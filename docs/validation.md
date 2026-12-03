# Validation roadmap

Each stage is a gate; record instruments, settings, uncertainty, data and
results in `tests/` before advancing.

1. **Requirements:** document the intended use and obtain the applicable
   regulatory and site-owner determination. Decide the permitted emissions
   and safe conducted-test procedure.
2. **SDR baseline:** establish the Mini's supported reference clock, sustained
   USB throughput, sample format, waveform fidelity, timestamping, TX/RX
   synchronisation, receiver noise and phase stability.
3. **Rotating interface:** run USB traffic and power at actual rates and loads
   while rotating for a defined endurance period. Record bit/sample loss,
   resets, contact resistance, voltage drop, wear and temperature. Compare
   against the rotating-Pi/Ethernet alternative.
4. **RF converter:** conducted tests into rated loads for conversion gain,
   noise figure, LO/image/harmonic suppression, phase noise, linearity and
   stable reference distribution. Test receive protection and recovery.
5. **Waveform and processing:** demonstrate pulse timing, range compression,
   leakage, blind range, unambiguous range/velocity, sample continuity and
   calibration with known delays and Doppler targets. Compare FMCW only after
   its isolation and phase-noise budget closes.
6. **Power and mechanics:** demonstrate PoE classification, demotion and
   peak-load margins, thermal control, interlocks, encoder calibration, motion
   limits and fail-safe shutdown. Test enclosure wet/dry RF behaviour.
7. **Authorised field tests:** establish actual transmit approval and RF
   exposure/site controls. Measure antenna pattern, link budget and usable
   precipitation sensitivity; compare with calibrated weather-radar and
   rain-gauge observations. Report uncertainty and limitations.
