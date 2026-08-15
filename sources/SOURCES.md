sources# Sources and code locations

Source IDs are kept stable so protocol entries can cite them.

## S001 — rasmartins/fbv2kpa

Repository:
https://github.com/rasmartins/fbv2kpa

Important files:

- `src/fbv2kpa/fbv/frame.h`
- `src/fbv2kpa/fbv/fbv.h`
- `src/chibios/main.c`

Key findings:

- frame structure;
- command IDs `0x30`, `0x80`, `0x81`, `0x82`, `0x90`;
- LED/display/tuner functions;
- 31,250 baud;
- Express MkII hardware information.

## S002 — kempline/open_fbv

Repository:
https://github.com/kempline/open_fbv

Important files:

- `open_fbv.py`
- `serial_interface.py`

Key findings:

- 31,250 baud;
- switch IDs;
- FBV3 colors;
- LED/display commands;
- incoming `0x80/81/82/90`;
- startup/configuration sequence.

## S003 — JanosGit/FBV3Bridge

Repository:
https://github.com/JanosGit/FBV3Bridge

Important files:

- `README.md`
- `Software/FBV3Bridge/FBV3Bridge.ino`

Key findings:

- FBV3 inline sniffer;
- host emulation;
- exact startup sequence example;
- 32,150 baud in prototype;
- RGB LED command;
- display formats.

## S004 — vlotech/FBV-tools

Repository:
https://github.com/vlotech/FBV-tools

Important files:

- `MIOS32_FBV/fbv/fbv_uart.h`
- `MIOS32_FBV/fbv/fbv_uart.c`

Key findings:

- 31,250 baud;
- hardware IDs;
- LED command;
- short display/channel command;
- main display;
- note command `0x0C`;
- flat indicator `0x20`.

## S005 — kquann/FBV_MIDI

Repository:
https://github.com/kquann/FBV_MIDI

Important files:

- `Arduino_sketch/FBV_MIDI/FBV_MIDI.ino`
- `FBV_MIDI.py`
- `Config.txt`

Key findings:

- Arduino Mega FBV UART at 31,250 baud;
- transparent tagged UART bridge architecture;
- practical FBV→MIDI integration;
- example MIDI looper mappings (not FBV wire commands).

## S006 — stric9r/Line6-FBV3-Clone

Repository:
https://github.com/stric9r/Line6-FBV3-Clone

Important files:

- `fbv3.c`
- `fbv3_defines.h`

Key findings:

- Spider V USB protocol;
- USB VID/PID and control interface used by project;
- USB authentication/control packet templates;
- preset/effect control.

This source is intentionally kept separate from the RJ45 FBV protocol.

## S007 — Line 6 forum discussion

https://line6.com/support/topic/34938-unlock-your-fbv3mkii-all-colors-full-midi/

Useful reports about FBV3/MkII behavior and power caution.

Forum statements remain `XR` unless reproduced or supported by code.

## S008 — Fractal Audio forum discussion

https://forum.fractalaudio.com/threads/unlocked-fbv3-mkii-controllers-full-color-midi.141273/

Contains reports that Helix Control uses a different serial protocol/pinout from FBV.

Treat as `XR` until independently reproduced.


## S009 — Line 6 Knowledge Base: host mappings

Relevant official Line 6 Knowledge Base pages document host-specific FBV behavior, including:

- Spider V + FBV3 looper behavior;
- Spider IV + FBV3 looper mode / Tap behavior;
- Firehawk 1500 looper assignment to FS1-FS5;
- POD HD series + FBV3 mapping differences;
- Spider Jam + FBV3 assignments;
- overall FBV compatibility.

These are used for **host behavior**, not for claiming new wire-level command bytes.


## S010 — wrbi/FBV2MIDI

Repository:
https://github.com/wrbi/FBV2MIDI

Important files:

- `Line6Fbv/Line6Fbv.h`
- `Line6Fbv/Line6Fbv.cpp`

Key findings:

- Arduino Line 6 FBV Longboard library;
- recurring pedal heartbeat documented as:
  - `F0 02 90 00`
  - `F0 02 30 08`
- host sends `F0 02 01 00` after the `0x30` heartbeat;
- source code configures the FBV UART to **32,150 baud**;
- confirms `0x81` switch and `0x82` expression events;
- contains a function explicitly named `requestBoardType()`.

## S011 — FBV2 hardware / product reports

Useful public references include:

- Line 6 compatibility/product documentation describing FBV2 as a two-button direct preset controller;
- teardown reports identifying a P87LPC760BN MCU and SN74HC14N.

Treat teardown details as `XR` until independently inspected.


## S012 — NXP P87LPC760 manufacturer documentation

NXP historical product page / datasheet for P87LPC760.

Key value:

- confirms P87LPC760 is a 14-pin 80C51-family embedded microcontroller;
- useful for understanding the reported FBV2 teardown hardware.

## S013 — Texas Instruments SN74HC14 documentation

TI product documentation for SN74HC14.

Key value:

- six independent Schmitt-trigger inverters;
- 2–6 V logic family;
- supports the conclusion that the reported FBV2 auxiliary IC is logic conditioning, not a conventional RS-485 transceiver.

## S014 — FBV2 teardown reports

Two old independent forum reports describe FBV2 internals with the same major parts:

- P87LPC760BN
- SN74HC14N
- small passive component count
- host-derived power

Sources include Audiofanzine and rmmedia.ru.

Status: `XR`; valuable because the reports agree, but still not equivalent to our own hardware inspection.

## S015 — Line 6 official FBV compatibility / history

Line 6 Knowledge Base and historical product timeline.

Key value:

- FBV2 is a compact two-button preset/channel scrolling controller;
- device compatibility is narrower than the full FBV family;
- confirms that FBV2 is a distinct supported controller type.


## S016 — P87LPC760 datasheet details used in v0.6

Official Philips/NXP P87LPC760 datasheet.

Important manufacturer-confirmed facts:

- pin 8 = P1.1 / RxD
- pin 9 = P1.0 / TxD
- pin 3 = VSS
- pin 11 = VDD
- full-duplex enhanced 80C51 UART
- Mode 1 = start bit + 8 data bits + stop bit
- internal RC oscillator nominal 6 MHz
- Timer 1 Mode 1/3 baud formula

These facts enable a direct MCU-side reverse-engineering strategy if the reported FBV2 MCU identification is confirmed.
