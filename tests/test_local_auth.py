"""Local sensor authentication tests."""

import asyncio
import socket
import threading
from contextlib import contextmanager
from typing import Iterator

import pytest
from aiohttp import web

from seismiq_client import LocalSensor
from seismiq_client.client_websocket import WebsocketHandler
from seismiq_client.errors import WrongAuthenticationError
from seismiq_client.local_auth import sensor_base_url, websocket_url

PASSWORD = "sensor-password"
TOKEN = "4102444800.valid-token"
UID = "TESTUID1"


def fake_sensor() -> web.Application:
    """The sensor API as far as the client uses it, see `ringnes.http`."""

    def require_token(request: web.Request) -> None:
        bearer = request.headers.get("Authorization") == f"Bearer {TOKEN}"
        query = request.path == "/ws" and request.query.get("token") == TOKEN
        if not (bearer or query):
            raise web.HTTPUnauthorized(headers={"WWW-Authenticate": "Bearer"})

    async def login(request: web.Request) -> web.Response:
        if (await request.json()).get("password") != PASSWORD:
            raise web.HTTPUnauthorized(headers={"WWW-Authenticate": "Bearer"})
        return web.json_response({"token": TOKEN, "expires": 4102444800})

    async def state(request: web.Request) -> web.Response:
        require_token(request)
        return web.json_response({"uid": UID})

    async def websocket(request: web.Request) -> web.WebSocketResponse:
        require_token(request)
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        await ws.close()
        return ws

    app = web.Application()
    app.router.add_post("/auth/login", login)
    app.router.add_get("/state", state)
    app.router.add_get("/ws", websocket)
    return app


@contextmanager
def serve(app: web.Application) -> Iterator[str]:
    """Serve `app` from a thread, so that blocking `requests` calls can reach it."""
    loop = asyncio.new_event_loop()
    runner = web.AppRunner(app)
    loop.run_until_complete(runner.setup())
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    loop.run_until_complete(web.SockSite(runner, sock).start())
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{sock.getsockname()[1]}"
    finally:
        loop.call_soon_threadsafe(loop.stop)
        thread.join()
        loop.run_until_complete(runner.cleanup())
        loop.close()


@pytest.fixture()
def sensor_url() -> Iterator[str]:
    with serve(fake_sensor()) as url:
        yield url


def test_sensor_base_url() -> None:
    assert sensor_base_url("qssensor.local") == "https://qssensor.local"
    assert sensor_base_url("https://10.0.0.2/") == "https://10.0.0.2"
    assert sensor_base_url("http://localhost:5533") == "http://localhost:5533"


def test_websocket_url() -> None:
    assert websocket_url("https://qssensor.local") == "wss://qssensor.local/ws"
    assert websocket_url("http://localhost:5533") == "ws://localhost:5533/ws"


def test_credentials_not_serialized() -> None:
    sensor = LocalSensor()
    sensor._password = "secret-password"
    sensor._token = "secret-token"
    assert "secret" not in sensor.json()
    assert not any(key.startswith("_") for key in sensor.dict())


async def test_websocket_warning_hides_token(
    sensor_url: str, caplog: pytest.LogCaptureFixture
) -> None:
    def login() -> str:
        raise WrongAuthenticationError("password changed")

    handler = WebsocketHandler(sensor_url, token="1.stale-token", login=login)
    with pytest.raises(WrongAuthenticationError):
        async for _ in handler.start():
            pass
    assert "failed: 401" in caplog.text
    assert "stale-token" not in caplog.text
