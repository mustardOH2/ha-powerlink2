"""Config flow for the Visonic PowerLink2 integration."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_SCAN_INTERVAL, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import PowerLinkAuthError, PowerLinkClient, PowerLinkConnectionError, PowerLinkError
from .const import (
    CONF_CODE,
    CONF_LANGUAGE,
    DEFAULT_LANGUAGE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LANGUAGES,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

PASSWORD_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
LANGUAGE_SELECTOR = SelectSelector(SelectSelectorConfig(options=LANGUAGES))


async def _validate(hass, host: str, username: str, password: str, language: str) -> str | None:
    """Return an error key, or None when the credentials work."""
    session = async_create_clientsession(hass, cookie_jar=aiohttp.DummyCookieJar())
    client = PowerLinkClient(session, host, username, password, language)
    try:
        state = await client.async_validate()
    except PowerLinkAuthError:
        return "invalid_auth"
    except PowerLinkConnectionError:
        return "cannot_connect"
    except PowerLinkError:
        _LOGGER.exception("Unexpected PowerLink2 response")
        return "unknown_response"
    finally:
        await client.async_logout()
        await session.close()
    if state.raw_status is None:
        return "unknown_response"
    return None


class PowerLinkConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host.lower())
            self._abort_if_unique_id_configured()
            error = await _validate(
                self.hass,
                host,
                user_input[CONF_USERNAME],
                user_input[CONF_PASSWORD],
                user_input[CONF_LANGUAGE],
            )
            if error is None:
                return self.async_create_entry(
                    title=f"Visonic PowerMax ({host})",
                    data={**user_input, CONF_HOST: host},
                )
            errors["base"] = error

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_USERNAME, default="Admin"): str,
                vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR,
                vol.Required(CONF_LANGUAGE, default=DEFAULT_LANGUAGE): LANGUAGE_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            error = await _validate(
                self.hass,
                entry.data[CONF_HOST],
                user_input[CONF_USERNAME],
                user_input[CONF_PASSWORD],
                entry.data.get(CONF_LANGUAGE, DEFAULT_LANGUAGE),
            )
            if error is None:
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_USERNAME, default=entry.data[CONF_USERNAME]): str,
                    vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PowerLinkOptionsFlow()


class PowerLinkOptionsFlow(OptionsFlow):
    """Options: polling interval, UI language, optional HA-side code."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            if not user_input.get(CONF_CODE):
                user_input.pop(CONF_CODE, None)
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        data = self.config_entry.data
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL, max=60, step=1,
                        unit_of_measurement="s", mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_LANGUAGE,
                    default=options.get(CONF_LANGUAGE, data.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)),
                ): LANGUAGE_SELECTOR,
                vol.Optional(
                    CONF_CODE,
                    description={"suggested_value": options.get(CONF_CODE, "")},
                ): PASSWORD_SELECTOR,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
