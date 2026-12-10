# Examples

Each example is a script in the
[examples](https://github.com/seismiq-net/seismiq-client/tree/main/examples)
folder. It downloads the data of one sensor and plots it with matplotlib. The
figures show a HiDRA sensor.

```{toctree}
:maxdepth: 1

waveform_displacement
ppsd
hv_spectra
noise_autocorrelation
intensities
gnss_and_timing
```

## Running an example

The examples read your credentials and the UID of the sensor from environment
variables. [sqcli](https://github.com/seismiq-net/sqcli) reads the credentials
from the same two. `client.get_sensor_ids()` lists the UIDs of your sensors.

```shell
export SEISMIQ_USERNAME="user@yourorganisation.net"
export SEISMIQ_PASSWORD="!verystrongpassword1"
export SEISMIQ_SENSOR_UID="<the UID of your sensor>"
uv run --with seismiq-client examples/ppsd.py
```

`get_measurement`, `get_ppsd_spectra`, `get_peak_ground_acceleration` and
`get_peak_ground_velocity` need a release newer than 2.0.0. Until then, use
`--with git+https://github.com/seismiq-net/seismiq-client` instead.

## Where the data comes from

- **Waveforms and station metadata** come from the FDSN web services, as miniSEED
  and StationXML. The cloud fetches the waveforms from the sensor's ring buffer,
  which holds about the last 48 hours.
- **Data products** are spectra and correlations the sensor computes and sends to
  the cloud: PPSD spectra, H/V spectral ratios, noise autocorrelations and event
  records. The cloud keeps the newest data products of each kind per sensor, as
  many as `sensor.max_data_product_count` (100 for the sensor in the figures). A
  request returns up to 100.
- **Measurements** are numbers the sensor sends continuously, which the cloud
  stores in an InfluxDB. The dashboards show the same data. A
  `MeasurementQuery` can aggregate them over intervals, for example to the
  maximum of every 10 minutes.

(measurements)=

## Measurements

`sensor.get_measurement(measurement, field, query)` reads any numeric
measurement. These are the common ones. Which ones a sensor sends depends on its
hardware and its firmware.

| Measurement | Fields | Method |
|---|---|---|
| `rt_peak_ground_acceleration` | `pga`, `pha` (horizontal), in m/s² | `get_peak_ground_acceleration`, `get_peak_horizontal_acceleration` |
| `rt_peak_ground_velocity` | `pgv`, `phv` (horizontal), in m/s | `get_peak_ground_velocity` |
| `rt_jma_intensity` | `intensity` | `get_jma_intensity` |
| `rt_modified_mercalli_intensity` | `intensity` | |
| `rt_cwb_intensity` | `intensity` | |
| `rt_spectral_intensity` | `spectral_intensity` | `get_spectral_intensity` |
| `rms_amplitude` | `rms_amplitude`, in counts | `get_rms_amplitude` |
| `gpsd_stats` | `satellites_used`, `satellites_visible`, `gpsd_mode` (3: 3D fix), `latitude`, `longitude`, `altitude` | |
| `chrony` | `system_time`, `last_offset`, `rms_offset`, `root_delay`, `root_dispersion`, in s; `frequency`, `skew`, in ppm; `stratum` | `get_rms_offset` |
| `system_environment` | `temperature` (°C), `humidity`, `pressure` | |
