# Action markers and capture annotation

Reverse engineering becomes much easier when protocol traffic can be tied to
a known physical action.

The tooling now supports this workflow:

```text
physical action
      |
      +--> operator marker
      |
      +--> markers.csv
               |
capture.csv ---+--> fbv_annotate.py
                        |
                        +--> capture_annotated.csv
                                  |
                                  +--> fbv_analyze.py
```

## Record markers during live capture

Example:

```bash
python3 tools/fbv_logger.py \
  --channel "UART:/dev/ttyUSB0:31250" \
  --mark \
  --quiet
```

While it runs, type:

```text
LEFT_PRESS
LEFT_RELEASE
RIGHT_PRESS
RIGHT_RELEASE
```

Each line is timestamped in:

```text
markers.csv
```

## Use short aliases

For faster typing:

```bash
python3 tools/fbv_logger.py \
  --channel "UART:/dev/ttyUSB0:31250" \
  --mark \
  --quiet \
  --alias lp=LEFT_PRESS \
  --alias lr=LEFT_RELEASE \
  --alias rp=RIGHT_PRESS \
  --alias rr=RIGHT_RELEASE
```

Then type only:

```text
lp
lr
rp
rr
```

Optional notes may follow after a space:

```text
lp first-test
rp held-2-seconds
```

## Stop from the marker terminal

Type:

```text
q
```

and press Enter.

Ctrl-C still works normally.

## Associate markers with frames

After capture:

```bash
python3 tools/fbv_annotate.py \
  fbv_capture_.../capture.csv \
  fbv_capture_.../markers.csv
```

Output:

```text
capture_annotated.csv
```

By default, every marker is attached to the nearest unused frame within
0.5 seconds.

## Human reaction delay

If the marker is typed after pressing the pedal, the keyboard timestamp will
naturally be later than the actual bus event.

Compensate experimentally with an offset:

```bash
python3 tools/fbv_annotate.py \
  capture.csv markers.csv \
  --offset -0.15
```

This shifts all marker timestamps 150 ms earlier before matching.

Do not assume 150 ms is universally correct. Measure or tune the value from
the capture.

## Matching strategies

Default:

```text
--strategy nearest
```

One marker is attached to one nearest frame.

Alternative:

```text
--strategy window
```

Every frame inside the selected time window receives the marker label.

Example:

```bash
python3 tools/fbv_annotate.py \
  capture.csv markers.csv \
  --strategy window \
  --window 0.10
```

This can be useful when one physical action creates a short exchange in both
directions.

## Feed the annotated capture to the analyzer

```bash
python3 tools/fbv_analyze.py \
  capture_annotated.csv \
  --only-unknown
```

Now the structure analyzer can report correlations such as:

```text
payload[0]
  value 10 -> actions: LEFT_PRESS | LEFT_RELEASE
  value 20 -> actions: RIGHT_PRESS | RIGHT_RELEASE

payload[1]
  value 00 -> actions: LEFT_RELEASE | RIGHT_RELEASE
  value 01 -> actions: LEFT_PRESS | RIGHT_PRESS
```

This does not prove semantics by itself, but it is a strong experimental clue.

## Important limitation

Keyboard markers are coarse human annotations, not timing instrumentation.

For exact event timing use a logic analyzer or oscilloscope.
