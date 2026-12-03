# Radar performance and trade-offs

No rain-radar performance has been measured. A previous discussion suggested
20-40 km for moderate rain, but its link budget assumed ideal integration
across a whole antenna dwell. Distributed rain echoes can decorrelate; useful
coherent and noncoherent integration, detection thresholds, clutter and
attenuation were not established. **That range is an unverified aspiration,
not a design prediction or guarantee.**

## First-order design checks

At 10.15 GHz, wavelength is approximately 29.5 mm. For an ideal matched
filter, slant-range resolution is approximately `c / (2 B)`:

| Chirp bandwidth B | Ideal range resolution |
|---|---:|
| 20 MHz | 7.5 m |
| 25 MHz | 6.0 m |

Windowing and filtering broaden the practical response; a sample rate and
usable passband must be demonstrated. Range resolution is not range accuracy
or maximum range.

For an illustrative pulsed, monostatic system with pulse repetition frequency
PRF, the basic unambiguous range is approximately `c / (2 PRF)` and the
unambiguous radial-velocity interval is approximately
`± wavelength * PRF / 4`. At 2,750 Hz these are **54.5 km** and **±20.3 m/s**,
respectively, before range/velocity ambiguities and processing constraints.
Changing PRF trades one limit against the other. Staggered PRFs and
range/velocity unfolding are potential experiments, not automatic fixes.

A 20 microsecond pulse alone creates a minimum transmit blind distance of
about 3 km (`c * pulse duration / 2`), plus switch and receiver recovery.
Long and short interleaved pulses may recover near range but need their own
energy, ambiguity, timing and calibration analysis. At 2,750 Hz, 20
microseconds corresponds to 5.5% transmit duty; 100 microseconds is 27.5%,
not 10%. The PA's peak, average and thermal ratings must all be satisfied.

As a geometry estimate, a 30 cm dish at 10.15 GHz may have a roughly
6-7 degree beam and a 60 cm dish roughly 3-4 degrees; actual patterns and
radome effects need measurement. At 2 rpm, those correspond to about
0.5 s and 0.3 s of beam dwell. Dwell is not necessarily coherent integration
time. Elevation geometry, the radar horizon, terrain and beam overshoot can
limit usable observation even with adequate sensitivity.

## Required performance budget

Before quoting a usable range, produce a reproducible weather-radar budget
with measured or explicitly sourced:

- peak power at the antenna, pulse duration, PRF, duty and antenna gain;
- TX/RX losses, receiver noise figure, calibration uncertainty and noise floor;
- beamwidth and range weighting, target reflectivity in dBZ, detection and
  false-alarm criteria, number of independent looks and integration method;
- two-way rain and radome attenuation, including wet-radome effects;
- receiver protection and recovery, leakage, phase noise, clutter,
  polarisation and scan dynamics;
- range/Doppler ambiguity and actual usable IF/sample bandwidth.

Validate against known targets and independently measured precipitation.
Do not treat thermal-noise-only range as a guaranteed operational range.
