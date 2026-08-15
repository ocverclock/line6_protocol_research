# Line 6 Protocol Research

Independent documentation of publicly known Line 6 control protocols, initially focused on the FBV family.

> This project is not affiliated with or endorsed by Line 6 or Yamaha. Product names and trademarks belong to their respective owners.

## Goals

- Gather protocol information scattered across source code, old projects and forums.
- Separate facts from reports, inference and unresolved conflicts.
- Keep device generations separate when their electrical/protocol behavior differs.
- Make future experiments reproducible.
- Prepare clean reference implementations for Linux and microcontrollers.
- Ultimately make it possible to build both:
  - hosts that use an original FBV pedal;
  - small custom pedals that impersonate only the FBV functions actually required.

## Evidence labels

| Label | Meaning |
|---|---|
| `SC` | Source-confirmed: directly visible in public source code or project documentation |
| `XSC` | Cross-source confirmed: independently present in at least two public implementations |
| `INF` | Strong inference from parser/implementation behavior, not yet reproduced against real target hardware |
| `XR` | External report not independently reproduced here |
| `CONFLICT` | Public sources disagree or appear generation-dependent |
| `TODO` | Unknown / needs capture or measurement |
| `LAB` | Independently reproduced by this project on real hardware |

`SC` never means universal compatibility. Device model and generation always matter.

## v0.2 highlights

The second research pass found several important cross-checks:

- The `F0 <length> <command> ...` framing is independently implemented by `open_fbv`, `fbv2kpa` and `FBV-tools`.
- **31,250 baud** is independently used by `open_fbv`, `fbv2kpa`, `FBV-tools` and `FBV_MIDI`.
- `FBV3Bridge` instead uses **32,150 baud** on its FBV3 prototype, so baud is now tracked as a real conflict rather than silently normalized.
- Command `0x04` (LED), `0x08` (short/preset display), `0x10` (main display), `0x20` (flat/accidental indicator), `0x81` (button) and `0x82` (expression) are supported by multiple independent implementations.
- The meaning of incoming command `0x80` conflicts between projects and must not yet be treated as settled.
- FBV3 startup/initialization is now documented separately from older FBV behavior.

## Documentation

- [Hardware and electrical layer](docs/HARDWARE.md)
- [Electrical families](docs/ELECTRICAL_FAMILIES.md)
- [Framing and baud rates](docs/FBV_PROTOCOL.md)
- [Startup / handshake](docs/HANDSHAKE.md)
- [Known commands and IDs](docs/COMMANDS.md)
- [FBV3 physical IDs](docs/FBV3_IDS.md)
- [Host-specific mappings](docs/HOST_MAPPINGS.md)
- [Pedal-side emulation](docs/PEDAL_EMULATION.md)
- [FBV2 minimal controller notes](docs/FBV2.md)
- [FBV2 electrical analysis](docs/FBV2_ELECTRICAL_ANALYSIS.md)
- [FBV2 measurement procedure](docs/FBV2_MEASUREMENT_PROCEDURE.md)
- [Display and tuner](docs/DISPLAY.md)
- [Project cross-reference](docs/CROSS_REFERENCE.md)
- [Device compatibility](docs/COMPATIBILITY.md)
- [Custom minimal pedal path](docs/CUSTOM_PEDAL.md)
- [Open questions / experiments](docs/OPEN_QUESTIONS.md)
- [Sources](sources/SOURCES.md)


## v0.4 research conclusion

The strongest current route toward a custom low-cost pedal is now:

```text
1. identify the minimum pedal-side startup
2. send ordinary 0x81 physical switch events
3. use host profiles for musical meaning
```

The original two-button FBV2 is now a priority research target because it proves that direct preset +/- exists in the FBV ecosystem without requiring bank+A-D state tracking.


## v0.5 correction

A naming trap was found:

```text
wrbi/FBV2MIDI = FBV -> MIDI
```

not:

```text
FBV2 model -> MIDI
```

Its source explicitly targets the FBV Longboard. Consequently, its heartbeat and 32150-baud settings are no longer attributed to the two-button FBV2.

The FBV2 electrical layer is now intentionally marked unknown pending a real capture.


## v0.6 key inference

The P87LPC760 manufacturer datasheet provides an elegant explanation for the recurring 31,250-baud figure:

```text
internal RC oscillator = nominal 6 MHz

6,000,000 / 192 = 31,250
```

Therefore, **if** FBV2 uses its internal 6 MHz oscillator and Timer 1 with TH1=255 / SMOD1=0, 31,250 baud is generated exactly.

This remains an inference until a real FBV2 waveform is measured.
