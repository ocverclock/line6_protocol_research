# FBV protocol framing and transport

## 1. Generic frame structure

**Evidence: XSC**

Three independent implementations (`open_fbv`, `fbv2kpa`, `FBV-tools`) parse or generate the same basic framing:

```text
F0  LL  CC  [payload...]
│   │   │
│   │   └── command
│   └────── number of bytes following the length byte
└────────── frame start
```

Equivalent interpretation:

```text
total frame size = LL + 2
payload size     = LL - 1
```

Examples:

```text
F0 03 04 20 01
```

- `F0` = start
- `03` = 3 bytes follow: command + 2 payload bytes
- `04` = LED command
- `20` = hardware ID
- `01` = on

`fbv2kpa/frame.h` explicitly implements these length calculations.

## 2. UART settings

### Two baud rates exist in public working code

**Evidence: CONFLICT / profile-dependent**

#### 31,250 baud

Explicitly used by:

- `kempline/open_fbv` serial interface
- `rasmartins/fbv2kpa`
- `vlotech/FBV-tools`
- `kquann/FBV_MIDI`

#### 32,150 baud

Explicitly used by:

- `JanosGit/FBV3Bridge`
- `wrbi/FBV2MIDI` / `Line6Fbv::begin()`

The second case is important: 32,150 is not unique to one FBV3 prototype. An older Arduino Longboard library also configures the FBV UART to 32,150.

Therefore the repository must not call either value a typo.

Possible explanations:

- hardware/profile generations use slightly different clocking;
- some projects compensated for oscillator error;
- both rates may be tolerated by the receivers;
- implementation-specific clock calibration.

**Required LAB test:** measure bit time directly on each real device/host pair.

Serial framing used by these projects is effectively 8N1.


## 3. Incoming commands seen in public implementations

| Command | Interpretation | Evidence |
|---:|---|---|
| `0x30` | second/startup request | SC: fbv2kpa; seen in FBV3Bridge startup |
| `0x80` | alive **or** request settings | CONFLICT |
| `0x81` | button/switch event | XSC |
| `0x82` | expression-pedal event | XSC |
| `0x90` | first request / reconfiguration request | XSC, wording differs |

### `0x80` conflict

`open_fbv` treats `0x80` as an “alive” indication.

`fbv2kpa` names `0x80` “request settings (from FBV to host)”.

Until raw captures are compared by generation and startup state, this command remains `CONFLICT`.

## 4. Button-event structure

**Evidence: XSC**

Both `open_fbv` and `fbv2kpa` consume button events as:

```text
F0 03 81 <button_id> <value>
```

where the payload is:

```text
button_id
value
```

Public code uses:

```text
0x01 = pressed / on
0x00 = released / off
```

This is enough to build a first **pedal-emulation experiment**, but acceptance by a real Line 6 host still needs `LAB` validation.

## 5. Expression-event structure

**Evidence: XSC**

Both projects treat command `0x82` as expression data with at least two payload bytes:

```text
F0 03 82 <pedal_id> <value>
```

`fbv2kpa` masks the value with `0x7F`.

Exact pedal IDs and scaling should be recorded per hardware generation.


## FBV2 two-button warning

No raw FBV2 two-button serial capture has yet been recovered.

Do not apply the Longboard `32150` baud setting or heartbeat sequence to FBV2 merely because the repository `FBV2MIDI` contains “FBV2” in its name. The repository's own source identifies its target as the FBV Longboard.

FBV2's electrical layer and baud remain `TODO`.
