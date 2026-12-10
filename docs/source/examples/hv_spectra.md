# H/V spectral ratios

The ratio of the horizontal to the vertical spectrum of ambient noise peaks at the
fundamental resonance frequency of the ground below the sensor. The sensor
computes the ratio continuously; each data product averages `stack_duration`
seconds of noise in windows of `window_length` seconds. The top panel shows the
median of the spectra and the range of their middle 68 %, the bottom panel each
spectrum over time.

```{image} figures/hv_spectra-light.png
:class: only-light
:alt: The median H/V spectral ratio against frequency, with a peak of about 3.4 at 0.37 Hz, and the ratios over 16 hours, which keep the peak.
```

```{image} figures/hv_spectra-dark.png
:class: only-dark
:alt: The median H/V spectral ratio against frequency, with a peak of about 3.4 at 0.37 Hz, and the ratios over 16 hours, which keep the peak.
```

```{literalinclude} ../../../examples/hv_spectra.py
:language: python
```
