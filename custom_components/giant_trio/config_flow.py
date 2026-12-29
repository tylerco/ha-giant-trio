from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak, async_discovered_service_info
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS

from .const import DOMAIN, LOCAL_NAME_PREFIX


_UNSAFE_NAME_CHARS = re.compile(r"[^A-Za-z0-9 _.-]")


def _safe_name(name: str) -> str:
    """The BLE name is attacker-controllable and HA renders the confirm text as markdown."""
    return _UNSAFE_NAME_CHARS.sub("", name)


def _is_trio(info: BluetoothServiceInfoBleak) -> bool:
    return bool(info.name) and info.name.startswith(LOCAL_NAME_PREFIX) and "TRIO" in info.name.upper()


class TrioConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._discovery: BluetoothServiceInfoBleak | None = None
        self._found: dict[str, str] = {}
        self._names: dict[str, str] = {}

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak) -> ConfigFlowResult:
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        if not _is_trio(discovery_info):
            return self.async_abort(reason="not_supported")
        self._discovery = discovery_info
        self.context["title_placeholders"] = {"name": _safe_name(discovery_info.name)}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        assert self._discovery
        if user_input is not None:
            return self.async_create_entry(
                title=_safe_name(self._discovery.name), data={CONF_ADDRESS: self._discovery.address}
            )
        self._set_confirm_only()
        return self.async_show_form(
            step_id="confirm", description_placeholders={"name": _safe_name(self._discovery.name)}
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            addr = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(addr, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=self._names[addr], data={CONF_ADDRESS: addr})
        current = self._async_current_ids()
        for info in async_discovered_service_info(self.hass, connectable=True):
            if info.address not in current and _is_trio(info):
                # Address only in the picker: the title becomes the device name and entity IDs.
                self._names[info.address] = _safe_name(info.name)
                self._found[info.address] = f"{self._names[info.address]} ({info.address})"
        if not self._found:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(self._found)})
        )
