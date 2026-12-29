# Changelog

## 0.0.6 (2026-12-29)

- New diagnostic sensor *Clock offset*: minutes the controller clock is ahead of Home Assistant.
- Clock sync is read back; a repair issue says when it had no effect and goes away once the clock is right.

## 0.0.5 (2026-12-29)

- Fix: *CO2 sensor problem* no longer fires when the ecoNET300 module restarts and briefly answers without values.
  *Air quality sensor used* and *Overpressure enabled* are unknown then, instead of off.

## 0.0.4 (2026-12-29)

- *Pause* can no longer be selected as the main mode: the controller leaves it by itself within seconds, which raised a false "write not applied" issue.
  It is still displayed when the controller reports it. Use *Out* for a timed stop.

## 0.0.3 (2026-12-29)

- Fix: *CO2 sensor problem* no longer reports a stuck reading while the unit is off or paused.

## 0.0.2 (2026-12-10)

First published release (v0.0.1 was tagged but never released). No functional changes.

- CI: gitleaks scans the full history; the release workflow can also be started by hand for an existing tag.

## 0.0.1 (2026-12-10)

Initial release.

- Local ecoNET300 API client: `regParams` / `editParams` / `sysParams` reads, validated writes (allowlist, runtime ranges, bit merge, no-op skip, spacing, read-back).
- Config flow with re-authentication, reconfigure and options (poll intervals, request timeouts, control on/off, daily clock sync, filter warning, raw diagnostics).
- Sensors, binary and problem sensors, selects, switches, buttons and numbers, created only for hardware the unit reports.
- `set_parameter` and `sync_clock` services; redacted diagnostics; English and Polish.
- `plum-ecovent-card` dashboard card bundled with the integration.
- Blueprints: Home Assistant schedule, absence, CO2 escalation, seasonal heat exchanger control, notifications.
