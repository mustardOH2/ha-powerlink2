"""Async client for the Visonic PowerLink2 web interface.

Protocol reverse-engineered by bertbert72 (HomeAssistant_Powerlink, 2018)
and mbuffat (Powerlink2, 2022). Both MIT licensed.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field, replace
import logging
import re
import uuid
import xml.etree.ElementTree as ET

import aiohttp

from .const import (
    MARKER_NO_CHANGE,
    MARKER_RELOGIN,
    PANEL_STATUS_TEXTS,
    REQUEST_TIMEOUT,
    URL_ARMING,
    URL_AUTO_LOGOUT,
    URL_LOGIN,
    URL_LOGOUT,
    URL_STATUS,
    ZONE_ALARM_TEXTS,
    ZONE_LOW_BATTERY_TEXTS,
    ZONE_OK_TEXTS,
    ZONE_OPEN_PREFIXES,
)

_LOGGER = logging.getLogger(__name__)


class PowerLinkError(Exception):
    """Base error."""


class PowerLinkConnectionError(PowerLinkError):
    """The PowerLink2 could not be reached."""


class PowerLinkAuthError(PowerLinkError):
    """Login was rejected."""


class PowerLinkParseError(PowerLinkError):
    """The response could not be parsed."""


@dataclass
class Zone:
    """State of one detector/zone."""

    zone: str
    raw_status: str = ""
    is_alarm: bool = False
    extra: dict[str, str] = field(default_factory=dict)

    @property
    def status_key(self) -> str:
        return self.raw_status.strip().casefold()

    @property
    def is_open(self) -> bool:
        key = self.status_key
        return (
            self.is_alarm
            or key.startswith(ZONE_OPEN_PREFIXES)
            or key in ZONE_ALARM_TEXTS
        )

    @property
    def low_battery(self) -> bool:
        return self.status_key in ZONE_LOW_BATTERY_TEXTS

    @property
    def has_problem(self) -> bool:
        """Status is something other than OK/open/alarm/low battery (e.g. tamper)."""
        key = self.status_key
        return not (
            key in ZONE_OK_TEXTS
            or self.is_open
            or self.low_battery
        )

    @property
    def name(self) -> str | None:
        for tag in ("loc", "name", "location", "zonename", "description"):
            if value := self.extra.get(tag):
                return value
        return None


@dataclass
class Accessory:
    """A supervised accessory (keyfob, 2-way keypad, siren, ...).

    Enrolled accessories are listed in the <configuration> section (full
    snapshots only). Their current fault status comes from <faileds>: an empty
    status means OK; any value is a fault (e.g. low battery / not responding).
    """

    key: str
    name: str
    kind: str
    index: str = ""
    problem: bool = False
    status: str = ""


@dataclass
class PanelState:
    """Merged state of the panel."""

    raw_status: str | None = None
    status: str | None = None  # normalised key, see PANEL_STATUS_TEXTS values
    index: str = "0"
    zones: dict[str, Zone] = field(default_factory=dict)
    accessories: dict[str, Accessory] = field(default_factory=dict)
    last_xml: str | None = None

    @property
    def triggered(self) -> bool:
        return self.status == "triggered" or any(z.is_alarm for z in self.zones.values())

    @property
    def ready(self) -> bool | None:
        if self.status is None:
            return None
        return self.status != "not_ready"


def normalise_panel_status(raw: str | None, language: str) -> str | None:
    """Map the PowerLink2 status text to a normalised key."""
    if raw is None:
        return None
    key = raw.strip().casefold()
    table = {**PANEL_STATUS_TEXTS["EN"], **PANEL_STATUS_TEXTS.get(language, {})}
    if key in table:
        return table[key]
    # tolerate longer texts such as "Exit Delay 30"
    for text, value in sorted(table.items(), key=lambda kv: -len(kv[0])):
        if key.startswith(text):
            return value
    _LOGGER.info("Unknown PowerLink2 panel status %r", raw)
    return None


def parse_status_xml(text: str, previous: PanelState, language: str) -> PanelState:
    """Parse a status XML response and merge it into the previous state.

    The response may be a full snapshot or only the changed parts, so zones that
    are not included keep their previous state.
    """
    try:
        root = ET.fromstring(text)
    except ET.ParseError as err:
        raise PowerLinkParseError(f"Invalid XML: {err}") from err

    state = PanelState(
        raw_status=previous.raw_status,
        status=previous.status,
        index=previous.index,
        zones={k: Zone(v.zone, v.raw_status, v.is_alarm, dict(v.extra)) for k, v in previous.zones.items()},
        accessories={k: replace(v) for k, v in previous.accessories.items()},
        last_xml=text,
    )

    if len(root) and root[0].text is not None:
        state.index = root[0].text.strip()

    status_el = root.find("*/system/status")
    if status_el is None:
        status_el = root.find(".//system/status")
    if status_el is not None and status_el.text is not None:
        state.raw_status = status_el.text.strip()
        state.status = normalise_panel_status(state.raw_status, language)

    for det in root.findall("./detectors//detector"):
        values = {child.tag: (child.text or "").strip() for child in det}
        zone_id = values.pop("zone", "")
        if not zone_id:
            continue
        zone = state.zones.get(zone_id) or Zone(zone_id)
        zone.raw_status = values.pop("status", "")
        if zone.raw_status.casefold() == "none":
            zone.raw_status = ""
        zone.is_alarm = values.pop("isalarm", "").casefold() == "yes"
        zone.extra.update({k: v for k, v in values.items() if v})
        state.zones[zone_id] = zone

    # Accessories (keyfob, 2-way keypad, ...) are enrolled in <configuration>,
    # which is present only in full snapshots. Persist them across the partial
    # updates that omit the section.
    config = root.find("configuration")
    if config is not None:
        for child in config:
            if child.tag in ("sensors", "system", "cameras"):
                continue
            idx_el = child.find("index")
            name_el = child.find("name")
            if idx_el is None or name_el is None:
                continue
            index = (idx_el.text or "").strip()
            name = (name_el.text or "").strip()
            key = f"{child.tag.lower()}_{index or '0'}"
            acc = state.accessories.get(key) or Accessory(key=key, name=name, kind=child.tag)
            acc.name = name or acc.name
            acc.kind = child.tag
            acc.index = index
            state.accessories[key] = acc

    # <faileds> is authoritative for accessory fault status whenever present:
    # reset known accessories to OK, then flag the ones with a non-empty status.
    faileds = root.find("faileds")
    if faileds is not None and state.accessories:
        for acc in state.accessories.values():
            acc.problem = False
            acc.status = ""
        for failed in faileds.findall("failed"):
            ftype = (failed.findtext("type") or "").strip()
            fstatus = (failed.findtext("status") or "").strip()
            if not fstatus:
                continue
            matched = None
            low = ftype.casefold()
            for acc in state.accessories.values():
                if acc.name and acc.name.casefold() in low:
                    matched = acc
                    break
            if matched is None and (m := re.search(r"\((\d+)\)", ftype)):
                for acc in state.accessories.values():
                    if acc.index == m.group(1):
                        matched = acc
                        break
            if matched is not None:
                matched.problem = True
                matched.status = fstatus

    # When the panel is disarmed, a lingering zone alarm is memory of a past
    # alarm, not a live state: the panel holds the triggering zone as "Alarm"
    # until the next arm cycle. Clear both the alarm flag and an alarm-memory
    # status so the panel doesn't stay "triggered" and the zone doesn't read as
    # open. A genuine "Open" (physically open contact) is left untouched.
    if state.status in ("disarmed", "not_ready"):
        for zone in state.zones.values():
            zone.is_alarm = False
            if zone.status_key in ZONE_ALARM_TEXTS:
                zone.raw_status = ""

    return state


class PowerLinkClient:
    """Minimal async client for the PowerLink2 web interface."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        username: str,
        password: str,
        language: str = "EN",
    ) -> None:
        self._session = session
        self._base = host if host.startswith("http") else f"http://{host}"
        self._base = self._base.rstrip("/")
        self._username = username
        self._password = password
        self._language = language
        self._token = uuid.uuid4().hex
        self._lock = asyncio.Lock()
        self.state = PanelState()

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Content-type": "application/x-www-form-urlencoded",
            "Accept-language": "en-GB,en-US;q=0.8,en;q=0.6",
            "Cookie": f"PowerLink={self._token}",
        }

    async def _post(self, path: str, data: dict[str, str]) -> str:
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.post(
                    self._base + path, data=data, headers=self._headers
                ) as resp:
                    resp.raise_for_status()
                    return await resp.text(errors="replace")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PowerLinkConnectionError(f"{path}: {err}") from err

    async def _login(self) -> None:
        self._token = uuid.uuid4().hex
        text = await self._post(
            URL_LOGIN, {"user": self._username, "pass": self._password}
        )
        _LOGGER.debug("Login response: %s", text[:200])
        if not text.strip():
            raise PowerLinkAuthError("Empty login response")

    async def _ensure_login(self) -> None:
        text = await self._post(URL_AUTO_LOGOUT, {"task": "get_auto_logout_params"})
        if MARKER_RELOGIN in text or not text.strip():
            _LOGGER.debug("PowerLink2 login required")
            await self._login()

    async def async_update(self) -> PanelState:
        """Fetch the current state (logging in when needed)."""
        async with self._lock:
            for attempt in (1, 2):
                text = await self._post(
                    URL_STATUS,
                    {
                        "curindex": self.state.index,
                        "sesusername": self._username,
                        "sesusermanager": "1",
                    },
                )
                if MARKER_RELOGIN in text or not text.strip():
                    if attempt == 2:
                        raise PowerLinkAuthError("Session rejected after login")
                    await self._login()
                    continue
                if MARKER_NO_CHANGE in text:
                    return self.state
                self.state = parse_status_xml(text, self.state, self._language)
                return self.state
        return self.state  # pragma: no cover

    async def async_validate(self) -> PanelState:
        """Log in and read the state once (used by the config flow)."""
        async with self._lock:
            await self._login()
        self.state = PanelState()
        return await self.async_update()

    async def async_command(self, command: str) -> str:
        """Send an arming command (Disarm / ArmHome / ArmAway)."""
        async with self._lock:
            await self._ensure_login()
            text = await self._post(URL_ARMING, {"set": command})
            _LOGGER.debug("Command %s response: %s", command, text[:200])
            if MARKER_RELOGIN in text:
                await self._login()
                text = await self._post(URL_ARMING, {"set": command})
            return text

    async def async_logout(self) -> None:
        try:
            await self._post(URL_LOGOUT, {})
        except PowerLinkError:
            pass
