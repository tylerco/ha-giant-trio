# Giant Trio Lamp for Home Assistant

> **Beta.** Core control has been tested against a real `HYD00-02TRIO` over BLE: connect, power, brightness, RGB/white, and built-in effects on all three zones. Effect speeds, ripple motor, per-segment custom colours, and music modes are implemented from the app's code but not yet exercised on hardware.

Independent project for interoperability with a Trio lamp the author owns. Not affiliated with or endorsed by the vendor (Shenzhen Giant Lighting, Haoyida, or the Giant Home app).

Local Bluetooth control of the Giant Home **Trio lamp (RGBW)** (`HYD00-02TRIO`), the 3-zone floor lamp sold under the Giant Home app. No cloud, no pairing.

## Requirements

- Home Assistant with a Bluetooth adapter that can initiate connections, or an ESPHome Bluetooth proxy in range of the lamp.
- The lamp accepts one connection at a time. Close the Giant Home app before Home Assistant connects.
- The integration drops the connection after 120 seconds idle, so the phone app can connect again.

## Install

### HACS custom repository

1. HACS → ⋮ → **Custom repositories**.
2. Add `https://github.com/tylerco/ha-giant-trio` with type **Integration**.
3. Download **Giant Trio Lamp** and restart Home Assistant.

### Manual

Copy `custom_components/giant_trio` into `/config/custom_components` (so the path is `/config/custom_components/giant_trio`), then restart Home Assistant.

## Setup

**Settings → Devices & services**: configure the discovered `HYD00-02TRIO` device. You can also add the **Giant Home Trio Lamp** integration and pick a lamp that is already in range.

### Entities

| Entity | What |
|---|---|
| `light.<name>_upper` | RGB or white, 12 built-in effects |
| `light.<name>_side` | RGB, 31 scenes + Music 1-6 (lamp mic) + Custom |
| `light.<name>_lower` | Dimmable white |
| `number.<name>_upper_effect_speed`, `_side_effect_speed`, `_upper_ripple_speed` | 0-100 |

Upper effects: Gradient, Rainbow, Breath, Colorful, Forest, Terrace, Autumn, Flow, Mountain, Sky, Sunrise, Candlelight.

Side effects: Forest, Aurora, Flame, Ripple, Rainbow, Starlit Sky, Lightning, Ocean, Meteor, Sea Wave, Waves of Wheat, Snowflake, Christmas, Halloween, Easter, Valentine's Day, Carnival, Film, Sunrise, Sunset, Candlelight, Romantic, Soft, Birthday, Work, Read, Sleep, Colorful, Party, Disco, Wedding Day, Music 1-6, Custom.

### Custom effect

```yaml
action: giant_trio.set_custom_effect
target: { entity_id: light.trio_side }
data:
  colors: [[255, 0, 0], [0, 0, 255], [255, 255, 255], [0, 255, 0]]   # side segments 1-4
  gradient: true
  speed: 70
  brightness_pct: 80
```

Fields: `colors` (1-4 RGB; upper uses the first), `gradient`, `effect` (built-in name), `speed`, `brightness_pct`, `segment_brightness` (1-4 values).

## Removal

1. **Settings → Devices & services → Giant Home Trio Lamp** → delete the device or the integration.
2. HACS: open **Giant Trio Lamp** and remove it. Manual install: delete `/config/custom_components/giant_trio`.
3. Restart Home Assistant.

## Protocol

GATT service `FFF0`, write `FFF3`, notify `FFF4`. 10-byte frames `1D cmd p1..p6 channel D1` (`FF` = unused). Channels: `01` upper, `00` side, `80` lower, `02` all. See `custom_components/giant_trio/protocol.py`. Factory reset and OTA commands are intentionally not implemented.

## CLI (bench testing)

`tools/trio_cli.py` (needs `bleak`): `scan`, `gatt`, `state`, `on/off`, `bright`, `rgb`, `white`, `effects`, `effect`, `speed`, `custom`. `tools/smoke_test.py` runs offline against the `homeassistant` package.

## License

MIT License. Copyright 2026 Tyler Cooper. See [LICENSE](LICENSE).
