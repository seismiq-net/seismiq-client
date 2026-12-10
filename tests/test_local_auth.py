"""Local sensor authentication tests."""

from seismiq_client import LocalSensor
from seismiq_client.local_auth import sensor_base_url, websocket_url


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
