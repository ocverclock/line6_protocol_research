#!/usr/bin/env python3
"""
fbv_analyze.py - structure discovery for captured Line 6 FBV traffic.

Unlike fbv_decode.py, this tool does not need to know what a command means.
It groups observed frames by structure and studies each byte position:

- fixed bytes
- binary/state-like bytes
- low-cardinality selector/ID-like bytes
- wide-range / analog-like bytes
- simple counter-like sequences
- action/value correlations when CSV annotations are available

The tool is passive. It never opens a serial port and never transmits anything.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Iterable, Optional

import fbv_decode


@dataclass
class Observation:
    frame: list[int]
    timestamp: str = ""
    direction: str = ""
    action: str = ""
    notes: str = ""


@dataclass
class ByteAnalysis:
    position: int
    field: str
    classification: str
    unique_count: int
    min_value: int
    max_value: int
    values: list[str]
    counts: dict[str, int]
    action_hints: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class GroupAnalysis:
    direction: str
    length_byte: int
    total_length: int
    command: int
    known_name: str
    evidence: str
    observations: int
    unique_frames: int
    pattern: str
    byte_analysis: list[ByteAnalysis]
    hypotheses: list[str]


def field_name(position: int) -> str:
    if position == 0:
        return "start"
    if position == 1:
        return "length"
    if position == 2:
        return "command"
    return f"payload[{position - 3}]"


def hx(value: int) -> str:
    return f"{value:02X}"


def parse_frame_line(text: str) -> list[list[int]]:
    data = fbv_decode.parse_bytes(text)
    if not data:
        return []
    frames, _trailing = fbv_decode.extract_frames(data)
    return frames


def load_text(lines: Iterable[str]) -> list[Observation]:
    out: list[Observation] = []
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        direction = fbv_decode.infer_direction(line)
        for frame in parse_frame_line(line):
            out.append(Observation(frame=frame, direction=direction))
    return out


def load_csv(path: Path) -> list[Observation]:
    out: list[Observation] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "hex" not in reader.fieldnames:
            raise SystemExit("CSV input must contain a 'hex' column.")
        for row in reader:
            raw_hex = (row.get("hex") or "").strip()
            if not raw_hex:
                continue
            for frame in parse_frame_line(raw_hex):
                out.append(
                    Observation(
                        frame=frame,
                        timestamp=(row.get("timestamp") or "").strip(),
                        direction=(row.get("direction") or "").strip(),
                        action=(row.get("action") or "").strip(),
                        notes=(row.get("notes") or "").strip(),
                    )
                )
    return out


def load_input(path: Optional[Path]) -> list[Observation]:
    if path is None:
        return load_text(sys.stdin)
    if path.suffix.lower() == ".csv":
        return load_csv(path)
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        return load_text(fh)


def is_counter_like(values_in_order: list[int]) -> bool:
    if len(values_in_order) < 5:
        return False
    if len(set(values_in_order)) < 4:
        return False

    transitions = 0
    steps = 0
    previous = values_in_order[0]

    for current in values_in_order[1:]:
        if current == previous:
            previous = current
            continue
        transitions += 1
        if current == ((previous + 1) & 0xFF):
            steps += 1
        previous = current

    return transitions >= 3 and (steps / transitions) >= 0.75


def classify_values(values_in_order: list[int]) -> str:
    unique = sorted(set(values_in_order))
    n = len(unique)
    span = unique[-1] - unique[0]

    if n == 1:
        return "fixed"

    if set(unique).issubset({0, 1}) and n == 2:
        return "binary/state-like"

    if is_counter_like(values_in_order):
        return "counter-like"

    # Wide ranges must be checked before generic selector/ID heuristics.
    # A pedal captured at only 8-16 positions is still an analog-like field.
    if n >= 8 and span >= 16:
        if unique[-1] <= 0x7F:
            return "wide-range/7-bit-like"
        return "wide-range"

    if 2 <= n <= 4:
        return "low-cardinality"

    if 5 <= n <= 16:
        return "selector/ID-like"

    return "variable"


def action_hints_for_position(
    observations: list[Observation],
    position: int,
    max_values: int = 16,
) -> dict[str, list[str]]:
    mapping: dict[int, set[str]] = defaultdict(set)

    for obs in observations:
        if not obs.action or position >= len(obs.frame):
            continue
        mapping[obs.frame[position]].add(obs.action)

    if not mapping or len(mapping) > max_values:
        return {}

    return {
        hx(value): sorted(actions)
        for value, actions in sorted(mapping.items())
        if actions
    }


def analyze_byte_position(
    observations: list[Observation],
    position: int,
) -> ByteAnalysis:
    values = [obs.frame[position] for obs in observations]
    counts = Counter(values)
    unique = sorted(counts)
    classification = classify_values(values)

    if len(unique) <= 16:
        display_values = [hx(v) for v in unique]
    else:
        display_values = [hx(unique[0]), "...", hx(unique[-1])]

    return ByteAnalysis(
        position=position,
        field=field_name(position),
        classification=classification,
        unique_count=len(unique),
        min_value=min(unique),
        max_value=max(unique),
        values=display_values,
        counts={hx(k): v for k, v in sorted(counts.items())},
        action_hints=action_hints_for_position(observations, position),
    )


def make_pattern(analyses: list[ByteAnalysis]) -> str:
    parts: list[str] = []

    for item in analyses:
        if item.unique_count == 1:
            parts.append(hx(item.min_value))
        elif item.classification == "binary/state-like":
            parts.append("{00|01}")
        else:
            parts.append("??")

    return " ".join(parts)


def command_info(command: int) -> tuple[str, str]:
    return fbv_decode.COMMANDS.get(
        command,
        ("UNKNOWN_COMMAND", "TODO"),
    )


def group_observations(
    observations: list[Observation],
    merge_directions: bool = False,
) -> dict[tuple[str, int, int], list[Observation]]:
    groups: dict[tuple[str, int, int], list[Observation]] = defaultdict(list)

    for obs in observations:
        if len(obs.frame) < 3:
            continue
        direction = "" if merge_directions else (obs.direction or "?")
        groups[(direction, obs.frame[1], obs.frame[2])].append(obs)

    return groups


def derive_hypotheses(
    observations: list[Observation],
    analyses: list[ByteAnalysis],
) -> list[str]:
    hints: list[str] = []

    variable_positions = [
        item for item in analyses[3:]
        if item.unique_count > 1
    ]

    for current, nxt in zip(analyses[3:], analyses[4:]):
        if (
            current.classification in {
                "low-cardinality",
                "selector/ID-like",
                "variable",
            }
            and current.unique_count >= 2
            and nxt.classification == "binary/state-like"
        ):
            pairs = defaultdict(set)
            for obs in observations:
                pairs[obs.frame[current.position]].add(
                    obs.frame[nxt.position]
                )

            both_states = sum(
                1
                for states in pairs.values()
                if {0, 1}.issubset(states)
            )

            if both_states >= 1:
                hints.append(
                    f"{current.field} is a candidate selector/physical ID; "
                    f"{nxt.field} is a candidate press/release or on/off state."
                )

    for item in variable_positions:
        if item.classification == "wide-range/7-bit-like":
            hints.append(
                f"{item.field} behaves like a 7-bit continuous value "
                f"(observed 0x{item.min_value:02X}..0x{item.max_value:02X})."
            )
        elif item.classification == "wide-range":
            hints.append(
                f"{item.field} behaves like a wide continuous/numeric value "
                f"(observed 0x{item.min_value:02X}..0x{item.max_value:02X})."
            )
        elif item.classification == "counter-like":
            hints.append(
                f"{item.field} behaves like an incrementing counter/sequence."
            )

    if not variable_positions:
        hints.append("All payload bytes are fixed in this capture.")

    if len(variable_positions) == 1:
        item = variable_positions[0]
        hints.append(
            f"Only {item.field} varies; this is the strongest candidate "
            "parameter for this message family."
        )

    for item in variable_positions:
        if item.action_hints and len(item.action_hints) <= 8:
            hints.append(
                f"{item.field} has action annotations associated with its "
                "observed values; inspect the value/action table."
            )

    seen = set()
    result = []
    for hint in hints:
        if hint not in seen:
            seen.add(hint)
            result.append(hint)

    return result


def analyze_group(
    key: tuple[str, int, int],
    observations: list[Observation],
) -> GroupAnalysis:
    direction, length_byte, command = key
    common_len = min(len(obs.frame) for obs in observations)

    analyses = [
        analyze_byte_position(observations, pos)
        for pos in range(common_len)
    ]

    known_name, evidence = command_info(command)

    return GroupAnalysis(
        direction=direction,
        length_byte=length_byte,
        total_length=length_byte + 2,
        command=command,
        known_name=known_name,
        evidence=evidence,
        observations=len(observations),
        unique_frames=len({tuple(obs.frame) for obs in observations}),
        pattern=make_pattern(analyses),
        byte_analysis=analyses,
        hypotheses=derive_hypotheses(observations, analyses),
    )


def analyze_capture(
    observations: list[Observation],
    merge_directions: bool = False,
    only_unknown: bool = False,
    min_count: int = 1,
) -> list[GroupAnalysis]:
    groups = group_observations(
        observations,
        merge_directions=merge_directions,
    )

    result: list[GroupAnalysis] = []

    for key, obs_group in groups.items():
        if len(obs_group) < min_count:
            continue

        command = key[2]
        if only_unknown and command in fbv_decode.COMMANDS:
            continue

        result.append(analyze_group(key, obs_group))

    result.sort(
        key=lambda g: (
            g.direction,
            g.command,
            g.length_byte,
        )
    )

    return result


def format_counts(item: ByteAnalysis) -> str:
    if item.unique_count > 16:
        return (
            f"{item.unique_count} values, "
            f"range {hx(item.min_value)}..{hx(item.max_value)}"
        )

    return ", ".join(
        f"{value}×{count}"
        for value, count in item.counts.items()
    )


def format_group(group: GroupAnalysis) -> str:
    direction = group.direction or "merged"

    known = (
        f"{group.known_name} [{group.evidence}]"
        if group.known_name != "UNKNOWN_COMMAND"
        else "UNKNOWN"
    )

    lines = [
        "=" * 72,
        (
            f"direction={direction}  command=0x{group.command:02X}  "
            f"length=0x{group.length_byte:02X} "
            f"(total {group.total_length})"
        ),
        (
            f"observations={group.observations}  "
            f"unique_frames={group.unique_frames}  known={known}"
        ),
        f"pattern: {group.pattern}",
        "",
        "byte analysis:",
    ]

    for item in group.byte_analysis:
        lines.append(
            f"  [{item.position:02d}] {item.field:<12} "
            f"{item.classification:<22} {format_counts(item)}"
        )

        if item.action_hints:
            for value, actions in item.action_hints.items():
                lines.append(
                    f"       value {value} -> actions: "
                    + " | ".join(actions)
                )

    if group.hypotheses:
        lines.append("")
        lines.append("heuristic hypotheses:")
        for hint in group.hypotheses:
            lines.append(f"  - {hint}")

    return "\n".join(lines)


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Discover byte structure and variable fields in captured "
            "Line 6 FBV-style frames."
        )
    )

    p.add_argument(
        "input",
        nargs="?",
        help="Text or CSV capture. If omitted, read text frames from stdin.",
    )

    p.add_argument(
        "--only-unknown",
        action="store_true",
        help="Show only commands absent from fbv_decode.py's known table.",
    )

    p.add_argument(
        "--merge-directions",
        action="store_true",
        help="Group both traffic directions together.",
    )

    p.add_argument(
        "--min-count",
        type=int,
        default=1,
        help="Ignore groups observed fewer than N times.",
    )

    p.add_argument(
        "--json",
        action="store_true",
        help="Output one JSON object per structural group.",
    )

    return p


def main() -> int:
    args = build_arg_parser().parse_args()

    if args.min_count < 1:
        print("--min-count must be >= 1", file=sys.stderr)
        return 2

    path: Optional[Path] = None

    if args.input:
        path = Path(args.input)
        if not path.exists():
            print(f"File not found: {path}", file=sys.stderr)
            return 2
    elif sys.stdin.isatty():
        print(
            "No input file supplied. Pipe a capture or provide a file path.",
            file=sys.stderr,
        )
        return 2

    observations = load_input(path)

    analyses = analyze_capture(
        observations,
        merge_directions=args.merge_directions,
        only_unknown=args.only_unknown,
        min_count=args.min_count,
    )

    if args.json:
        for group in analyses:
            print(json.dumps(asdict(group), ensure_ascii=False))
        return 0

    print(f"Frames observed : {len(observations)}")
    print(f"Groups analysed : {len(analyses)}")

    if args.only_unknown:
        print("Filter          : unknown commands only")

    print()

    if not analyses:
        print("No matching frame groups.")
        return 0

    for group in analyses:
        print(format_group(group))
        print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
