"""Shared arguments for the Home Assistant scripts."""

import argparse
from pathlib import Path

from .config import DEFAULT_CONFIG


def home_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--home", help="Home name from the config. Defaults to local detection.")
    parser.add_argument(
        "--config", type=Path, default=DEFAULT_CONFIG,
        help="YAML config path. Defaults to secrets.yaml next to the scripts.",
    )
    return parser
