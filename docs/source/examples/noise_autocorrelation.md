# Noise autocorrelations

The sensor autocorrelates the ambient noise on its vertical channel, filtered to
0.3–1 Hz by default, and stacks the correlations of many windows into one
correlogram. Changes in the subsurface, for example in its water content, change
the correlogram at late lag times. The left panel shows the correlograms over
time, the right panel their mean.

```{image} figures/noise_autocorrelation-light.png
:class: only-light
:alt: 100 noise autocorrelations over a week, as an image of lag time against date, with stable bands of positive and negative correlation up to about 5 seconds lag.
```

```{image} figures/noise_autocorrelation-dark.png
:class: only-dark
:alt: 100 noise autocorrelations over a week, as an image of lag time against date, with stable bands of positive and negative correlation up to about 5 seconds lag.
```

```{literalinclude} ../../../examples/noise_autocorrelation.py
:language: python
```
