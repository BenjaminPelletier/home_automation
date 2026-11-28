# Home Assistant sensor queries

Read the [README](README.md) for setup, home selection, command examples, and CSV format. Use the local `secrets.yaml` through the commands and keep tokens out of command arguments and chat.

1. Use the home the user specifies for both lookup and export. Otherwise, check the home reported by the first command. If you run discovery before exporting, pass that reported name as `--home` to keep both commands on the same instance. Ask which home to use if automatic selection is ambiguous and the request gives no way to identify it.
2. If the user gives a partial name or ID, use `uv run which_sensor.py` to find the full entity ID. Use the displayed names and request context to select the sensor. Ask the user if several matches still fit.
3. Export with `uv run query_sensor.py` using the full IDs and the requested time window. With no time flags the command exports all retained history. Use `--duration` for requests such as the last 7 days. Include a UTC offset when passing local timestamps as bounds. The CSV uses the selected home's time zone by default. Preserve `unknown` and `unavailable` as state strings when analyzing results, and report any requested IDs with no recorded rows.
