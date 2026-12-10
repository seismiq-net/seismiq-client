"""Sensor on the local network."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from obspy import Stream, read
from pydantic import Extra, PrivateAttr

from seismiq_client import local_auth
from seismiq_client.client_websocket import WebsocketHandler
from seismiq_client.fdsnws import FDSNWSDataselectQuery
from seismiq_client.fdsnws import dataselect as fdsnws_dataselect
from seismiq_client.models.data_product_query import (
    DataProductQuery,
    EventRecordQueryResult,
    HVSpectraQueryResult,
    NoiseAutocorrelationQueryResult,
)
from seismiq_client.models.measurement import (
    MeasurementQuery,
    MeasurementQueryFull,
    MeasurementResult,
)
from seismiq_client.models.sensor_state import SensorState
from seismiq_client.types import StationDetailLevel

# A sensor on the local network only serves its own state and raw waveforms.
# Everything derived from them is computed by the backend.
_NO_MEASUREMENTS = (
    "Local sensors do not serve measurements. "
    "Use SQCloudClient to query them from the SeismiQ backend."
)
_NO_DATA_PRODUCTS = (
    "Local sensors do not serve data products. "
    "Use SQCloudClient to query them from the SeismiQ backend."
)
_NO_STATIONXML = (
    "Local sensors do not serve StationXML metadata. "
    "Use SQCloudClient to download it from the SeismiQ backend."
)


class LocalSensor(SensorState):
    """A base schema for other schemas to derive from."""

    # Declared so they stay out of `.dict()` and `.json()`.
    _url: str = PrivateAttr("")
    _password: str = PrivateAttr("")
    _token: str = PrivateAttr("")
    _verify: local_auth.Verify = PrivateAttr(False)

    @classmethod
    def connect(
        cls, sensor_url: str, password: str, verify: local_auth.Verify = False
    ) -> LocalSensor:
        """Log in to the sensor at `sensor_url` and get its state.

        Args:
            sensor_url: Host name or address of the sensor, e.g. "qssensor.local".
                Without a scheme the HTTPS interface of the sensor is used. Use
                "http://<host>:5533" only for a virtual sensor without HTTPS.
            password: The sensor password, the sensor UID unless it was changed.
                Firmware from before sensor authentication has no password, any
                value works there.
            verify: TLS certificate verification, as in `requests`. Off by default,
                sensors ship a self-signed certificate.

        Raises:
            WrongAuthenticationError: The password is wrong.
        """
        base_url = local_auth.sensor_base_url(sensor_url)
        token = local_auth.login(base_url, password, verify)
        response = local_auth.get(
            f"{base_url}/state", verify, headers=local_auth.auth_headers(token)
        )
        response.raise_for_status()
        sensor = LocalSensor.parse_raw(response.text)
        sensor._url = base_url
        sensor._password = password
        sensor._token = token
        sensor._verify = verify
        return sensor

    def _login(self) -> str:
        self._token = local_auth.login(self._url, self._password, self._verify)
        return self._token

    def _get_data_product(
        self,
        data_product_name: str,
        query: DataProductQuery,
    ) -> dict:
        """Request data products of the sensor.

        Raises:
            NotImplementedError: Local sensors do not serve data products.
        """
        raise NotImplementedError(_NO_DATA_PRODUCTS)

    def get_event_records(self, query: DataProductQuery) -> EventRecordQueryResult:
        """Get Event Records of the sensor.

        Args:
            query: The query parameters like time limit and time frame.

        Raises:
            NotImplementedError: Local sensors do not serve data products.
        """
        raise NotImplementedError(_NO_DATA_PRODUCTS)

    def get_hv_spectra(self, query: DataProductQuery) -> HVSpectraQueryResult:
        """Get HV Spectres of the sensor.

        Args:
            query: The query parameters like time limit and time frame.

        Raises:
            NotImplementedError: Local sensors do not serve data products.
        """
        raise NotImplementedError(_NO_DATA_PRODUCTS)

    def get_noise_autocorrelations(
        self, query: DataProductQuery
    ) -> NoiseAutocorrelationQueryResult:
        """Get the Event Records of the sensor.

        Args:
            query: The query parameters like time limit and time frame.

        Raises:
            NotImplementedError: Local sensors do not serve data products.
        """
        raise NotImplementedError(_NO_DATA_PRODUCTS)

    def _get_measurement(self, query: MeasurementQueryFull) -> MeasurementResult:
        """Request measurements of the sensor.

        Raises:
            NotImplementedError: Local sensors do not serve measurements.
        """
        raise NotImplementedError(_NO_MEASUREMENTS)

    def get_peak_horizontal_acceleration(
        self, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get the PGA measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Raises:
            NotImplementedError: Local sensors do not serve measurements.
        """
        raise NotImplementedError(_NO_MEASUREMENTS)

    def get_jma_intensity(self, query: MeasurementQuery) -> MeasurementResult:
        """Get the JMA Intensity measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Raises:
            NotImplementedError: Local sensors do not serve measurements.
        """
        raise NotImplementedError(_NO_MEASUREMENTS)

    def get_rms_amplitude(self, query: MeasurementQuery) -> MeasurementResult:
        """Get the RMS Amplitude measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Raises:
            NotImplementedError: Local sensors do not serve measurements.
        """
        raise NotImplementedError(_NO_MEASUREMENTS)

    def get_spectral_intensity(self, query: MeasurementQuery) -> MeasurementResult:
        """Get the Spectral Intensity measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Raises:
            NotImplementedError: Local sensors do not serve measurements.
        """
        raise NotImplementedError(_NO_MEASUREMENTS)

    def get_rms_offset(self, query: MeasurementQuery) -> MeasurementResult:
        """Get the RMS Offset measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Raises:
            NotImplementedError: Local sensors do not serve measurements.
        """
        raise NotImplementedError(_NO_MEASUREMENTS)

    def get_waveform_stream(self) -> WebsocketHandler:
        """Get a `WebsocketHandler` to serve waveform data."""
        return WebsocketHandler(
            self._url, token=self._token, login=self._login, verify=self._verify
        )

    def get_waveform_data(
        self,
        file: Path,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> Path:
        """Request FDSN data from sensors and save to buffer.

        Args:
            file (Path): Outfile to write MiniSEED to, if file can be a directory.
            start_time (datetime | None, optional): Start time, if `None` all
                available data is returned. Defaults to None.
            end_time (datetime | None, optional):  if `None` it defaults
                to the current time. Defaults to None. Defaults to None.

        Returns:
            Path: Written MiniSEED file.
        """
        logging.debug("requesting waveform data for sensor %s.", self.uid)

        if start_time and end_time and start_time > end_time:
            raise ValueError("start_time must be before end_time")

        end_time = end_time or datetime.now(tz=timezone.utc)
        params = FDSNWSDataselectQuery(starttime=start_time, endtime=end_time)

        if file.is_dir():
            filename = file / f"mseed-tmp-{uuid4()}"
        else:
            filename = file

        with filename.open("wb") as buffer:
            out_name = fdsnws_dataselect(
                uri=self._url,
                params=params,
                buffer=buffer,
                verify=self._verify,
            )

        if file.is_dir():
            return filename.rename(file / out_name.replace(":", ""))
        return file

    def get_waveforms_obspy(
        self,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> Stream:
        """Request FDSN data from sensors and return as an ObsPy stream.

        Args:
            start_time (datetime | None, optional): Start time, if `None` all
                available data is returned. Defaults to None.
            end_time (datetime | None, optional):  if `None` it defaults
                to the current time. Defaults to None. Defaults to None.

        Returns:
            Stream: The retrieved waveform data as obspy.stream.
        """
        logging.debug("requesting waveform data for sensor %s.", self.uid)
        if start_time and end_time and start_time > end_time:
            raise ValueError("start_time must be before end_time")

        end_time = end_time or datetime.now(tz=timezone.utc)
        params = FDSNWSDataselectQuery(starttime=start_time, endtime=end_time)

        buffer = BytesIO()
        fdsnws_dataselect(
            uri=self._url,
            params=params,
            buffer=buffer,
            verify=self._verify,
        )
        buffer.flush()
        buffer.seek(0)

        return read(buffer)

    def get_stationxml(
        self,
        start_time: datetime,
        end_time: datetime,
        minlatitude: float = -90,
        maxlatitude: float = 90,
        minlongitude: float = -180,
        maxlongitude: float = 180,
        level: StationDetailLevel = "station",
        location_to_store: Path | str = None,
    ) -> Path:
        """Request FDSN StationXML metadata of the sensor.

        Raises:
            NotImplementedError: Local sensors do not serve StationXML.
        """
        raise NotImplementedError(_NO_STATIONXML)

    class Config:  # noqa
        """Configuration subclass for pydantics BaseModel."""

        extra = Extra.allow
        underscore_attrs_are_private = True
