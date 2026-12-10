"""Plot the GNSS reception and the time quality of a sensor.

Besides the seismic measurements, sensors send their state of health to the
InfluxDB, for example the satellites their GNSS receiver tracks (`gpsd_stats`) and
how well chrony keeps their clock on GNSS time (`chrony`). `get_measurement` reads
any of these by measurement and field name.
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
    aggregator="mean",
)
visible = sensor.get_measurement("gpsd_stats", "satellites_visible", query)
used = sensor.get_measurement("gpsd_stats", "satellites_used", query)
# The offset of the system clock from GNSS time, in seconds.
offset = sensor.get_measurement("chrony", "system_time", query)
# chrony's long-term average of that offset, in seconds.
rms_offset = sensor.get_measurement("chrony", "rms_offset", query)

fig, axes = plt.subplots(3, 1, sharex=True, figsize=(8, 6), layout="constrained")
axes[0].plot(visible.data.times, visible.data.values, label="visible")
axes[0].plot(used.data.times, used.data.values, label="used for the fix")
axes[0].set_title("GNSS satellites", loc="left")
axes[0].set_ylim(bottom=0)
axes[0].legend(loc="lower right", bbox_to_anchor=(1, 1), ncols=2)

axes[1].plot(offset.data.times, np.array(offset.data.values) * 1e6)
axes[1].axhline(0, color="gray", linewidth=0.8)
axes[1].set_title("Clock offset from GNSS time (µs)", loc="left")

axes[2].plot(rms_offset.data.times, np.array(rms_offset.data.values) * 1e6)
axes[2].set_title("RMS clock offset (µs)", loc="left")
axes[2].set_ylim(bottom=0)
axes[2].set_xlabel("Time (UTC), mean of every 10 minutes")
plt.show()
