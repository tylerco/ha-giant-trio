"""Giant Home Trio lamp (HYD00-02TRIO) over BLE."""
from __future__ import annotations

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import DOMAIN
from .device import TrioLamp

PLATFORMS = [Platform.LIGHT, Platform.NUMBER]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    address = entry.data[CONF_ADDRESS]
    ble_device = bluetooth.async_ble_device_from_address(hass, address.upper(), connectable=True)
    if not ble_device:
        raise ConfigEntryNotReady(f"Trio lamp {address} not seen by any connectable adapter/proxy")
    lamp = TrioLamp(ble_device)

    def _seen(service_info, _change):
        lamp.set_ble_device(service_info.device)

    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass, _seen, {"address": address, "connectable": True}, bluetooth.BluetoothScanningMode.PASSIVE
        )
    )
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = lamp
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        lamp: TrioLamp = hass.data[DOMAIN].pop(entry.entry_id)
        await lamp.disconnect()
    return ok
