#!/usr/bin/env python3
"""check_pins.py <netlist>   Reads the exported netlist (not the generator) and compares it with the firmware pin map
and with the pinouts of the parts. Exits with an error if something differs."""
import sys                                              # adapted from the ARIS hardware tools, CERN-OHL-S-2.0
from pluma.ksym import get, parse

FIRMWARE = {  # firmware-core/port/stm32/port_stm32.c, STM32F411: port pin -> (package pin of UFQFPN48, net)
    "PA4": (14, "RADIO1_NSS"), "PA3": (13, "RADIO1_RST"), "PB0": (18, "RADIO1_DIO0"), "PA5": (15, "SCK"), "PA6": (16, "MISO"), "PA7": (17, "MOSI"),
    "PC13": (2, "LED_STATUS"), "PB8": (45, "LED_TX"), "PB9": (46, "LED_RX"), "PA9": (30, "UART_TX"), "PA10": (31, "UART_RX"),
    "PA13": (34, "SWDIO"), "PA14": (37, "SWCLK"), "PH0": (5, "HSE_IN"), "PH1": (6, "HSE_OUT")}
RFM95W = {1: "GND", 2: "MISO", 3: "MOSI", 4: "SCK", 5: "RADIO1_NSS", 6: "RADIO1_RST", 8: "GND", 9: "ANT", 10: "GND", 13: "+3V3", 14: "RADIO1_DIO0"}   # HopeRF, 1.4 Pin Description
HOST = ["VEXT", "GND", "HOST_RX", "HOST_TX", "NRST", "BOOT0"]
POWER = {1: "+3V3", 9: "+3V3", 24: "+3V3", 36: "+3V3", 48: "+3V3", 8: "GND", 23: "GND", 35: "GND", 47: "GND", 49: "GND", 22: "VCAP", 7: "NRST", 44: "BOOT0", 20: "BOOT1"}

root, board = parse(open(sys.argv[1], encoding="utf-8").read()), "pluma"
q = lambda s: s.strip('"'); net, name, bad = {}, {}, []
for n in get(root, "nets")[1:]:
    for x in n:
        if x[0] == "node":
            k = q(get(x, "ref")[1]), q(get(x, "pin")[1]); f = get(x, "pinfunction"); net[k] = q(get(n, "name")[1]).lstrip("/"); name[k] = q(f[1]) if f else ""


def want(ref, pin, n, func=None):
    k = ref, str(pin)
    if net.get(k) != n: bad.append("%s.%s is %s, expected %s" % (ref, pin, net.get(k), n))
    if func and not name[k].startswith(func): bad.append("%s.%s is called %s, expected %s" % (ref, pin, name[k], func))


mcu = FIRMWARE
for port, (pin, n) in mcu.items(): want("U1", pin, n, port)
for pin, n in POWER.items(): want("U1", pin, n)
for pin, n in RFM95W.items(): want("U2", pin, n)
for pin, n in enumerate(HOST, 1): want("J1", pin, n)
used = {str(p) for p, _ in mcu.values()} | {str(p) for p in POWER}
print(board, "also in use:", {name[k]: v for k, v in sorted(net.items()) if k[0] == "U1" and k[1] not in used and not v.startswith("unconnected")})
print(board, "pin map", "\n  ".join(["DIFFERS"] + bad) if bad else "ok"); sys.exit(bool(bad))
