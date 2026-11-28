# Home Assistant sensor queries

Use these tools to find Home Assistant sensor IDs and export recorded states to CSV. Run the examples from this directory with uv installed. Both scripts also work when called by path from elsewhere.

## Set up the homes

Copy `secrets.yaml.example` to `secrets.yaml` and fill in your Home Assistant addresses and tokens. On each Home Assistant instance, open your profile, go to **Security**, and create a **Long-lived access token**. Put each token under the corresponding name in the `homes` mapping. Use an account that can read the entities you need. Git ignores `secrets.yaml`. Leave tokens out of command arguments and chat. [Home Assistant authentication](https://www.home-assistant.io/docs/authentication/)

## Choose a home

Both commands accept `--home NAME` and use the selected home's `local_url` if it responds, otherwise its `url`. Without `--home`, the commands check the configured `local_url` addresses without tokens and use the one that responds. Use distinct LAN hostnames for the two homes, even if their private IP ranges overlap. If neither address responds, the command uses the optional `default_home` or the sole configured home. If both respond, or neither responds and there is no fallback, specify `--home`. Use HTTPS for remote URLs.

## Find sensor IDs

```sh
uv run which_sensor.py --home candice pool temperature
uv run which_sensor.py "front door"
```

Each term can match a fragment of the entity ID or friendly name, ignoring case. The command lists current `sensor.*` and `binary_sensor.*` entities, with the entity ID and friendly name separated by a tab. Run without terms to list all sensors.

## Export recorded states

```sh
uv run query_sensor.py --home candice sensor.pool_temperature sensor.pool_pressure -o /tmp/pool.csv
uv run query_sensor.py --home candice sensor.pool_temperature \
  --start 2026-11-25T08:00:00-08:00 --end 2026-11-25T18:00:00-08:00 -o /tmp/pool-day.csv
uv run query_sensor.py --home candice sensor.pool_temperature --duration 7d -o /tmp/pool-week.csv
uv run query_sensor.py --home candice sensor.pool_temperature --excel-dates -o /tmp/pool-excel.csv
```

Pass one or more full entity IDs, separated by spaces or commas. With no time flags, the command exports all retained state history. Use `--start` to begin at a specific time or `--end` to stop at a specific time. Use ISO timestamps with offsets for local times. A date such as `2026-11-25` means midnight UTC.

Use `--duration` with `--start` to count forward or with `--end` to count backward. On its own, `--duration` selects the most recent period. Use positive elapsed lengths such as `30m`, `2h`, or `1d12h`, with units `s`, `m`, `h`, `d`, and `w`. A day is 24 elapsed hours, including across daylight saving changes.

Supply an output path in an existing directory. A successful export replaces an existing CSV at that path.

The columns are `timestamp`, `entity_id`, `state`, and `unit_of_measurement` when recorded. By default, timestamps are ISO 8601 strings in the selected home's Home Assistant time zone, including the UTC offset in effect at each record. Use `--utc` to write them in UTC. Each row represents a recorded change, including attribute-only updates where Home Assistant returns them. The command asks Home Assistant to omit the carried-forward state at the start of the range. The CSV preserves state strings such as `unknown` and `unavailable`. A header-only CSV is valid. The command reports any IDs with no rows. Recorder retention, exclusions, account permissions, and a lack of changes can all affect which rows are available. [Home Assistant REST API history](https://contributors.home-assistant.io/core/internals/rest-api/#get-apihistoryperiodtimestamp)

Use `--excel-dates` to write numeric timestamps in Excel's standard 1900 date system. In Excel, format the `timestamp` column as `yyyy-mm-dd hh:mm:ss` to display the date and time. Excel serial values represent wall-clock time without a UTC offset. Combine `--excel-dates` with `--utc` if you need to distinguish repeated local times when daylight saving ends. [Excel date systems](https://support.microsoft.com/en-gb/excel/date-systems-in-excel) [Excel date and time formats](https://support.microsoft.com/en-us/excel/format-numbers-as-dates-or-times)
