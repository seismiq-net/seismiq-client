"""Local sensor authentication tests."""

import asyncio
import socket
import threading
from contextlib import contextmanager
from typing import Iterator

import aiohttp
import pytest
from aiohttp import web

from seismiq_client import LocalSensor
from seismiq_client.client_websocket import WebsocketHandler
from seismiq_client.errors import WrongAuthenticationError
from seismiq_client.local_auth import sensor_base_url, websocket_url
from seismiq_client.sensor_actor import SensorActor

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


@pytest.fixture(params=[404, 405], ids=["ringnes", "nginx"])
def sensor_without_login_url(request: pytest.FixtureRequest) -> Iterator[str]:
    """Firmware from before sensor authentication: no login, open API."""

    async def state(_: web.Request) -> web.Response:
        return web.json_response({"uid": UID})

    async def websocket(request: web.Request) -> web.WebSocketResponse:
        if "token" in request.query:
            raise web.HTTPBadRequest(text="unexpected token")
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        await ws.close()
        return ws

    app = web.Application()
    app.router.add_get("/state", state)
    app.router.add_get("/ws", websocket)
    if request.param == 405:
        # nginx serves the web UI for unknown paths and refuses a POST.
        app.router.add_get("/auth/login", state)
    with serve(app) as url:
        yield url


@pytest.fixture()
def not_a_sensor_url() -> Iterator[str]:
    async def page(_: web.Request) -> web.Response:
        return web.Response(text="<html></html>", content_type="text/html")

    app = web.Application()
    app.router.add_get("/state", page)
    with serve(app) as url:
        yield url


def test_connect(sensor_url: str) -> None:
    sensor = LocalSensor.connect(sensor_url, password=PASSWORD)
    assert sensor.uid == UID
    assert sensor._token == TOKEN


def test_connect_wrong_password(sensor_url: str) -> None:
    with pytest.raises(WrongAuthenticationError):
        LocalSensor.connect(sensor_url, password="wrong")


def test_connect_without_login(sensor_without_login_url: str) -> None:
    sensor = LocalSensor.connect(sensor_without_login_url, password="any")
    assert sensor.uid == UID
    assert sensor._token == ""


async def test_stream_without_login(sensor_without_login_url: str) -> None:
    handler = WebsocketHandler(sensor_without_login_url)
    async with aiohttp.ClientSession() as session:
        # The fake refuses a token and closes right after the handshake.
        async for _ in handler.create_websocket(session):
            pass


async def test_actor(sensor_url: str) -> None:
    assert await SensorActor(sensor_url).is_alive()
    state = await SensorActor(sensor_url, password=PASSWORD).get_state()
    assert state["uid"] == UID
    with pytest.raises(WrongAuthenticationError):
        await SensorActor(sensor_url, password="wrong").get_state()


async def test_actor_without_login(sensor_without_login_url: str) -> None:
    assert await SensorActor(sensor_without_login_url).is_alive()
    state = await SensorActor(sensor_without_login_url).get_state()
    assert state["uid"] == UID


async def test_actor_not_a_sensor(not_a_sensor_url: str) -> None:
    assert not await SensorActor(not_a_sensor_url).is_alive()
