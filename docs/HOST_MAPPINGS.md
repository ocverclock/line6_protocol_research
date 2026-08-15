# Host-specific FBV mappings

The wire protocol exposes physical controls. The connected Line 6 device decides what those controls mean.

This page therefore keeps **host behavior separate from FBV physical IDs**.

## Spider V 120 / 240 family + FBV3

Line 6 support documentation states that the FBV3 **Function** footswitch controls the Spider V looper.

FBV3 physical Function ID:

```text
0x01
```

Observed/documented user behavior:

```text
single press, empty loop     -> record
single press after record    -> playback
single press while playing   -> overdub / leave overdub
double press                 -> stop
hold in stopped state        -> clear
```

LED color provides looper state feedback.

### Implication for a custom pedal

A minimal Spider V looper control may only need to reproduce Function-switch press/release events after the required startup handshake.

Candidate pedal-side event:

```text
F0 03 81 01 01   # Function press
F0 03 81 01 00   # Function release
```

**Status: INF, not LAB.**

The event format and Function ID are source-confirmed; actual acceptance by a Spider V without a full FBV handshake still needs testing.

## Spider IV 75/120/150/HD150 + FBV3

Line 6 documentation states:

- Function enters looper mode.
- Tap controls recording, playback and overdubbing while in looper mode.

Relevant FBV3 physical IDs:

```text
Function = 0x01
Tap      = 0x61
```

This is a different host interpretation from Spider V.

A custom Spider IV pedal may therefore require at least two logical controls, or firmware that sends the appropriate Function/ Tap sequences.

## Firehawk 1500 + FBV3

Line 6 documentation states that the looper can be assigned to one of FBV3 FS1–FS5.

Physical IDs:

```text
FS1 = 0x02
FS2 = 0x12
FS3 = 0x41
FS4 = 0x51
FS5 = 0x21
```

The selected single switch then performs the looper state machine:

- record
- playback
- overdub
- reverse by hold
- stop by double tap
- clear by hold while stopped

### Architectural consequence

The looper protocol is not a unique universal FBV command.

At the FBV wire level, it appears to be ordinary physical button events whose meaning depends on:

- host model;
- mode;
- preset/configuration;
- sometimes press timing.

## POD HD / HD Pro / HD Pro X + FBV3

Line 6 documentation confirms full FBV3 compatibility but warns that FBV3 physical labels do not line up directly with older FBV Shortboard MkII functions.

The official mapping notes state:

- the Shortboard MkII Stomp/Mod/Delay/Reverb roles map to FBV3 FS2–FS5;
- an older Function role maps differently on FBV3;
- Looper Mode remains available;
- footswitch assignment numbering can be shifted by one.

Because public Line 6 support material contains confusing wording around Function/FS1 for this family, the exact low-level mapping is kept `CONFLICT` until a real POD HD + FBV3 capture is available.

## Spider Valve MkII / Spider IV with Shortboard MkII

Line 6 documentation identifies a dedicated newer Shortboard MkII Function 2 role for arming/activating the built-in looper on these older products.

This is useful evidence that host generations remap physical FBV controls rather than relying on one universal "looper command."

## Spider Jam + FBV3

Line 6 documentation maps:

```text
FS1 -> Recording Mode
FS2 -> Boost
FS3 -> FX1
FS4 -> FX2
FS5 -> Reverb
```

Again, identical FBV3 physical switch IDs have entirely different musical functions on another host.

## Compatibility scope

Line 6 currently lists FBV3 compatibility with product families including:

- Firehawk 1500
- AMPLIFi
- POD HD / HD Pro / HD Pro X
- Spider V
- Spider IV
- Spider Valve MkII
- selected Spider III models
- Spider Jam

Legacy products should not be assumed compatible solely because they have an RJ45 connector.
