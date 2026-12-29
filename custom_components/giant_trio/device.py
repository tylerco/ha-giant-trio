"""Async BLE client for the Giant Trio lamp (bleak; HA-friendly)."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from bleak import BleakClient
from bleak.backends.device import BLEDevice

from . import protocol as p

try:  # inside HA this is always available
    from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
except ImportError:  # standalone CLI fallback
    establish_connection = None
    BleakClientWithServiceCache = BleakClient

_LOGGER = logging.getLogger(__name__)
DISCONNECT_DELAY = 120  # seconds idle before dropping the link (frees it for the phone app)


class TrioLamp:
    def __init__(self, ble_device: BLEDevice) -> None:
        self._ble_device = ble_device
        self._client: BleakClient | None = None
        self._lock = asyncio.Lock()
        self._disconnect_timer: asyncio.TimerHandle | None = None
        self._callbacks: list[Callable[[], None]] = []
        self._write_response = True
        self.state: dict[str, bool | None] = {"all": None, "upper": None, "side": None, "lower": None}
        self.speeds: dict[str, int] = {"upper": 50, "side": 50, "motor": 50}  # app defaults

    @property
    def address(self) -> str:
        return self._ble_device.address

    @property
    def name(self) -> str:
        return self._ble_device.name or self.address

    def set_ble_device(self, ble_device: BLEDevice) -> None:
        self._ble_device = ble_device

    def register_callback(self, cb: Callable[[], None]) -> Callable[[], None]:
        self._callbacks.append(cb)
        return lambda: self._callbacks.remove(cb)

    def fire(self) -> None:
        for cb in list(self._callbacks):
            cb()

    def _notify(self, _char, data: bytearray) -> None:
        st = p.parse_state(bytes(data))
        if st:
            self.state.update({k: v for k, v in st.items() if v is not None})
            self.fire()

    async def _ensure_connected(self) -> BleakClient:
        if self._client and self._client.is_connected:
            return self._client
        if establish_connection:
            client = await establish_connection(
                BleakClientWithServiceCache, self._ble_device, self.name, max_attempts=3
            )
        else:
            client = BleakClient(self._ble_device)
            await client.connect()
        try:
            char = client.services.get_characteristic(p.WRITE_UUID)
            if char is None:
                raise RuntimeError("FFF3 write characteristic not found - not a Trio lamp?")
            self._write_response = "write" in char.properties
            await client.start_notify(p.NOTIFY_UUID, self._notify)
        except BaseException:
            await client.disconnect()  # the lamp has one connection slot; never leak it
            raise
        self._client = client
        await asyncio.sleep(0.2)
        await self._write(p.time_sync())  # app does this on every connect
        return client

    async def _write(self, data: bytes) -> None:
        assert self._client
        await self._client.write_gatt_char(p.WRITE_UUID, data, response=self._write_response)

    def _reset_disconnect_timer(self) -> None:
        if self._disconnect_timer:
            self._disconnect_timer.cancel()
        loop = asyncio.get_running_loop()
        self._disconnect_timer = loop.call_later(
            DISCONNECT_DELAY, lambda: asyncio.ensure_future(self.disconnect())
        )

    async def send(self, *frames: bytes) -> None:
        async with self._lock:
            try:
                await self._ensure_connected()
                for f in frames:
                    _LOGGER.debug("TX %s", f.hex(" "))
                    await self._write(f)
                    await asyncio.sleep(0.05)
            finally:  # also after a failed write, or the link would stay up indefinitely
                if self._client:
                    self._reset_disconnect_timer()

    async def update(self) -> None:
        await self.send(p.state_query())
        await asyncio.sleep(0.5)

    async def disconnect(self) -> None:
        async with self._lock:
            if self._disconnect_timer:
                self._disconnect_timer.cancel()
                self._disconnect_timer = None
            if self._client and self._client.is_connected:
                await self._client.disconnect()
            self._client = None
