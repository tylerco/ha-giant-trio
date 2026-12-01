"""Light entities: upper (RGB + white + scenes), side (RGB + scenes + custom), lower (dim white)."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_EFFECT, ATTR_RGB_COLOR, ATTR_WHITE, ColorMode, LightEntity, LightEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import effects as fx, protocol as p
from .const import DOMAIN
from .device import TrioLamp

_LOGGER = logging.getLogger(__name__)

# key, name, channel, color modes, effect table
ZONES = [
    ("upper", "Upper", p.CH_UPPER, {ColorMode.RGB, ColorMode.WHITE}, fx.UPPER),
    ("side", "Side", p.CH_SIDE, {ColorMode.RGB}, fx.SIDE),
    ("lower", "Lower", p.CH_LOWER, {ColorMode.BRIGHTNESS}, None),
]

SERVICE_CUSTOM = "set_custom_effect"
RGB = vol.All(vol.ExactSequence((cv.byte, cv.byte, cv.byte)), vol.Coerce(tuple))
CUSTOM_SCHEMA = {
    vol.Optional("colors"): vol.All(cv.ensure_list, [RGB], vol.Length(min=1, max=4)),
    vol.Optional("gradient"): cv.boolean,
    vol.Optional("effect"): cv.string,
    vol.Optional("speed"): vol.All(vol.Coerce(int), vol.Range(0, 100)),
    vol.Optional("brightness_pct"): vol.All(vol.Coerce(int), vol.Range(1, 100)),
    vol.Optional("segment_brightness"): vol.All(
        cv.ensure_list, [vol.All(vol.Coerce(int), vol.Range(1, 100))], vol.Length(min=1, max=4)
    ),
}


def _pct(b255: int) -> int:
    return max(1, min(100, round(b255 * 100 / 255)))


def device_info(lamp: TrioLamp, entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        connections={(CONNECTION_BLUETOOTH, lamp.address)},
        identifiers={(DOMAIN, lamp.address)},
        name=entry.title,
        manufacturer="Shenzhen Giant Lighting (Haoyida)",
        model="Trio lamp (RGBW) HYD00-02TRIO",
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    lamp: TrioLamp = hass.data[DOMAIN][entry.entry_id]
    add([TrioZoneLight(lamp, entry, *z) for z in ZONES])
    entity_platform.async_get_current_platform().async_register_entity_service(
        SERVICE_CUSTOM, CUSTOM_SCHEMA, "async_set_custom_effect"
    )
    try:
        await lamp.update()  # one state query; link drops after idle timeout
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("initial state query failed: %s", err)


def effect_frames(table: dict, name: str, ch: int) -> list[bytes]:
    kind, *args = table[name]
    if kind == "mode":
        return [p.mode(args[0], ch)]
    if kind == "rgb":
        return [p.rgb(*args, ch)]
    if kind == "white":
        return [p.white(args[0], ch)]
    if kind == "mic":
        return [p.mic_mode(args[0])]
    raise ValueError(kind)


class TrioZoneLight(LightEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_assumed_state = True

    def __init__(self, lamp, entry, key, name, channel, modes, effects) -> None:
        self._lamp, self._key, self._ch, self._fx = lamp, key, channel, effects
        self._attr_name = name
        self._attr_unique_id = f"{lamp.address}_{key}"
        self._attr_supported_color_modes = modes
        self._attr_color_mode = ColorMode.WHITE if key == "upper" else next(iter(modes))
        self._attr_brightness = 255
        self._attr_rgb_color = (255, 255, 255) if ColorMode.RGB in modes else None
        self._attr_is_on = None
        self._attr_effect = None
        if effects:
            self._attr_supported_features = LightEntityFeature.EFFECT
            self._attr_effect_list = list(effects) + ([fx.CUSTOM] if key == "side" else [])
        self._attr_device_info = device_info(lamp, entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._lamp.register_callback(self._from_device))

    def _from_device(self) -> None:
        v = self._lamp.state.get(self._key)
        if v is not None:
            self._attr_is_on = v
            self.async_write_ha_state()

    async def async_turn_on(self, **kw: Any) -> None:
        frames = [p.power(True, self._ch)]
        if ATTR_EFFECT in kw and self._fx:
            name = kw[ATTR_EFFECT]
            if name == fx.CUSTOM:
                return await self.async_set_custom_effect()
            if name not in self._fx:
                raise ServiceValidationError(f"Unknown effect {name!r}")
            if self._key == "side":
                frames.append(p.segmented(False))
            frames += effect_frames(self._fx, name, self._ch)
            self._attr_effect = name
        elif ATTR_WHITE in kw and self._key == "upper":
            self._attr_color_mode, self._attr_effect = ColorMode.WHITE, None
            self._attr_brightness = kw[ATTR_WHITE]
            frames.append(p.white(_pct(kw[ATTR_WHITE])))
        elif ATTR_RGB_COLOR in kw and ColorMode.RGB in self.supported_color_modes:
            if self._key == "side":
                frames.append(p.segmented(False))
            self._attr_color_mode, self._attr_effect = ColorMode.RGB, None
            self._attr_rgb_color = kw[ATTR_RGB_COLOR]
            frames.append(p.rgb(*kw[ATTR_RGB_COLOR], self._ch))
        if ATTR_BRIGHTNESS in kw:
            self._attr_brightness = kw[ATTR_BRIGHTNESS]
            if self._key == "upper" and self._attr_color_mode == ColorMode.WHITE and not self._attr_effect:
                frames.append(p.white(_pct(kw[ATTR_BRIGHTNESS])))
            else:
                frames.append(p.brightness(_pct(kw[ATTR_BRIGHTNESS]), self._ch))
        await self._lamp.send(*frames)
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kw: Any) -> None:
        await self._lamp.send(p.power(False, self._ch))
        self._attr_is_on = False
        self.async_write_ha_state()

    async def async_set_custom_effect(self, colors=None, gradient=None, effect=None, speed=None,
                                      brightness_pct=None, segment_brightness=None) -> None:
        """Side: up to 4 segment colours (+gradient blend). Upper: colour/effect + speed."""
        frames = [p.power(True, self._ch)]
        if self._key == "lower":
            raise ServiceValidationError("Lower light is white-only; no effects")
        if effect:
            if effect not in self._fx:
                raise ServiceValidationError(f"Unknown effect {effect!r} for {self._key}")
            frames += effect_frames(self._fx, effect, self._ch)
            self._attr_effect = effect
        if colors:
            if self._key == "side":
                cols = list(colors) + [colors[-1]] * (4 - len(colors))
                frames.append(p.segmented(True))
                frames += [p.segment_color(i + 1, *c) for i, c in enumerate(cols)]
                self._attr_effect = fx.CUSTOM
            else:  # upper has no segments: first colour only
                frames.append(p.rgb(*colors[0], self._ch))
                self._attr_effect = None
            self._attr_color_mode, self._attr_rgb_color = ColorMode.RGB, tuple(colors[0])
        if gradient is not None and self._key == "side":
            frames.append(p.gradient(gradient))
        if segment_brightness and self._key == "side":
            frames += [p.segment_brightness(i + 1, b) for i, b in enumerate(segment_brightness)]
        if brightness_pct:
            frames.append(p.brightness(brightness_pct, self._ch))
            self._attr_brightness = round(brightness_pct * 255 / 100)
        if speed is not None:
            frames.append(p.speed(speed, self._ch))
            self._lamp.speeds[self._key] = speed
            self._lamp.fire()
        await self._lamp.send(*frames)
        self._attr_is_on = True
        self.async_write_ha_state()
