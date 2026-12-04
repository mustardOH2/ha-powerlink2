"""Base entity for the PowerLink2 integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import PowerLinkCoordinator

PANEL_NAME = "Visonic PowerMax"
MODEL = "PowerMax (PowerLink2)"

# Sub-device key -> display name. Entities attached to a sub-device appear under
# their own card, so zone and accessory entities are grouped separately.
SUBDEVICES = {
    "sensors": "Sensors",
    "accessories": "Accessories",
}


class PowerLinkEntity(CoordinatorEntity[PowerLinkCoordinator]):
    """Entity attached to the panel device, or to one of its sub-devices."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: PowerLinkCoordinator, key: str, device: str | None = None
    ) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        base = entry.unique_id or entry.entry_id
        self._attr_unique_id = f"{base}_{key}"
        if device is None:
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, base)},
                manufacturer=MANUFACTURER,
                model=MODEL,
                name=PANEL_NAME,
                configuration_url=f"http://{entry.data[CONF_HOST]}",
            )
        else:
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, f"{base}_{device}")},
                manufacturer=MANUFACTURER,
                model=MODEL,
                name=SUBDEVICES.get(device, device.title()),
                via_device=(DOMAIN, base),
            )
