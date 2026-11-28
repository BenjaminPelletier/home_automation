# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6,<7", "tzdata"]
# ///

"""Export recorded Home Assistant entity states to CSV."""

from datetime import UTC
from pathlib import Path
import sys

from lib import HomeAssistantError
from lib.cli import home_parser
from lib.client import HomeAssistantClient
from lib.sensors import history_window, read_history, sensor_ids, write_history_csv


def main() -> None:
    parser = home_parser("Export recorded Home Assistant entity states to CSV. Defaults to all retained history.")
    parser.add_argument("entities", nargs="+", metavar="ENTITY_ID", help="Space- or comma-separated entity IDs.")
    parser.add_argument("--start", help="ISO date or timestamp with offset. Defaults to the earliest retained history.")
    parser.add_argument("--end", help="ISO date or timestamp with offset. Defaults to now.")
    parser.add_argument(
        "--duration", metavar="LENGTH",
        help="Elapsed time such as 30m, 2h, or 1d12h. Use with --start, --end, or by itself for the most recent period.",
    )
    parser.add_argument("--utc", action="store_true", help="Write CSV timestamps in UTC instead of the home's time zone.")
    parser.add_argument("--excel-dates", action="store_true", help="Write timestamps as Excel date/time serial numbers.")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output CSV path.")
    args = parser.parse_args()

    try:
        entities = sensor_ids(args.entities)
        start, end = history_window(args.start, args.end, args.duration)
        if args.output.resolve() == args.config.resolve():
            raise HomeAssistantError("The output path must differ from the config path.")
        client = HomeAssistantClient.connect(args.config, args.home)
        time_zone = UTC if args.utc else client.time_zone()
        rows = read_history(client, entities, start, end)
        write_history_csv(args.output, rows, time_zone, excel_dates=args.excel_dates)
    except (HomeAssistantError, OSError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    found = {row.entity_id for row in rows}
    missing = [entity for entity in entities if entity not in found]
    if missing:
        print(f"No recorded rows from {client.home!r} for: {', '.join(missing)}", file=sys.stderr)
    print(f"Wrote {len(rows)} rows from {client.home!r} to {args.output}")


if __name__ == "__main__":
    main()
