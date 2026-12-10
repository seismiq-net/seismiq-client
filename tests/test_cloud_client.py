"""Tests for the SeismiQ client."""

import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import PosixPath

import pytest

from seismiq_client import CloudSensor, SQCloudClient
from seismiq_client.models.data_product_query import (
    DataProductQuery,
    PPSDSpectrumQueryResult,
)
from seismiq_client.models.measurement import (
    InfluxAggregator,
    MeasurementQuery,
    MeasurementResult,
)


@pytest.fixture
def client() -> SQCloudClient:
    email = os.environ.get("TEST_CLIENT_EMAIL")
    password = os.environ.get("TEST_CLIENT_PASSWORD")
    base_domain = os.environ.get("TEST_CLIENT_DOMAIN")
    if any([email is None, password is None, base_domain is None]):
        raise Exception(
            "TEST_CLIENT_EMAIL, TEST_CLIENT_PASSWORD, TEST_CLIENT_DOMAIN "
            "environment variables required."
        )

    """Get a set-up client."""
    client = SQCloudClient(
        email,
        password,
        base_domain,
    )
    yield client


@pytest.fixture
def sensor(client: SQCloudClient) -> CloudSensor:
    """Get the first available sensor."""
    sensor_uids = client.get_sensor_ids()

    if len(sensor_uids) == 0:
        raise Exception("No sensors associated with this user account!")

    logging.info(f"Test sensor: {sensor_uids[0]}")
    yield client.get_sensor(sensor_uids[0])


def test_sensor_first_seen(sensor: CloudSensor) -> None:
    """Test that the sensors 'first_seen' attribute is set."""
    assert isinstance(sensor.first_seen, datetime)


@pytest.mark.parametrize("aggregator", InfluxAggregator.__dict__["__args__"])
@pytest.mark.parametrize(
    "query_method",
    [
        "get_peak_ground_acceleration",
        "get_peak_horizontal_acceleration",
        "get_peak_ground_velocity",
        "get_jma_intensity",
        "get_rms_amplitude",
        "get_spectral_intensity",
    ],
)
def test_data_products(sensor: CloudSensor, aggregator: str, query_method: str) -> None:
    """Test all dataproduct endpoints with all available aggregators."""
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(minutes=2)

    query = MeasurementQuery(
        start_time=start_time,
        end_time=end_time,
        interval=timedelta(minutes=1),
        aggregator=aggregator,
    )
    method = getattr(sensor, query_method)
    result = method(query)
    assert isinstance(result, MeasurementResult)


def test_measurement_by_name(sensor: CloudSensor) -> None:
    """Test reading a measurement that has no method of its own."""
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(minutes=10)

    query = MeasurementQuery(start_time=start_time, end_time=end_time)
    result = sensor.get_measurement("gpsd_stats", "satellites_used", query)
    assert isinstance(result, MeasurementResult)
    assert result.query.measurement == "gpsd_stats"
    assert result.query.field == "satellites_used"


def test_ppsd_spectra(sensor: CloudSensor) -> None:
    """Test reading the PPSD data products."""
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=6)

    query = DataProductQuery(start_time=start_time, end_time=end_time, limit=3)
    result = sensor.get_ppsd_spectra(query)
    assert isinstance(result, PPSDSpectrumQueryResult)
    for spectrum in result.data_products:
        assert len(spectrum.periods) == len(spectrum.ppsd)


def test_waveforms(sensor: CloudSensor) -> None:
    """Test downloading raw waveforms."""
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(minutes=1)

    result = sensor.get_waveform_data(
        start_time=start_time,
        end_time=end_time,
    )
    assert isinstance(result, PosixPath)
