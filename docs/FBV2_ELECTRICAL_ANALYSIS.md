# FBV2 electrical analysis — P87LPC760 implications

This page only derives what can be concluded from the reported FBV2 MCU part number plus the **manufacturer datasheet** for that MCU.

Any statement that depends on the FBV2 teardown report itself remains `XR` until a real unit is inspected.

## 1. Relevant P87LPC760 pins

NXP/Philips documents the 14-pin P87LPC760BN as follows:

| Pin | MCU function |
|---:|---|
| 3 | VSS / ground |
| 8 | P1.1 / RxD |
| 9 | P1.0 / TxD |
| 11 | VDD |
| 4 | P2.1 / X1 |
| 5 | P2.0 / X2 / CLKOUT |

The UART pins are therefore directly accessible on the DIP package if this reported part number is correct.

This gives us excellent diagnostic test points on a real FBV2:

```text
pin 3  -> scope ground reference
pin 8  -> MCU receive signal
pin 9  -> MCU transmit signal
pin 11 -> MCU supply
```

## 2. UART capabilities

The P87LPC760 contains a full-duplex enhanced 80C51 UART.

In UART Mode 1 it transmits:

```text
1 start bit
8 data bits
1 stop bit
```

which is the familiar 8N1-type asynchronous serial frame used by the public FBV protocol implementations.

Mode 1 uses Timer 1 as the variable baud-rate generator.

## 3. The 31,250-baud clue

The P87LPC760 has a selectable **internal RC oscillator with a nominal frequency of 6 MHz**.

For UART Mode 1/3 with the normal SMOD1 setting, the manufacturer gives:

```text
baud = CPU_clock / [192 × (256 - TH1)]
```

If:

```text
CPU clock = 6,000,000 Hz
TH1       = 255
```

then:

```text
baud = 6,000,000 / 192
     = 31,250 baud exactly
```

This is a very strong architectural clue.

### What this does NOT prove

It does not prove the FBV2 firmware actually selects:

```text
internal RC oscillator
TH1 = 255
SMOD1 = 0
```

We do not have the FBV2 firmware.

Therefore the evidence level is:

```text
INF — technically elegant and plausible, but not measured
```

## 4. RC oscillator tolerance

NXP specifies the nominal 6 MHz on-chip RC oscillator with a calibration figure around ±1%, and wider operating tolerance depending on temperature.

That means a real measured bit rate may not be exactly 31,250 even if the firmware was designed around the nominal 6 MHz oscillator.

However, the public value **32,150 baud** is about +2.88% relative to 31,250.

This value should therefore continue to be treated as a separate empirical/project value rather than automatically explained away as the nominal 6 MHz calculation.

## 5. Why the SN74HC14 matters

Texas Instruments documents SN74HC14 as:

```text
6 independent Schmitt-trigger inverters
2 V to 6 V supply
push-pull outputs
```

If the reported FBV2 teardown is correct, this device is capable of:

- signal inversion;
- edge cleanup;
- noise rejection;
- buffering.

But its presence alone does **not** prove:

- RS-485;
- a differential link;
- single-wire serial;
- which RJ45 pin is TX/RX;
- whether one or multiple inverter stages are used.

## 6. Likely switch-input architecture

The P87LPC760 provides a dedicated keyboard-interrupt function on port pins:

```text
P0.3
P0.4
P0.5
P0.6
```

For a two-button device, using two of those pins would be an economical firmware/hardware choice.

This is only an engineering inference.

A continuity test on a real PCB can resolve it immediately.

## 7. Key conclusion

If the reported component list is correct, FBV2 is unusually friendly to reverse engineering because we have direct access to:

```text
MCU TXD
MCU RXD
MCU power
MCU ground
```

before even knowing what the RJ45 electrical conditioning does.

This means we do not have to start by guessing the cable protocol.

We can observe the MCU-side UART first, decode it, and only then trace how the SN74HC14 / passive network transforms it onto RJ45.
