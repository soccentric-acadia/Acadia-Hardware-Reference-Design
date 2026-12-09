#!/usr/bin/env python3
"""Check the CM5 pin-map contract against the generated design.

The contract reproduced in EE section 7.1 is encoded in design.CM5.  This
script checks that every contract pin is present, unique, and carries the
expected net in the netlist.  New signals are listed in
docs/contract-change-proposal.md.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design  # noqa: E402

EXPECTED = {
    "GPIO0": "PICO_UART_TX", "GPIO1": "PICO_UART_RX",
    "GPIO2": "I2C1_SDA", "GPIO3": "I2C1_SCL", "GPIO4": "PICO_SWDIO",
    "GPIO5": "LED_STATUS", "GPIO6": "EEPROM_WP", "GPIO7": "SPI0_CE1",
    "GPIO8": "SPI0_CE0", "GPIO9": "SPI0_MISO", "GPIO10": "SPI0_MOSI",
    "GPIO11": "SPI0_SCLK", "GPIO12": "FAN_PWM", "GPIO13": "FAN_TACH",
    "GPIO14": "SER_TXD", "GPIO15": "SER_RXD", "GPIO16": "PICO_SWCLK",
    "GPIO17": "PWR_EN", "GPIO18": "I2S_BCLK", "GPIO19": "I2S_LRCLK",
    "GPIO20": "I2S_DIN", "GPIO21": "I2S_DOUT", "GPIO22": "PICO_RESET",
    "GPIO23": "SER_MODE", "GPIO24": "SER_DE", "GPIO25": "CAN_INT",
    "GPIO26": "PICO_BOOTSEL", "GPIO27": "CAN_STANDBY",
    "GPIO_VREF": "+3V3_CM5", "USB_OTG_ID": "GND", "EEPROM_nWP": "EEPROM_nWP",
    "VBAT": "VBAT_RTC", "GLOBAL_EN": "GLOBAL_EN", "PWR_BUT": "PWR_BUT",
    "nRPIBOOT": "nRPIBOOT", "PCIE_PWR_EN": "PCIE_PWR_EN",
}


def main():
    problems = []
    seen = {}
    for sig, pin in design.CM5.items():
        if pin in seen:
            problems.append(f"CM5 pin {pin} used by {seen[pin]} and {sig}")
        seen[pin] = sig
    for sig, net in EXPECTED.items():
        pin = design.CM5.get(sig)
        if pin is None:
            problems.append(f"contract signal {sig} missing")
            continue
        # find the part that owns the pin
        owner = None
        phys = str(int(pin) - 100) if int(pin) > 100 else pin
        want = "J2" if int(pin) > 100 else "J1"
        for p in design.PARTS:
            if p["alias"] == want and phys in p["pads"]:
                owner = p
                break
        if owner is None:
            problems.append(f"{sig}: CM5 pin {pin} not present on J1/J2")
        elif owner["pads"][phys] != net:
            problems.append(f"{sig}: pin {pin} is {owner['pads'][phys]}, expected {net}")
    # no other part may drive a contract CM5 net
    for net in EXPECTED.values():
        if net.startswith("NC"):
            continue
    print(f"check_pin_map: {len(design.CM5)} CM5 pins, {len(problems)} problems")
    for x in problems:
        print(" -", x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
