from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta
import logging

from bleak import BleakClient
from bleak_retry_connector import establish_connection

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_ADDRESS, CONF_PIN, DEFAULT_NAME, NOTIFY_UUID, WRITE_UUID

_LOGGER = logging.getLogger(__name__)


class ZipforceCoordinator(DataUpdateCoordinator[dict[str, float | int | str]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.address: str = entry.data[CONF_ADDRESS]
        self.name: str = entry.data.get(CONF_NAME, DEFAULT_NAME)
        self.pin: str = entry.data[CONF_PIN]
        self._client: BleakClient | None = None
        self._rx_buffer = ""
        self._got_data = asyncio.Event()

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"ZIPFORCE BLE {self.name}",
            update_interval=timedelta(seconds=60),
        )

    @property
    def device_identifier(self) -> tuple[str, str]:
        return ("zipforce_ble", self.address)

    @callback
    def _disconnected(self, client: BleakClient) -> None:
        _LOGGER.debug("ZIPFORCE disconnected: %s", client)
        self._client = None

    async def async_shutdown(self) -> None:
        client = self._client
        self._client = None
        if client is not None and client.is_connected:
            await client.disconnect()

    async def async_force_poll(self) -> None:
        bluetooth.async_rediscover_address(self.hass, self.address)
        await self.async_request_refresh()

    async def _async_update_data(self) -> dict[str, float | int | str]:
        try:
            await self._ensure_connected()
            await self._poll_device()
            return dict(self.data or {})
        except Exception as err:
            self._client = None
            raise UpdateFailed(str(err)) from err

    async def _ensure_connected(self) -> None:
        if self._client is not None and self._client.is_connected:
            return

        ble_device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
        if ble_device is None:
            raise UpdateFailed(f"ZIPFORCE {self.address} is not visible through any Bluetooth adapter/proxy")

        client = await establish_connection(
            BleakClient,
            ble_device,
            self.name,
            self._disconnected,
            max_attempts=8,
            use_services_cache=True,
        )
        await client.start_notify(NOTIFY_UUID, self._notification_handler)
        self._client = client

        await self._write(f"X{self.pin}0")
        await self._write(f"X{self.pin}:")
        await self._write("S")
        await self._write("T")
        await self._write("t")

    async def _poll_device(self) -> None:
        self._got_data.clear()
        await self._write("T")
        await self._write("M")
        try:
            await asyncio.wait_for(self._got_data.wait(), timeout=12)
        except TimeoutError as err:
            raise UpdateFailed("Timed out waiting for ZIPFORCE data") from err

    async def _write(self, value: str) -> None:
        client = self._client
        if client is None or not client.is_connected:
            raise UpdateFailed("ZIPFORCE is not connected")
        _LOGGER.debug("ZIPFORCE write: %s", value)
        await client.write_gatt_char(WRITE_UUID, value.encode("ascii"), response=True)
        await asyncio.sleep(0.35)

    def _notification_handler(self, _sender: int, data: bytearray) -> None:
        text = bytes(data).decode("ascii", errors="ignore")
        _LOGGER.debug("ZIPFORCE notify: %r", text)
        self._parse_text(text)

    def _parse_text(self, text: str) -> None:
        self._rx_buffer += text

        while "#" in self._rx_buffer:
            start = self._rx_buffer.find("#")
            end = self._rx_buffer.find("*", start)
            if end == -1:
                if start > 0:
                    self._rx_buffer = self._rx_buffer[start:]
                return

            frame = self._rx_buffer[start + 1 : end]
            self._rx_buffer = self._rx_buffer[end + 1 :]
            if not frame:
                continue
            self._handle_frame(frame[0], frame[1:])

    def _handle_frame(self, key: str, value: str) -> None:
        data = dict(self.data or {})

        try:
            if key == "m":
                data["battery_percent"] = int(float(value))
            elif key == "x":
                data["odometer_km"] = round(float(value) / 1000, 3)
            elif key == "z":
                data["trip_distance_km"] = round(float(value) / 1000, 3)
            elif key == "S":
                data["speed"] = float(value)
            elif key == "n":
                data["cadence"] = int(float(value))
            elif key == "R":
                data["support_level"] = int(float(value))
            else:
                return
        except ValueError:
            _LOGGER.debug("Ignoring unparsable ZIPFORCE frame #%s%s*", key, value)
            return

        self.async_set_updated_data(data)
        self._got_data.set()
