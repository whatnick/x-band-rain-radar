# RF converter and amplifier

Planned rotating board: filtered IF-to-X-band TX conversion, PA/driver and
monitoring; protected X-band RX, low-noise amplification, filtering and
downconversion; shared reference and fail-safe transmit inhibit. The IF,
LO and X-band example plan is in [architecture](../../docs/architecture.md).

Open decisions include waveform, single versus separate antennas, switching,
limiter, filter topology, X-band stackup, RF shielding, heatsink, output power
and protection thresholds. Candidate off-the-shelf parts and staging are in
[parts-selection.md](parts-selection.md); the KiCad 10 scaffold is in
[kicad/](kicad/) (block plan only, ERC/DRC clean). Record measured gains, phase noise, insertion loss,
leakage and emissions before selecting parts or claiming performance.
