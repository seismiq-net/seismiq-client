# Ground motion intensities

The sensor computes ground motion intensities continuously and sends them as
measurements. The example reads the last day, aggregated to the maximum of every
10 minutes. The {ref}`measurement table <measurements>` lists more, such as
the modified Mercalli intensity.

```{image} figures/intensities-light.png
:class: only-light
:alt: Peak ground acceleration, peak ground velocity, JMA instrumental intensity and spectral intensity over a day, each as the maximum of every 10 minutes.
```

```{image} figures/intensities-dark.png
:class: only-dark
:alt: Peak ground acceleration, peak ground velocity, JMA instrumental intensity and spectral intensity over a day, each as the maximum of every 10 minutes.
```

```{literalinclude} ../../../examples/intensities.py
:language: python
```
