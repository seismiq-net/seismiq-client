"""Plot the H/V spectral ratios the sensor computes.

The ratio of the horizontal to the vertical spectrum of ambient noise peaks at the
fundamental resonance frequency of the ground below the sensor.
"""

import os
from datetime import datetime, timedelta, timezone

import matplotlib.pyplot as plt
import numpy as np

from seismiq_client import SQCloudClient
from seismiq_client.models.data_product_query import DataProductQuery

client = SQCloudClient(
    email=os.environ["SEISMIQ_USERNAME"], password=os.environ["SEISMIQ_PASSWORD"]
)
sensor = client.get_sensor(os.environ["SEISMIQ_SENSOR_UID"])
plt.rcParams["date.converter"] = "concise"

# Up to 100 data products per request: the newest ones of the last day.
end_time = datetime.now(timezone.utc)
query = DataProductQuery(start_time=end_time - timedelta(days=1), end_time=end_time)
result = sensor.get_hv_spectra(query)

spectra = sorted(result.data_products, key=lambda spectrum: spectrum.timestamp)
times = [spectrum.timestamp for spectrum in spectra]
frequencies = np.array(spectra[0].frequencies)
ratios = np.array([spectrum.spectrum for spectrum in spectra])

median = np.median(ratios, axis=0)
low, high = np.percentile(ratios, [16, 84], axis=0)
peak = frequencies[np.argmax(median)]

fig, (ax_ratio, ax_time) = plt.subplots(
    2, 1, sharex=True, figsize=(8, 6), height_ratios=[1, 1.3], layout="constrained"
)
ax_ratio.fill_between(frequencies, low, high, alpha=0.3, linewidth=0)
ax_ratio.plot(frequencies, median, linewidth=2)
ax_ratio.axvline(peak, color="gray", linestyle="--", linewidth=1)
ax_ratio.annotate(f" peak at {peak:.2f} Hz", (peak, median.max()), va="top", ha="left")
ax_ratio.set_title(f"H/V, median and 16–84 % of {len(spectra)} spectra", loc="left")
ax_ratio.set_ylabel("H/V")

mesh = ax_time.pcolormesh(frequencies, times, ratios, shading="nearest")
fig.colorbar(mesh, ax=ax_time, label="H/V")
ax_time.set_title("H/V over time", loc="left")
ax_time.set_xscale("log")
ax_time.set_xlabel("Frequency (Hz)")
plt.show()
