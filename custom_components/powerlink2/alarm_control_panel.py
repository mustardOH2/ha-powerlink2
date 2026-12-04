"""Alarm control panel for the Visonic PowerMax via PowerLink2."""

from __future__ import annotations

from typing import Any

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
    CodeFormat,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CMD_ARM_AWAY, CMD_ARM_HOME, CMD_DISARM, CONF_CODE, DOMAIN
from .coordinator import PowerLinkConfigEntry, PowerLinkCoordinator
from .entity import PowerLinkEntity

STATE_MAP: dict[str, AlarmControlPanelState] = {
    "disarmed": AlarmControlPanelState.DISARMED,
    "not_ready": AlarmControlPanelState.DISARMED,
    "arming": AlarmControlPanelState.ARMING,
    "pending": AlarmControlPanelState.PENDING,
    "armed_home": AlarmControlPanelState.ARMED_HOME,
    "armed_away": AlarmControlPanelState.ARMED_AWAY,
    "triggered": AlarmControlPanelState.TRIGGERED,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PowerLinkConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([PowerLinkAlarmPanel(entry.runtime_data)])


class PowerLinkAlarmPanel(PowerLinkEntity, AlarmControlPanelEntity):
    """The PowerMax panel."""

    _attr_name = None  # use the device name
    _attr_supported_features = (
        AlarmControlPanelEntityFeature.ARM_HOME | AlarmControlPanelEntityFeature.ARM_AWAY
    )
    _attr_code_arm_required = False

    def __init__(self, coordinator: PowerLinkCoordinator) -> None:
        super().__init__(coordinator, "panel")
        self._code: str | None = coordinator.config_entry.options.get(CONF_CODE) or None
        self._attr_code_format = CodeFormat.NUMBER if self._code and self._code.isdigit() else (
            CodeFormat.TEXT if self._code else None
        )

    @property
    def alarm_state(self) -> AlarmControlPanelState | None:
        data = self.coordinator.data
        status = data.status
        if status is None:
            return None
        # Disarmed always wins: a past alarm in memory must not read as live.
        if status in ("disarmed", "not_ready"):
            return AlarmControlPanelState.DISARMED
        if data.triggered:
            return AlarmControlPanelState.TRIGGERED
        return STATE_MAP.get(status)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        return {
            "panel_status": data.raw_status,
            "ready": data.ready,
            "open_zones": sorted(z.zone for z in data.zones.values() if z.is_open),
        }

    def _check_code(self, code: str | None) -> None:
        if self._code and code != self._code:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_code"
            )

    async def async_alarm_disarm(self, code: str | None = None) -> None:
        self._check_code(code)
        await self.coordinator.async_send(CMD_DISARM)

    async def async_alarm_arm_home(self, code: str | None = None) -> None:
        await self.coordinator.async_send(CMD_ARM_HOME)

    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        await self.coordinator.async_send(CMD_ARM_AWAY)
