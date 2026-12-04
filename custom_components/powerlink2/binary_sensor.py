"""Zone binary sensors for the Visonic PowerMax via PowerLink2."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import ZONE_KINDS
from .coordinator import PowerLinkConfigEntry, PowerLinkCoordinator
from .entity import PowerLinkEntity

_KIND_DEVICE_CLASS = {
    "door": BinarySensorDeviceClass.DOOR,
    "window": BinarySensorDeviceClass.WINDOW,
    "motion": BinarySensorDeviceClass.MOTION,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PowerLinkConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    async_add_entities([PowerLinkReady(coordinator)])

    @callback
    def _add_new_zones() -> None:
        new = [z for z in coordinator.data.zones if z not in known]
        if not new:
            return
        known.update(new)
        entities: list[BinarySensorEntity] = []
        for zone_id in sorted(new, key=lambda z: (len(z), z)):
            entities.append(PowerLinkZone(coordinator, zone_id))
            entities.append(PowerLinkZoneBattery(coordinator, zone_id))
            entities.append(PowerLinkZoneProblem(coordinator, zone_id))
        async_add_entities(entities)

    _add_new_zones()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_zones))

    known_acc: set[str] = set()

    @callback
    def _add_new_accessories() -> None:
        new = [k for k in coordinator.data.accessories if k not in known_acc]
        if not new:
            return
        known_acc.update(new)
        async_add_entities([PowerLinkAccessory(coordinator, k) for k in sorted(new)])

    _add_new_accessories()
    entry.async_on_unload(coordinator.async_add_listener(_add_new_accessories))


class PowerLinkReady(PowerLinkEntity, BinarySensorEntity):
    """Panel ready to arm (all zones closed)."""

    _attr_translation_key = "ready"

    def __init__(self, coordinator: PowerLinkCoordinator) -> None:
        super().__init__(coordinator, "ready")

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.ready


class _ZoneBase(PowerLinkEntity, BinarySensorEntity):
    def __init__(self, coordinator: PowerLinkCoordinator, zone_id: str, key: str) -> None:
        super().__init__(coordinator, f"zone_{zone_id}_{key}", device="sensors")
        self._zone_id = zone_id
        self._attr_translation_placeholders = {"zone": zone_id}

    @property
    def _zone(self):
        return self.coordinator.data.zones.get(self._zone_id)

    @property
    def available(self) -> bool:
        return super().available and self._zone is not None


class PowerLinkZone(_ZoneBase):
    """Zone open / motion. Kind is set from ZONE_KINDS (override per zone in the
    UI with "Show as")."""

    _attr_device_class = BinarySensorDeviceClass.OPENING
    _attr_translation_key = "zone"

    def __init__(self, coordinator: PowerLinkCoordinator, zone_id: str) -> None:
        super().__init__(coordinator, zone_id, "open")
        loc = zone.name if (zone := self._zone) else None
        kind = ZONE_KINDS.get(loc.casefold()) if loc else None
        if kind in _KIND_DEVICE_CLASS:
            self._attr_device_class = _KIND_DEVICE_CLASS[kind]
        if loc:
            self._attr_translation_key = None
            if kind in ("door", "window"):
                self._attr_name = f"{loc} {kind}"
            else:
                self._attr_name = loc

    @property
    def is_on(self) -> bool | None:
        return self._zone.is_open if self._zone else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        zone = self._zone
        if zone is None:
            return {}
        return {
            "zone": zone.zone,
            "panel_status": zone.raw_status or "OK",
            "alarm": zone.is_alarm,
            **zone.extra,
        }


class PowerLinkZoneBattery(_ZoneBase):
    _attr_device_class = BinarySensorDeviceClass.BATTERY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "zone_battery"

    def __init__(self, coordinator: PowerLinkCoordinator, zone_id: str) -> None:
        super().__init__(coordinator, zone_id, "battery")
        if (zone := self._zone) and zone.name:
            self._attr_translation_key = None
            self._attr_name = f"{zone.name} Battery"

    @property
    def is_on(self) -> bool | None:
        return self._zone.low_battery if self._zone else None


class PowerLinkZoneProblem(_ZoneBase):
    """Any other zone status (tamper, supervision, ...)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "zone_problem"

    def __init__(self, coordinator: PowerLinkCoordinator, zone_id: str) -> None:
        super().__init__(coordinator, zone_id, "problem")
        if (zone := self._zone) and zone.name:
            self._attr_translation_key = None
            self._attr_name = f"{zone.name} Problem"

    @property
    def is_on(self) -> bool | None:
        return self._zone.has_problem if self._zone else None


class PowerLinkAccessory(PowerLinkEntity, BinarySensorEntity):
    """A supervised accessory (keyfob, 2-way keypad). On = fault reported."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: PowerLinkCoordinator, key: str) -> None:
        super().__init__(coordinator, f"accessory_{key}", device="accessories")
        self._key = key
        if acc := self._acc:
            self._attr_name = acc.name

    @property
    def _acc(self):
        return self.coordinator.data.accessories.get(self._key)

    @property
    def available(self) -> bool:
        return super().available and self._acc is not None

    @property
    def is_on(self) -> bool | None:
        return self._acc.problem if self._acc else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        acc = self._acc
        if acc is None:
            return {}
        return {
            "kind": acc.kind,
            "index": acc.index,
            "status": acc.status or "OK",
        }
