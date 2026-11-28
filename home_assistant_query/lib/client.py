"""Select a configured home and make authenticated REST requests."""

import json
from dataclasses import dataclass, field
from http import HTTPStatus
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import HomeAssistantError
from .config import load_homes


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# Use the configured endpoint directly and never forward a token on a redirect.
_opener = build_opener(ProxyHandler({}), _NoRedirects())


@dataclass(frozen=True)
class HomeAssistantClient:
    home: str
    url: str
    token: str = field(repr=False)

    @classmethod
    def connect(cls, config: Path, home: str | None) -> "HomeAssistantClient":
        homes, default_home = load_homes(config)
        choices = ", ".join(sorted(homes))
        if home is not None:
            if home not in homes:
                raise HomeAssistantError(f"Unknown home {home!r}. Use --home with one of {choices}.")
            settings = homes[home]
            url = settings.url
            if settings.local_url and settings.local_url != url and _local_api_responds(settings.local_url):
                url = settings.local_url
            return cls(home, url, settings.token)

        matches = []
        for name, settings in homes.items():
            if settings.local_url and _local_api_responds(settings.local_url):
                matches.append(cls(name, settings.local_url, settings.token))
        if len(matches) == 1:
            return matches[0]
        if matches:
            names = ", ".join(match.home for match in matches)
            raise HomeAssistantError(f"Multiple local homes responded ({names}). Specify --home.")

        home = default_home
        if home is None:
            if len(homes) > 1:
                raise HomeAssistantError(f"No local home responded. Use --home with one of {choices}.")
            home = next(iter(homes))
        settings = homes[home]
        return cls(home, settings.url, settings.token)

    def time_zone(self) -> ZoneInfo:
        config = self.get("/api/config")
        name = config.get("time_zone") if isinstance(config, dict) else None
        if isinstance(name, str):
            try:
                return ZoneInfo(name)
            except (ValueError, ZoneInfoNotFoundError):
                pass
        raise HomeAssistantError(f"Home {self.home!r} did not return a recognized time zone.")

    def get(self, path: str, params: dict[str, str] | None = None) -> object:
        query = f"?{urlencode(params)}" if params else ""
        request = Request(
            f"{self.url}{path}{query}",
            headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"},
        )
        try:
            with _opener.open(request, timeout=60) as response:
                return json.load(response)
        except HTTPError as error:
            error.close()
            detail = f"HTTP {error.code}"
            if error.code in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
                detail += ". Check the access token and account permissions"
            raise HomeAssistantError(f"Home {self.home!r} rejected {path} ({detail}).") from None
        except (URLError, OSError):
            raise HomeAssistantError(
                f"Could not reach Home Assistant for {self.home!r} at {self.url}."
            ) from None
        except (ValueError):
            raise HomeAssistantError(f"Home {self.home!r} returned invalid JSON for {path}.") from None


def _local_api_responds(url: str) -> bool:
    # An unauthenticated GET of Home Assistant's API root normally returns 401.
    try:
        with _opener.open(f"{url}/api/", timeout=2) as response:
            return json.loads(response.read(256)) == {"message": "API running."}
    except HTTPError as error:
        error.close()
        return error.code == HTTPStatus.UNAUTHORIZED
    except (URLError, OSError, ValueError):
        return False
