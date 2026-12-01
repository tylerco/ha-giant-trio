#!/usr/bin/env python3
"""Standalone prototype: scan / inspect / control a Giant Trio lamp.

  trio_cli.py scan
  trio_cli.py gatt  <MAC>
  trio_cli.py state <MAC>
  trio_cli.py on|off <MAC> [all|upper|side|lower]
  trio_cli.py bright <MAC> <zone> <0-100>
  trio_cli.py rgb <MAC> <upper|side> R G B
  trio_cli.py white <MAC> <0-100>          (upper light)
  trio_cli.py effects                      (list built-in effects)
  trio_cli.py effect <MAC> <upper|side> "<name>"
  trio_cli.py speed <MAC> <upper|side|motor> <0-100>
  trio_cli.py custom <MAC> R,G,B [R,G,B ...up to 4] [--gradient]   (side segments)
Never sends RESET (0x0C) or firmware/OTA frames. No pairing.
"""
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "custom_components", "giant_trio"))
import protocol as p  # noqa: E402
import effects as fx  # noqa: E402
from bleak import BleakClient, BleakScanner  # noqa: E402

ZONE = {"all": p.CH_ALL, "upper": p.CH_UPPER, "side": p.CH_SIDE, "lower": p.CH_LOWER}


async def run(a):
    cmd = a[0]
    if cmd == "scan":
        for d, adv in (await BleakScanner.discover(timeout=10, return_adv=True)).values():
            if (d.name or "").startswith("HYD") or p.SERVICE_UUID in adv.service_uuids:
                print(d.address, d.name, adv.rssi, adv.service_uuids, adv.manufacturer_data)
        return
    if cmd == "effects":
        for z, t in (("upper", fx.UPPER), ("side", fx.SIDE)):
            print(z + ":", ", ".join(t))
        return
    mac = a[1]
    async with BleakClient(mac, timeout=20) as c:
        if cmd == "gatt":
            for s in c.services:
                print("svc", s.uuid)
                for ch in s.characteristics:
                    print("  chr", ch.uuid, ch.properties)
            return
        got = []
        await c.start_notify(p.NOTIFY_UUID, lambda _c, d: (got.append(bytes(d)), print("RX", bytes(d).hex(" "))))
        resp = "write" in c.services.get_characteristic(p.WRITE_UUID).properties
        async def tx(f):
            print("TX", f.hex(" ")); await c.write_gatt_char(p.WRITE_UUID, f, response=resp); await asyncio.sleep(0.1)
        await tx(p.time_sync())
        if cmd == "state":
            await tx(p.state_query())
        elif cmd in ("on", "off"):
            await tx(p.power(cmd == "on", ZONE[a[2] if len(a) > 2 else "all"]))
        elif cmd == "bright":
            await tx(p.brightness(int(a[3]), ZONE[a[2]]))
        elif cmd == "rgb":
            await tx(p.rgb(int(a[3]), int(a[4]), int(a[5]), ZONE[a[2]]))
        elif cmd == "white":
            await tx(p.white(int(a[2])))
        elif cmd == "effect":
            ch, table = (p.CH_UPPER, fx.UPPER) if a[2] == "upper" else (p.CH_SIDE, fx.SIDE)
            kind, *args = table[a[3]]
            if a[2] == "side":
                await tx(p.segmented(False))
            await tx({"mode": lambda: p.mode(args[0], ch), "rgb": lambda: p.rgb(*args, ch),
                      "white": lambda: p.white(args[0], ch), "mic": lambda: p.mic_mode(args[0])}[kind]())
        elif cmd == "speed":
            v = int(a[3])
            await tx(p.motor_speed(v) if a[2] == "motor" else p.speed(v, ZONE[a[2]]))
        elif cmd == "custom":
            cols = [tuple(int(x) for x in c.split(",")) for c in a[2:] if not c.startswith("--")][:4]
            cols += [cols[-1]] * (4 - len(cols))
            await tx(p.power(True, p.CH_SIDE)); await tx(p.segmented(True))
            for i, c in enumerate(cols):
                await tx(p.segment_color(i + 1, *c))
            if "--gradient" in a:
                await tx(p.gradient(True))
        await tx(p.state_query())
        await asyncio.sleep(1.0)
        for g in got:
            if p.parse_state(g): print("STATE", p.parse_state(g))

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    asyncio.run(run(sys.argv[1:]))
