from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ZipforceCoordinator


READ_NOW = ButtonEntityDescription(
    key="read_now",
    translation_key="read_now",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ZipforceCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ZipforceReadNowButton(coordinator)])


class ZipforceReadNowButton(CoordinatorEntity[ZipforceCoordinator], ButtonEntity):
    entity_description = READ_NOW
    _attr_has_entity_name = True

    def __init__(self, coordinator: ZipforceCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.address}_read_now".lower().replace(":", "")
        self._attr_device_info = {
            "identifiers": {coordinator.device_identifier},
            "name": coordinator.name,
            "manufacturer": "ZIPFORCE",
            "model": "ZIPFORCE BLE motor",
        }

    async def async_press(self) -> None:
        await self.coordinator.async_force_poll()

    @property
    def available(self) -> bool:
        return True
