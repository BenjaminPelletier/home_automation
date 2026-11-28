"""Read connection settings for named Home Assistant instances."""

from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from . import HomeAssistantError

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "secrets.yaml"


@dataclass(frozen=True)
class Home:
    url: str
    local_url: str | None
    token: str = field(repr=False)


def load_homes(path: Path) -> tuple[dict[str, Home], str | None]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise HomeAssistantError(
            f"Config file {path} is missing. Copy secrets.yaml.example and fill in your settings."
        ) from None
    except (OSError, UnicodeError, yaml.YAMLError):
        raise HomeAssistantError(f"Could not read valid YAML from {path}.") from None

    if not isinstance(data, dict) or not isinstance(data.get("homes"), dict) or not data["homes"]:
        raise HomeAssistantError(f"{path} must contain a nonempty 'homes' mapping.")

    homes = {}
    for name, settings in data["homes"].items():
        if not isinstance(name, str) or not name.strip() or not isinstance(settings, dict):
            raise HomeAssistantError("Each home must have a name and a settings mapping.")
        token = settings.get("token")
        if not isinstance(token, str) or not token.strip() or any(c.isspace() for c in token):
            raise HomeAssistantError(f"Home {name!r} needs a long-lived access token.")
        url = _read_url(settings.get("url"), name, "url")
        local_url = settings.get("local_url")
        if local_url is not None:
            local_url = _read_url(local_url, name, "local_url")
        homes[name] = Home(url, local_url, token)

    default_home = data.get("default_home")
    if default_home is not None and (not isinstance(default_home, str) or default_home not in homes):
        raise HomeAssistantError("'default_home' must match a configured home name.")
    return homes, default_home


def _read_url(value: object, home: str, key: str) -> str:
    if isinstance(value, str) and not any(c.isspace() for c in value):
        try:
            url = urlsplit(value)
            if (
                url.scheme in ("http", "https")
                and url.hostname
                and url.username is None
                and url.path in ("", "/")
                and not url.query
                and not url.fragment
                and (url.port is None or url.port > 0)
            ):
                return f"{url.scheme}://{url.netloc}"
        except ValueError:
            pass
    raise HomeAssistantError(f"Home {home!r} needs a valid HTTP(S) base address for {key!r}.")
