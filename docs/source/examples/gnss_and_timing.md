# GNSS and timing quality

Besides the seismic measurements, sensors send their state of health, for example
the satellites their GNSS receiver tracks and how closely chrony keeps their clock
on GNSS time. `get_measurement` reads these by measurement and field name; the
{ref}`measurement table <measurements>` lists more.

```{image} figures/gnss_and_timing-light.png
:class: only-light
:alt: Over a day, the number of GNSS satellites visible and used for the fix, the clock offset from GNSS time, and the RMS clock offset, both in microseconds.
```

```{image} figures/gnss_and_timing-dark.png
:class: only-dark
:alt: Over a day, the number of GNSS satellites visible and used for the fix, the clock offset from GNSS time, and the RMS clock offset, both in microseconds.
```

```{literalinclude} ../../../examples/gnss_and_timing.py
:language: python
```
