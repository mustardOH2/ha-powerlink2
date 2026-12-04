# Changelog

## 1.0.6
- Clear a zone's alarm-memory status on disarm, so a closed zone that triggered
  an alarm no longer shows as open. A physically open contact is left untouched.

## 1.0.5
- Clear a stale zone alarm flag on disarm, so the panel no longer sticks on
  "triggered" after a test alarm.

## 1.0.4
- Group entities into "Sensors" and "Accessories" sub-devices.
- Per-zone sensor kind (door / window / motion) via `ZONE_KINDS`.

## 1.0.3
- Add keyfob and 2-way keypad as diagnostic sensors, parsed from the panel's
  `<configuration>` / `<faileds>` sections.

## 1.0.2
- Battery and problem diagnostic sensors use the zone location name.

## 1.0.1
- Use the zone location (`<loc>`) for zone entity names.

## 1.0.0
- Rewrite of the 2018/2022 PowerLink2 code for current Home Assistant:
  config flow, native alarm panel and zone binary sensors, async HTTP,
  diagnostics, polling, no MQTT/YAML.
