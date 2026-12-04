"""Data update coordinator for the PowerLink2."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PanelState, PowerLinkAuthError, PowerLinkClient, PowerLinkError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

type PowerLinkConfigEntry = ConfigEntry[PowerLinkCoordinator]


class PowerLinkCoordinator(DataUpdateCoordinator[PanelState]):
    """Polls the PowerLink2."""

    config_entry: PowerLinkConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PowerLinkConfigEntry,
        client: PowerLinkClient,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
            always_update=False,
        )
        self.client = client

    async def _async_update_data(self) -> PanelState:
        try:
            return await self.client.async_update()
        except PowerLinkAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except PowerLinkError as err:
            raise UpdateFailed(str(err)) from err

    async def async_send(self, command: str) -> None:
        try:
            await self.client.async_command(command)
        except PowerLinkAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except PowerLinkError as err:
            raise HomeAssistantError(f"PowerLink2 command failed: {err}") from err
        await self.async_request_refresh()
