from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfLength, UnitOfSpeed
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ZipforceCoordinator


@dataclass(frozen=True, kw_only=True)
class ZipforceSensorEntityDescription(SensorEntityDescription):
    value_key: str


SENSORS: tuple[ZipforceSensorEntityDescription, ...] = (
    ZipforceSensorEntityDescription(
        key="battery_percent",
        value_key="battery_percent",
        translation_key="battery",
        native_unit_of_measurement="%",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    ZipforceSensorEntityDescription(
        key="odometer_km",
        value_key="odometer_km",
        translation_key="odometer",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=3,
    ),
    ZipforceSensorEntityDescription(
        key="trip_distance_km",
        value_key="trip_distance_km",
        translation_key="trip_distance",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
    ),
    ZipforceSensorEntityDescription(
        key="speed",
        value_key="speed",
        translation_key="speed",
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    ZipforceSensorEntityDescription(
        key="cadence",
        value_key="cadence",
        translation_key="cadence",
        native_unit_of_measurement="rpm",
        state_class=SensorStateClass.MEASUREMENT,
    ),
    ZipforceSensorEntityDescription(
        key="support_level",
        value_key="support_level",
        translation_key="support_level",
        state_class=SensorStateClass.MEASUREMENT,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ZipforceCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(ZipforceSensor(coordinator, description) for description in SENSORS)


class ZipforceSensor(CoordinatorEntity[ZipforceCoordinator], SensorEntity):
    entity_description: ZipforceSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ZipforceCoordinator,
        description: ZipforceSensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.address}_{description.key}".lower().replace(":", "")
        self._attr_device_info = {
            "identifiers": {coordinator.device_identifier},
            "name": coordinator.name,
            "manufacturer": "ZIPFORCE",
            "model": "ZIPFORCE BLE motor",
        }

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.value_key) if self.coordinator.data else None

    @property
    def available(self) -> bool:
        return self.native_value is not None
