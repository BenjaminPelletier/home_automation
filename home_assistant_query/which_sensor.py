# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML>=6,<7"]
# ///

"""Find Home Assistant sensor IDs by entity ID or friendly name."""

import sys

from lib import HomeAssistantError
from lib.cli import home_parser
from lib.client import HomeAssistantClient
from lib.sensors import find_sensors


def main() -> None:
    parser = home_parser(__doc__)
    parser.add_argument("terms", nargs="*", help="Case-insensitive ID or name fragments. Omit to list all sensors.")
    args = parser.parse_args()

    try:
        client = HomeAssistantClient.connect(args.config, args.home)
        sensors = find_sensors(client, args.terms)
    except HomeAssistantError as error:
        parser.exit(1, f"{parser.prog}: {error}\n")

    print(f"Found {len(sensors)} matching sensors in {client.home!r}.", file=sys.stderr)
    for entity_id, name in sensors:
        print(f"{entity_id}\t{name}")


if __name__ == "__main__":
    main()
