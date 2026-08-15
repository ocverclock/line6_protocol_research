# Captures

Store reproducible raw captures here by device.

Do not overwrite earlier captures when interpretation changes.

## Suggested layout

```text
captures/
  FBV3/
    YYYY-MM-DD-test-name/
      raw-rx.bin
      raw-tx.bin
      capture.csv
      decoded.txt
      notes.md
```

## Standard CSV format

Use [`template.csv`](template.csv) when manually annotating captures.

Columns:

```text
timestamp,direction,action,hex,command,id,value,notes
```

Only `hex` is required by `tools/fbv_decode.py`.

Example:

```text
timestamp,direction,action,hex,command,id,value,notes
0.000,FBV->HOST,boot,F0 02 90 01,,,,
0.015,HOST->FBV,response,F0 02 50 00,,,,
2.140,FBV->HOST,Function press,F0 03 81 01 01,,,,
2.265,FBV->HOST,Function release,F0 03 81 01 00,,,,
```

Keep raw captures as well as decoded/annotated versions.

## Required metadata

Each capture directory should document:

```text
pedal model
pedal firmware if known
host model
host firmware
capture point
RJ45 orientation
supply voltage
signal voltage
baud rate
polarity/inversion
serial format
measurement equipment
```

For unresolved hardware, record measurements rather than assumptions.
