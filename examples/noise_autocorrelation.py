"""Plot the ambient noise autocorrelations the sensor computes.

The sensor autocorrelates its vertical channel and stacks the correlations. Changes
in the subsurface, for example of its water content, change the late lag times.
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

# Up to 100 data products per request: the newest ones of the last week.
end_time = datetime.now(timezone.utc)
query = DataProductQuery(start_time=end_time - timedelta(days=7), end_time=end_time)
result = sensor.get_noise_autocorrelations(query)

correlations = sorted(result.data_products, key=lambda ac: ac.timestamp)
times = [ac.timestamp for ac in correlations]
correlograms = np.array([ac.correlogram for ac in correlations])
# The correlograms start at lag 0 and are one-sided.
lags = np.arange(correlograms.shape[1]) * correlations[0].deltat

# The correlation at lag 0 is 1 and dwarfs the rest: scale the colors to the lags
# after the first second.
limit = np.abs(correlograms[:, lags > 1.0]).max()

fig, (ax_time, ax_stack) = plt.subplots(
    1, 2, sharey=True, figsize=(9, 5), width_ratios=[4, 1], layout="constrained"
)
mesh = ax_time.pcolormesh(
    times,
    lags,
    correlograms.T,
    cmap="RdBu_r",
    vmin=-limit,
    vmax=limit,
    shading="nearest",
)
fig.colorbar(mesh, ax=ax_stack, label="Correlation")
ax_time.set_title(f"{len(correlations)} autocorrelations", loc="left")
ax_time.set_ylabel("Lag time (s)")
ax_time.invert_yaxis()

ax_stack.plot(correlograms.mean(axis=0), lags, linewidth=1)
ax_stack.set_xlim(-limit, limit)
ax_stack.set_title("Mean", loc="left")
plt.show()
