#!/usr/bin/env python3
"""
P87LPC760 UART Mode 1/3 baud-rate helper.

Formula from the Philips/NXP P87LPC760 datasheet for Timer 1
auto-reload operation:

    baud = CPU_clock / ((192 or 96) * (256 - TH1))

Use 192 for SMOD1=0 and 96 for SMOD1=1.
"""

def baud(cpu_hz, th1, smod1=0):
    divisor = 96 if smod1 else 192
    return cpu_hz / (divisor * (256 - th1))

def main():
    cpu = 6_000_000

    print("P87LPC760 baud candidates for a nominal 6 MHz CPU clock")
    print()
    print("TH1   SMOD1   baud        bit time (us)")
    print("----------------------------------------")

    for smod1 in (0, 1):
        for th1 in range(240, 256):
            b = baud(cpu, th1, smod1)
            if 20_000 <= b <= 130_000:
                bit_us = 1_000_000 / b
                print(f"{th1:3d}      {smod1}   {b:10.3f}   {bit_us:10.3f}")

    print()
    print("Key case:")
    b = baud(6_000_000, 255, 0)
    print(f"6 MHz, TH1=255, SMOD1=0 -> {b:.0f} baud")

if __name__ == "__main__":
    main()
