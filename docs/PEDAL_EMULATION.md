# Pedal-side emulation: candidate minimum state machines

This page addresses a different direction from most public projects.

Most existing projects emulate the **host** in order to use a real FBV pedal.

Our target here is the inverse:

```text
custom MCU -> impersonates an FBV pedal -> Line 6 host
```

Everything below must remain `INF` until replayed against real Line 6 hardware.

---

## 1. Common event frames

The strongest cross-source pedal-side events are:

### Button

```text
F0 03 81 <physical_id> <state>
```

Typical:

```text
01 = pressed
00 = released
```

### Expression

```text
F0 03 82 <pedal_id> <value>
```

These are independently implemented by multiple public projects.

---

## 2. Legacy FBV Longboard-style heartbeat

`wrbi/FBV2MIDI` (despite its repository name, a **FBV Longboard-to-MIDI** project) documents a heartbeat sent by the Longboard approximately every 7 seconds:

```text
PEDAL -> HOST
F0 02 90 00

PEDAL -> HOST
F0 02 30 08
```

The same library responds to the `0x30` heartbeat frame by sending:

```text
HOST -> PEDAL
F0 02 01 00
```

This matches the heartbeat/init response used by `fbv2kpa`.

### Candidate minimum legacy pedal emulator

```text
BOOT
 |
 +--> send F0 02 90 00
 |
 +--> send F0 02 30 08
 |
 +--> wait/accept host F0 02 01 00
 |
 +--> READY
       |
       +--> send F0 03 81 <id> 01
       +--> send F0 03 81 <id> 00
       |
       +--> repeat heartbeat periodically
```

**Status: INF**

This is strongly supported by host-side libraries but not yet replay-tested into a Line 6 amplifier by this project.

---

## 3. FBV3 startup

`FBV3Bridge` contains an explicit startup sequence copied from a Spider amp ↔ FBV3 conversation.

### Stage A

```text
PEDAL -> HOST
F0 02 90 01
```

Expected host response:

```text
HOST -> PEDAL
F0 02 50 00
```

### Stage B

```text
PEDAL -> HOST
F0 02 90 00
```

then:

```text
PEDAL -> HOST
F0 02 30 08
```

### Stage C — host configuration phase

`FBV3Bridge` host emulation replies with:

```text
HOST -> PEDAL
F0 01 40
```

then:

```text
HOST -> PEDAL
F0 03 31 01 16
```

followed by UI setup messages and finally:

```text
HOST -> PEDAL
F0 02 01 00
```

`open_fbv` provides another working FBV3 initialization pattern:

```text
F0 01 40
F0 03 31 02 40
...settings...
F0 01 41
F0 02 01 00
F0 02 01 01
```

This proves that exact host configuration content varies between implementations and possibly product profiles.

### Candidate minimum FBV3 pedal emulator

```text
BOOT
 |
 +--> F0 02 90 01
 |
 +-- wait for F0 02 50 00
 |
 +--> F0 02 90 00
 +--> F0 02 30 08
 |
 +-- consume host configuration traffic
 |
 +-- detect one or more of:
 |      F0 02 01 00
 |      F0 02 01 01
 |
 +--> READY
       |
       +--> button/expression events
       +--> periodic heartbeat
```

**Status: INF**

The most useful experiment is to implement this state machine in a logger/replayer and test whether a Spider accepts a button event after READY.

---

## 4. Unknown identity / capability exchange

A major unresolved question is how the host distinguishes pedal types.

**Correction:** the Longboard heartbeat documented above must not be assigned to the FBV2 two-button pedal. FBV2 startup traffic is still unknown.

Evidence:

- FBV2 has only two switches and the host interprets them as direct preset decrement/increment.
- FBV3 Up/Down are normally bank navigation.
- FBV Express/Shortboard/FBV3 expose different physical control sets.
- Host-side libraries contain a function named `requestBoardType()` that sends:

```text
F0 02 01 00
```

- `open_fbv` treats incoming `0x80` as an alive response.
- `fbv2kpa` calls incoming `0x80` a settings request.

This suggests there is still an unresolved identity/capability response after `0x01 00`.

### Priority capture

Capture everything immediately following:

```text
HOST -> PEDAL
F0 02 01 00
```

for:

- FBV2
- Express MkII
- Shortboard MkII
- FBV3

The difference between these replies may reveal the board-type field.

---

## 5. First replay experiment

Do not start with looper or preset logic.

Use one harmless visible event:

```text
Function press/release on Spider V
```

Candidate:

```text
F0 03 81 01 01
F0 03 81 01 00
```

Test matrix:

1. send without handshake;
2. send after legacy heartbeat;
3. send after FBV3 startup;
4. compare host reaction;
5. record all host replies.

This immediately tells us how much initialization the host actually requires.

---

## 6. Minimal firmware architecture

```text
POWER
 |
 +-- electrical profile
 |
 +-- baud/profile detection
 |
 +-- startup state machine
 |
 +-- host RX parser
 |
 +-- physical footswitch debounce
 |
 +-- FBV event sender
 |
 +-- heartbeat timer
```

There is no need for display, LEDs or expression support in the first prototype.

A small MCU is sufficient.
