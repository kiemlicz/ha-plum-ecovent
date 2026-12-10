# Local test environment

A throwaway Home Assistant in Docker with this integration and its blueprints mounted from the repository,
talking to a fake ecoNET300 module that serves the scrubbed fixtures (`tests/fake_econet.py`).
Nothing here touches a real unit.

Requires Docker with Compose and any `python3` (the script uses only the standard library).

## Quick start

```bash
python3 dev/e2e.py up      # start, onboard, add the integration, run the checks, leave it running
```

Then open <http://127.0.0.1:8123> and log in as `dev` / `dev`.
The sidebar has a **Plum ecoVENT** dashboard (YAML mode) with the card, controls, problem sensors and blueprint helpers.

| Command | What it does |
|---|---|
| `python3 dev/e2e.py up` | Starts the stack (idempotent), creates the dev user on first start, adds the integration if missing, runs the checks |
| `python3 dev/e2e.py check` | Only the checks: entry loaded, entities available, card served and loaded, a main mode write reaching the module and back |
| `python3 dev/e2e.py logs` | Follows Home Assistant's log (`custom_components.plum_ecovent` at debug) |
| `python3 dev/e2e.py down` | Stops the stack and **deletes** its config volume: the next `up` starts from scratch |

Environment overrides: `HA_VERSION` (image tag, default `stable`), `HA_PORT` (8123), `ECONET_PORT` (18080), `TZ`.

## Setting it up yourself

To go through onboarding and the config flow by hand, as a new user would:

```bash
python3 dev/e2e.py down                     # fresh volume
docker compose -f dev/compose.yaml up -d    # only start the containers
```

1. Open <http://127.0.0.1:8123> and complete onboarding with any user.
   (`e2e.py up` / `check` log in as `dev` / `dev`, so after a manual onboarding use the UI instead of them, or create that user too.)
2. *Settings → Devices & services → Add integration → Plum ecoVENT (ecoNET300)*:
   host `econet:8080`, username `user`, password `secret` (the fake module's login, from the Home Assistant container's point of view).
3. Options (*Configure* on the integration) include the collapsed *Advanced* section with the request timeouts.
4. Blueprints are already in *Settings → Automations & scenes → Blueprints*.
   Helpers they need exist: `input_boolean.someone_home` (feeds `binary_sensor.presence`), `guests`, `absence_hold`, `absence_schedule`,
   `co2_party`, and `schedule.night`.
5. The card is in the card picker of any dashboard as *Plum ecoVENT*; it loads without adding a resource.

## Driving the fake module

The fake applies writes like the controller would.
In this environment it also drifts its values every 10 s so history looks like a running unit:
CO2 follows a one-hour cycle between roughly 450 and 1150 ppm, temperatures, actual flows and pressures wobble around the fixture values.
Home Assistant shows the drift at its own pace: live values every 30 s, CO2, flows and pressures every 120 s.

Values can also be set from the host. The drift pulls them back, so pause it first when a value has to stay put
(for example to trip the *CO2 sensor problem* "stuck" check, or to hold CO2 above a blueprint threshold):

```bash
curl -s http://127.0.0.1:18080/fake | jq .curr.REKWS1                     # current values
curl -s "http://127.0.0.1:18080/fake?info=152&value=1250"                 # CO2 1250 ppm (information param 152)
curl -s "http://127.0.0.1:18080/fake?name=REKcurIntTemp&value=-8.5"       # outdoor temperature
curl -s "http://127.0.0.1:18080/fake?info=62&value=3"                     # 3 days to filter change
curl -s "http://127.0.0.1:18080/fake?simulate=0"                          # pause the drift (simulate=1 resumes)
```

`name=` sets a named value (`regParams` `curr`, or an `editParams` setting); `info=` sets an information parameter; `value` is JSON.
Home Assistant picks changes up at the next poll (30 s live values, 120 s settings), or use *Reload* on the integration.
Restarting the `econet` container resets it to the fixtures. `e2e.py check` pauses the drift while it runs.

## Working on the code

The integration and blueprints are bind-mounted read-only, so edits in the repository are live after a restart:

```bash
docker compose -f dev/compose.yaml restart homeassistant
```

Card changes need `cd card && npm run build` first (it writes the bundle into `custom_components/plum_ecovent/www/`), then a browser refresh.

## Against the real unit

Not automated on purpose. Every write outside a deliberate test needs care, so add the real module by hand in the UI
(its IP and login instead of `econet:8080`) and turn **Allow control** off in the options right after, for read-only inspection.
Remove that entry before `e2e.py check`, which writes the main mode.
