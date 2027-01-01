"""Client for the functions that Basement OS adds to the Supervisor API."""

import os
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession


class BasementError(Exception):
    """The host refused a request or cannot be reached."""


class NotBasementError(BasementError):
    """Home Assistant does not run on Basement OS."""


class BasementClient:
    """Talks to the host that runs this Home Assistant."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Take the access from the environment, like the integration of the Supervisor does."""
        self.session = async_get_clientsession(hass)
        self.host = os.environ.get("SUPERVISOR")
        self.headers = {"Authorization": f"Bearer {os.environ.get('SUPERVISOR_TOKEN', '')}"}

    @property
    def url(self) -> str:
        """Return the base address."""
        if not self.host:
            raise NotBasementError("Home Assistant does not run on Basement OS")
        return f"http://{self.host}/basement"

    async def request(self, method: str, path: str, data: dict | None = None) -> Any:
        """Send a request and return the content of the answer."""
        try:
            async with self.session.request(
                method, self.url + path, json=data, headers=self.headers, timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 404 and path == "/state":  # the original Supervisor
                    raise NotBasementError("Home Assistant does not run on Basement OS")
                result = await response.json()
                if result.get("result") != "ok":
                    raise BasementError(result.get("message") or f"HTTP {response.status}")
                return result["data"]
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise BasementError(str(err) or type(err).__name__) from err
