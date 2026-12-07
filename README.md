# Open X-band rain radar

An open hardware and software concept for a mechanically scanned,
solid-state weather radar using a LimeSDR Mini 2.0 and Raspberry Pi.
The intended experiment is a 10 GHz rotating radar for precipitation
reflectivity and Doppler, inspired by earlier open weather-radar work.

**Status: concept only.** A conceptual FreeCAD assembly and sweep animation
are available; no production RF board, motor controller, antenna or radome
has been built, certified or performance-tested in this repository.
Range and power figures are engineering hypotheses, not performance or
deployment claims. No transmission is authorised by this document.

## Initial ideation

![Initial concept illustration of the mechanically scanned X-band radar](docs/images/initial-ideation.jpg)

AI-generated starting-point illustration only; it is conceptual, not to scale,
and does not represent a validated design.

## Architecture

The working concept puts the SDR, converter, power amplifier and antenna on
the continuously rotating azimuth head. A fixed Raspberry Pi communicates
through a USB-rated rotary joint and powers the head through separately rated
slip-ring circuits. A PoE-powered base board supplies the Pi, motors and head.
Moving the Pi onto the head and sending Ethernet through the rotary joint is
the fallback if a reliable USB 3 link cannot be demonstrated.

```text
5G router -- Ethernet --> PoE injector -- outdoor cable --> tower
  --> PoE PD / power and motor board --> Raspberry Pi (Wi-Fi off)
             |         |                  |
             |         +-- azimuth and elevation controls
             +-- DC slip ring ------+     +-- USB rotary joint -----+
                                    v                              v
                         rotating SDR + RF converter + PA --> antenna
                                    ^                  |
                                    +-- receiver / protection
                       [assembly inside weatherproof fixed radome]
```

Frequency translation is required: the LimeSDR Mini 2.0 cannot directly
transmit or receive at 10 GHz. Pulse compression is the initial candidate;
continuous FMCW remains an alternative requiring a measured isolation and
phase-noise budget. Neither architecture is yet selected by experiment.

## Documents

| Document | Contents |
|---|---|
| [System architecture](docs/architecture.md) | Interfaces, frequency plan and hardware boundaries |
| [Radar performance](docs/radar-performance.md) | Resolution, scan timing, range and Doppler trade-offs |
| [Mechanics and enclosure](docs/mechanics.md) | Rotary joints, radome, tower and elevation axis |
| [FreeCAD assembly and animation](mechanical/freecad/README.md) | 300 mm parabolic concept, two-axis scan, native CAD and STEP |
| [Azimuth bench controller](firmware/azimuth/README.md) | Continuous stepper drive, output encoder and Pi host tools |
| [Power and networking](docs/power-networking.md) | PoE, 5G link, power budget and variants |
| [Safety and regulatory](docs/safety-regulatory.md) | RF, electrical, site and licensing gates |
| [Validation roadmap](docs/validation.md) | Evidence needed before integration and deployment |
| [Kuhne MKU 10 G5 evaluation](docs/kuhne-mku-10-g5-evaluation.md) | Off-the-shelf 10 GHz transverter/PA route and extra parts |
| [References](docs/references.md) | Presentation, prior work and technical sources |

`hardware/`, `mechanical/`, `firmware/`, `software/` and `tests/` contain
design workspaces and plans; their READMEs describe status and interfaces.
See [hardware/README.md](hardware/README.md) for the planned boards.

## License

Original repository material is licensed under [Apache-2.0](LICENSE).
Referenced third-party materials remain under their respective licenses and
are linked rather than copied.
