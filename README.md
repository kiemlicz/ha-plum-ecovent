# Plum ecoVENT (ecoNET300) for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
[![Validate](https://github.com/kiemlicz/ha-plum-ecovent/actions/workflows/validate.yml/badge.svg)](https://github.com/kiemlicz/ha-plum-ecovent/actions/workflows/validate.yml)
[![Tests](https://github.com/kiemlicz/ha-plum-ecovent/actions/workflows/tests.yml/badge.svg)](https://github.com/kiemlicz/ha-plum-ecovent/actions/workflows/tests.yml)

Home Assistant custom integration for heat recovery ventilation units (recuperators) with a **Plum ecoVENT** controller and an **ecoNET300** module,
such as Frapol units (developed against a Frapol Onyx).
It talks only to the module's **local HTTP API**: no cloud, no RS-485 adapter.
It comes with a dashboard card that draws the unit and its four air ports, and with automation blueprints.

> **Unofficial.** This project is not affiliated with, endorsed by or supported by Plum or Frapol.
> Product names are used only to describe compatibility. Changing controller settings is at your own risk.

| Light | Dark |
|---|---|
| ![Card in light mode](docs/card-light.png) | ![Card in dark mode](docs/card-dark.png) |

## Installation

**HACS (custom repository):** HACS → ⋮ → *Custom repositories* → add `https://github.com/kiemlicz/ha-plum-ecovent` as *Integration*,
install **Plum ecoVENT (ecoNET300)**, restart Home Assistant.

**Manual:** download `plum_ecovent.zip` from the [latest release](https://github.com/kiemlicz/ha-plum-ecovent/releases),
unpack it into `config/custom_components/plum_ecovent/`, restart Home Assistant.

Requires Home Assistant 2026.12 or newer.

## Configuration

*Settings → Devices & services → Add integration → Plum ecoVENT (ecoNET300)*, then enter:

- **Host:** IP address or hostname of the ecoNET300 module (the address of its web page).
- **Username / password:** the module's web login.
  Many modules still use the factory credentials: change them on the module, then use *Reconfigure* or the re-authentication prompt here.

The module's identifier becomes the unique id, so a changed IP address only needs *Reconfigure*.

### Options

| Option | Default | Notes |
|---|---|---|
| Live values interval | 30 s (min 10 s) | `regParams`: cheap, ~0.1-0.3 s per read. |
| Settings interval | 120 s (min 60 s) | `editParams`: flows, CO2, counters. Costs the controller **~5 s per read**: polling it faster was the main load on the unit. |
| Allow control | on | Off: read-only, no control entities, services refuse to write. |
| Sync controller clock daily | off | Writes Home Assistant's local time to the controller at 03:05 (the controller has no DST). |
| Filter change warning | 7 days | Threshold of the *Filter change due* problem sensor. |
| Raw diagnostic entities | off | Raw state words (`REKmodState`, `REKmodSett`, ...) for troubleshooting. |
| *Advanced:* live values timeout | 10 s (3-30 s) | Request timeout for `regParams`, `sysParams` and writes; must be shorter than the live values interval. |
| *Advanced:* settings timeout | 30 s (10-120 s) | Request timeout for `editParams`; raise it if settings entities go unavailable while live values don't. Must be shorter than the settings interval. |

## Entities

Entities are created only for hardware the unit reports: for example no ground heat exchanger temperature without a GHE,
no after-exchanger temperature without that sensor, CO2 or humidity depending on the configured air quality sensor.

**Sensors:** intake (outdoor), extract, exhaust and supply temperature; after-exchanger and ground heat exchanger temperature (if fitted);
temperature setpoint; supply / extract fan %; preset and current supply / extract air flow (m³/h); supply / extract pressure (Pa);
CO2 (or humidity); bypass, cooler, secondary heater and recirculation signals (if fitted); main mode; temporary mode and its time left;
heat exchanger control; cooler type; days to filter change, days of filter use, days to exchanger cleaning, days of operation, days to next service;
fan work counters; clock offset (minutes the controller clock is ahead); **heat recovery efficiency**.

Heat recovery efficiency is `(supply − intake) / (extract − intake)`, reported only when extract and intake differ by more than 3 K.
It is overstated while the preheater runs, because the preheater warms the intake air after the intake sensor.

**Binary sensors:** bypass open, preheater on, overpressure enabled, air quality sensor used, and problem sensors:

- *Filter change due:* fewer days left than the threshold in the options.
- *Air flow deficit:* actual flow below 85 % of the preset for an hour, outside Off / Pause. Often caused by clogged filters, but see frost protection below.
- *CO2 sensor problem:* unavailable for 15 min, unchanged for an hour while the unit runs (not in Off / Pause), outside 300-2000 ppm, or disabled in the controller (attribute `reason`).

**Controls** (with *Allow control* on):

| Entity | What it does |
|---|---|
| Select *Main mode* | Off / Mode 1-3, Mode 4 once its air flows are configured. Pause is only displayed: the controller leaves it by itself within seconds, so use *Out* for a timed stop |
| Select *Heat exchanger control* | No recovery / Full recovery / Auto with free cooling / Auto without free cooling |
| Switch *Unit* | Off → main mode Off; on → the last running mode (remembered across restarts) |
| Switch *Controller schedule* | The controller's weekly schedule; while on, it owns the main mode |
| Buttons | Party, Out, Airing, End temporary mode, Sync clock |
| Numbers | Party / Out / Airing duration; supply and extract air flow for modes 1-4; Party and Airing flows; CO2 setpoint, hysteresis and boost flow |

Ranges come from the controller at runtime. Party and Airing flows have no published range, so the unit's maximum flow is used.

### How writes are made safe

Every write (entities and services) goes through one path:
an allowlist of parameters; values out of range are **rejected**, never clamped; choice parameters are bitmasks, so the current raw value is read
right before writing and only the choice's bits change; writes that would not change anything are skipped (less flash wear);
writes are queued at least 5 s apart; the controller must answer `OK`; and about 10 s after the last write of a burst the settings are read back once.
If a value did not stick, a repair issue lists it. Every write is logged at info level, for example `REKAiringDur: 5 -> 6`.

## Services

- `plum_ecovent.set_parameter`: write one allowlisted parameter, for example `name: REKAiringDur, value: 6`.
  Main mode, temporary mode and heat exchanger control take option names (`mode_2`, `party`, `full_recovery`), the controller schedule `true` / `false`.
  Returns the old and new raw value.
- `plum_ecovent.sync_clock`: write Home Assistant's local date and time to the controller.

## Dashboard card

The card is bundled: installing the integration also serves the card and loads it on every dashboard (storage and YAML mode alike).
Add it from the card picker (*Plum ecoVENT*) or with YAML:

```yaml
type: custom:plum-ecovent-card
device_id: <device id>  # optional with a single unit
title: Recuperator      # optional
compact: false          # hides fan % and pressures
show_controls: true     # mode buttons and Party / Airing / Out / End
entities:               # optional overrides, by role
  co2: sensor.living_room_co2
```

It finds the unit's entities through the device, so renamed entity ids keep working.
Tap any value for its details. Air animation follows the measured flow and stops in Off / Pause; it is disabled with *reduce motion*.
Roles for overrides are listed in [`card/src/types.ts`](card/src/types.ts).

## Blueprints

Each blueprint takes entities as inputs. Import them with the buttons or from `blueprints/automation/plum_ecovent/` in this repository.

| Blueprint | Import |
|---|---|
| **Home Assistant schedule:** night mode during the blocks of a schedule helper, day mode otherwise; optional guests toggle uses the day mode at night. Acts only on transitions and leaves the unit alone while it is off. | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fkiemlicz%2Fha-plum-ecovent%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplum_ecovent%2Fha_schedule.yaml) |
| **Absence:** unit off when everyone has been away for a while (pausing the controller schedule if it was on), back on with the first person home; reverts panel changes while away. Needs two `input_boolean` helpers. | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fkiemlicz%2Fha-plum-ecovent%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplum_ecovent%2Fabsence.yaml) |
| **CO2 escalation:** Party when CO2 stays above 900 ppm for 15 min, ended below 700 ppm for 10 min if the blueprint started it; restarted if it times out with CO2 still high. | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fkiemlicz%2Fha-plum-ecovent%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplum_ecovent%2Fco2_escalation.yaml) |
| **Seasonal heat exchanger control:** full recovery in winter months, auto with free cooling in summer months, daily at a set time. | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fkiemlicz%2Fha-plum-ecovent%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplum_ecovent%2Fseasonal_exchanger.yaml) |
| **Notifications:** notify when a problem sensor turns on and, optionally, when CO2 stays above 1200 ppm for 15 min. | [![Import](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fkiemlicz%2Fha-plum-ecovent%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fplum_ecovent%2Fnotifications.yaml) |

Use either the controller schedule or the Home Assistant schedule blueprint for the main mode, not both:
while the controller schedule is on, it switches the mode at its own times.

## How the unit behaves

- **Constant-flow regulation.** On constant-flow units a mode *is* its air flow (`Mode n supply / extract air flow`); the per-mode fan % presets are unused.
  The controller's CO2 function adds a fixed *CO2 boost air flow* while CO2 is above *setpoint + hysteresis*.
  It is one step, not proportional: with a full house, CO2 can stay at 900-1000 ppm all night with the boost on. The CO2 escalation blueprint adds a stronger step.
- **Frost protection.** Below about −5 °C intake the controller cycles the supply fan down (for example ~80 % → ~29 %) with the preheater on every few minutes,
  so actual supply is about half the preset and the house runs at underpressure. The air flow deficit sensor may turn on in long frosts.
- **Controller schedule.** While it is on it owns the main mode: a change from outside lasts until its next switch.
- **Controller clock.** It has no DST and on some units it drifts or gets reset, so scheduled switches happen at the wrong time.
  The *Clock offset* sensor shows by how much. Enable the daily clock sync or call `plum_ecovent.sync_clock`;
  if a repair issue says the sync had no effect, set the time on the controller panel.
- **Humidity on CO2 setups.** When the air quality input is a 0-10 V CO2 sensor, the controller's "humidity" is a rescaled copy of CO2; this integration does not expose it then.

### Preheater runtime

Not built in; a `history_stats` sensor does it:

```yaml
sensor:
  - platform: history_stats
    name: Preheater runtime today
    entity_id: binary_sensor.ecovent_preheater
    state: "on"
    type: time
    start: "{{ today_at() }}"
    end: "{{ now() }}"
```

### Prometheus

Enum sensors (main mode, temporary mode, heat exchanger control) have text states. For a numeric series, map them with a template sensor:

```yaml
template:
  - sensor:
      - name: Recuperator main mode code
        state: >-
          {{ {'off': 0, 'pause': 1, 'mode_1': 2, 'mode_2': 3, 'mode_3': 4, 'mode_4': 5}
             .get(states('sensor.ecovent_main_mode')) }}
```

## Troubleshooting

- **Cannot connect:** open `http://<host>/econet/regParams` in a browser with the same credentials; it should return JSON.
- **Entities unavailable:** the module stopped answering; the log has one warning per outage and one when it recovers.
- **A write "did not stick":** a repair issue names the parameter. Check the panel: the controller may refuse a change in its current state.
- **Diagnostics:** *Device → Download diagnostics* dumps the parsed parameters with host, credentials, identifiers, serials and network fields redacted.

## Development

```bash
uv sync --group dev
uv run pytest                 # API client, integration, blueprints, translations
uv run ruff check . && uv run mypy
cd card && npm ci && npm run check   # typecheck, unit tests, build into custom_components/plum_ecovent/www
```

For manual testing, `python3 dev/e2e.py up` starts a local Home Assistant in Docker with this integration against a fake ecoNET300 module;
see [`dev/README.md`](dev/README.md).
`card/preview/` renders the built card with a mock Home Assistant: run `python3 -m http.server` in the repository root and open `/card/preview/`.

Test fixtures are real controller dumps scrubbed by `tests/scrub_fixtures.py`, which replaces identifiers, serials and network fields
and fails if anything that looks private remains. Never commit raw dumps.

## License

[MIT](LICENSE)
