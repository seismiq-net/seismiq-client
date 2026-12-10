# Waveforms in displacement

Downloads the last 10 minutes of waveforms and the instrument response, and
converts the waveforms to ground displacement between 1 and 40 Hz with ObsPy.

```{image} figures/waveform_displacement-light.png
:class: only-light
:alt: Ten minutes of ground displacement on the channels EH1, EH2 and EHZ, in nanometres.
```

```{image} figures/waveform_displacement-dark.png
:class: only-dark
:alt: Ten minutes of ground displacement on the channels EH1, EH2 and EHZ, in nanometres.
```

```{literalinclude} ../../../examples/waveform_displacement.py
:language: python
```

The StationXML can carry the sensor's default network code, `Q_`, instead of the
network code in the waveforms. So that `remove_response` finds the response, the
example gives the inventory the network code of the waveforms.
