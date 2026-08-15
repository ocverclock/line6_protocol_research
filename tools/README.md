# Tools

Utilities for passive capture analysis and later controlled protocol experiments.


## `fbv_logger.py`

Live receive-only serial acquisition tool.

It supports one or more simultaneous serial inputs, preserves raw bytes in
`.bin` files, writes complete frames to the repository CSV format and can
decode known commands live.

Install on Debian/Raspberry Pi OS:

```bash
sudo apt install python3-serial
```

List interfaces:

```bash
python3 tools/fbv_logger.py --list-ports
```

Two receive-only directions:

```bash
python3 tools/fbv_logger.py \
  --channel "FBV->HOST:/dev/ttyUSB0:31250" \
  --channel "HOST->FBV:/dev/ttyUSB1:31250" \
  --decode --profile fbv3
```

See [Live passive capture](../docs/LIVE_CAPTURE.md).


## `fbv_decode.py`

Passive decoder for already-captured Line 6 FBV hexadecimal traffic.

It **never opens a serial port and never transmits anything**.

### Interactive use

```bash
python3 tools/fbv_decode.py --profile fbv3
```

Then paste a frame:

```text
fbv> F0 03 81 01 01
F0 03 81 01 01
  -> BUTTON [XSC]: Function: PRESSED / ON
```

Quit with:

```text
q
```

### Pipe a frame

```bash
echo "F0 03 81 61 01" | python3 tools/fbv_decode.py --profile fbv3
```

### Decode a text capture

```bash
python3 tools/fbv_decode.py capture.txt --profile legacy
```

A line may include timestamp/direction text before the first `F0`:

```text
12:01:03.442 RX: F0 03 81 20 01
```

### Decode the repository CSV capture format

```bash
python3 tools/fbv_decode.py captures/my-test.csv --profile fbv3
```

The CSV must contain at least a column named:

```text
hex
```

The standard repository template also contains:

```text
timestamp,direction,action,hex,command,id,value,notes
```

### JSON output

Useful for future scripts:

```bash
python3 tools/fbv_decode.py capture.txt --profile fbv3 --json
```

### Profiles

```text
generic
fbv3
legacy
```

The profile only changes human-readable physical-control names.

This matters because a single hardware ID can have different labels or musical meaning on different Line 6 generations.

### Run tests

From the repository root:

```bash
python3 -m unittest tools/test_fbv_decode.py
```

or:

```bash
cd tools
python3 -m unittest test_fbv_decode.py
```


## `fbv_diff.py`

Compare a baseline capture with an action capture. The tool removes unchanged
frame patterns from the main view and highlights frames that are new, missing
or whose occurrence count changed.

Example:

```bash
python3 tools/fbv_diff.py \
  tools/example_idle.txt \
  tools/example_function_press.txt \
  --profile fbv3
```

Typical result:

```text
== NEW IN ACTION ==
F0 03 81 01 01   baseline=0 action=1 delta=+1
  -> BUTTON [XSC]: Function: PRESSED / ON
```

If a new frame is very close to a baseline frame with the same command and
length, the tool also reports which bytes changed. This is useful for spotting
button IDs and press/release values.

Options:

```text
--profile generic|fbv3|legacy
--show-common
--json
```

Both text captures and the repository CSV format are supported.



## `fbv_annotate.py`

Associates operator action markers with captured frames.

During live capture, enable markers:

```bash
python3 tools/fbv_logger.py \
  --channel "UART:/dev/ttyUSB0:31250" \
  --mark --quiet \
  --alias lp=LEFT_PRESS \
  --alias lr=LEFT_RELEASE
```

Then type marker labels or aliases followed by Enter.

The logger writes:

```text
capture.csv
markers.csv
```

After capture:

```bash
python3 tools/fbv_annotate.py \
  capture.csv markers.csv
```

This generates:

```text
capture_annotated.csv
```

The annotated file can be fed directly to `fbv_analyze.py`.

See [Action markers and annotation](../docs/ANNOTATION.md).


## `fbv_analyze.py`

Structure-discovery tool for unknown captures.

Unlike `fbv_decode.py`, it does **not** need to know what a command means.
It groups frames by direction, command byte and frame length, then analyses
each byte position statistically.

Example:

```bash
python3 tools/fbv_analyze.py tools/example_unknown.csv --only-unknown
```

Typical discovery:

```text
pattern: F0 03 A1 ?? {00|01}

payload[0]   low-cardinality
payload[1]   binary/state-like

heuristic hypotheses:
  - payload[0] is a candidate selector/physical ID;
    payload[1] is a candidate press/release or on/off state.
```

For a continuous field:

```text
payload[1] wide-range/7-bit-like  range 00..7F
```

When the CSV `action` column is filled, values are correlated with the
experimental annotation.

Options:

```text
--only-unknown
--merge-directions
--min-count N
--json
```

The analyzer is completely passive.


## `p87lpc760_baud.py`

Baud-rate helper for the P87LPC760 investigation.

```bash
python3 tools/p87lpc760_baud.py
```

## Planned tools

Next candidates:

- capture diff tool for "press one switch and compare";
- host emulator;
- pedal emulator;
- safe command tester.

Experimental active/brute-force functionality must remain disabled by default.
