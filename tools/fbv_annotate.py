#!/usr/bin/env python3
"""
fbv_annotate.py - attach experimental action markers to captured FBV frames.

Typical workflow:

1. fbv_logger.py records capture.csv and markers.csv.
2. The operator types short labels while testing hardware:
       lp
       lr
       rp
       rr
3. fbv_annotate.py associates each marker with the nearest captured frame.
4. fbv_analyze.py can correlate changing byte values with those action labels.

Examples:

    python3 tools/fbv_annotate.py \
        fbv_capture_.../capture.csv \
        fbv_capture_.../markers.csv

    python3 tools/fbv_annotate.py \
        capture.csv markers.csv \
        --window 0.5 \
        --offset -0.15 \
        --output capture_annotated.csv

The source capture is never modified unless --output explicitly names it.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


@dataclass
class Marker:
    timestamp: float
    action: str
    notes: str = ""


@dataclass
class FrameRow:
    row: dict[str, str]
    timestamp: float
    index: int


def parse_float(value: str, what: str) -> float:
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"invalid {what}: {value!r}") from exc


def read_capture(path: Path) -> tuple[list[str], list[FrameRow]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError("capture CSV has no header")
        if "timestamp" not in reader.fieldnames:
            raise ValueError("capture CSV needs a 'timestamp' column")
        if "action" not in reader.fieldnames:
            raise ValueError("capture CSV needs an 'action' column")

        fieldnames = list(reader.fieldnames)
        rows: list[FrameRow] = []

        for index, row in enumerate(reader):
            ts_text = (row.get("timestamp") or "").strip()
            if not ts_text:
                continue

            timestamp = parse_float(ts_text, "capture timestamp")
            rows.append(
                FrameRow(
                    row={k: (v or "") for k, v in row.items()},
                    timestamp=timestamp,
                    index=index,
                )
            )

    return fieldnames, rows


def read_markers(path: Path) -> list[Marker]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError("markers CSV has no header")

        required = {"timestamp", "action"}
        missing = required.difference(reader.fieldnames)
        if missing:
            raise ValueError(
                "markers CSV missing columns: "
                + ", ".join(sorted(missing))
            )

        markers: list[Marker] = []

        for row in reader:
            ts_text = (row.get("timestamp") or "").strip()
            action = (row.get("action") or "").strip()

            if not ts_text or not action:
                continue

            markers.append(
                Marker(
                    timestamp=parse_float(
                        ts_text,
                        "marker timestamp",
                    ),
                    action=action,
                    notes=(row.get("notes") or "").strip(),
                )
            )

    markers.sort(key=lambda item: item.timestamp)
    return markers


def append_action(existing: str, action: str) -> str:
    existing = existing.strip()
    action = action.strip()

    if not existing:
        return action

    parts = [part.strip() for part in existing.split(" | ")]
    if action in parts:
        return existing

    return existing + " | " + action


def append_note(existing: str, note: str) -> str:
    existing = existing.strip()
    note = note.strip()

    if not note:
        return existing
    if not existing:
        return note
    if note in existing:
        return existing

    return existing + " | " + note


def find_nearest_frame(
    frames: list[FrameRow],
    target_time: float,
    window: float,
    used_indexes: Optional[set[int]] = None,
) -> Optional[FrameRow]:
    best: Optional[FrameRow] = None
    best_distance = math.inf

    for frame in frames:
        if used_indexes is not None and frame.index in used_indexes:
            continue

        distance = abs(frame.timestamp - target_time)

        if distance > window:
            continue

        if distance < best_distance:
            best = frame
            best_distance = distance
        elif (
            best is not None
            and distance == best_distance
            and frame.timestamp < best.timestamp
        ):
            # Deterministic tie-break: prefer the earlier frame.
            best = frame

    return best


def find_frames_within_window(
    frames: list[FrameRow],
    target_time: float,
    window: float,
) -> list[FrameRow]:
    return [
        frame
        for frame in frames
        if abs(frame.timestamp - target_time) <= window
    ]


def annotate_nearest(
    frames: list[FrameRow],
    markers: list[Marker],
    window: float,
    offset: float,
    reuse_frames: bool,
) -> list[tuple[Marker, Optional[FrameRow], float]]:
    used: set[int] = set()
    result = []

    for marker in markers:
        target = marker.timestamp + offset
        frame = find_nearest_frame(
            frames,
            target,
            window,
            None if reuse_frames else used,
        )

        if frame is not None:
            frame.row["action"] = append_action(
                frame.row.get("action", ""),
                marker.action,
            )

            marker_note = (
                f"marker@{marker.timestamp:.6f}"
                + (
                    f" ({marker.notes})"
                    if marker.notes
                    else ""
                )
            )

            if "notes" in frame.row:
                frame.row["notes"] = append_note(
                    frame.row.get("notes", ""),
                    marker_note,
                )

            if not reuse_frames:
                used.add(frame.index)

            result.append(
                (
                    marker,
                    frame,
                    frame.timestamp - target,
                )
            )
        else:
            result.append((marker, None, math.nan))

    return result


def annotate_window(
    frames: list[FrameRow],
    markers: list[Marker],
    window: float,
    offset: float,
) -> list[tuple[Marker, list[FrameRow]]]:
    result = []

    for marker in markers:
        target = marker.timestamp + offset
        matched = find_frames_within_window(
            frames,
            target,
            window,
        )

        for frame in matched:
            frame.row["action"] = append_action(
                frame.row.get("action", ""),
                marker.action,
            )

            marker_note = (
                f"marker@{marker.timestamp:.6f}"
                + (
                    f" ({marker.notes})"
                    if marker.notes
                    else ""
                )
            )

            if "notes" in frame.row:
                frame.row["notes"] = append_note(
                    frame.row.get("notes", ""),
                    marker_note,
                )

        result.append((marker, matched))

    return result


def write_capture(
    path: Path,
    fieldnames: list[str],
    frames: list[FrameRow],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=fieldnames,
            extrasaction="ignore",
        )
        writer.writeheader()

        for frame in sorted(frames, key=lambda item: item.index):
            writer.writerow(frame.row)


def default_output_path(capture_path: Path) -> Path:
    return capture_path.with_name(
        capture_path.stem + "_annotated.csv"
    )


def print_nearest_report(
    matches: list[tuple[Marker, Optional[FrameRow], float]],
) -> None:
    print("Marker association report")
    print()

    for marker, frame, delta in matches:
        if frame is None:
            print(
                f"  {marker.timestamp:10.6f}  "
                f"{marker.action:<24} -> NO FRAME"
            )
            continue

        direction = frame.row.get("direction", "")
        raw_hex = frame.row.get("hex", "")

        print(
            f"  {marker.timestamp:10.6f}  "
            f"{marker.action:<24} -> "
            f"{frame.timestamp:10.6f}  "
            f"delta={delta:+.6f}s  "
            f"{direction:<12}  {raw_hex}"
        )


def print_window_report(
    matches: list[tuple[Marker, list[FrameRow]]],
) -> None:
    print("Marker window association report")
    print()

    for marker, frames in matches:
        print(
            f"  {marker.timestamp:10.6f}  "
            f"{marker.action:<24} -> "
            f"{len(frames)} frame(s)"
        )


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Associate experimental action markers with captured "
            "Line 6 FBV frames."
        )
    )

    p.add_argument(
        "capture",
        help="capture.csv produced by fbv_logger.py",
    )

    p.add_argument(
        "markers",
        help="markers.csv produced by fbv_logger.py",
    )

    p.add_argument(
        "--output",
        help=(
            "Annotated CSV output. Default: "
            "capture_annotated.csv beside the source capture."
        ),
    )

    p.add_argument(
        "--window",
        type=float,
        default=0.5,
        help=(
            "Maximum marker/frame distance in seconds "
            "(default: 0.5)."
        ),
    )

    p.add_argument(
        "--offset",
        type=float,
        default=0.0,
        help=(
            "Shift marker timestamps before matching. "
            "Negative values compensate for typing after the physical action."
        ),
    )

    p.add_argument(
        "--strategy",
        choices=["nearest", "window"],
        default="nearest",
        help=(
            "nearest: annotate one closest frame per marker; "
            "window: annotate every frame within the time window."
        ),
    )

    p.add_argument(
        "--reuse-frames",
        action="store_true",
        help=(
            "With nearest strategy, allow several markers to attach "
            "to the same frame."
        ),
    )

    return p


def main() -> int:
    args = build_arg_parser().parse_args()

    if args.window < 0:
        print("--window must be >= 0", file=sys.stderr)
        return 2

    capture_path = Path(args.capture)
    markers_path = Path(args.markers)

    if not capture_path.exists():
        print(
            f"Capture not found: {capture_path}",
            file=sys.stderr,
        )
        return 2

    if not markers_path.exists():
        print(
            f"Markers not found: {markers_path}",
            file=sys.stderr,
        )
        return 2

    try:
        fieldnames, frames = read_capture(capture_path)
        markers = read_markers(markers_path)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    output_path = (
        Path(args.output)
        if args.output
        else default_output_path(capture_path)
    )

    if args.strategy == "nearest":
        matches = annotate_nearest(
            frames=frames,
            markers=markers,
            window=args.window,
            offset=args.offset,
            reuse_frames=args.reuse_frames,
        )
        print_nearest_report(matches)
        matched_count = sum(
            1 for _marker, frame, _delta in matches
            if frame is not None
        )
    else:
        matches = annotate_window(
            frames=frames,
            markers=markers,
            window=args.window,
            offset=args.offset,
        )
        print_window_report(matches)
        matched_count = sum(
            1 for _marker, matched in matches
            if matched
        )

    write_capture(
        output_path,
        fieldnames,
        frames,
    )

    print()
    print(f"Markers          : {len(markers)}")
    print(f"Markers matched  : {matched_count}")
    print(f"Annotated CSV    : {output_path}")
    print()
    print(
        "Next step:\n"
        f"  python3 tools/fbv_analyze.py "
        f"{output_path} --only-unknown"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
