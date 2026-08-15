#!/usr/bin/env python3
"""
fbv_diff.py - compare two passive Line 6 FBV captures.

The tool never opens a serial port and never transmits anything.
It compares already-captured hexadecimal FBV traffic and highlights frames
whose frequency changed between a baseline and an action capture.

Examples:
    python3 tools/fbv_diff.py idle.txt button.txt --profile fbv3
    python3 tools/fbv_diff.py idle.csv action.csv --profile legacy
    python3 tools/fbv_diff.py idle.txt action.txt --json
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

import fbv_decode


def load_text(path: Path) -> list[list[int]]:
    frames: list[list[int]] = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            data = fbv_decode.parse_bytes(line)
            if not data:
                continue
            found, _trailing = fbv_decode.extract_frames(data)
            frames.extend(found)
    return frames


def load_csv(path: Path) -> list[list[int]]:
    frames: list[list[int]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "hex" not in reader.fieldnames:
            raise SystemExit(f"{path}: CSV input must contain a 'hex' column")
        for row in reader:
            text = (row.get("hex") or "").strip()
            if not text:
                continue
            data = fbv_decode.parse_bytes(text)
            if not data:
                continue
            found, _trailing = fbv_decode.extract_frames(data)
            frames.extend(found)
    return frames


def load_capture(path: Path) -> list[list[int]]:
    if not path.exists():
        raise SystemExit(f"File not found: {path}")
    if path.suffix.lower() == ".csv":
        return load_csv(path)
    return load_text(path)


def key(frame: Iterable[int]) -> tuple[int, ...]:
    return tuple(frame)


def hamming_positions(a: tuple[int, ...], b: tuple[int, ...]) -> list[int]:
    if len(a) != len(b):
        return []
    return [i for i, (x, y) in enumerate(zip(a, b)) if x != y]


def closest_baseline_candidate(
    frame: tuple[int, ...], baseline_keys: Iterable[tuple[int, ...]]
) -> tuple[tuple[int, ...] | None, list[int]]:
    """Find the closest same-length/same-command baseline frame."""
    if len(frame) < 3:
        return None, []

    best = None
    best_pos: list[int] = []
    for candidate in baseline_keys:
        if len(candidate) != len(frame) or len(candidate) < 3:
            continue
        if candidate[2] != frame[2]:
            continue
        pos = hamming_positions(candidate, frame)
        if not pos:
            continue
        if best is None or len(pos) < len(best_pos):
            best = candidate
            best_pos = pos
    return best, best_pos


def explain_positions(
    baseline: tuple[int, ...], action: tuple[int, ...], positions: list[int]
) -> str:
    labels = {0: "start", 1: "length", 2: "command", 3: "payload[0]/id", 4: "payload[1]/value"}
    parts = []
    for pos in positions:
        label = labels.get(pos, f"byte[{pos}]")
        parts.append(f"{label}: {baseline[pos]:02X}->{action[pos]:02X}")
    return ", ".join(parts)


def analyze(baseline_frames: list[list[int]], action_frames: list[list[int]], profile: str):
    base = Counter(key(f) for f in baseline_frames)
    act = Counter(key(f) for f in action_frames)

    rows = []
    all_keys = sorted(set(base) | set(act))
    for frame in all_keys:
        before = base[frame]
        after = act[frame]
        delta = after - before
        if delta == 0:
            status = "unchanged"
        elif before == 0:
            status = "new"
        elif after == 0:
            status = "disappeared"
        elif delta > 0:
            status = "increased"
        else:
            status = "decreased"

        decoded = fbv_decode.decode(list(frame), profile)
        nearest, positions = (None, [])
        relation = ""
        if status in {"new", "increased"}:
            nearest, positions = closest_baseline_candidate(frame, base.keys())
            if nearest and positions:
                relation = explain_positions(nearest, frame, positions)

        rows.append(
            {
                "frame": fbv_decode.hex_string(frame),
                "before": before,
                "after": after,
                "delta": delta,
                "status": status,
                "command": decoded.command,
                "evidence": decoded.evidence,
                "description": decoded.description,
                "closest_baseline": fbv_decode.hex_string(nearest) if nearest else "",
                "changed_bytes": positions,
                "relation": relation,
            }
        )

    return rows


def print_summary(rows, baseline_count: int, action_count: int, show_common: bool):
    changed = [r for r in rows if r["status"] != "unchanged"]
    print("Line 6 FBV capture diff")
    print(f"Baseline frames : {baseline_count}")
    print(f"Action frames   : {action_count}")
    print(f"Changed patterns: {len(changed)}")
    print()

    order = ["new", "increased", "disappeared", "decreased"]
    if show_common:
        order.append("unchanged")

    titles = {
        "new": "NEW IN ACTION",
        "increased": "MORE FREQUENT IN ACTION",
        "disappeared": "MISSING FROM ACTION",
        "decreased": "LESS FREQUENT IN ACTION",
        "unchanged": "UNCHANGED",
    }

    any_output = False
    for status in order:
        subset = [r for r in rows if r["status"] == status]
        if not subset:
            continue
        any_output = True
        print(f"== {titles[status]} ==")
        for r in subset:
            print(f"{r['frame']}   baseline={r['before']} action={r['after']} delta={r['delta']:+d}")
            ev = f" [{r['evidence']}]" if r["evidence"] else ""
            print(f"  -> {r['command']}{ev}: {r['description']}")
            if r["relation"]:
                print(f"  ~= closest baseline: {r['closest_baseline']}")
                print(f"     changed: {r['relation']}")
        print()

    if not any_output:
        print("No frame-frequency differences found.")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Compare two passive Line 6 FBV captures."
    )
    p.add_argument("baseline", help="Idle/reference capture (text or CSV)")
    p.add_argument("action", help="Action capture (text or CSV)")
    p.add_argument(
        "--profile",
        choices=sorted(fbv_decode.PROFILES),
        default="generic",
        help="Physical-control naming profile (default: generic)",
    )
    p.add_argument(
        "--show-common",
        action="store_true",
        help="Also print frame patterns whose count did not change",
    )
    p.add_argument(
        "--json",
        action="store_true",
        help="Emit one JSON summary object instead of human-readable text",
    )
    return p


def main() -> int:
    args = build_parser().parse_args()
    baseline_path = Path(args.baseline)
    action_path = Path(args.action)

    baseline_frames = load_capture(baseline_path)
    action_frames = load_capture(action_path)
    rows = analyze(baseline_frames, action_frames, args.profile)

    if args.json:
        print(json.dumps({
            "baseline": str(baseline_path),
            "action": str(action_path),
            "profile": args.profile,
            "baseline_frame_count": len(baseline_frames),
            "action_frame_count": len(action_frames),
            "differences": [r for r in rows if args.show_common or r["status"] != "unchanged"],
        }, ensure_ascii=False, indent=2))
    else:
        print_summary(rows, len(baseline_frames), len(action_frames), args.show_common)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
