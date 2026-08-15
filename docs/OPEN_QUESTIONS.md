# Open questions and experiment queue

## P0 — identify board type / minimal pedal handshake

- [ ] Capture FBV2 boot and first 15 seconds idle.
- [ ] Measure every FBV2 RJ45 pin before assuming RS-485.
- [ ] Determine whether the SN74HC14 is used on RX, TX, both, or other logic.
- [ ] Capture Express MkII boot.
- [ ] Capture Shortboard MkII boot.
- [ ] Capture FBV3 boot.
- [ ] Compare replies immediately after host `F0 02 01 00`.
- [ ] Determine whether `0x80` carries board identity/capabilities.
- [ ] Determine minimum startup required before a host accepts `0x81` button events.

## P0b — make custom pedal emulation possible


- [ ] Capture a real FBV boot sequence against a target Line 6 host.
- [ ] Capture Program + press/release.
- [ ] Capture Program - press/release.
- [ ] Determine which startup frames are mandatory.
- [ ] Replay a known `0x81` button frame from our own hardware.
- [ ] Verify whether simple button replay works without full FBV UI emulation.

## P1 — looper mapping

- [ ] Identify FBV3 dedicated looper button IDs.
- [ ] Identify older Shortboard looper behavior.
- [ ] Map host-specific functions for Spider/POD generations.
- [ ] Determine whether looper mode changes meanings of existing button IDs.

## P2 — resolve protocol conflicts

### Baud

- [ ] Measure FBV Express MkII.
- [ ] Measure Shortboard MkII.
- [ ] Measure FBV3.
- [ ] Explain 31250 vs 32150.

### Command `0x80`

- [ ] Capture `0x80` with timestamps and startup state.
- [ ] Determine whether payload changes meaning.
- [ ] Determine whether behavior differs by generation.

### Command `0x31`

Observed host frames include:

```text
F0 03 31 02 40
F0 03 31 01 16
```

- [ ] identify parameter semantics;
- [ ] correlate parameters with host/product type.

### Command `0x50`

Observed in FBV3Bridge startup:

```text
F0 02 50 00
```

- [ ] determine function.

## P3 — electrical profiles

Create one profile per:

- [ ] FBV Express MkII
- [ ] Shortboard MkII
- [ ] FBV3
- [ ] original FBV / Shortboard
- [ ] Spider host generations
- [ ] POD host generations

## P4 — protocol explorer

Future Linux tool:

```text
LINE6 PROTOCOL EXPLORER

Profile: FBV3
Baud: detected
Mode: passive

RX  F0 03 81 12 01
    command: BUTTON
    id:      12
    state:   PRESSED

TX  ...
```

Features:

- timestamp;
- direction;
- known-frame decoder;
- unknown-frame grouping;
- diff captures;
- action annotations;
- export to Markdown/CSV.

Active command fuzzing stays disabled until safe ranges are understood.
