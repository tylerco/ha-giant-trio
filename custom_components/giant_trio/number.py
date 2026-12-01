"""Speed controls: upper/side effect speed (CMD 02) and upper ripple motor (CMD 14)."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import protocol as p
from .const import DOMAIN
from .device import TrioLamp
from .light import device_info

NUMBERS = [
    ("upper", "Upper effect speed", lambda v: p.speed(v, p.CH_UPPER)),
    ("side", "Side effect speed", lambda v: p.speed(v, p.CH_SIDE)),
    ("motor", "Upper ripple speed", p.motor_speed),
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    lamp: TrioLamp = hass.data[DOMAIN][entry.entry_id]
    add([TrioSpeed(lamp, entry, *n) for n in NUMBERS])


class TrioSpeed(NumberEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_assumed_state = True
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:speedometer"

    def __init__(self, lamp: TrioLamp, entry: ConfigEntry, key: str, name: str, build) -> None:
        self._lamp, self._key, self._build = lamp, key, build
        self._attr_name = name
        self._attr_unique_id = f"{lamp.address}_speed_{key}"
        self._attr_device_info = device_info(lamp, entry)

    @property
    def native_value(self) -> float | None:
        return self._lamp.speeds.get(self._key)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._lamp.register_callback(self.async_write_ha_state))

    async def async_set_native_value(self, value: float) -> None:
        await self._lamp.send(self._build(int(value)))
        self._lamp.speeds[self._key] = int(value)
        self._lamp.fire()
