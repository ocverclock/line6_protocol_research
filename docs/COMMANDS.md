# Known FBV command bytes and hardware IDs

## 1. Command cross-reference

| Dir. | Cmd | Function / current interpretation | Evidence |
|---|---:|---|---|
| host → FBV | `0x01` | heartbeat / init/version-like exchange | XSC |
| host → FBV | `0x04` | LED state | XSC |
| host → FBV3 | `0x05` | LED color | XSC |
| host → FBV | `0x08` | short/preset display | XSC |
| host → FBV | `0x09`–`0x0C` | individual short-display segment/character paths | SC |
| host → FBV | `0x0C` | tuner/note character in older implementation | XSC |
| host → FBV | `0x10` | main display text | XSC |
| host → FBV | `0x20` | flat/accidental indicator | XSC |
| host → FBV | `0x31` | startup/configuration command; parameters unresolved | XSC |
| host → FBV | `0x40` | settings/configuration start marker | XSC |
| host → FBV | `0x41` | settings/configuration end marker | SC |
| host → FBV3 | `0x50` | startup response, exact meaning unknown | SC |
| FBV → host | `0x30` | startup second request | XSC |
| FBV → host | `0x80` | alive OR settings request | CONFLICT |
| FBV → host | `0x81` | button event | XSC |
| FBV → host | `0x82` | expression event | XSC |
| FBV → host | `0x90` | first/reconfiguration request | XSC |

## 2. LED command

**Evidence: XSC**

```text
F0 03 04 <hardware_id> <state>
```

Common values:

```text
00 = off
01 = on
```

FBV3Bridge notes an additional `0x02` behavior for some button LEDs (“off” versus “dark”), so state semantics may be RGB/FBV3 dependent.

## 3. FBV3 LED color

**Evidence: XSC (`open_fbv` + FBV3Bridge command structure)**

```text
F0 03 05 <hardware_id> <color>
```

Color values from `open_fbv`:

| Value | Color |
|---:|---|
| `0x00` | no color / off |
| `0x01` | white |
| `0x02` | red |
| `0x03` | green |
| `0x04` | dark blue |
| `0x05` | light blue |
| `0x06` | yellow |
| `0x07` | purple |
| `0x08` | orange |
| `0x09` | pink |

## 4. Hardware IDs

The following IDs are independently consistent between `open_fbv` and `FBV-tools`; a subset is also present in `fbv2kpa`.

| ID | Common label(s) |
|---:|---|
| `0x00` | Bank Down |
| `0x10` | Bank Up |
| `0x20` | Channel A |
| `0x30` | Channel B |
| `0x40` | Channel C |
| `0x50` | Channel D |
| `0x60` | Favorite channel |
| `0x01` | Amp 1 |
| `0x11` | Amp 2 |
| `0x21` | Reverb |
| `0x31` | Tremolo / Pitch depending project/model |
| `0x41` | Modulation |
| `0x51` | Delay |
| `0x61` | Tap Tempo |
| `0x02` | FX Loop |
| `0x12` | Stomp 1 |
| `0x22` | Stomp 2 |
| `0x32` | Stomp 3 |
| `0x43` | pedal/Wah switch |
| `0x53` | second pedal/Volume switch |
| `0x03` | pedal LED |
| `0x13` | pedal LED |
| `0x23` | pedal LED |
| `0x33` | pedal LED |

### Important naming warning

The physical ID may be more stable than the printed function name.

Example:

```text
0x31
```

is called `TREMOLO` in `open_fbv` and `PITCH` in `FBV-tools`.

This is a good indication that IDs identify **physical control positions / historical FBV roles**, while a particular Line 6 product may assign different musical functions.

## 5. Button event

**Evidence: XSC**

```text
F0 03 81 <hardware_id> <state>
```

This is the most important frame for a future minimal custom pedal.

Before calling pedal emulation “working”, we still need to prove on a real host:

- startup/identity requirements;
- press/release timing;
- whether all hosts accept the same IDs;
- which IDs invoke looper functions on each target product.
