"""Plot the ground motion intensities the sensor computes.

The sensor computes them continuously and sends them as measurements, which the
cloud stores in an InfluxDB. The query aggregates them to the maximum of every
10 minutes.
"""

import os
from datetime import datetime, timedelta, timezone

import matplotlib.pyplot as plt
import numpy as np

from seismiq_client import SQCloudClient
from seismiq_client.models.measurement import MeasurementQuery

client = SQCloudClient(
    email=os.environ["SEISMIQ_USERNAME"], password=os.environ["SEISMIQ_PASSWORD"]
)
sensor = client.get_sensor(os.environ["SEISMIQ_SENSOR_UID"])
plt.rcParams["date.converter"] = "concise"

# End at a full 10 minutes, so that the last window is complete.
now = datetime.now(timezone.utc)
end_time = now.replace(minute=now.minute // 10 * 10, second=0, microsecond=0)
query = MeasurementQuery(
    start_time=end_time - timedelta(days=1),
    end_time=end_time,
    interval=timedelta(minutes=10),
    aggregator="max",
)
# The title of each panel, the measurement, and the factor to the unit in the title.
panels = [
    ("Peak ground acceleration (mm/s²)", sensor.get_peak_ground_acceleration, 1e3),
    ("Peak ground velocity (mm/s)", sensor.get_peak_ground_velocity, 1e3),
    ("JMA instrumental intensity", sensor.get_jma_intensity, 1),
    ("Spectral intensity", sensor.get_spectral_intensity, 1),
]

fig, axes = plt.subplots(
    len(panels), 1, sharex=True, figsize=(8, 7), layout="constrained"
)
for ax, (title, get_measurement, factor) in zip(axes, panels, strict=True):
    result = get_measurement(query)
    ax.plot(result.data.times, np.array(result.data.values) * factor)
    ax.set_title(title, loc="left")
axes[-1].set_xlabel("Time (UTC), maximum of every 10 minutes")
plt.show()
