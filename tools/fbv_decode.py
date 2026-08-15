#!/usr/bin/env python3
"""
fbv_decode.py - passive Line 6 FBV frame decoder

This tool decodes already-captured hexadecimal FBV traffic.
It does not open a serial port and never transmits anything.

Examples:
    python3 fbv_decode.py
    echo "F0 03 81 01 01" | python3 fbv_decode.py --profile fbv3
    python3 fbv_decode.py capture.txt --profile legacy
    python3 fbv_decode.py capture.csv --profile fbv3
    python3 fbv_decode.py capture.txt --json

Evidence labels follow the Line6 Protocol Research repository:
SC, XSC, INF, XR, CONFLICT, TODO, LAB.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Optional


COMMANDS = {
    0x01: ("HOST_REQUEST / KEEPALIVE", "XSC"),
    0x04: ("LED_STATE", "XSC"),
    0x05: ("LED_COLOR", "XSC"),
    0x08: ("SHORT_DISPLAY", "XSC"),
    0x09: ("DISPLAY_SEGMENT_1", "SC"),
    0x0A: ("DISPLAY_SEGMENT_2", "SC"),
    0x0B: ("DISPLAY_SEGMENT_3", "SC"),
    0x0C: ("DISPLAY_SEGMENT_4 / TUNER_NOTE", "XSC"),
    0x10: ("MAIN_DISPLAY", "XSC"),
    0x20: ("ACCIDENTAL / FLAT", "XSC"),
    0x30: ("STARTUP / HEARTBEAT_PART_2", "XSC"),
    0x31: ("STARTUP_CONFIG", "XSC"),
    0x40: ("CONFIG_START", "XSC"),
    0x41: ("CONFIG_END", "SC"),
    0x50: ("FBV3_STARTUP_RESPONSE", "SC"),
    0x80: ("ALIVE / SETTINGS_REQUEST", "CONFLICT"),
    0x81: ("BUTTON", "XSC"),
    0x82: ("EXPRESSION", "XSC"),
    0x90: ("STARTUP / HEARTBEAT_PART_1", "XSC"),
}

GENERIC_IDS = {
    0x00: "Down / Bank Down",
    0x01: "Function / Amp 1",
    0x02: "FS1 / FX Loop",
    0x03: "Pedal 1 green / Volume LED",
    0x10: "Up / Bank Up",
    0x11: "Amp 2",
    0x12: "FS2 / Stomp 1",
    0x13: "Pedal 1 red / Wah LED",
    0x20: "A / Channel A",
    0x21: "FS5 / Reverb",
    0x22: "Stomp 2",
    0x23: "Pedal 2 green",
    0x30: "B / Channel B",
    0x31: "Pitch / Tremolo",
    0x32: "Stomp 3",
    0x33: "Pedal 2 red",
    0x40: "C / Channel C",
    0x41: "FS3 / Modulation",
    0x43: "Toe switch / Pedal 1 switch",
    0x50: "D / Channel D",
    0x51: "FS4 / Delay",
    0x53: "Pedal 2 switch",
    0x60: "Favorite channel",
    0x61: "Tap / Tap Tempo",
}

FBV3_IDS = {
    0x00: "Down",
    0x01: "Function",
    0x02: "FS1",
    0x03: "Volume LED",
    0x10: "Up",
    0x12: "FS2",
    0x13: "Wah LED",
    0x20: "A",
    0x21: "FS5",
    0x30: "B",
    0x40: "C",
    0x41: "FS3",
    0x43: "Toe switch",
    0x50: "D",
    0x51: "FS4",
    0x61: "Tap",
}

LEGACY_IDS = {
    0x00: "Bank Down",
    0x01: "Amp 1",
    0x02: "FX Loop",
    0x03: "Pedal 1 green",
    0x10: "Bank Up",
    0x11: "Amp 2",
    0x12: "Stomp 1",
    0x13: "Pedal 1 red",
    0x20: "Channel A",
    0x21: "Reverb",
    0x22: "Stomp 2",
    0x23: "Pedal 2 green",
    0x30: "Channel B",
    0x31: "Pitch / Tremolo (model-dependent label)",
    0x32: "Stomp 3",
    0x33: "Pedal 2 red",
    0x40: "Channel C",
    0x41: "Modulation",
    0x43: "Pedal 1 switch",
    0x50: "Channel D",
    0x51: "Delay",
    0x53: "Pedal 2 switch",
    0x60: "Favorite channel",
    0x61: "Tap Tempo",
}

PROFILES = {
    "generic": GENERIC_IDS,
    "fbv3": FBV3_IDS,
    "legacy": LEGACY_IDS,
}

COLORS = {
    0x00: "no color",
    0x01: "white",
    0x02: "red",
    0x03: "green",
    0x04: "dark blue",
    0x05: "light blue",
    0x06: "yellow",
    0x07: "purple",
    0x08: "orange",
    0x09: "pink",
}

HEX_BYTE_RE = re.compile(r"(?i)(?<![0-9a-f])(?:0x)?([0-9a-f]{2})(?![0-9a-f])")


@dataclass
class DecodedFrame:
    raw: str
    valid_length: bool
    expected_length: int
    actual_length: int
    command: Optional[str] = None
    command_hex: Optional[str] = None
    evidence: Optional[str] = None
    description: str = ""
    id_hex: Optional[str] = None
    id_name: Optional[str] = None
    value: Optional[int] = None
    timestamp: str = ""
    direction: str = ""
    action: str = ""
    notes: str = ""


def printable(data: Iterable[int]) -> str:
    return "".join(chr(b) if 32 <= b <= 126 else "." for b in data)


def hex_string(data: Iterable[int]) -> str:
    return " ".join(f"{b:02X}" for b in data)


def parse_bytes(text: str) -> list[int]:
    """Extract hex bytes, ignoring anything before the first F0 marker."""
    vals = [int(m.group(1), 16) for m in HEX_BYTE_RE.finditer(text)]
    try:
        start = vals.index(0xF0)
    except ValueError:
        return []
    return vals[start:]


def extract_frames(data: list[int]) -> tuple[list[list[int]], list[int]]:
    """
    Split a byte stream into FBV frames using:
        total frame size = length_byte + 2
    Returns (frames, trailing_or_invalid_bytes).
    """
    frames: list[list[int]] = []
    i = 0

    while i < len(data):
        if data[i] != 0xF0:
            i += 1
            continue

        if i + 1 >= len(data):
            return frames, data[i:]

        length_byte = data[i + 1]
        total = length_byte + 2

        # A legal message needs at least F0 + length + command.
        if total < 3:
            i += 1
            continue

        if i + total > len(data):
            return frames, data[i:]

        frames.append(data[i:i + total])
        i += total

    return frames, []


def id_name(identifier: int, profile: str) -> str:
    return PROFILES[profile].get(identifier, f"unknown ID 0x{identifier:02X}")


def state_name(value: int) -> str:
    if value == 0:
        return "RELEASED / OFF"
    if value == 1:
        return "PRESSED / ON"
    if value == 2:
        return "state 2 (reported as OFF by FBV3Bridge)"
    return f"state {value}"


def decode(frame: list[int], profile: str) -> DecodedFrame:
    expected = frame[1] + 2 if len(frame) >= 2 else 0
    valid = len(frame) == expected

    result = DecodedFrame(
        raw=hex_string(frame),
        valid_length=valid,
        expected_length=expected,
        actual_length=len(frame),
    )

    if len(frame) < 3:
        result.description = "Incomplete frame"
        return result

    cmd = frame[2]
    payload = frame[3:]
    name, evidence = COMMANDS.get(cmd, ("UNKNOWN_COMMAND", "TODO"))

    result.command = name
    result.command_hex = f"0x{cmd:02X}"
    result.evidence = evidence

    if cmd == 0x81 and len(payload) >= 2:
        ident, value = payload[0], payload[1]
        result.id_hex = f"0x{ident:02X}"
        result.id_name = id_name(ident, profile)
        result.value = value
        result.description = f"{result.id_name}: {state_name(value)}"

    elif cmd == 0x82 and len(payload) >= 2:
        ident, value = payload[0], payload[1] & 0x7F
        pedal_names = {
            0x00: "Pedal 1 / Wah",
            0x01: "Pedal 2 / Volume",
        }
        result.id_hex = f"0x{ident:02X}"
        result.id_name = pedal_names.get(ident, f"Pedal 0x{ident:02X}")
        result.value = value
        result.description = f"{result.id_name}: {value}/127"

    elif cmd == 0x04 and len(payload) >= 2:
        ident, value = payload[0], payload[1]
        result.id_hex = f"0x{ident:02X}"
        result.id_name = id_name(ident, profile)
        result.value = value
        result.description = f"LED {result.id_name}: {state_name(value)}"

    elif cmd == 0x05 and len(payload) >= 2:
        ident, value = payload[0], payload[1]
        result.id_hex = f"0x{ident:02X}"
        result.id_name = id_name(ident, profile)
        result.value = value
        result.description = f"RGB {result.id_name}: {COLORS.get(value, f'unknown color {value}')}"

    elif cmd == 0x08:
        text = printable(payload)
        result.description = f"Short display: {text!r}"

    elif cmd in (0x09, 0x0A, 0x0B, 0x0C) and payload:
        char = printable(payload[:1])
        result.value = payload[0]
        result.description = f"Display segment {cmd - 0x08}: {char!r} (0x{payload[0]:02X})"

    elif cmd == 0x10:
        if len(payload) >= 2:
            prefix = payload[:2]
            text = printable(payload[2:])
            result.description = f"Main display prefix={hex_string(prefix)} text={text!r}"
        else:
            result.description = f"Main display payload={hex_string(payload)}"

    elif cmd == 0x20 and payload:
        result.value = payload[0]
        result.description = f"Flat/accidental indicator: {'ON' if payload[0] else 'OFF'}"

    elif cmd == 0x01:
        if payload == [0x00]:
            result.description = (
                "Host request / keepalive 00. Public projects call this "
                "board-type request or heartbeat/init-like."
            )
        elif payload == [0x01]:
            result.description = (
                "Host request / keepalive 01. Used by public projects around "
                "pedal-position/FBV3 keepalive initialization."
            )
        else:
            result.description = f"Host request payload={hex_string(payload)}"

    elif cmd == 0x30:
        if payload == [0x08]:
            result.description = "Startup / heartbeat part 2: known payload 08"
        else:
            result.description = f"Startup / heartbeat part 2 payload={hex_string(payload)}"

    elif cmd == 0x31:
        result.description = f"Startup/config parameters: {hex_string(payload)}"

    elif cmd == 0x40:
        result.description = "Configuration start marker"

    elif cmd == 0x41:
        result.description = "Configuration end marker"

    elif cmd == 0x50:
        if payload == [0x00]:
            result.description = "FBV3 startup response payload 00"
        else:
            result.description = f"FBV3 startup response payload={hex_string(payload)}"

    elif cmd == 0x80:
        result.description = (
            "Meaning unresolved: public projects disagree between "
            "'alive' and 'request settings'."
        )

    elif cmd == 0x90:
        if payload == [0x01]:
            result.description = "FBV3 initial startup request (payload 01)"
        elif payload == [0x00]:
            result.description = "Startup / heartbeat part 1 (payload 00)"
        else:
            result.description = f"Startup / heartbeat part 1 payload={hex_string(payload)}"

    else:
        result.description = f"Payload: {hex_string(payload)}"

    return result


def infer_direction(text: str) -> str:
    u = text.upper()
    if re.search(r"\bRX\b", u):
        return "RX"
    if re.search(r"\bTX\b", u):
        return "TX"
    if "HOST" in u and ("->" in u or "→" in u):
        return "HOST"
    if "FBV" in u and ("->" in u or "→" in u):
        return "FBV"
    return ""


def decode_line(
    line: str,
    profile: str,
    metadata: Optional[dict[str, str]] = None,
) -> list[DecodedFrame]:
    data = parse_bytes(line)
    if not data:
        return []

    frames, trailing = extract_frames(data)
    results = [decode(f, profile) for f in frames]

    meta = metadata or {}
    for item in results:
        item.timestamp = meta.get("timestamp", "")
        item.direction = meta.get("direction", "") or infer_direction(line)
        item.action = meta.get("action", "")
        item.notes = meta.get("notes", "")

    if trailing:
        expected = trailing[1] + 2 if len(trailing) >= 2 else 0
        bad = DecodedFrame(
            raw=hex_string(trailing),
            valid_length=False,
            expected_length=expected,
            actual_length=len(trailing),
            command="INCOMPLETE",
            evidence="TODO",
            description="Incomplete trailing frame",
            timestamp=meta.get("timestamp", ""),
            direction=meta.get("direction", "") or infer_direction(line),
            action=meta.get("action", ""),
            notes=meta.get("notes", ""),
        )
        results.append(bad)

    return results


def format_text(item: DecodedFrame) -> str:
    prefix = []
    if item.timestamp:
        prefix.append(item.timestamp)
    if item.direction:
        prefix.append(item.direction)
    if item.action:
        prefix.append(f"[{item.action}]")

    left = " ".join(prefix)
    if left:
        left += "  "

    validity = "" if item.valid_length else (
        f"  ! LENGTH actual={item.actual_length} expected={item.expected_length}"
    )

    cmd = item.command or "?"
    ev = f"[{item.evidence}]" if item.evidence else ""

    return (
        f"{left}{item.raw}\n"
        f"  -> {cmd} {ev}: {item.description}{validity}"
    )


def emit(items: Iterable[DecodedFrame], json_mode: bool) -> None:
    for item in items:
        if json_mode:
            print(json.dumps(asdict(item), ensure_ascii=False))
        else:
            print(format_text(item))


def read_csv(path: Path, profile: str, json_mode: bool) -> int:
    count = 0
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "hex" not in reader.fieldnames:
            raise SystemExit("CSV input must contain a 'hex' column.")

        for row in reader:
            hex_text = (row.get("hex") or "").strip()
            if not hex_text:
                continue

            metadata = {
                "timestamp": (row.get("timestamp") or "").strip(),
                "direction": (row.get("direction") or "").strip(),
                "action": (row.get("action") or "").strip(),
                "notes": (row.get("notes") or "").strip(),
            }
            items = decode_line(hex_text, profile, metadata)
            emit(items, json_mode)
            count += len(items)
    return count


def read_text_stream(
    lines: Iterable[str],
    profile: str,
    json_mode: bool,
) -> int:
    count = 0
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        items = decode_line(line, profile)
        emit(items, json_mode)
        count += len(items)
    return count


def interactive(profile: str, json_mode: bool) -> None:
    print("Line 6 FBV passive frame decoder")
    print(f"Profile: {profile}")
    print("Paste hexadecimal frames. Type q to quit.")
    print()

    while True:
        try:
            line = input("fbv> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if line.lower() in {"q", "quit", "exit"}:
            return
        if not line:
            continue

        items = decode_line(line, profile)
        if not items:
            print("No F0-framed hexadecimal data found.")
            continue
        emit(items, json_mode)


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Passive decoder for captured Line 6 FBV hexadecimal frames."
    )
    p.add_argument(
        "input",
        nargs="?",
        help="Text or CSV capture file. If omitted, stdin or interactive mode is used.",
    )
    p.add_argument(
        "--profile",
        choices=sorted(PROFILES),
        default="generic",
        help="Physical control naming profile (default: generic).",
    )
    p.add_argument(
        "--json",
        action="store_true",
        help="Output one JSON object per decoded frame.",
    )
    return p


def main() -> int:
    args = build_arg_parser().parse_args()

    if args.input:
        path = Path(args.input)
        if not path.exists():
            print(f"File not found: {path}", file=sys.stderr)
            return 2

        if path.suffix.lower() == ".csv":
            read_csv(path, args.profile, args.json)
        else:
            with path.open("r", encoding="utf-8", errors="replace") as fh:
                read_text_stream(fh, args.profile, args.json)
        return 0

    if not sys.stdin.isatty():
        read_text_stream(sys.stdin, args.profile, args.json)
        return 0

    interactive(args.profile, args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
