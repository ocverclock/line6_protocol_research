# FBV2 two-button controller

The Line 6 FBV2 is a particularly interesting target for minimal-controller research because it is an official, deliberately simple controller:

```text
[ PREVIOUS ]   [ NEXT ]
       |
      RJ45
       |
   Line 6 host
```

Its purpose is to move through preset/channel memories without the large FBV floorboard.

## Confirmed product role

Line 6 documentation describes FBV2 as a compact two-button controller for scrolling through preset channels on compatible products.

Line 6 currently lists compatibility with several older product families including:

- Spider II / III / IV
- selected Spider V models
- Spider Valve / Spider Valve MkII
- Flextone III
- Vetta / Vetta II
- HD147
- POD 2.0 FBV version
- POD XT / XT Pro
- Bass POD XT

It is **not** universally compatible with every product that has an FBV-family connector.

For example, Line 6 documentation excludes families such as AMPLIFi and POD HD from FBV2 support.

## Important correction from v0.4

The public GitHub repository:

```text
wrbi/FBV2MIDI
```

does **not** mean “FBV2 model to MIDI.”

Its source header explicitly says:

```text
Arduino Line6 FBV Longboard to MIDI Library
```

Therefore the heartbeat and `32150` baud findings from that project belong to the **FBV Longboard / legacy FBV** research, not specifically to the two-button FBV2.

Do not use those values as FBV2 facts.

## Hardware reports

Two independent old teardown reports identify essentially the same FBV2 internals:

- Philips/NXP `P87LPC760BN`
- Texas Instruments `SN74HC14N`
- two heavy footswitches
- RJ45 connector
- only a small number of resistors/capacitors
- host-provided power

One report also gives a firmware marking:

```text
FBV2 v1.01
c/s E1A1h
```

**Evidence status: XR, cross-reported.**

### Component facts from manufacturer documentation

NXP identifies the `P87LPC760` as a 14-pin 80C51-family microcontroller intended for low-pin-count embedded applications.

Texas Instruments identifies `SN74HC14` as six independent Schmitt-trigger inverters.

These parts are very different from a dedicated RS-485 transceiver.

## Electrical inference

The publicly reported FBV2 parts list contains no obvious dedicated RS-485 transceiver.

That means we must **not** copy the FBV Express MkII full-duplex RS-485 interface into an FBV2 emulator without measurement.

Possible architectures include:

- single-ended serial buffered/inverted through the 74HC14;
- a proprietary multi-wire logic interface;
- differential behavior produced with discrete logic rather than a conventional transceiver.

At present, the correct statement is only:

```text
FBV2 electrical layer = UNKNOWN
```

A Spider II service-manual copy found publicly also describes an RJ45 path involving a buffer/inverter and an 8 V rail, which is consistent with the teardown reports, but that source is secondary and should not be treated as definitive.

## What is still missing

Despite targeted searches, no publicly indexed raw FBV2 capture was found containing:

```text
boot traffic
previous-switch frame
next-switch frame
heartbeat
board identity
```

A 2016 blog post titled:

```text
Reverse Engineering: Line 6 FBV2
```

is referenced from the Line 6 community, but the same discussion says the attempt did not appear to be followed through to a completed protocol decode.

No usable raw frames from that work have been recovered in this research pass.

## Highest-value real experiment

FBV2 is now one of the easiest devices to reverse engineer ourselves.

Required capture:

```text
1. power-on
2. idle for 15–20 seconds
3. left switch press
4. left switch release
5. idle
6. right switch press
7. right switch release
```

Simultaneously measure all RJ45 pins.

That single experiment should answer:

- supply voltage;
- ground pins;
- active signal wires;
- electrical polarity;
- baud / bit timing;
- startup behavior;
- exact Previous / Next messages.

## Why this remains valuable

If FBV2's two events can be reproduced directly, a minimal custom pedal for compatible hosts might become:

```text
2–4 switches
small MCU
simple interface
RJ45 power + data
```

No display, RGB LEDs or expression circuitry would be required.


## New in v0.6 — MCU-side measurement route

If the reported P87LPC760BN is confirmed in a real FBV2, its manufacturer pinout gives direct test points:

```text
pin 8  = RxD
pin 9  = TxD
pin 3  = ground
pin 11 = VDD
```

This makes MCU-side capture preferable to guessing the RJ45 layer.

See:

- [`FBV2_ELECTRICAL_ANALYSIS.md`](FBV2_ELECTRICAL_ANALYSIS.md)
- [`FBV2_MEASUREMENT_PROCEDURE.md`](FBV2_MEASUREMENT_PROCEDURE.md)
