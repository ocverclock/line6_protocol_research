# Device and project compatibility notes

## FBV Express MkII

### fbv2kpa

Directly targets FBV Express MkII.

Confirmed in code/docs:

- full-duplex differential FBV link;
- 31,250 baud;
- FBV framing;
- button/expression parsing;
- LED control;
- display/tuner control;
- heartbeat/connection behavior.

## Express MkII / Shortboard MkII / FBV3

### open_fbv

The project reports successful use with:

- FBV Express MkII;
- Shortboard MkII;
- FBV3.

Its core protocol implementation uses 31,250 baud.

This broad compatibility makes it valuable, but it also means some semantic names may be abstractions that hide generation differences.

## FBV3

### FBV3Bridge

Specifically designed around FBV3.

Strong points:

- inline host↔FBV sniffing;
- host emulation;
- explicit startup sequence;
- RGB LED control;
- button and expression reading.

Its code uses 32,150 baud, conflicting with the 31,250 baud used elsewhere.

## FBV-tools

Older MIOS32-based implementation.

Strong points:

- 31,250 baud;
- many switch IDs;
- LED control;
- channel display;
- main display;
- tuner note and flat indicator.

It independently confirms several commands found in newer code.

## FBV_MIDI

Arduino Mega + Raspberry Pi architecture.

The Arduino acts largely as a UART bridge and explicitly runs the FBV UART at 31,250 baud.

This is useful evidence that an Arduino-class MCU has more than enough performance for the wire protocol.

Its configuration also demonstrates practical mapping to external MIDI functions, including looper controls, but those entries describe **MIDI destinations**, not FBV wire-level looper commands.

## Line6-FBV3-Clone

Targets Spider V through USB rather than the FBV RJ45 protocol.

Useful because it demonstrates a separate Line 6 control surface:

- USB authentication;
- preset selection;
- effect toggling;
- reverse engineering from Spider V Remote traffic.

Keep this protocol family separate from FBV RJ45.
