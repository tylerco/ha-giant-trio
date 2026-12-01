# Giant Trio Lamp for Home Assistant

Local Bluetooth control of the Giant Home **Trio lamp (RGBW)** (`HYD00-02TRIO`), the 3-zone floor lamp
sold under the Giant Home app. No cloud, no pairing.

## Entities
| Entity | What |
|---|---|
| `light.<name>_upper` | RGB or white, 12 built-in effects |
| `light.<name>_side` | RGB, 31 scenes + Music 1-6 (lamp mic) + Custom |
| `light.<name>_lower` | Dimmable white |
| `number.<name>_upper_effect_speed`, `_side_effect_speed`, `_upper_ripple_speed` | 0-100 |

Upper effects: Gradient, Rainbow, Breath, Colorful, Forest, Terrace, Autumn, Flow, Mountain, Sky, Sunrise, Candlelight.
Side effects: Forest, Aurora, Flame, Ripple, Rainbow, Starlit Sky, Lightning, Ocean, Meteor, Sea Wave, Waves of Wheat,
Snowflake, Christmas, Halloween, Easter, Valentine's Day, Carnival, Film, Sunrise, Sunset, Candlelight, Romantic, Soft,
Birthday, Work, Read, Sleep, Colorful, Party, Disco, Wedding Day, Music 1-6, Custom.

## Custom effect action
```yaml
action: giant_trio.set_custom_effect
target: { entity_id: light.hyd00_02trio_xx_side }
data:
  colors: [[255, 0, 0], [0, 0, 255], [255, 255, 255], [0, 255, 0]]   # side segments 1-4
  gradient: true
  speed: 70
  brightness_pct: 80
```
Fields: `colors` (1-4 RGB; upper uses the first), `gradient`, `effect` (built-in name), `speed`, `brightness_pct`,
`segment_brightness` (1-4 values).

## Install (HACS, private repo)
1. HACS > ⋮ > Custom repositories > `https://github.com/tylerco/ha-giant-trio`, type **Integration** > Add.
2. Open "Giant Trio Lamp" > Download. Restart Home Assistant.
3. Settings > Devices & services: the discovered `HYD00-02TRIO ...` appears; Configure.
   Close the Giant Home phone app first (the lamp takes one BLE connection at a time).

Requires a connectable Bluetooth adapter or ESPHome Bluetooth proxy in range.

## Protocol
GATT service `FFF0`, write `FFF3`, notify `FFF4`. 10-byte frames `1D cmd p1..p6 channel D1`
(`FF` = unused). Channels: `01` upper, `00` side, `80` lower, `02` all. See `custom_components/giant_trio/protocol.py`.
Factory reset and OTA commands are intentionally not implemented.

## CLI (bench testing)
`tools/trio_cli.py` (needs `bleak`): `scan`, `gatt`, `state`, `on/off`, `bright`, `rgb`, `white`, `effects`,
`effect`, `speed`, `custom`. `tools/smoke_test.py` runs offline against the `homeassistant` package.

## Status
Protocol from the vendor app; not yet verified on hardware.
