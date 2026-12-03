# References and provenance

## Prior work and presentation

- Tishampati Dhar, [Open Hardware Weather Radar](https://linux.conf.au/schedule/presentation/92/),
  linux.conf.au presentation on LimeSDR, precipitation, Doppler and open
  hardware. This project develops the mechanically scanned concept further;
  it does not assert that the presentation's phased-array concept was built.
- A modified Furuno marine radar was previously mounted on a
  telecommunications tower, per the project owner's account. The model,
  modification, site details and test evidence are not yet documented here.
- Henrik Forsten's [fmcw3 design](https://github.com/Ttl/fmcw3) and
  [description](https://hforsten.com/third-version-of-homemade-6-ghz-fmcw-radar.html);
  the [whatnick KiCad 10 branch](https://github.com/whatnick/fmcw3/tree/kicad10-drc-clean)
  supplies related 6 GHz board and 3D-model work. It is not the 10 GHz
  converter specified by this concept.
- Forsten's [SAR drone](https://hforsten.com/homemade-polarimetric-synthetic-aperture-radar-drone.html)
  and [interferometric follow-up](https://hforsten.com/interferometric-synthetic-aperture-radar-drone.html)
  illustrate coherent waveform generation, storage and phase-calibration
  challenges; this repository describes a stationary weather radar, not SAR.
- [Freerouting RF tracking issue #1259](https://github.com/freerouting/freerouting/issues/1259)
  and [test fixture issue #1257](https://github.com/freerouting/freerouting/issues/1257)
  capture related routing objectives. The proposed board is not yet a fixture.

## Technical and regulatory sources

- [LimeSDR Mini 2.0 specifications](https://limemicro.com/sdr/limesdr-mini-2-0/)
- [LimeSuite driver stack](https://github.com/myriadrf/LimeSuite)
- [Weather radar equation overview](https://www.radartutorial.eu/15.weather/en/wr05.en.html)
- [ADI LT4295 802.3bt PD controller](https://www.analog.com/en/products/lt4295.html)
- [Radiocommunications (Amateur Stations) Class Licence 2023](https://www.legislation.gov.au/F2023L01648/latest/text)
- [ACMA amateur operating procedures](https://www.acma.gov.au/amateur-radio-operating-procedures)

References are links, not copied designs. Their licensing, revision and
applicability must be checked before reuse.
