# Public-project cross-reference

## Capabilities

| Project | Device focus | 31250 | 32150 | Parse FBV | Send UI | Sniff host↔FBV | Emulate host |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| open_fbv | Express MkII / Shortboard MkII / FBV3 reported | ✓ | | ✓ | ✓ | | ✓ |
| fbv2kpa | FBV Express MkII | ✓ | | ✓ | ✓ | | ✓ |
| FBV-tools | older FBV integration | ✓ | | ✓ | ✓ | | ✓ |
| FBV3Bridge | FBV3 | | ✓ | transparent/logger | ✓ | ✓ | ✓ |
| FBV_MIDI | FBV3 / MkII ecosystem | ✓ | | bridge | via host software | | bridge |
| Line6-FBV3-Clone | Spider V USB, not RJ45 FBV | n/a | n/a | different protocol | n/a | USB research | emulates controller role |

## Command overlap

| Command | open_fbv | fbv2kpa | FBV-tools | FBV3Bridge |
|---:|:---:|:---:|:---:|:---:|
| `0x01` | ✓ | ✓ | ✓ | ✓ |
| `0x04` | ✓ | ✓ | ✓ | ✓ |
| `0x05` | ✓ | | | ✓ |
| `0x08` | ✓ | ✓ | ✓ | ✓ |
| `0x0C` | segment | ✓ | ✓ | |
| `0x10` | ✓ | ✓ | ✓ | ✓ |
| `0x20` | ✓ | ✓ | ✓ | |
| `0x30` RX | | ✓ | | ✓ |
| `0x31` TX | ✓ | | | ✓ |
| `0x40` TX | ✓ | | | ✓ |
| `0x41` TX | ✓ | | | |
| `0x50` TX | | | | ✓ |
| `0x80` RX | alive | settings request | | |
| `0x81` RX | ✓ | ✓ | parser | |
| `0x82` RX | ✓ | ✓ | parser | |
| `0x90` RX | reconfigure | first request | | ✓ |

## What the overlap tells us

The strongest candidates for a portable FBV core are:

```text
framing
0x01
0x04
0x08
0x10
0x20
0x81
0x82
0x90
```

Commands related to startup and displays have enough variation that a future library should use **device profiles**, not one global protocol definition.


## FBV3 physical switch map added in v0.3

`FBV_MIDI` explicitly maps incoming FBV3 button events and `FBV3Bridge` independently confirms most matching LED IDs.

See [`FBV3_IDS.md`](FBV3_IDS.md).

This resolves the FBV3 physical IDs for A-D, FS1-FS5, Tap, Up, Down and Function well enough for controlled replay experiments.
