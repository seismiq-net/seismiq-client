# Power spectral densities (PPSD)

For each channel, the sensor stacks the power spectral densities of several
windows and sends the stack as a data product. The spectra are in dB relative to
1 (m/s²)²/Hz, so they compare directly with Peterson's (1993) new low and new high
noise models (NLNM and NHNM). The thin lines are single spectra, the thick line is
their median.

```{image} figures/ppsd-light.png
:class: only-light
:alt: The power spectral densities of the channels EH1, EH2 and EHZ against period, with the median of each channel and Peterson's noise models NLNM and NHNM.
```

```{image} figures/ppsd-dark.png
:class: only-dark
:alt: The power spectral densities of the channels EH1, EH2 and EHZ against period, with the median of each channel and Peterson's noise models NLNM and NHNM.
```

```{literalinclude} ../../../examples/ppsd.py
:language: python
```

Each data product also tells how it was stacked: `stacked_windows` windows of
`ppsd_length_seconds` seconds each.
