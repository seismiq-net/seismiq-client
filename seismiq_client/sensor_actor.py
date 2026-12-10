import asyncio
import logging
from ipaddress import IPv4Address
from typing import Any, Optional

import aiohttp
from aiohttp import ClientSession

from seismiq_client import local_auth

logger = logging.getLogger(__name__)


class SensorActor:
    def __init__(
        self,
        ip_address: IPv4Address,
        password: Optional[str] = None,
        verify: local_auth.Verify = False,
    ) -> None:
        """A SensorActor interfaces a sensor on the local network.

        Args:
            ip_address: Address of the sensor.
            password: Sensor password, needed for `get_state`.
            verify: TLS certificate verification, see `LocalSensor.connect`.
        """
        self.ip_address = ip_address
        self.base_url = local_auth.sensor_base_url(str(ip_address))
        self.password = password
        self.verify = verify

    async def ping(self) -> None:
        """Check that the sensor API answers.

        Raises:
            ConnectionError: Something else than a sensor answered.
        """
        async with ClientSession() as session:
            # Without a token the sensor answers 401 with a Bearer challenge.
            async with session.get(
                f"{self.base_url}/state", ssl=local_auth.aiohttp_ssl(self.verify)
            ) as response:
                challenge = response.headers.get("WWW-Authenticate", "")
                if response.status == 401 and challenge.startswith("Bearer"):
                    return
                # Firmware without a login serves its state to anyone.
                if response.status == 200 and "uid" in await response.json():
                    return
                raise ConnectionError(f"{self.base_url} is not a sensor")

    async def get_state(self) -> Any:
        """Log in and retrieve the sensor state.

        Raises:
            WrongAuthenticationError: The password is missing or wrong.
        """
        async with ClientSession() as session:
            token = await local_auth.async_login(
                session, self.base_url, self.password or "", self.verify
            )
            async with session.get(
                f"{self.base_url}/state",
                headers=local_auth.auth_headers(token),
                ssl=local_auth.aiohttp_ssl(self.verify),
            ) as response:
                response.raise_for_status()
                return await response.json()

    async def is_alive(self) -> bool:
        """Check if sensor is alive.

        Returns:
            bool: Alive state.
        """
        try:
            await asyncio.wait_for(self.ping(), timeout=1.0)
            return True
        except aiohttp.client_exceptions.ClientConnectorError as e:
            logger.debug(e)
        except TimeoutError as e:
            logger.info(e)
            return False
        except Exception as e:
            logger.debug(e)
            return False
