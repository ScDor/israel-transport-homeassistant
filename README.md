# Israeli Transportation for Home Assistant

This custom sensor reports minutes until the next bus.

## YAML configuration

Keep the existing directory and platform spelling, including the capital I.
For example, add this entry under `sensor` in `configuration.yaml`.

```yaml
sensor:
  - platform: Israeli_transport
    stations:
      - name: Bus stop
        station_id: 24068
        bus_lines: [40, 42]
        only_real_time: true
```

The sensor exposes `station_id`, `bus_lines`, `real_time_data` and `next_buses`
on successful updates. Each arrival includes its line, destination, real-time
flag and ETA in minutes. The integration sends the configured station and lines
to a third-party transport service.

## Development

Use mise 2026.12.7 as in CI. Review and trust this checkout before installing
the pinned tools. Python dependencies are locked in `uv.lock`.

```sh
mise trust
mise install
mise run install-hooks
mise run focus custom_components/Israeli_transport/sensor.py tests/test_transport.py
mise run test tests/test_transport.py
mise run check
```

Hook installation includes `mise run setup`, the locked uv sync with test
dependencies. Repeat setup after lockfile changes. Tests use the bundled
sample and mocks. They need no account, running Home Assistant or live API.

The hk pre-commit checks cover whitespace, file endings, conflict markers,
private keys, syntax, TOML ordering and Ruff lint and formatting. Run
`mise run focus` without paths to select staged files. Focus reads the working
copy and never fixes or stages changes. Use `mise run fix` to apply automatic
fixes across the checkout and review the diff before staging.

Pre-push and CI run `mise run check` across the repository. This adds lockfile
validation, ty, jscpd (zero Python clones) and pytest. GitHub Actions also
runs hassfest and HACS integration validation.

The ty baseline records six existing diagnostics for the HTTP timeout,
the sensor availability override, line argument types and three references
to the missing scheduled arrival field. New diagnostics fail the check.
Remove resolved entries when fixing those issues.
