"""Offline smoke test: import the integration under real HA and check frames."""
import asyncio, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from custom_components.giant_trio import config_flow, light, number, effects as fx, protocol as p  # noqa
from custom_components.giant_trio import __init__ as _i  # noqa
from homeassistant.components.light import valid_supported_color_modes
import voluptuous as vol

class FakeLamp:
    address = "AA:BB:CC:DD:EE:FF"; state = {}
    def __init__(s): s.sent = []; s.speeds = {"upper": 50, "side": 50, "motor": 50}
    async def send(s, *f): s.sent += [x.hex(" ") for x in f]
    def register_callback(s, cb): return lambda: None
    def fire(s): pass

class E: title = "HYD00-02TRIO xx"

async def main():
    for z in light.ZONES: valid_supported_color_modes(z[3])
    lamp = FakeLamp()
    ents = {z[0]: light.TrioZoneLight(lamp, E(), *z) for z in light.ZONES}
    for e in ents.values(): e.async_write_ha_state = lambda: None
    await ents["upper"].async_turn_on(rgb_color=(255, 0, 0), brightness=128)
    assert lamp.sent[:3] == ["1d 04 00 0f ff ff ff ff 01 d1", "1d 05 01 ff 00 00 ff ff 01 d1", "1d 01 00 32 ff ff ff ff 01 d1"]
    await ents["upper"].async_turn_on(white=255); assert "1d 05 02 64 ff ff ff ff 01 d1" in lamp.sent
    await ents["lower"].async_turn_off(); assert lamp.sent[-1] == "1d 04 00 00 ff ff ff ff 80 d1"
    lamp.sent.clear(); await ents["upper"].async_turn_on(effect="Breath")      # 455 = 0x01C7
    assert lamp.sent[-1] == "1d 03 01 c7 ff ff ff ff 01 d1", lamp.sent
    lamp.sent.clear(); await ents["upper"].async_turn_on(effect="Forest")
    assert lamp.sent[-1] == "1d 05 01 00 ff 00 ff ff 01 d1"
    lamp.sent.clear(); await ents["side"].async_turn_on(effect="Aurora")       # 301 = 0x012D
    assert lamp.sent[-1] == "1d 03 01 2d ff ff ff ff 00 d1" and "1d 0d 00 ff ff ff ff ff 00 d1" in lamp.sent
    lamp.sent.clear(); await ents["side"].async_turn_on(effect="Music 2")      # model 3 -> wire 4
    assert lamp.sent[-1] == "1d 06 04 ff ff ff ff ff 00 d1"
    schema = vol.Schema(light.CUSTOM_SCHEMA)
    args = schema({"colors": [[255, 0, 0], [0, 0, 255]], "gradient": True, "speed": 70})
    lamp.sent.clear(); await ents["side"].async_set_custom_effect(**args)
    print("custom:", *lamp.sent, sep="\n  ")
    assert "1d 0d 01 ff ff ff ff ff 00 d1" in lamp.sent
    assert "1d 0f 01 ff 00 00 ff ff 00 d1" in lamp.sent and "1d 0f 04 00 00 ff ff ff 00 d1" in lamp.sent
    assert "1d 10 00 ff ff ff ff ff 00 d1" in lamp.sent and lamp.sent[-1] == "1d 02 46 ff ff ff ff ff 00 d1"
    assert ents["side"].effect == fx.CUSTOM and lamp.speeds["side"] == 70
    nums = {n[0]: number.TrioSpeed(lamp, E(), *n) for n in number.NUMBERS}
    lamp.sent.clear(); await nums["motor"].async_set_native_value(100); await nums["motor"].async_set_native_value(5)
    assert lamp.sent == ["1d 14 01 ff ff ff ff ff 01 d1", "1d 14 00 ff ff ff ff ff 01 d1"]
    print("effects upper:", len(fx.UPPER), "side:", len(fx.SIDE), "| OK")

asyncio.run(main())
