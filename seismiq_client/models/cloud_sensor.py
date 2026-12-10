"""Module containing the sensor model."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, get_args

import requests
from pydantic import Extra, ValidationError

from seismiq_client.errors import CorruptedDataError, NoDataError
from seismiq_client.fdsnws import NoData
from seismiq_client.models.data_product_query import (
    DataProductQuery,
    EventRecordQueryResult,
    HVSpectraQueryResult,
    NoiseAutocorrelationQueryResult,
    PPSDSpectrumQueryResult,
)
from seismiq_client.models.measurement import (
    MeasurementQuery,
    MeasurementQueryFull,
    MeasurementResult,
)
from seismiq_client.models.permission import Permission
from seismiq_client.models.sensor_state import SensorState
from seismiq_client.models.warnings import SensorWarnings
from seismiq_client.types import StationDetailLevel
from seismiq_client.util import assure_output_path, handle_response

if TYPE_CHECKING:
    from seismiq_client import SQCloudClient


class CloudSensor(SensorState):
    """A base schema for other schemas to derive from."""

    _client: SQCloudClient
    _api_base_url: str
    _fdsn_base_url: str

    first_seen: datetime
    last_updated: datetime
    permission: Permission
    warnings: SensorWarnings
    max_data_product_count: int

    def __init__(
        self: CloudSensor,
        api_base_url: str,
        fdsn_base_url: str,
        client: SQCloudClient,
        **data: dict,
    ) -> None:
        """Create an instance of the class."""
        super().__init__(**data)
        self._client = client
        self._api_base_url = api_base_url
        self._fdsn_base_url = fdsn_base_url

    @property
    def _headers(self: CloudSensor) -> dict:
        """The authorization headers, renewing the session token if needed."""
        return self._client._get_authorization_headers()

    def _get_data_product(
        self: CloudSensor,
        data_product_name: str,
        query: DataProductQuery,
    ) -> dict:
        """Request data products of the sensor."""
        logging.debug(
            "SQCloudClient requesting data product %s for sensor %s.",
            data_product_name,
            self.uid,
        )
        response = requests.post(
            url=f"{self._api_base_url}/sensors/{self.uid}/data_products/{data_product_name}",
            headers=self._headers,
            params=query.dict(),
            data=[],
        )
        response_data = handle_response(response)
        return response_data

    def get_event_records(
        self: CloudSensor, query: DataProductQuery
    ) -> EventRecordQueryResult:
        """Get Event Records of the sensor.

        Args:
            query: The query parameters like time limit and time frame.

        Returns:
            EventRecordQueryResult: The queried data products.
        """
        result = self._get_data_product("EventRecord", query)

        try:
            result = EventRecordQueryResult.parse_obj(result)
        except ValidationError as e:
            raise CorruptedDataError() from e
        return result

    def get_hv_spectra(
        self: CloudSensor, query: DataProductQuery
    ) -> HVSpectraQueryResult:
        """Get HV Spectres of the sensor.

        Args:
            query: The query parameters like time limit and time frame.

        Returns:
            HVSpectraQueryResult: The queried data products.
        """
        result = self._get_data_product("HVSpectra", query)

        try:
            result = HVSpectraQueryResult.parse_obj(result)
        except ValidationError as e:
            raise CorruptedDataError() from e
        return result

    def get_noise_autocorrelations(
        self: CloudSensor, query: DataProductQuery
    ) -> NoiseAutocorrelationQueryResult:
        """Get the noise autocorrelations of the sensor.

        Args:
            query: The query parameters like time limit and time frame.

        Returns:
            NoiseAutocorrelationQueryResult: The queried data products.
        """
        result = self._get_data_product("NoiseAutocorrelation", query)

        try:
            result = NoiseAutocorrelationQueryResult.parse_obj(result)
        except ValidationError as e:
            raise CorruptedDataError() from e
        return result

    def get_ppsd_spectra(
        self: CloudSensor, query: DataProductQuery
    ) -> PPSDSpectrumQueryResult:
        """Get the power spectral densities (PPSD) of the sensor.

        Each data product is the spectrum of one channel, in dB relative to
        1 (m/s²)²/Hz, stacked over `stacked_windows` windows of
        `ppsd_length_seconds` each.

        Args:
            query: The query parameters like time limit and time frame.

        Returns:
            PPSDSpectrumQueryResult: The queried data products.
        """
        result = self._get_data_product("PPSDSpectrum", query)

        try:
            result = PPSDSpectrumQueryResult.parse_obj(result)
        except ValidationError as e:
            raise CorruptedDataError() from e
        return result

    def _get_measurement(
        self: CloudSensor, query: MeasurementQueryFull
    ) -> MeasurementResult:
        """Request measurements of the sensor."""
        logging.debug("SQCloudClient requesting measurement for sensor %s.", self.uid)
        response = requests.post(
            url=f"{self._api_base_url}/sensors/{self.uid}/measurements",
            headers=self._headers,
            data=query.json(),
        )
        response_data = handle_response(response)
        try:
            result = MeasurementResult(**response_data)
        except ValidationError as e:
            raise CorruptedDataError() from e
        return result

    def get_measurement(
        self: CloudSensor, measurement: str, field: str, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get any numeric measurement the sensor sends, as a time series.

        Sensors send their measurements to an InfluxDB, which also feeds the
        dashboards. Besides the methods for the common measurements below, this
        reads any of them, for example the number of GNSS satellites
        (`gpsd_stats`, `satellites_used`) or the clock offset (`chrony`,
        `system_time`).

        Args:
            measurement: The name of the measurement, e.g. `gpsd_stats`.
            field: The field of the measurement, e.g. `satellites_used`.
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        full_query = MeasurementQueryFull(
            **query.dict(), measurement=measurement, field=field
        )
        return self._get_measurement(query=full_query)

    def get_peak_ground_acceleration(
        self: CloudSensor, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get the peak ground acceleration (PGA) of the sensor, in m/s².

        Args:
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        return self.get_measurement("rt_peak_ground_acceleration", "pga", query)

    def get_peak_horizontal_acceleration(
        self: CloudSensor, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get the peak horizontal acceleration of the sensor, in m/s².

        Args:
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        return self.get_measurement("rt_peak_ground_acceleration", "pha", query)

    def get_peak_ground_velocity(
        self: CloudSensor, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get the peak ground velocity (PGV) of the sensor, in m/s.

        Args:
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        return self.get_measurement("rt_peak_ground_velocity", "pgv", query)

    def get_jma_intensity(
        self: CloudSensor, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get the JMA Intensity measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        return self.get_measurement("rt_jma_intensity", "intensity", query)

    def get_rms_amplitude(
        self: CloudSensor, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get the RMS Amplitude measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        return self.get_measurement("rms_amplitude", "rms_amplitude", query)

    def get_spectral_intensity(
        self: CloudSensor, query: MeasurementQuery
    ) -> MeasurementResult:
        """Get the Spectral Intensity measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        return self.get_measurement(
            "rt_spectral_intensity", "spectral_intensity", query
        )

    def get_rms_offset(self: CloudSensor, query: MeasurementQuery) -> MeasurementResult:
        """Get the RMS Offset measurement of the sensor.

        Args:
            query: The query parameters like time frame and aggregator.

        Returns:
            MeasurementResult: The queried data (if exists) as time series.
        """
        return self.get_measurement("chrony", "rms_offset", query)

    def get_waveform_data(
        self: CloudSensor,
        start_time: datetime,
        end_time: datetime,
        location_to_store: Path | str = None,
    ) -> Path | None:
        """Request FDSN waveform dat of the sensor."""
        logging.debug("SQCloudClient requesting waveform data for sensor %s.", self.uid)

        location_to_store = assure_output_path(location_to_store)

        params = {"starttime": start_time, "endtime": end_time, "sensor_uids": self.uid}
        response = requests.get(
            url=f"{self._fdsn_base_url}/dataselect/1/queryauth_jwt_by_id",
            headers=self._headers,
            params=params,
        )

        if response.status_code in get_args(NoData):
            raise NoDataError(
                f"No waveform data for sensor {self.uid} "
                f"between {start_time} and {end_time}."
            )
        if response.status_code != 200:
            raise CorruptedDataError(response.text)

        filename = response.headers.get(
            "Content-Disposition", "filename=qsdata.mseed"
        ).split("=")[1]
        storage_path = location_to_store / filename
        with open(storage_path, "wb") as file:
            file.write(response.content)
        return storage_path

    def get_stationxml(
        self: CloudSensor,
        start_time: datetime,
        end_time: datetime,
        minlatitude: float = -90,
        maxlatitude: float = 90,
        minlongitude: float = -180,
        maxlongitude: float = 180,
        level: StationDetailLevel = "station",
        location_to_store: Path | str = None,
    ) -> Path:
        """Request FDSN StationXML metadata of the sensor."""
        logging.debug("SQCloudClient requesting stationxml for sensor %s.", self.uid)

        location_to_store = assure_output_path(location_to_store)

        params = {
            "starttime": start_time,
            "endtime": end_time,
            "sensor_uids": self.uid,
            "minlatitude": minlatitude,
            "maxlatitude": maxlatitude,
            "minlongitude": minlongitude,
            "maxlongitude": maxlongitude,
            "level": level,
        }
        response = requests.get(
            url=f"{self._fdsn_base_url}/station/1/queryauth_jwt_by_id",
            headers=self._headers,
            params=params,
        )

        if response.status_code in get_args(NoData):
            raise NoDataError(
                f"No station metadata for sensor {self.uid} "
                f"between {start_time} and {end_time}."
            )
        if response.status_code != 200:
            raise CorruptedDataError(response.text)

        filename = response.headers["Content-Disposition"].split("=")[1]
        storage_path = location_to_store / filename
        with open(storage_path, "wb") as file:
            file.write(response.content)
        return storage_path

    class Config:  # noqa
        """Configuration subclass for pydantics BaseModel."""

        extra = Extra.allow
        underscore_attrs_are_private = True
