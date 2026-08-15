# Path toward a small custom Line 6 pedal

## Core idea

A custom pedal does **not** need to reproduce the entire user interface of an FBV.

It only needs:

1. the correct electrical interface;
2. the startup/handshake expected by the target host;
3. the physical button events required by that host;
4. optional parsing of host feedback if state synchronization is needed.

Example:

```text
[ - ] [ + ] [ LOOP ]
        │
       MCU
        │
 differential transceiver
        │
       RJ45
        │
    Line 6 host
```

The main advantage of the FBV connection is the possibility of using one cable for data and host-provided power, subject to the exact device's electrical profile.

## FBV3 physical controls now decoded

The FBV3 incoming button IDs are source-confirmed:

```text
A        0x20
B        0x30
C        0x40
D        0x50

FS1      0x02
FS2      0x12
FS3      0x41
FS4      0x51
FS5      0x21

Tap      0x61
Toe      0x43
Up       0x10
Down     0x00
Function 0x01
```

Candidate press/release frame:

```text
F0 03 81 <id> 01
F0 03 81 <id> 00
```

## Looper: easier than expected on some hosts

### Spider V

The Spider V uses the FBV3 Function switch for the entire single-switch looper state machine.

Therefore the low-level looper input may simply be:

```text
Function press/release
ID = 0x01
```

The **host**, not the FBV, interprets single click, double click and hold.

This is excellent for a minimal custom pedal because the MCU may not need to implement looper logic at all: it may only need to reproduce the switch timing faithfully.

### Spider IV

Different behavior:

```text
Function 0x01 -> looper mode
Tap      0x61 -> looper actions inside that mode
```

### Firehawk 1500

Looper can be assigned to one of FS1–FS5, so the relevant ID depends on the user's assignment.

This proves we need host profiles.

## Program increment/decrement is less trivial

The FBV3 physical controls provide:

```text
Up   = 0x10
Down = 0x00
A-D  = 0x20 / 0x30 / 0x40 / 0x50
```

On products such as Spider V, Up/Down navigate banks while A-D select one of four presets.

Therefore a true generic:

```text
PROGRAM +
PROGRAM -
```

cannot automatically be assumed to equal:

```text
Up
Down
```

A robust mini-pedal may need to:

1. know the current bank/preset;
2. choose A/B/C/D for adjacent presets;
3. send bank Up/Down when crossing a bank boundary;
4. update its state from host display/feedback so front-panel changes do not desynchronize it.

That is still very manageable, but it is a **state-tracking feature**, not merely one fixed frame.

## Recommended first real-hardware prototype

For a Spider V-class target:

```text
Button 1 = Function / Looper
Button 2 = Bank Down
Button 3 = Bank Up
Button 4 = optional A/B/C/D test selector
```

Why this first:

- Function ID is known.
- Up/Down IDs are known.
- results are immediately visible/audible;
- no dangerous parameter writes;
- we can validate pedal emulation before building preset +/- intelligence.

## Development order

### Phase A — passive capture

Real host + real FBV3:

- power-on;
- idle;
- Function press/release;
- Up press/release;
- Down press/release;
- A/B/C/D;
- looper single/double/hold sequences.

### Phase B — minimal emulator

Replay only:

```text
startup
Function
Up
Down
```

### Phase C — state-aware preset navigation

Decode host→FBV display/preset feedback and implement real Program +/-.

### Phase D — universal profile layer

Example firmware API:

```cpp
line6.setProfile(SPIDER_V);

line6.press(FBV_FUNCTION);
line6.nextPreset();
line6.previousPreset();
```

Each profile translates high-level behavior into the physical events required by that target.
