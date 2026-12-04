"""Constants for the Visonic PowerLink2 integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "powerlink2"
MANUFACTURER: Final = "Visonic"

CONF_LANGUAGE: Final = "language"
CONF_CODE: Final = "code"

DEFAULT_SCAN_INTERVAL: Final = 5  # seconds
MIN_SCAN_INTERVAL: Final = 2
DEFAULT_LANGUAGE: Final = "EN"
LANGUAGES: Final = ["EN", "FR"]
REQUEST_TIMEOUT: Final = 10  # seconds

# PowerLink2 web endpoints (unchanged from the original integration)
URL_LOGIN: Final = "/web/ajax/login.login.ajax.php"
URL_LOGOUT: Final = "/web/login.php?act=logout"
URL_ARMING: Final = "/web/ajax/security.main.status.ajax.php"
URL_STATUS: Final = "/web/ajax/alarm.chkstatus.ajax.php"
URL_AUTO_LOGOUT: Final = "/web/ajax/system.autologout.ajax.php"

# Markers returned by the PowerLink2 instead of XML
MARKER_RELOGIN: Final = "[RELOGIN]"
MARKER_NO_CHANGE: Final = "[NOCNG]"

# Arming commands accepted by the PowerLink2 ("set" parameter)
CMD_DISARM: Final = "Disarm"
CMD_ARM_HOME: Final = "ArmHome"
CMD_ARM_AWAY: Final = "ArmAway"

# Panel status texts as shown by the PowerLink2 web UI, per UI language.
# Matching is case-insensitive.
PANEL_STATUS_TEXTS: Final[dict[str, dict[str, str]]] = {
    "EN": {
        "ready": "disarmed",
        "not ready": "not_ready",
        "exit delay": "arming",
        "entry delay": "pending",
        "home": "armed_home",
        "away": "armed_away",
        "alarm": "triggered",
    },
    "FR": {
        "pret": "disarmed",
        "prêt": "disarmed",
        "non pret": "not_ready",
        "non prêt": "not_ready",
        "tempo sort": "arming",
        "tempo entr": "pending",
        "part": "armed_home",
        "totl": "armed_away",
        "alarme": "triggered",
        "alarm": "triggered",
    },
}

# Per-zone sensor kind, keyed by the zone LOCATION (case-insensitive) as the
# PowerLink2 reports it. Edit to match your installation. Recognised values:
#   "door"   -> Door device class (Open/Closed), name gets " door" appended
#   "window" -> Window device class (Open/Closed), name gets " window" appended
#   "motion" -> Motion device class (Clear/Detected), name left as the location
# A location not listed here keeps the default Opening device class and its
# plain name; a zone's class can also be overridden per entity in the UI.
# Example (edit to match your own installation, or leave empty and set each
# zone's class in the UI with "Show as"):
#   ZONE_KINDS = {
#       "front door": "door",
#       "patio": "window",
#       "hall": "motion",
#   }
ZONE_KINDS: Final[dict[str, str]] = {}

# Detector status texts. Anything matching OPEN prefixes is an open zone;
# LOW_BATTERY texts flag a low battery. An empty status means "OK".
ZONE_OPEN_PREFIXES: Final = ("open", "ouv")
ZONE_ALARM_TEXTS: Final = ("alarm", "alarme")
ZONE_LOW_BATTERY_TEXTS: Final = ("low battery", "batt. faible", "pile faible")
ZONE_OK_TEXTS: Final = ("", "ok", "none")
