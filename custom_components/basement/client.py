"""HTTP client for the Basement agent."""

from typing import Any

import aiohttp


class BasementError(Exception):
    """The agent refused a request or cannot be reached."""


class BasementConnectionError(BasementError):
    """The agent cannot be reached."""


class BasementAuthError(BasementError):
    """The agent does not accept the token or pairing code."""


class BasementClient:
    """Talks to one agent."""

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int, token: str | None = None) -> None:
        """Initialize the client."""
        self.session = session
        self.host = host
        self.port = port
        self.token = token

    @property
    def url(self) -> str:
        """Return the base address."""
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"http://{host}:{self.port}"

    @property
    def headers(self) -> dict[str, str]:
        """Return the headers that authenticate a request."""
        return {"X-Basement-Authorization": f"Bearer {self.token}"} if self.token else {}

    async def request(self, method: str, path: str, data: dict | None = None, timeout: float = 30) -> Any:  # noqa: ASYNC109
        """Send a request and return the decoded answer."""
        try:
            async with self.session.request(
                method, self.url + path, json=data, headers=self.headers, timeout=aiohttp.ClientTimeout(total=timeout)
            ) as response:
                if response.content_type != "application/json":
                    raise BasementConnectionError("This is not a Basement agent")
                result = await response.json()
                if response.status in (401, 403, 429):
                    raise BasementAuthError(result.get("error", "unauthorized"))
                if response.status >= 400:
                    raise BasementError(result.get("error", f"HTTP {response.status}"))
                return result
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise BasementConnectionError(str(err) or type(err).__name__) from err
