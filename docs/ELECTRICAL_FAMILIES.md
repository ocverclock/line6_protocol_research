# FBV electrical families

A major research rule is now:

> RJ45 does not imply one universal electrical interface.

Different generations must be measured independently.

## Family A — FBV Express MkII

Best documented public electrical implementation.

`fbv2kpa` reports:

- full-duplex RS-485
- separate TX and RX differential pairs
- host-supplied power
- published RJ45 pinout

Status: `SC` for that project/device.

## Family B — FBV3

Public projects use RS-485-style differential interfaces and inline bridge hardware.

However, supply-voltage assumptions differ between projects/reports.

Status:

```text
data transport: well supported as differential
power profile: needs per-device validation
```

## Family C — legacy FBV Longboard

`wrbi/FBV2MIDI` is specifically a Longboard-oriented Arduino library.

It implements the same high-level `F0 ...` message family and configures its serial link at 32150 baud.

Its hardware implementation must still be documented separately from FBV2.

## Family D — FBV2 two-button

Teardown reports list:

```text
P87LPC760BN MCU
SN74HC14N Schmitt inverter
few passives
```

No obvious dedicated RS-485 transceiver appears in the reported parts list.

Therefore:

```text
FBV2 != assumed RS-485
```

until directly measured.

## Why this matters

A universal hardware adapter may eventually need selectable front ends, for example:

```text
                    +-- full-duplex RS-485 profile
MCU / analyzer -----+
                    +-- buffered single-ended legacy profile
```

The software framing may be related while the electrical layer differs.

## Mandatory capture metadata

Every future capture should include:

```text
pedal model
host model
RJ45 pin orientation
supply voltage
signal voltage swing
idle levels
bit rate
inversion
direction
termination
```

Without these fields, a hexadecimal capture is not enough to reproduce the link safely.


## FBV2 reverse-engineering shortcut

If the reported P87LPC760BN is verified, the MCU's manufacturer-defined UART pins allow the FBV2 protocol to be captured internally before the RJ45 electrical layer is understood.

This is now the preferred experimental path.
