"""Plot the power spectral densities (PPSD) the sensor computes.

For each channel, the sensor stacks the power spectral densities of several
windows and sends the stack to the cloud. The spectra are in dB relative to
1 (m/s²)²/Hz, so they compare directly with Peterson's (1993) new low and new high
noise models.
"""

import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import matplotlib.pyplot as plt
import numpy as np
from obspy.signal.spectral_estimation import get_nhnm, get_nlnm

from seismiq_client import SQCloudClient
from seismiq_client.models.data_product_query import DataProductQuery

client = SQCloudClient(
    email=os.environ["SEISMIQ_USERNAME"], password=os.environ["SEISMIQ_PASSWORD"]
)
sensor = client.get_sensor(os.environ["SEISMIQ_SENSOR_UID"])

# Up to 100 data products per request: the newest ones of the last day.
end_time = datetime.now(timezone.utc)
query = DataProductQuery(start_time=end_time - timedelta(days=1), end_time=end_time)
result = sensor.get_ppsd_spectra(query)

spectra = defaultdict(list)
for spectrum in result.data_products:
    spectra[spectrum.channel].append(spectrum)
channels = sorted(spectra)

fig, axes = plt.subplots(
    1, len(channels), sharey=True, squeeze=False, figsize=(9, 4), layout="constrained"
)
axes = axes[0]
for index, (ax, channel) in enumerate(zip(axes, channels, strict=True)):
    periods = spectra[channel][0].periods
    psds = np.array([spectrum.ppsd for spectrum in spectra[channel]])

    ax.plot(*get_nlnm(), color="gray", linestyle="--", linewidth=1, label="NLNM")
    ax.plot(*get_nhnm(), color="gray", linestyle=":", linewidth=1, label="NHNM")
    ax.plot(periods, psds.T, color=f"C{index}", alpha=0.2, linewidth=0.8)
    ax.plot(periods, np.median(psds, axis=0), color=f"C{index}", linewidth=2)
    ax.set_title(f"{channel}, {len(psds)} spectra", loc="left")
    ax.set_xscale("log")
    ax.set_xlim(min(periods), max(periods))
    ax.set_xlabel("Period (s)")
axes[0].set_ylabel("Power (dB rel. 1 (m/s²)²/Hz)")
axes[0].legend(loc="upper left")
plt.show()
