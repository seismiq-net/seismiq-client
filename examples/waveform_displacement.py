"""Download waveforms and convert them to ground displacement.

The waveforms come as miniSEED from the FDSN dataselect service, the instrument
response as StationXML from the FDSN station service. ObsPy removes the response.
"""

import os
from datetime import datetime, timedelta, timezone

import matplotlib.pyplot as plt
import obspy

from seismiq_client import SQCloudClient

client = SQCloudClient(
    email=os.environ["SEISMIQ_USERNAME"], password=os.environ["SEISMIQ_PASSWORD"]
)
sensor = client.get_sensor(os.environ["SEISMIQ_SENSOR_UID"])

# The last 10 minutes. The cloud fetches the waveforms from the sensor's ring
# buffer, which holds about the last 48 hours.
end_time = datetime.now(timezone.utc)
start_time = end_time - timedelta(minutes=10)

waveform_file = sensor.get_waveform_data(start_time, end_time, "data")
stationxml_file = sensor.get_stationxml(
    start_time, end_time, level="response", location_to_store="data"
)
stream = obspy.read(waveform_file)
inventory = obspy.read_inventory(stationxml_file)

# The StationXML can carry the sensor's default network code instead of the one
# in the waveforms. Use the waveforms' code, so that ObsPy finds the response.
for network in inventory:
    network.code = stream[0].stats.network

stream.merge(fill_value="interpolate")
stream.detrend("linear")
stream.taper(max_percentage=0.05)
# Displacement between 1 and 40 Hz: pre_filt tapers the spectrum outside them.
stream.remove_response(
    inventory=inventory, output="DISP", pre_filt=(0.5, 1.0, 40.0, 45.0)
)

fig, axes = plt.subplots(
    len(stream), 1, sharex=True, figsize=(8, 5), layout="constrained"
)
for index, (ax, trace) in enumerate(zip(axes, stream, strict=True)):
    ax.plot(trace.times(), trace.data * 1e9, color=f"C{index}", linewidth=0.5)
    ax.set_title(trace.stats.channel, loc="left")
    ax.set_ylabel("nm")
fig.suptitle("Ground displacement, 1–40 Hz")
start = stream[0].stats.starttime.strftime("%Y-%m-%d %H:%M:%S")
axes[-1].set_xlabel(f"Seconds after {start} UTC")
plt.show()
