# FBV startup and handshake research

Startup behavior is one of the areas where device generation matters most.

## FBV3Bridge startup sequence

**Evidence: SC — FBV3Bridge source**

When no original amp is connected, FBV3Bridge waits for and sends the following sequence to impersonate the host.

### Step 1

FBV3 → host:

```text
F0 02 90 01
```

Host → FBV3:

```text
F0 02 50 00
```

Command `0x50` is not yet semantically decoded.

### Step 2

FBV3 → host:

```text
F0 02 90 00
```

then:

```text
F0 02 30 08
```

### Step 3

Host → FBV3:

```text
F0 01 40
```

then:

```text
F0 03 31 01 16
```

The project comments that this startup sequence was obtained by observing a Line 6 Spider amp and then reproducing it by trial and error.

### Step 4 — initialize visible UI

Preset display example:

```text
F0 05 08 20 'F' 'B' 'V'
```

Main display example uses command `0x10`.

LED color example:

```text
F0 03 05 20 02
```

### Step 5 — heartbeat/init-like frame

```text
F0 02 01 00
```

After this the bridge reports the FBV3 connected and becomes byte-transparent.

## open_fbv startup/reconfiguration behavior

**Evidence: SC**

Initial `begin()` sends:

```text
F0 03 31 02 40
```

When the board requests reconfiguration (`0x90` in this implementation), `open_fbv` sends:

Start settings marker:

```text
F0 01 40
```

communication-start frame:

```text
F0 03 31 02 40
```

then application-specific settings callbacks, followed by:

```text
F0 01 41
```

and finally:

```text
F0 02 01 00
F0 02 01 01
```

The source explicitly says the exact meaning of the final two values is not fully known, but they are important for FBV3 keepalive behavior.

## fbv2kpa connection logic

**Evidence: SC**

Its command definitions call:

```text
0x90 = first request
0x30 = second request
0x80 = request settings
```

On receiving `0x30`, it sends:

```text
F0 02 01 00
```

and considers the FBV connected.

This independently supports the importance of command `0x01` during startup/heartbeat.

## Cross-source interpretation

### Strongly supported

- `0x90` participates in startup/reconfiguration.
- `0x30` participates in startup on at least older/Express-style and FBV3Bridge flows.
- `0x01` host→pedal frame is important during connection/heartbeat.
- `0x40` appears at the beginning of a settings/configuration phase.

### Not settled

- exact semantic name of `0x50`;
- exact meaning of `0x31` and its parameters;
- whether `0x41` is required by every generation;
- meaning of `0x80`;
- whether startup parameter values identify host/product capabilities.

These should be solved by passive capture before brute-force testing.
