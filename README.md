# SeismiQ Client

[![PyPI](https://img.shields.io/pypi/v/seismiq-client)](https://pypi.org/project/seismiq-client/)
[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/seismiq-net/seismiq-client/main/pyproject.toml)](https://pypi.org/project/seismiq-client/)
[![Test](https://github.com/seismiq-net/seismiq-client/actions/workflows/test.yml/badge.svg)](https://github.com/seismiq-net/seismiq-client/actions/workflows/test.yml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

This is the client for the [SeismiQ](https://seismiq.net/) sensor services.

You can find the documentation [here](https://seismiq-net.github.io/seismiq-client/).
Its [examples](https://seismiq-net.github.io/seismiq-client/examples/index.html)
plot waveforms in displacement, PPSDs, H/V spectral ratios, noise
autocorrelations, ground motion intensities, and the GNSS and timing quality of a
sensor.

## Installation

The client needs Python 3.11 or newer. Install it with
[uv](https://docs.astral.sh/uv/getting-started/installation/).

Add it to your uv project:

```shell
uv add seismiq-client
```

Or install it into a virtual environment without a project:

```shell
uv venv
uv pip install seismiq-client
```

To run one of the example scripts below without setting anything up:

```shell
uv run --with seismiq-client example.py
```

To work with your sensors from the terminal, we recommend
[sqcli](https://github.com/seismiq-net/sqcli). It is a standalone program for
Linux, macOS and Windows and does much more than this package's command-line
tool: it lists the sensors of your account, downloads their waveforms, shows
live waveforms in the terminal, sends actions such as a reboot to a sensor and
finds sensors on your local network.

This package's own command-line tool, `sq-client`, only finds sensors on your
local network. To install it on its own:

```shell
uv tool install seismiq-client
sq-client detect
```

To get the latest development version, install from GitHub instead:

```shell
uv add git+https://github.com/seismiq-net/seismiq-client
```

The package used to be called `quakesaver-client`. Versions up to 1.2.0 are
still on PyPI under that name. When you switch, change the imports from
`quakesaver_client` to `seismiq_client` and `QSCloudClient` to
`SQCloudClient`. The command-line tool is now `sq-client` instead of
`qs-client`.

## Getting Started

### Setting up the client

`EMAIL` and `PASSWORD` correspond to the credentials you use to log in at [https://network.seismiq.net](https://network.seismiq.net).

```python
from seismiq_client import SQCloudClient

EMAIL = "user@yourorganisation.net"
PASSWORD = "!verstrongpassword1"

client = SQCloudClient(email=EMAIL, password=PASSWORD)
```

### Example to stream from the cloud

Authenticate against the SeismiQ server and download raw, as well as processed data.

Please note, that for security reasons each login session is only valid for 15 minutes. The client renews the session automatically when it expires, so long-running scripts keep working; it re-authenticates with the credentials you passed in.

```python
"""Example script for seismiq_client usage."""

import sys
from datetime import datetime, timedelta
from pprint import pp

import obspy
from obspy import Stream

from seismiq_client import SQCloudClient
from seismiq_client.models.data_product_query import DataProductQuery
from seismiq_client.models.measurement import MeasurementQuery

EMAIL = "user@yourorganisation.net"
PASSWORD = "!verstrongpassword1"
DATA_PATH = "./data"

client = SQCloudClient(email=EMAIL, password=PASSWORD)

# Get a list of all available sensor IDs:
sensor_ids = client.get_sensor_ids()
pp(sensor_ids)

if len(sensor_ids) == 0:
    print("No sensors available")
    sys.exit()

# For demonstration, we use the first sensor in the list
sensor_uid_to_get = sensor_ids[0]

# Get the sensor from the client
sensor = client.get_sensor(sensor_uid_to_get)
pp(sensor.dict())

# Queries such as waveforms, station metadata and measurements (data products calculated
# on the sensor)
# require that you select a time window. We use that last 5 hours of data
end_time = datetime.utcnow()
start_time = end_time - timedelta(hours=5)

# Query various Measurements. In this case we calculate a rolling `mean` over 10 minutes
# time windows.
# Other `aggregators` are:
#  * None (default)
#  * max
#  * min
query = MeasurementQuery(
    start_time=start_time,
    end_time=end_time,
    interval=timedelta(minutes=10),
    aggregator="mean",
)
result = sensor.get_jma_intensity(query)
print(result)
result = sensor.get_peak_horizontal_acceleration(query)
print(result)
result = sensor.get_spectral_intensity(query)
print(result)
result = sensor.get_rms_offset(query)
print(result)

# Query various Data Products. You can only get 100 results at once, which is why there
# are limit and skip values. You can get data products from a specific time frame, by
# specifying start and end times.
end_time = datetime.utcnow()
start_time = end_time - timedelta(hours=5)
query = DataProductQuery(
    start_time=start_time,
    end_time=end_time,
    limit=100,
    skip=0,
)
result = sensor.get_event_records(query)
print(result)
result = sensor.get_hv_spectra(query)
print(result)
result = sensor.get_noise_autocorrelations(query)
print(result)

# Download station meta data as StationXML and store them in a local directory.
file_path = sensor.get_stationxml(
    start_time=start_time,
    end_time=end_time,
    level="response",
    location_to_store=DATA_PATH,
)
with open(file_path, "r") as file:
    print(file.read())

# Download raw full waveforms from the sensor. Note that you can only query what is in
# the sensor's ringbuffer (usually the last ~ 48 hours).
file_path = sensor.get_waveform_data(
    start_time=start_time, end_time=end_time, location_to_store=DATA_PATH
)

# Read the file into obspy for further processing...
stream: Stream = obspy.read(file_path)
for trace in stream.traces:
    print(trace.stats)
```

## `LocalSensor` Examples

Interact with sensors on your local network using the `LocalSensor`.

Note that a local sensor only serves its own state and raw waveforms.
Measurements, data products and StationXML metadata are computed by the
backend, so query those through `SQCloudClient`.

The sensor API is password protected. The password is the sensor UID until it
is changed in the sensor web interface. `LocalSensor` connects through the HTTPS
interface of the sensor. Sensors use a self-signed certificate, so certificate
verification is off unless you pass `verify=` a CA bundle. Firmware from before
sensor authentication has no password; the client connects without one.

### Streaming Data

```python
import asyncio
from seismiq_client import LocalSensor


async def run():
    sensor = LocalSensor.connect("qssensor.local", password="<sensor password>")
    stream = sensor.get_waveform_stream()
    async for chunk in stream.start():
        print(chunk)


asyncio.run(run())
```

### Downloading Data

Download the latest 10 minutes from a local sensor and write that into a file:

```python
from datetime import datetime, timedelta, timezone
from pathlib import Path

from seismiq_client import LocalSensor

sensor = LocalSensor.connect("qssensor.local", password="<sensor password>")

end_time = datetime.now(tz=timezone.utc)
start_time = end_time - timedelta(minutes=10)

file = Path("/tmp/my-miniseed.mseed")
file_path = sensor.get_waveform_data(file, start_time, end_time)
print(file_path)

# Or get an obspy.stream
st = sensor.get_waveforms_obspy(start_time, end_time)
st.plot()
```

## Development

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[just](https://just.systems/man/en/packages.html).

```shell
git clone https://github.com/seismiq-net/seismiq-client
cd seismiq-client
just install
```

`just install` creates `.venv` with the locked dependencies and installs the
pre-commit hooks. `just` lists all recipes:

| Recipe                 | What it does                                      |
| ---------------------- | ------------------------------------------------- |
| `just test`            | Run the tests; extra arguments go to pytest       |
| `just lint`            | Run all pre-commit hooks on all files             |
| `just format`          | Format the code and apply ruff's fixes            |
| `just docs`            | Build the HTML docs into `docs/build/html`        |
| `just build`           | Build the sdist and the wheel into `dist/`        |
| `just generate_models` | Regenerate the pydantic models from the schemas   |

The cloud tests run against a live backend and need the environment variables
`TEST_CLIENT_EMAIL`, `TEST_CLIENT_PASSWORD` and `TEST_CLIENT_DOMAIN`. The
local tests run only with `just test --runlocal` and need a sensor on
`localhost:5533`.

Releases take their version from the git tag: pushing a tag such as `v1.3.0`
builds `1.3.0` and publishes it to PyPI. The upload uses
[trusted publishing](https://docs.pypi.org/trusted-publishers/), so there is
no PyPI token to manage.
