# Visonic PowerMax (PowerLink2) for Home Assistant

A Home Assistant custom integration for Visonic PowerMax alarm panels fitted
with a **PowerLink2** Ethernet module. It talks to the PowerLink2 the same way
its web interface does — HTTP (port 80) to the module's IP — so no extra
hardware, MQTT, or YAML is required.

> **Not affiliated with or endorsed by Visonic / Johnson Controls.** This is an
> unofficial, community integration. An alarm panel is safety equipment —
> test arming and disarming only when a false alarm is acceptable, and do not
> rely on this integration as your sole means of monitoring.

## Status

Built for the **PowerLink2** module and tested against a real panel on
**Home Assistant 2026.11** (HAOS). It runs reliably in the author's setup, but
it is young software and **may still contain bugs** — especially around status
texts and panel variants it hasn't seen.

It is provided **as-is, without warranty of any kind** (see [LICENSE](LICENSE)).
Use it at your own risk on safety equipment.

Bug reports, diagnostics, and improvement suggestions are very welcome — see
[Contributing](#contributing).

## Features

- Alarm panel entity: arm home, arm away, disarm (optional HA-side code).
- One binary sensor per zone, discovered automatically and named after the
  zone's location as reported by the panel.
- Optional per-zone device class (door / window / motion) via `ZONE_KINDS`.
- Per-zone battery and problem diagnostic sensors.
- Keyfob and 2-way keypad accessories as diagnostic sensors (OK / fault),
  read from the panel's own supervision data.
- "Ready to arm" and panel status sensors.
- Config flow (UI setup), diagnostics download, local polling. No MQTT.

Entities are grouped into a panel device with **Sensors** and **Accessories**
sub-devices.

## Requirements

- A Visonic PowerMax panel with a PowerLink2 module on your LAN, reachable over
  HTTP (port 80).
- A PowerLink2 web user (a standard user is sufficient — Master is not required
  for status or arm/disarm).
- The web interface language (used to interpret status texts). English and
  French are supported.

## Installation

### Marketplace / HACS (recommended)

On **Home Assistant 2026.11 and newer**, the community store is built in as the
**Marketplace** (Settings → Marketplace; this replaced the separately installed
HACS). On 2026.10 and older, use **HACS** — the steps and catalog are the same.

1. Open **Settings → Marketplace** (or **HACS** on older versions) and choose to
   add a custom repository by link (the "Add from link" button, or ⋮ → **Custom
   repositories**).
2. Add `https://github.com/mustardoh2/ha-powerlink2` as an **Integration**.
3. Install **Visonic PowerMax (PowerLink2)**, then restart Home Assistant (a
   repair under Settings → System may prompt the restart).

### Manual

Copy `custom_components/powerlink2/` into your Home Assistant `config/custom_components/`
directory and restart Home Assistant.

## Configuration

Settings → Devices & Services → **Add Integration** → *Visonic PowerMax
(PowerLink2)*. Enter:

- **Host** — the PowerLink2's IP address
- **Username / Password** — your PowerLink2 web login
- **Language** — the language the PowerLink2 web UI is set to (EN or FR)

If Home Assistant and the PowerLink2 are on different subnets or VLANs, make
sure your firewall allows Home Assistant to reach the module on TCP 80.

### Zone types (`ZONE_KINDS`)

The panel reports a zone's *programming* type (Delay, Perimeter, …), which does
not say whether a sensor is a door contact or a motion detector. To get the
right device class and behaviour, map each zone location in
`custom_components/powerlink2/const.py`:

```python
ZONE_KINDS = {
    "front door": "door",    # Open / Closed
    "patio": "window",       # Open / Closed
    "hall": "motion",        # Clear / Detected
}
```

Keys are the zone location (case-insensitive) as the PowerLink2 reports it.
A zone that isn't listed keeps the default *Opening* class. You can also
override a zone's class per entity in the UI with **Show as**.

## Troubleshooting

Enable debug logging:

```yaml
logger:
  default: warning
  logs:
    custom_components.powerlink2: debug
```

For status texts that aren't recognised, download diagnostics
(device → ⋮ → **Download diagnostics**) and open an issue. Diagnostics redact
your username and password.

## Contributing

Issues and pull requests are welcome. Helpful things to include in a bug
report:

- Home Assistant version and the integration version.
- A diagnostics download (device → ⋮ → **Download diagnostics**) — it redacts
  your username and password.
- The PowerLink2 web UI language, and what you expected vs. what happened.

Improvement ideas (more languages, extra accessory types, additional panel
models) are appreciated. This is a spare-time project, so responses may take a
while.

## Credits

This integration is a rewrite for current Home Assistant, building on earlier
work:

- **bertbert72** — original PowerMax / PowerLink work (2018)
- **mbuffat** — [Powerlink2](https://github.com/mbuffat/Powerlink2) (2022)
- **mustardoh2** — this rewrite (2026)

The PowerLink2 HTTP/XML protocol handling is derived from the above projects.

## Licence

[MIT](LICENSE). The original copyright notices are preserved.
