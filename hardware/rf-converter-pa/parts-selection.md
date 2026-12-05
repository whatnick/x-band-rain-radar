# 10 GHz converter and amplifier: candidate parts

Candidates only. Nothing here has been bought, measured or approved for
transmission. Prices and stock are a **Mouser Canada snapshot taken
2026-12-03 (CAD unless stated)** and the Kuhne shop listing (EUR incl. 19%
VAT); recheck before ordering and obtain Australian pricing.

## Route A: off-the-shelf transverter (fastest bench start)

| Part | Key facts | Price | Fit / risks |
|---|---|---|---|
| Kuhne MKU 10 G5 transverter (×2) | 10.0–10.5 GHz RF, 28–440 MHz IF, 70 MHz usable bandwidth, ≥200 mW out, 1.3 dB NF, 10 MHz ref input | €749 each (€629 net) | Half-duplex: one shared IF port and 20–99 ms sequencing. Use two units (TX held / RX held) on a shared reference with separate antennas and pulse compression. See the [detailed evaluation](../../docs/kuhne-mku-10-g5-evaluation.md). |
| Kuhne MKU PA 3CM-2W C | 10.0–10.5 GHz, ≥2 W, 20 dB gain, class A, ≤1.5 A, max input +20 dBm | €505 (€424 net) | Matching PA; pad the +23 dBm transverter output. Kuhne sells MKU parts only to licensed amateurs. |
| Down East Microwave 10368CK kit | 10 GHz, 10 mW, <3.5 dB NF, separate TX/RX, Q5 DigiLO synthesiser, external reference input | US$550 | Kit aimed at 10368 MHz narrowband; separate TX/RX ports are convenient for FMCW. Low output needs driver + PA. |

## Route B: custom KiCad board (this branch)

Design concept and how it removes the Kuhne limitations:
[single-board-design.md](single-board-design.md).

| Function | Candidate | Key facts | Snapshot |
|---|---|---|---|
| LO synthesiser | TI LMX2595RHAT | PLL/VCO to 20 GHz | 2,521 stock, 265.95 |
| TX up / RX down mixers | ADI LTC5552IUDB | 3–20 GHz double-balanced mixer, wide IF | 10 stock, 65.92 |
| RX LNA | Qorvo CMD319C3 | 8–12 GHz ultra-low-NF LNA | 2,788 stock, 106.30 |
| IF gain | ADI HMC8411LP2FE | DC–8 GHz, 15 dB gain block | 1,432 stock, 99.88 |
| Low-power switching | ADI ADRF5020BCCZN | SPDT to 30 GHz, high isolation | 3,078 stock, 150.75 |
| PA + T/R front end | Qorvo QPM2637 | 9–10.5 GHz GaN FEM: T/R switch, LNA (2.7 dB NF, 21 dB), PA 4 W sat, antenna port tolerates 4 W | Restricted availability, 0 stock; EVB 1,701 |
| PA alternative | Qorvo QPA2610 | 8.5–10.5 GHz, 2 W GaN | 0 stock; 67.90 cut tape; EVB 1,863 (1 stock) |
| PA alternative | Qorvo QPA2213 | 2–20 GHz, 2 W GaN | 80 stock, US$229.67, restricted availability |

Not available or unsuitable: ADF4372 (0 stock), HMC903LP3E (restricted),
HMC547ALC3 (restricted), HMC1131/HMC7229 (wrong band).

Still to select: image-reject and harmonic band-pass filters at the chosen
RF (PCB hairpin/edge-coupled on low-loss laminate, or connectorised cavity
filters), circulator, limiter, directional coupler and power detector,
GaN bias sequencer, and the reference distribution.

## Recommended staging

1. Bench-characterise Route A (MKU 10 G5) with the LimeSDR into a dummy load:
   bandwidth, spurs, phase noise, leakage and switching time.
2. In parallel, buy one LMX2595 + LTC5552 evaluation chain to compare.
3. Capture this KiCad board only once the PA source is secured; until then,
   use a connectorised PA module and keep the board to LO, mixers, LNA,
   filters and control.

## Design invariants (tool-neutral)

- Controlled-impedance 50 Ω RF on a low-loss top dielectric (e.g.
  RO4350B-class) over a solid ground layer; 4-layer hybrid stackup assumed.
- Via-fenced RF lines, shielding-can footprints per block, no digital routing
  under RF paths.
- GaN PA: gate bias negative before drain, drain off before gate removal;
  hardware TX inhibit independent of software.
- Separate TX and RX LO paths with filtering; isolate PA supply from LO/PLL.
- Board outline in `kicad/` is a 100 × 80 mm placeholder, not a mechanical fit.

## Caveats

- X-band GaN radar parts often carry export-control or restricted-sale
  terms; confirm eligibility with the distributor before designing them in.
- Transmission at any frequency requires the authorisation described in
  [safety and regulatory](../../docs/safety-regulatory.md).
