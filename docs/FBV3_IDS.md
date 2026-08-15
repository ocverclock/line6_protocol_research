# FBV3 physical button and LED IDs

This page separates the **physical FBV3 control IDs** from the musical function assigned by a particular Line 6 host.

The strongest source is `kquann/FBV_MIDI`, whose FBV3 profile explicitly maps incoming `0x81` button frames. The `FBV3Bridge` Max patch independently confirms the corresponding LED IDs for most controls.

## FBV3 button frames

General button format:

```text
F0 03 81 <id> <state>
```

Typical state:

```text
01 = pressed
00 = released
```

## Physical controls

| FBV3 control | ID | Hex | Evidence |
|---|---:|---:|---|
| A | 32 | `0x20` | XSC |
| B | 48 | `0x30` | XSC |
| C | 64 | `0x40` | XSC |
| D | 80 | `0x50` | XSC |
| FS1 | 2 | `0x02` | XSC |
| FS2 | 18 | `0x12` | XSC |
| FS3 | 65 | `0x41` | XSC |
| FS4 | 81 | `0x51` | XSC |
| FS5 | 33 | `0x21` | XSC |
| Tap | 97 | `0x61` | XSC |
| Toe switch | 67 | `0x43` | SC |
| Up arrow | 16 | `0x10` | SC |
| Down arrow | 0 | `0x00` | SC |
| Function | 1 | `0x01` | XSC |

`FBV_MIDI` explicitly defines all of the incoming FBV3 button prefixes above.

`FBV3Bridge` independently uses the same IDs for LED control, including:

- A `0x20`
- B `0x30`
- C `0x40`
- D `0x50`
- FS1 `0x02`
- FS2 `0x12`
- FS3 `0x41`
- FS4 `0x51`
- FS5 `0x21`
- Tap `0x61`
- Function `0x01`

This strongly supports the idea that these IDs represent stable physical control identities.

## LED IDs

The button LED generally uses the same physical ID:

```text
F0 03 04 <id> <state>
```

FBV3 color:

```text
F0 03 05 <id> <color>
```

Exceptions around the expression pedal:

| Indicator | ID |
|---|---:|
| Volume LED | `0x03` |
| Wah LED | `0x13` |

## Important architectural conclusion

Do not name protocol IDs after one amp's musical function.

Bad:

```text
0x01 = LOOPER
```

Better:

```text
0x01 = FBV3 FUNCTION SWITCH
```

Then a device profile defines:

```text
Spider V:
    FUNCTION -> Looper state machine

Spider IV:
    FUNCTION -> Enter/exit looper mode

Other host:
    FUNCTION -> host-specific behavior
```

This prevents exactly the confusion seen in older projects, where IDs such as `0x31` are named differently depending on the target product.
