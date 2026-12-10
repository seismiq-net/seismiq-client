"""Log in to the HTTP API of a sensor on the local network.

Sensors protect their API with a password, the sensor UID until it is changed in
the sensor web interface. A login returns a bearer token that is valid for 30 days
or until the password changes.

Sensors serve their API through HTTPS with a self-signed certificate. It is the
same on every sensor, so certificate verification is off by default.

Firmware from before sensor authentication has no login and an open API. The
client then goes on without a token.
"""

from __future__ import annotations

import logging
import ssl
import warnings
from contextlib import contextmanager
from typing import Iterator, Union
from urllib.parse import urlsplit

import aiohttp
import requests
from urllib3.exceptions import InsecureRequestWarning

from seismiq_client.errors import WrongAuthenticationError

logger = logging.getLogger(__name__)

# `verify` argument of requests: on/off or the path of a CA bundle.
Verify = Union[bool, str]

TIMEOUT = 10.0  # seconds

_WARNED_UNENCRYPTED: set[str] = set()

# Answers to a login on firmware without one: its nginx serves the web UI for
# unknown paths and refuses the POST, ringnes on port 5533 has no such route.
NO_LOGIN_STATUS = (404, 405)


def sensor_base_url(sensor_url: str) -> str:
    """Base URL of a sensor, `https://` unless a scheme is given."""
    if "://" not in sensor_url:
        sensor_url = f"https://{sensor_url}"
    if urlsplit(sensor_url).scheme == "http" and sensor_url not in _WARNED_UNENCRYPTED:
        _WARNED_UNENCRYPTED.add(sensor_url)
        logger.warning(
            "Connecting to %s without TLS, the password is sent unencrypted.",
            sensor_url,
        )
    return sensor_url.rstrip("/")


def websocket_url(base_url: str) -> str:
    """URL of the sensor websocket."""
    scheme, _, rest = base_url.partition("://")
    return f"{'wss' if scheme == 'https' else 'ws'}://{rest}/ws"


def aiohttp_ssl(verify: Verify) -> Union[bool, None, ssl.SSLContext]:
    """Translate `verify` for aiohttp, which takes a CA bundle through an SSLContext."""
    if verify is False:
        return False
    if verify is True:
        return None
    return ssl.create_default_context(cafile=verify)


def auth_headers(token: str) -> dict[str, str]:
    """Headers to authenticate a request with a token, none without a token."""
    return {"Authorization": f"Bearer {token}"} if token else {}


def _no_login(base_url: str) -> str:
    logger.info("Sensor %s has no login, its firmware predates it.", base_url)
    return ""


@contextmanager
def _quiet_unverified(verify: Verify) -> Iterator[None]:
    # Verification is off on purpose (see module docstring), do not warn each call.
    with warnings.catch_warnings():
        if verify is False:
            warnings.simplefilter("ignore", InsecureRequestWarning)
        yield


def get(url: str, verify: Verify, **kwargs) -> requests.Response:
    """`requests.get` with the sensor's TLS settings."""
    with _quiet_unverified(verify):
        return requests.get(url, verify=verify, timeout=TIMEOUT, **kwargs)


def login(base_url: str, password: str, verify: Verify = False) -> str:
    """Log in to a sensor and return the bearer token, "" if it has no login.

    Raises:
        WrongAuthenticationError: The password is wrong.
    """
    with _quiet_unverified(verify):
        response = requests.post(
            f"{base_url}/auth/login",
            json={"password": password},
            verify=verify,
            timeout=TIMEOUT,
        )
    if response.status_code == 401:
        raise WrongAuthenticationError(f"Wrong password for sensor {base_url}")
    if response.status_code in NO_LOGIN_STATUS:
        return _no_login(base_url)
    response.raise_for_status()
    return response.json()["token"]


async def async_login(
    session: aiohttp.ClientSession, base_url: str, password: str, verify: Verify
) -> str:
    """Log in to a sensor and return the bearer token, see `login`."""
    async with session.post(
        f"{base_url}/auth/login",
        json={"password": password},
        ssl=aiohttp_ssl(verify),
        timeout=aiohttp.ClientTimeout(total=TIMEOUT),
    ) as response:
        if response.status == 401:
            raise WrongAuthenticationError(f"Wrong password for sensor {base_url}")
        if response.status in NO_LOGIN_STATUS:
            return _no_login(base_url)
        response.raise_for_status()
        return (await response.json())["token"]
