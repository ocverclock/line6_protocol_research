#!/usr/bin/env python3
"""
fbv_logger.py - passive live serial logger for Line 6 protocol research.

The program NEVER calls Serial.write() and is intended for receive-only capture.
Hardware must also be wired as a passive/high-impedance receive tap.

Supports:
- one serial input (TTL/UART or one bus direction);
- multiple simultaneous serial inputs (e.g. full-duplex RX and TX taps);
- baud values such as 31250 and 32150 when supported by pyserial/OS;
- raw .bin capture per channel;
- standard repository CSV output;
- optional live frame decode.

Dependency:
    sudo apt install python3-serial
or:
    python3 -m pip install pyserial

Examples:

Single UART:
    python3 tools/fbv_logger.py \
        --channel "UART:/dev/ttyUSB0:31250" \
        --decode --profile generic

Two receive-only directions:
    python3 tools/fbv_logger.py \
        --channel "FBV->HOST:/dev/ttyUSB0:31250" \
        --channel "HOST->FBV:/dev/ttyUSB1:31250" \
        --decode --profile fbv3

List available serial ports:
    python3 tools/fbv_logger.py --list-ports

Stop with Ctrl-C.
"""

from __future__ import annotations

import argparse
import csv
import queue
import re
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import fbv_decode


@dataclass
class ChannelSpec:
    name: str
    port: str
    baud: int


@dataclass
class SerialChunk:
    channel: str
    data: bytes
    monotonic_time: float


@dataclass
class ActionMarker:
    action: str
    notes: str
    monotonic_time: float


def safe_name(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9_.-]+", "_", text.strip())
    return text.strip("_") or "channel"


def parse_channel_spec(text: str) -> ChannelSpec:
    """
    Parse NAME:PORT:BAUD.

    Examples:
        UART:/dev/ttyUSB0:31250
        RX:COM4:32150
    """
    parts = text.rsplit(":", 2)
    if len(parts) != 3:
        raise ValueError(
            "channel must be NAME:PORT:BAUD, "
            'example "FBV->HOST:/dev/ttyUSB0:31250"'
        )

    name, port, baud_text = (part.strip() for part in parts)

    if not name:
        raise ValueError("channel name cannot be empty")
    if not port:
        raise ValueError("serial port cannot be empty")

    try:
        baud = int(baud_text)
    except ValueError as exc:
        raise ValueError(f"invalid baud rate: {baud_text!r}") from exc

    if baud <= 0:
        raise ValueError("baud rate must be > 0")

    return ChannelSpec(name=name, port=port, baud=baud)


class FrameStreamParser:
    """
    Incremental parser for:

        F0 <length> <command> ...
        total bytes = length + 2

    Noise before F0 is excluded from CSV frame parsing but is still preserved
    by fbv_logger.py in the raw .bin capture.
    """

    def __init__(self, max_frame_size: int = 260):
        self.buffer = bytearray()
        self.max_frame_size = max_frame_size
        self.discarded_bytes = 0
        self.invalid_headers = 0

    def feed(self, data: bytes) -> list[bytes]:
        if data:
            self.buffer.extend(data)

        frames: list[bytes] = []

        while True:
            try:
                start = self.buffer.index(0xF0)
            except ValueError:
                self.discarded_bytes += len(self.buffer)
                self.buffer.clear()
                break

            if start:
                self.discarded_bytes += start
                del self.buffer[:start]

            if len(self.buffer) < 2:
                break

            total = self.buffer[1] + 2

            if total < 3 or total > self.max_frame_size:
                self.invalid_headers += 1
                del self.buffer[0]
                continue

            if len(self.buffer) < total:
                break

            frames.append(bytes(self.buffer[:total]))
            del self.buffer[:total]

        return frames

    def flush_incomplete(self) -> bytes:
        trailing = bytes(self.buffer)
        self.buffer.clear()
        return trailing


def import_serial():
    try:
        import serial
        from serial.tools import list_ports
    except ImportError:
        raise SystemExit(
            "pyserial is required for live capture.\n"
            "Install it on Debian/Raspberry Pi OS with:\n"
            "  sudo apt install python3-serial\n"
            "or in a virtual environment with:\n"
            "  python3 -m pip install pyserial"
        )

    return serial, list_ports


def list_serial_ports() -> int:
    _serial, list_ports = import_serial()
    ports = list(list_ports.comports())

    if not ports:
        print("No serial ports found.")
        return 0

    print("Available serial ports:")
    for item in ports:
        print(
            f"  {item.device:<18} "
            f"{item.description or ''}  {item.hwid or ''}"
        )

    return 0


def open_serial(spec: ChannelSpec):
    serial, _list_ports = import_serial()

    try:
        ser = serial.Serial(
            port=spec.port,
            baudrate=spec.baud,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=0.01,
            write_timeout=0,
            xonxoff=False,
            rtscts=False,
            dsrdtr=False,
        )
    except Exception as exc:
        raise SystemExit(
            f"Cannot open {spec.name} on {spec.port} "
            f"at {spec.baud} baud: {exc}"
        )

    # Keep modem-control outputs inactive when the driver exposes them.
    # The program never calls write().
    for attr in ("rts", "dtr"):
        try:
            setattr(ser, attr, False)
        except Exception:
            pass

    return ser


def reader_thread(
    spec: ChannelSpec,
    ser,
    out_queue: queue.Queue,
    stop_event: threading.Event,
):
    try:
        while not stop_event.is_set():
            first = ser.read(1)
            if not first:
                continue

            # After the first received byte, collect anything already buffered
            # by the driver without deliberately waiting for 256 bytes.
            try:
                waiting = int(ser.in_waiting)
            except Exception:
                waiting = 0

            extra = ser.read(waiting) if waiting > 0 else b""

            out_queue.put(
                SerialChunk(
                    channel=spec.name,
                    data=first + extra,
                    monotonic_time=time.monotonic(),
                )
            )

    except Exception as exc:
        out_queue.put(("ERROR", spec.name, str(exc)))
        stop_event.set()



def parse_alias(text: str) -> tuple[str, str]:
    if "=" not in text:
        raise ValueError(
            "alias must be SHORT=ACTION, example lp=LEFT_PRESS"
        )

    short, action = text.split("=", 1)
    short = short.strip()
    action = action.strip()

    if not short or not action:
        raise ValueError(
            "alias must contain non-empty SHORT and ACTION"
        )

    return short, action


def marker_input_thread(
    out_queue: queue.Queue,
    stop_event: threading.Event,
    aliases: dict[str, str],
):
    """
    Read line-based operator markers from stdin.

    Line input is intentionally used instead of raw keyboard hooks so the
    logger stays dependency-free and works over SSH.
    """
    while not stop_event.is_set():
        try:
            line = sys.stdin.readline()
        except Exception:
            return

        if line == "":
            return

        text = line.strip()
        if not text:
            continue

        if text.lower() in {"q", "quit", "stop"}:
            out_queue.put(("STOP_MARKER_INPUT",))
            return

        if " " in text:
            token, notes = text.split(" ", 1)
            notes = notes.strip()
        else:
            token = text
            notes = ""

        action = aliases.get(token, token)

        out_queue.put(
            ActionMarker(
                action=action,
                notes=notes,
                monotonic_time=time.monotonic(),
            )
        )


def make_output_dir(requested: Optional[str]) -> Path:
    if requested:
        path = Path(requested)
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = Path(f"fbv_capture_{stamp}")

    path.mkdir(parents=True, exist_ok=True)
    return path


def frame_to_hex(frame: bytes) -> str:
    return " ".join(f"{b:02X}" for b in frame)


def print_live_frame(
    elapsed: float,
    channel: str,
    frame: bytes,
    decode_live: bool,
    profile: str,
):
    prefix = (
        f"{elapsed:10.6f}  "
        f"{channel:<14}  "
        f"{frame_to_hex(frame)}"
    )

    print(prefix, flush=True)

    if decode_live:
        decoded = fbv_decode.decode(list(frame), profile)
        print(
            f"{'':10}  {'':14}  -> "
            f"{decoded.command} [{decoded.evidence}]: "
            f"{decoded.description}",
            flush=True,
        )


def run_capture(args) -> int:
    specs: list[ChannelSpec] = []

    for raw in args.channel:
        try:
            specs.append(parse_channel_spec(raw))
        except ValueError as exc:
            print(f"Invalid --channel {raw!r}: {exc}", file=sys.stderr)
            return 2

    if not specs:
        print(
            "At least one --channel NAME:PORT:BAUD is required.",
            file=sys.stderr,
        )
        return 2

    names = [spec.name for spec in specs]
    if len(names) != len(set(names)):
        print("Channel names must be unique.", file=sys.stderr)
        return 2

    aliases: dict[str, str] = {}
    for raw_alias in args.alias:
        try:
            short, action = parse_alias(raw_alias)
        except ValueError as exc:
            print(f"Invalid --alias {raw_alias!r}: {exc}", file=sys.stderr)
            return 2
        aliases[short] = action

    output_dir = make_output_dir(args.output_dir)
    csv_path = output_dir / "capture.csv"
    markers_path = output_dir / "markers.csv"

    serial_handles = {}
    raw_files = {}
    parsers = {}

    print("Line 6 passive live logger")
    print(f"Output directory : {output_dir}")
    print(f"CSV              : {csv_path}")
    if args.mark:
        print(f"Markers          : {markers_path}")
    print()
    print("Software transmit path: DISABLED (no Serial.write calls).")
    print(
        "Hardware warning: use receive-only/high-impedance taps; "
        "a normal RS-485 adapter may drive or terminate the bus."
    )
    print(
        "Timing warning: timestamps are Linux receive times. "
        "Use a logic analyzer for precise cross-direction timing."
    )
    print()

    try:
        for spec in specs:
            ser = open_serial(spec)
            serial_handles[spec.name] = ser
            parsers[spec.name] = FrameStreamParser()

            raw_path = (
                output_dir / f"raw_{safe_name(spec.name)}.bin"
            )
            raw_files[spec.name] = raw_path.open("wb")

            print(
                f"{spec.name:<14} "
                f"{spec.port:<18} "
                f"{spec.baud:>6} baud  "
                f"raw={raw_path.name}"
            )

    except BaseException:
        for ser in serial_handles.values():
            try:
                ser.close()
            except Exception:
                pass

        for fh in raw_files.values():
            try:
                fh.close()
            except Exception:
                pass

        raise

    print()
    if args.duration:
        print(f"Capture duration : {args.duration:.3f} s")
    else:
        print("Capture duration : until Ctrl-C")
    print()

    q: queue.Queue = queue.Queue()
    stop_event = threading.Event()
    threads = []

    for spec in specs:
        t = threading.Thread(
            target=reader_thread,
            args=(
                spec,
                serial_handles[spec.name],
                q,
                stop_event,
            ),
            daemon=True,
            name=f"reader-{safe_name(spec.name)}",
        )
        t.start()
        threads.append(t)

    if args.mark:
        marker_thread = threading.Thread(
            target=marker_input_thread,
            args=(q, stop_event, aliases),
            daemon=True,
            name="marker-input",
        )
        marker_thread.start()
        threads.append(marker_thread)

        print("Marker input enabled.")
        if aliases:
            print(
                "Aliases: "
                + ", ".join(
                    f"{short}={action}"
                    for short, action in sorted(aliases.items())
                )
            )
        print(
            "Type an action label + Enter. "
            "Optional notes follow after a space."
        )
        print("Type q + Enter to stop capture.")
        print()

    start_mono = time.monotonic()
    frame_count = 0
    byte_counts = {spec.name: 0 for spec in specs}

    try:
        with csv_path.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as csv_fh, markers_path.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as markers_fh:
            writer = csv.DictWriter(
                csv_fh,
                fieldnames=[
                    "timestamp",
                    "direction",
                    "action",
                    "hex",
                    "command",
                    "id",
                    "value",
                    "notes",
                ],
            )
            writer.writeheader()
            csv_fh.flush()

            marker_writer = csv.DictWriter(
                markers_fh,
                fieldnames=[
                    "timestamp",
                    "action",
                    "notes",
                ],
            )
            marker_writer.writeheader()
            markers_fh.flush()

            while not stop_event.is_set():
                if args.duration is not None:
                    if (
                        time.monotonic() - start_mono
                        >= args.duration
                    ):
                        break

                try:
                    item = q.get(timeout=0.05)
                except queue.Empty:
                    continue

                if (
                    isinstance(item, tuple)
                    and item
                    and item[0] == "ERROR"
                ):
                    _tag, channel, message = item
                    print(
                        f"Reader error on {channel}: {message}",
                        file=sys.stderr,
                    )
                    break

                if (
                    isinstance(item, tuple)
                    and item
                    and item[0] == "STOP_MARKER_INPUT"
                ):
                    break

                if isinstance(item, ActionMarker):
                    elapsed = item.monotonic_time - start_mono
                    marker_writer.writerow(
                        {
                            "timestamp": f"{elapsed:.6f}",
                            "action": item.action,
                            "notes": item.notes,
                        }
                    )
                    markers_fh.flush()

                    print(
                        f"{elapsed:10.6f}  MARKER        "
                        f"{item.action}"
                        + (
                            f"  ({item.notes})"
                            if item.notes
                            else ""
                        ),
                        flush=True,
                    )
                    continue

                assert isinstance(item, SerialChunk)

                raw_files[item.channel].write(item.data)
                raw_files[item.channel].flush()
                byte_counts[item.channel] += len(item.data)

                frames = parsers[item.channel].feed(item.data)

                for frame in frames:
                    elapsed = item.monotonic_time - start_mono
                    decoded = fbv_decode.decode(
                        list(frame),
                        args.profile,
                    )

                    writer.writerow(
                        {
                            "timestamp": f"{elapsed:.6f}",
                            "direction": item.channel,
                            "action": "",
                            "hex": frame_to_hex(frame),
                            "command": decoded.command_hex or "",
                            "id": decoded.id_hex or "",
                            "value": (
                                ""
                                if decoded.value is None
                                else str(decoded.value)
                            ),
                            "notes": decoded.description,
                        }
                    )
                    csv_fh.flush()
                    frame_count += 1

                    if not args.quiet:
                        print_live_frame(
                            elapsed=elapsed,
                            channel=item.channel,
                            frame=frame,
                            decode_live=args.decode,
                            profile=args.profile,
                        )

    except KeyboardInterrupt:
        print("\nStopping capture...")

    finally:
        stop_event.set()

        for t in threads:
            t.join(timeout=1.0)

        while True:
            try:
                item = q.get_nowait()
            except queue.Empty:
                break

            if isinstance(item, SerialChunk):
                raw_files[item.channel].write(item.data)
                byte_counts[item.channel] += len(item.data)
                parsers[item.channel].feed(item.data)

        for ser in serial_handles.values():
            try:
                ser.close()
            except Exception:
                pass

        for fh in raw_files.values():
            try:
                fh.flush()
                fh.close()
            except Exception:
                pass

    elapsed_total = time.monotonic() - start_mono

    print()
    print("Capture complete")
    print(f"Elapsed          : {elapsed_total:.3f} s")
    print(f"Complete frames  : {frame_count}")

    for spec in specs:
        parser = parsers[spec.name]
        trailing = parser.flush_incomplete()

        print(
            f"{spec.name:<14}: "
            f"{byte_counts[spec.name]} bytes, "
            f"{parser.discarded_bytes} parser-discarded non-frame bytes, "
            f"{parser.invalid_headers} invalid F0 headers"
        )

        if trailing:
            trailing_path = (
                output_dir
                / f"trailing_{safe_name(spec.name)}.bin"
            )
            trailing_path.write_bytes(trailing)

            print(
                f"  incomplete parser buffer saved to "
                f"{trailing_path.name} "
                f"({len(trailing)} bytes)"
            )

    print()
    print(f"CSV saved in     : {csv_path}")
    if args.mark:
        print(f"Markers saved in : {markers_path}")
    print(
        "Raw .bin files preserve every received byte, "
        "independently of frame parsing."
    )

    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Receive-only live serial logger for "
            "Line 6 FBV protocol research."
        )
    )

    p.add_argument(
        "--channel",
        action="append",
        default=[],
        metavar="NAME:PORT:BAUD",
        help=(
            "Receive channel; repeat for multiple directions. "
            'Example: "FBV->HOST:/dev/ttyUSB0:31250".'
        ),
    )

    p.add_argument(
        "--output-dir",
        help=(
            "Capture directory. Default: "
            "./fbv_capture_YYYYMMDD_HHMMSS"
        ),
    )

    p.add_argument(
        "--duration",
        type=float,
        help="Stop automatically after N seconds.",
    )

    p.add_argument(
        "--decode",
        action="store_true",
        help="Print decoded meaning below each complete live frame.",
    )

    p.add_argument(
        "--profile",
        choices=sorted(fbv_decode.PROFILES),
        default="generic",
        help="Human-readable control naming profile.",
    )

    p.add_argument(
        "--quiet",
        action="store_true",
        help="Do not print individual frames; still save them.",
    )

    p.add_argument(
        "--mark",
        action="store_true",
        help=(
            "Enable line-based action markers from stdin during capture."
        ),
    )

    p.add_argument(
        "--alias",
        action="append",
        default=[],
        metavar="SHORT=ACTION",
        help=(
            "Marker shorthand; repeat as needed, "
            "e.g. --alias lp=LEFT_PRESS."
        ),
    )

    p.add_argument(
        "--list-ports",
        action="store_true",
        help="List serial devices and exit.",
    )

    return p


def main() -> int:
    args = build_arg_parser().parse_args()

    if args.list_ports:
        return list_serial_ports()

    if args.duration is not None and args.duration <= 0:
        print("--duration must be > 0", file=sys.stderr)
        return 2

    return run_capture(args)


if __name__ == "__main__":
    raise SystemExit(main())
