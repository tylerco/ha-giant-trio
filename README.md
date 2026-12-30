# Arsoma Trio floor lamp for Home Assistant

Home Assistant integration for the **Arsoma** smart floor lamp: the tall 3-light standing lamp with a ripple projector on top, a colour light on the pole, and a warm-white reading light at the bottom. It is sold with the **Giant Home** phone app. One retail listing is [this Amazon product](https://www.amazon.com/dp/B0GK5R7BC5) (model **HYD002-TRIO**).

This is an independent project. It is not affiliated with or endorsed by Arsoma, Shenzhen Giant Lighting, Haoyida, or the Giant Home app.

Home Assistant talks to the lamp over Bluetooth Low Energy (short-range Bluetooth). There is no cloud account and no pairing step.

> **Beta.** On a real lamp, connect, power, brightness, colour, white, and the built-in effects have been tested. Effect speed, the upper ripple motor, custom side-light colours, and music modes are implemented from the Giant Home app, but have not been checked on hardware yet.

## Is this your lamp?

This integration is for that one 3-light floor lamp. Other Arsoma lamps, and other lamps that use the Giant Home app, are not supported.

You likely have the right lamp if most of these match:

- The box, manual, or listing says **Arsoma** and model **HYD002-TRIO** (sometimes written HYD002TRIO).
- You control it with the **Giant Home** app over Bluetooth.
- It has three lights you can switch separately:
  - **Upper:** ripple projector that shines patterns on the wall or ceiling (colour and warm white)
  - **Side:** colour light along the pole
  - **Lower:** warm-white reading light
- In the Giant Home app, or in a Bluetooth scanner, the lamp’s name starts with `HYD00-02TRIO`, followed by a short suffix.

## What you can do

After setup, Home Assistant adds one device with three lights and three speed sliders.

| Control | What it does |
|---|---|
| Upper light | On/off, brightness, colour or warm white, built-in effects |
| Side light | On/off, brightness, colour, built-in effects, music modes |
| Lower light | On/off and brightness (warm white only) |
| Upper effect speed, Side effect speed, Upper ripple speed | Sliders from 0 to 100 |

Upper effects: Gradient, Rainbow, Breath, Colorful, Forest, Terrace, Autumn, Flow, Mountain, Sky, Sunrise, Candlelight. Forest, Terrace, Autumn, Flow, and Sky are solid colours or white, matching the Giant Home app.

Side effects: Forest, Aurora, Flame, Ripple, Rainbow, Starlit Sky, Lightning, Ocean, Meteor, Sea Wave, Waves of Wheat, Snowflake, Christmas, Halloween, Easter, Valentine's Day, Carnival, Film, Sunrise, Sunset, Candlelight, Romantic, Soft, Birthday, Work, Read, Sleep, Colorful, Party, Disco, Wedding Day, Music 1–6, Custom.

Music 1–6 use the lamp’s built-in microphone. **Custom** colours for the side light are set with the action below, not from the effect list alone.

The buttons on the lamp, and a remote if yours has one, still work. Giant Home timers, firmware updates, and factory reset are not included.

If you change a light with the buttons, a remote, or the Giant Home app, Home Assistant may keep showing the last colour or effect it sent. On/off state is read from the lamp when Home Assistant connects.

## What you need

- Home Assistant with Bluetooth that can **connect** to devices, not only listen. That can be a Bluetooth adapter on the Home Assistant machine, or a Bluetooth proxy in range of the lamp. An ESPHome Bluetooth proxy works if it allows connections. Some proxies can only listen, and those cannot control this lamp.
- The lamp powered on and within Bluetooth range of that adapter or proxy.

The lamp accepts **one Bluetooth connection at a time**. Close the Giant Home app, and make sure no phone is still connected, before Home Assistant uses the lamp.

After 120 seconds with no commands, this integration disconnects so the phone app can connect again.

## Install

<!-- ha-marketplace:exclude-start -->

This repository is not in the Marketplace catalog, so you add it from the GitHub link.

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=tylerco&repository=ha-giant-trio&category=integration)

### Marketplace (Home Assistant 2026.11 and newer)

1. Go to **Settings → Marketplace**.
2. In the upper-right corner, select **Add from link**. Connect GitHub if asked. That connection is only used to read public repository information.
3. Enter `https://github.com/tylerco/ha-giant-trio` and select **Add**. If asked for a type, choose **Integration**.
4. Open **Arsoma Trio Floor Lamp** and select **Install**.
5. Restart Home Assistant if a repair asks you to.

On Home Assistant before 2026.11, add the same URL in HACS as a custom repository of type Integration, then download it and restart.

### Manual

Copy `custom_components/giant_trio` into your Home Assistant config folder so the path is `custom_components/giant_trio`, then restart Home Assistant.

<!-- ha-marketplace:exclude-end -->

## Set up

1. Power the lamp on.
2. Close the Giant Home app.
3. Open **Settings → Devices & services**.
4. If the lamp was discovered, select it and confirm. The discovered name starts with `HYD00-02TRIO`.
5. If it was not discovered, select **Add integration**, search for **Arsoma Trio Floor Lamp**, and pick the lamp from the list.

## If the lamp is not found

Work through these in order:

1. Confirm the lamp is plugged in and turned on.
2. Force-close the Giant Home app. The lamp will not show up for Home Assistant while the phone app holds the Bluetooth connection.
3. Wait a few seconds, then check **Settings → Devices & services** again.
4. Open **Settings → Connectivity → Bluetooth** and confirm Home Assistant has a working adapter or proxy. A proxy must be able to make connections, not only listen.
5. Move the lamp closer to the Home Assistant machine, or put a Bluetooth proxy in the same room as the lamp.
6. Restart Home Assistant if **Arsoma Trio Floor Lamp** does not appear in **Add integration**. That usually means the install has not been loaded yet.
7. If setup says no lamp was seen, the adapter or proxy in range cannot connect, or the lamp is still busy with the phone app.

## Custom side-light colours

Call the `giant_trio.set_custom_effect` action on the side light. Replace the entity ID with yours.

```yaml
action: giant_trio.set_custom_effect
target:
  entity_id: light.your_lamp_side
data:
  colors: [[255, 0, 0], [0, 0, 255], [255, 255, 255], [0, 255, 0]]  # side segments 1-4
  gradient: true
  speed: 70
  brightness_pct: 80
```

Fields: `colors` (1–4 RGB values; the upper light uses the first), `gradient`, `effect` (built-in name), `speed`, `brightness_pct`, `segment_brightness` (1–4 values).

## Remove

1. Go to **Settings → Devices & services → Arsoma Trio Floor Lamp** and delete the device or the integration.
2. In the Marketplace, open **Arsoma Trio Floor Lamp** and uninstall it. For a manual install, delete `custom_components/giant_trio`.
3. Restart Home Assistant if asked.

## For developers

The lamp uses GATT service `FFF0`, write characteristic `FFF3`, and notify characteristic `FFF4`. Commands are 10-byte frames `1D cmd p1..p6 channel D1` (`FF` = unused). Channels: `01` upper, `00` side, `80` lower, `02` all. See `custom_components/giant_trio/protocol.py`. Factory reset and firmware-update commands are intentionally not implemented.

`tools/trio_cli.py` is a bench tool (needs `bleak`): `scan`, `gatt`, `state`, `on/off`, `bright`, `rgb`, `white`, `effects`, `effect`, `speed`, `custom`. `tools/smoke_test.py` runs offline against the `homeassistant` package.

## License

MIT License. Copyright 2026 Tyler Cooper. See [LICENSE](LICENSE).
