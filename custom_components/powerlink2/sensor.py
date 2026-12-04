"""Panel status text sensor."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PowerLinkConfigEntry, PowerLinkCoordinator
from .entity import PowerLinkEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PowerLinkConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([PowerLinkStatusText(entry.runtime_data)])


class PowerLinkStatusText(PowerLinkEntity, SensorEntity):
    """Status text exactly as shown by the PowerLink2."""

    _attr_translation_key = "panel_status"

    def __init__(self, coordinator: PowerLinkCoordinator) -> None:
        super().__init__(coordinator, "panel_status")

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.raw_status
