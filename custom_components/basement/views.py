"""HTTP endpoints: agent API for the panel, ingress for app interfaces, login check for apps."""

import asyncio
from dataclasses import dataclass
import logging
import re
import secrets
import time

import aiohttp
from aiohttp import hdrs, web
from homeassistant.auth.models import User
from homeassistant.auth.providers import homeassistant as auth_ha
from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from multidict import CIMultiDict

from .client import BasementConnectionError, BasementError
from .const import CONF_USER_ID, DOMAIN, INGRESS_COOKIE, INGRESS_PATH
from .coordinator import BasementCoordinator

_LOGGER = logging.getLogger(__name__)
SESSION_SECONDS = 15 * 60
MAX_MESSAGE = 16 * 1024 * 1024
RE_PATH = re.compile(r"^(?:[\w.-]+/)*[\w.-]+$")
HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding",
    "upgrade", "host", "content-length", "sec-websocket-key", "sec-websocket-version", "sec-websocket-extensions",
    "sec-websocket-protocol", "sec-websocket-accept",
}
# Never let a browser set these, and never hand Home Assistant credentials to an app.
DROP = HOP_BY_HOP | {
    "authorization", "x-basement-authorization", "x-ingress-path", "x-remote-user-id", "x-remote-user-name",
    "x-remote-user-display-name", "x-hass-source", "x-supervisor-token", "x-hassio-key",
}


@dataclass
class IngressSession:
    """Access of one browser to one app."""

    token: str
    user: User
    expires: float


def _coordinator(hass: HomeAssistant) -> BasementCoordinator:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        return entry.runtime_data
    raise web.HTTPServiceUnavailable(text="Basement OS is not connected")


@callback
def async_register_views(hass: HomeAssistant) -> None:
    """Register the endpoints once."""
    if DOMAIN in hass.data:
        return
    sessions: dict[str, IngressSession] = {}
    hass.data[DOMAIN] = sessions
    client = async_create_clientsession(hass, auto_decompress=False, cookie_jar=aiohttp.DummyCookieJar())
    hass.http.register_view(AgentView())
    hass.http.register_view(AuthView())
    hass.http.register_view(IngressSessionView(sessions))
    # Not a view of Home Assistant: those add their own answers to OPTIONS requests, which belong to the app.
    hass.http.app.router.add_route("*", INGRESS_PATH + "/{token}/{path:.*}", IngressView(sessions, client).handle)


class AgentView(HomeAssistantView):
    """Pass requests of the panel on to the agent. Administrators only."""

    url = "/api/basement/agent/{path:.*}"
    name = "api:basement:agent"

    async def _handle(self, request: web.Request, path: str) -> web.StreamResponse:
        if not request[KEY_HASS_USER].is_admin:
            raise web.HTTPForbidden
        if not RE_PATH.match(path) or ".." in path or path in ("homeassistant", "unpair"):
            raise web.HTTPBadRequest
        client = _coordinator(request.app[KEY_HASS]).client
        body = await request.read() if request.can_read_body else None
        try:
            async with client.session.request(
                request.method, f"{client.url}/api/{path}", params=request.query, data=body,
                headers=client.headers | ({"Content-Type": "application/json"} if body else {}),
                timeout=aiohttp.ClientTimeout(total=None, sock_read=120),
            ) as upstream:
                headers = {k: v for k, v in upstream.headers.items() if k in ("Content-Type", "Cache-Control")}
                response = web.StreamResponse(status=502 if upstream.status == 401 else upstream.status, headers=headers)
                await response.prepare(request)
                async for chunk in upstream.content.iter_any():
                    await response.write(chunk)
                await response.write_eof()
                return response
        except aiohttp.ClientConnectionError as err:
            raise web.HTTPBadGateway(text="The Basement host does not answer") from err

    get = post = delete = _handle


class AuthView(HomeAssistantView):
    """Check a login for an app on the host. Only the agent may ask."""

    url = "/api/basement/auth"
    name = "api:basement:auth"

    async def post(self, request: web.Request) -> web.Response:
        """Validate a user name and password."""
        hass = request.app[KEY_HASS]
        owners = {entry.data.get(CONF_USER_ID) for entry in hass.config_entries.async_entries(DOMAIN)}
        if request[KEY_HASS_USER].id not in owners:
            raise web.HTTPForbidden
        data = await request.json()
        provider = auth_ha.async_get_provider(hass)
        try:
            await provider.async_validate_login(str(data["username"]), str(data["password"]))
        except auth_ha.InvalidAuth:
            return self.json({"valid": False})
        credentials = await provider.async_get_or_create_credentials({"username": str(data["username"])})
        user = await hass.auth.async_get_user_by_credentials(credentials)
        return self.json({"valid": bool(user and user.is_active)})


class IngressSessionView(HomeAssistantView):
    """Open the web interface of an app for a signed-in user."""

    url = "/api/basement/ingress/{slug}"
    name = "api:basement:ingress_session"

    def __init__(self, sessions: dict[str, IngressSession]) -> None:
        """Initialize the view."""
        self._sessions = sessions

    async def post(self, request: web.Request, slug: str) -> web.Response:
        """Create or extend a session. The cookie goes out with the answer, scripts cannot read it."""
        user: User = request[KEY_HASS_USER]
        coordinator = _coordinator(request.app[KEY_HASS])
        app = coordinator.app(slug)
        if not app or not app["ingress"]:
            raise web.HTTPNotFound
        if app["panel_admin"] and not user.is_admin:
            raise web.HTTPForbidden
        try:
            details = await coordinator.client.request("GET", f"/api/apps/{slug}")
        except BasementConnectionError as err:
            raise web.HTTPBadGateway from err
        except BasementError as err:
            raise web.HTTPBadRequest(text=str(err)) from err
        token, now = details["ingress_token"], time.monotonic()
        for key in [key for key, session in self._sessions.items() if session.expires < now]:
            del self._sessions[key]
        # Every app has its own cookie, so several can be open at the same time.
        name = f"{INGRESS_COOKIE}_{slug.replace('-', '_')}"
        key = request.cookies.get(name, "")
        session = self._sessions.get(key)
        if not session or session.user.id != user.id or session.token != token:
            key = secrets.token_urlsafe(32)
        self._sessions[key] = IngressSession(token, user, now + SESSION_SECONDS)
        response = self.json({"url": f"{INGRESS_PATH}/{token}/{details['ingress_entry']}", "state": app["state"]})
        secure = request.secure or request.headers.get("X-Forwarded-Proto") == "https"
        response.set_cookie(name, key, path=f"{INGRESS_PATH}/{token}/", httponly=True, samesite="Strict", secure=secure)
        return response


class IngressView:
    """Web interface of an app below the address of Home Assistant.

    An iframe cannot send a token, so the session cookie takes its place.
    """

    def __init__(self, sessions: dict[str, IngressSession], client: aiohttp.ClientSession) -> None:
        """Initialize the view."""
        self._sessions = sessions
        self._client = client

    def _session(self, request: web.Request, token: str) -> IngressSession:
        now = time.monotonic()
        for name, value in request.cookies.items():
            session = self._sessions.get(value) if name.startswith(INGRESS_COOKIE) else None
            if session and session.token == token and session.expires > now and session.user.is_active:
                session.expires = now + SESSION_SECONDS
                return session
        raise web.HTTPUnauthorized

    def _headers(self, request: web.Request, token: str, user: User, agent: dict[str, str]) -> CIMultiDict[str]:
        headers = CIMultiDict[str]()
        for name, value in request.headers.items():
            if name.lower() == "cookie":
                value = "; ".join(c for c in value.split("; ") if not c.startswith(INGRESS_COOKIE))
                if not value:
                    continue
            if name.lower() not in DROP:
                headers.add(name, value)
        headers.update(agent)
        headers["X-Ingress-Path"] = f"{INGRESS_PATH}/{token}"
        headers["X-Remote-User-Id"] = user.id
        if user.name:
            headers["X-Remote-User-Display-Name"] = user.name.encode("ascii", "replace").decode()
        headers.setdefault("X-Forwarded-Host", request.host)
        headers.setdefault("X-Forwarded-Proto", request.scheme)
        if request.remote:
            earlier = request.headers.get("X-Forwarded-For")
            headers["X-Forwarded-For"] = f"{earlier}, {request.remote}" if earlier else request.remote
        return headers

    async def handle(self, request: web.Request) -> web.StreamResponse:
        """Pass a request on to the app."""
        token = request.match_info["token"]
        session = self._session(request, token)
        agent = _coordinator(request.app[KEY_HASS]).client
        raw = request.rel_url.raw_path.removeprefix(f"{INGRESS_PATH}/{token}/")
        url = f"{agent.url}/ingress/{token}/{raw}"
        if request.query_string:
            url += f"?{request.query_string}"
        headers = self._headers(request, token, session.user, agent.headers)
        if request.headers.get(hdrs.UPGRADE, "").lower() == "websocket":
            return await self._websocket(request, url, headers)
        try:
            async with self._client.request(
                request.method, url, headers=headers, data=request.content if request.can_read_body else None,
                allow_redirects=False, timeout=aiohttp.ClientTimeout(total=None),
                skip_auto_headers={hdrs.CONTENT_TYPE, hdrs.USER_AGENT},
            ) as upstream:
                response = web.StreamResponse(status=upstream.status, reason=upstream.reason)
                for name, value in upstream.headers.items():
                    if name.lower() not in HOP_BY_HOP:
                        response.headers.add(name, value)
                if (length := upstream.headers.get(hdrs.CONTENT_LENGTH)) is not None:
                    response.headers[hdrs.CONTENT_LENGTH] = length
                await response.prepare(request)
                if request.method != hdrs.METH_HEAD:
                    async for chunk in upstream.content.iter_any():
                        await response.write(chunk)
                await response.write_eof()
                return response
        except aiohttp.ClientConnectionError as err:
            raise web.HTTPBadGateway(text="The Basement host does not answer") from err

    async def _websocket(self, request: web.Request, url: str, headers: CIMultiDict[str]) -> web.WebSocketResponse:
        protocols = [p.strip() for p in request.headers.get(hdrs.SEC_WEBSOCKET_PROTOCOL, "").split(",") if p.strip()]
        try:
            upstream = await self._client.ws_connect(url, headers=headers, protocols=protocols, max_msg_size=MAX_MESSAGE)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise web.HTTPBadGateway from err
        server = web.WebSocketResponse(
            protocols=[upstream.protocol] if upstream.protocol else [], max_msg_size=MAX_MESSAGE
        )
        await server.prepare(request)
        tasks = [asyncio.create_task(_pipe(server, upstream)), asyncio.create_task(_pipe(upstream, server))]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await upstream.close()
            await server.close()
        return server


async def _pipe(source, target) -> None:
    async for message in source:
        if message.type is aiohttp.WSMsgType.TEXT:
            await target.send_str(message.data)
        elif message.type is aiohttp.WSMsgType.BINARY:
            await target.send_bytes(message.data)
        else:
            break
