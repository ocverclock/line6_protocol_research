# Hardware and RJ45 electrical layer

## FBV Express MkII — best documented electrical case

**Evidence: SC**

`rasmartins/fbv2kpa` documents FBV Express MkII as:

- RJ45 carries communication and power;
- full-duplex RS-485;
- +8 VDC to +9 VDC device supply;
- host-side pinout:

| RJ45 pin | Function |
|---:|---|
| 1 | TX+ |
| 2 | +9 VDC |
| 3 | RX+ |
| 4 | GND |
| 5 | +9 VDC |
| 6 | GND |
| 7 | RX- |
| 8 | TX- |

This is a four-wire differential link: separate TX and RX pairs.

## FBV3 electrical caution

**Evidence: CONFLICT**

Do not automatically reuse the Express MkII power assumptions for FBV3.

Public material contains inconsistent voltage assumptions, and a Line 6 service-engineer forum response specifically warns that 9 V is incompatible with FBV3.

Therefore every hardware profile must record its own measured:

- connector pinout;
- supply voltage;
- loaded current;
- polarity;
- data-pair orientation.

## Serial baud conflict

Most public FBV implementations use:

```text
31250 baud, 8N1
```

`FBV3Bridge` uses:

```text
32150 baud, 8N1
```

for its FBV3/Spider setup.

Treat baud as a per-profile parameter until measured.

## Experimental interface

Never connect MCU UART pins directly to the differential data pairs.

Use a suitable differential transceiver/interface.

For passive sniffing:

- avoid loading the bus;
- keep grounds/power arrangements controlled;
- do not inject data until the passive capture is understood.

## Power-validation checklist

1. Identify exact Line 6 host and FBV model.
2. Number RJ45 pins explicitly from a documented connector orientation.
3. Measure unloaded host voltages.
4. Attach the real pedal and measure loaded voltages.
5. Identify grounds.
6. Identify differential pairs.
7. Measure data rate with a logic analyzer/scope.
8. Record everything before building the external interface.
