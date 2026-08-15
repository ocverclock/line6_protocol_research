# Live passive capture

`fbv_logger.py` is the live acquisition layer for the research tools.

It never calls `Serial.write()`. It only reads serial ports.

> **Important:** software receive-only does not automatically make the
> electrical connection passive. A normal RS-485 adapter may actively drive
> or terminate the bus. Use a receive-only/high-impedance tap or a properly
> designed sniffer interface.

## Install dependency

Debian / Raspberry Pi OS:

```bash
sudo apt update
sudo apt install -y python3-serial
```

Alternative in a virtual environment:

```bash
python3 -m pip install pyserial
```

## Find serial interfaces

```bash
python3 tools/fbv_logger.py --list-ports
```

Typical Linux devices:

```text
/dev/ttyUSB0
/dev/ttyUSB1
/dev/ttyACM0
```

## Single-channel capture

Useful when sniffing directly on a TTL UART or only one traffic direction:

```bash
python3 tools/fbv_logger.py \
  --channel "UART:/dev/ttyUSB0:31250" \
  --decode \
  --profile generic
```

## Two-direction capture

For a full-duplex bus, use two independent **receive-only** channels:

```bash
python3 tools/fbv_logger.py \
  --channel "FBV->HOST:/dev/ttyUSB0:31250" \
  --channel "HOST->FBV:/dev/ttyUSB1:31250" \
  --decode \
  --profile fbv3
```

The channels may use different baud rates if an experiment requires it.

## Controlled boot capture

Example, 20 seconds:

```bash
python3 tools/fbv_logger.py \
  --channel "FBV->HOST:/dev/ttyUSB0:31250" \
  --channel "HOST->FBV:/dev/ttyUSB1:31250" \
  --duration 20 \
  --decode \
  --profile fbv3
```

## Output

By default:

```text
fbv_capture_YYYYMMDD_HHMMSS/
├── capture.csv
├── raw_FBV-_HOST.bin
└── raw_HOST-_FBV.bin
```

The `.bin` files preserve every byte received, including bytes rejected by
the FBV frame parser.

The CSV contains complete frames:

```text
timestamp,direction,action,hex,command,id,value,notes
```

The `action` field is deliberately left empty during live capture. It can be
annotated afterwards without altering the raw acquisition.

## Analyse after capture

Known commands:

```bash
python3 tools/fbv_decode.py \
  fbv_capture_.../capture.csv \
  --profile fbv3
```

Unknown structure:

```bash
python3 tools/fbv_analyze.py \
  fbv_capture_.../capture.csv \
  --only-unknown
```

Idle versus action:

```bash
python3 tools/fbv_diff.py \
  fbv_idle/capture.csv \
  fbv_action/capture.csv \
  --profile fbv3
```

## Timing limitation

The timestamp is generated when bytes arrive in the Linux process.

With two separate USB serial adapters:

```text
timestamp difference != guaranteed bus timing difference
```

USB buffering, drivers, scheduling and separate clocks can skew the apparent
ordering by milliseconds.

Use these timestamps for:

- capture navigation;
- approximate sequence;
- action correlation.

For precise handshake timing or exact cross-direction ordering, use a
multi-channel logic analyzer or oscilloscope on both directions
simultaneously.

## Suggested FBV2 experiment

If the reported P87LPC760 is confirmed, capture its MCU-side UART first.

Suggested sequence:

```text
1. power on
2. idle
3. left press
4. left release
5. idle
6. right press
7. right release
8. idle
```

A 20-30 second recording should already reveal the essential message family.

## Full-duplex RS-485 warning

Many inexpensive USB-RS485 dongles are designed to transmit as well as
receive and may contain termination resistors.

They are therefore not automatically safe passive sniffers.

For an Express MkII-style full-duplex link, the desired topology is:

```text
FBV TX differential pair
        |
        +-> high-impedance receive-only differential receiver
                                      |
                                      +-> USB UART 1

HOST TX differential pair
        |
        +-> high-impedance receive-only differential receiver
                                      |
                                      +-> USB UART 2
```

Before connecting any adapter to an unknown Line 6 bus, establish:

```text
driver enable behavior
input impedance
termination
common-mode range
signal voltage
ground reference
```
