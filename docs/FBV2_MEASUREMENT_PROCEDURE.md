# FBV2 measurement procedure

Goal:

```text
determine electrical layer
+
determine baud
+
capture Previous / Next frames
```

without making assumptions about the RJ45 interface.

## Required tools

Recommended:

- oscilloscope with x10 probe;
- logic analyzer;
- multimeter;
- continuity mode;
- real compatible Line 6 host;
- FBV2;
- RJ45 breakout / sacrificial patch lead.

Use the oscilloscope first to establish voltage levels before attaching a logic analyzer.

## Phase 1 — unpowered continuity mapping

FBV2 disconnected from everything.

### MCU reference pins

If the reported MCU is P87LPC760BN:

```text
pin 3  = GND
pin 8  = RxD
pin 9  = TxD
pin 11 = VDD
```

Record continuity/resistance between:

```text
RJ45 1..8 <-> MCU pin 3
RJ45 1..8 <-> MCU pin 8
RJ45 1..8 <-> MCU pin 9
RJ45 1..8 <-> MCU pin 11
RJ45 1..8 <-> SN74HC14 pins / passive network
```

Do not assume RJ45 pin numbering from cable colors. Document connector orientation with a photo.

## Phase 2 — power mapping

Connect FBV2 to a compatible Line 6 host.

Measure with reference to MCU ground (pin 3):

```text
MCU VDD pin 11
RJ45 pins 1..8
```

Record:

```text
DC voltage
idle voltage
any obvious pulsing/activity
```

This tells us whether the host sends a higher supply voltage that is locally reduced to the MCU voltage.

## Phase 3 — MCU-side UART first

Probe:

```text
pin 9 TxD
pin 8 RxD
```

This is the safest point for protocol discovery because it bypasses uncertainty about the RJ45 conditioning.

Capture:

```text
power-on -> 20 seconds idle
left press
left release
5 seconds idle
right press
right release
20 seconds idle
```

Save the raw acquisition before decoding.

## Phase 4 — determine baud from bit width

Expected candidate bit times:

| Candidate baud | Bit time |
|---:|---:|
| 31,250 | 32.000 µs |
| 32,150 | 31.104 µs |

Measure a long sequence containing several transitions.

Do not rely only on an analyzer's auto-baud function.

### Practical rule

If measured bit width is near:

```text
32.0 µs -> test 31,250 first
31.1 µs -> test 32,150 first
```

## Phase 5 — determine polarity

A normal idle-high UART Mode 1 signal should typically show:

```text
idle = high
start bit = low
```

If the MCU pin follows that pattern but the RJ45 signal is inverted, the SN74HC14 is likely participating in that path.

Record separately:

```text
MCU TxD polarity
RJ45 transmitted polarity
MCU RxD polarity
RJ45 received polarity
```

## Phase 6 — decode frames

Test candidate serial settings:

```text
31250 8N1
32150 8N1
```

Look first for the known FBV framing marker:

```text
F0
```

Possible known frame family:

```text
F0 <length> <command> ...
```

Do not force the decoder to fit this if the raw waveform disagrees.

## Phase 7 — isolate Previous / Next

Create four separate captures:

```text
LEFT_PRESS
LEFT_RELEASE
RIGHT_PRESS
RIGHT_RELEASE
```

Compare only bytes that change.

Questions to answer:

```text
Does each switch emit 0x81-style events?
Are left/right IDs 0x00 / 0x10?
Are there dedicated FBV2 IDs?
Does the host type negotiation alter their meaning?
```

## Phase 8 — inspect RJ45 transformation

Once MCU UART traffic is known:

- identify which RJ45 pin carries the corresponding transitions;
- compare MCU TxD with each SN74HC14 stage;
- determine inversion count;
- determine whether transmission is single-ended or transformed into another topology;
- measure voltage amplitude and idle state.

Only after this phase should an emulator circuit be designed.

## Minimum dataset to publish

```text
device:
  model: FBV2
  firmware_marking:
  pcb_revision:

host:
  model:
  firmware:

power:
  MCU_VDD:
  RJ45_pins:

uart:
  measured_baud:
  bit_time_us:
  format:
  MCU_TX_idle:
  MCU_RX_idle:

frames:
  boot:
  idle:
  left_press:
  left_release:
  right_press:
  right_release:

electrical:
  RJ45_TX_pin:
  RJ45_RX_pin:
  inversion:
  interface_notes:
```
