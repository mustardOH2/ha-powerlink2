"""Diagnostics: includes the raw status XML to help map unknown texts."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .const import CONF_CODE
from .coordinator import PowerLinkConfigEntry

TO_REDACT = {CONF_PASSWORD, CONF_USERNAME, CONF_CODE}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PowerLinkConfigEntry
) -> dict[str, Any]:
    data = entry.runtime_data.data
    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "panel": {
            "raw_status": data.raw_status,
            "status": data.status,
            "index": data.index,
            "zones": {
                zid: {
                    "raw_status": z.raw_status,
                    "is_alarm": z.is_alarm,
                    "is_open": z.is_open,
                    "low_battery": z.low_battery,
                    "has_problem": z.has_problem,
                    "extra": z.extra,
                }
                for zid, z in data.zones.items()
            },
            "accessories": {
                key: {
                    "name": a.name,
                    "kind": a.kind,
                    "index": a.index,
                    "problem": a.problem,
                    "status": a.status,
                }
                for key, a in data.accessories.items()
            },
            "last_xml": data.last_xml,
        },
    }
