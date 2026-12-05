# Custom single-board 10 GHz converter: design concept

**Answer: yes.** A custom board can remove every structural limitation found
in the [Kuhne MKU 10 G5 evaluation](../../docs/kuhne-mku-10-g5-evaluation.md).
The cost is X-band layout risk, test equipment and a still-unsourced driver
amplifier. This is a concept; no schematic is captured or validated yet.

## Kuhne limitation → board solution

| Kuhne limitation | Custom-board solution |
|---|---|
| One shared IF port, half-duplex | Separate TX IF and RX IF ports to LimeSDR TX and RX; true full duplex |
| 20–99 ms PTT / relay switching | Solid-state TX and RX blanking switches driven by a timing line (ns–µs class; verify datasheets) |
| Two units with independent LOs | **One LO synthesiser** feeding both mixers — common-LO coherence; FMCW range correlation restored |
| 70 MHz 2nd-IF bandwidth limit | Single conversion; bandwidth limited by RF/IF filters and LimeSDR (≤40 MHz) |
| Low IF (≤440 MHz), image close in | High IF (~1.2 GHz) places image 2.4 GHz from RF — easy PCB filtering |
| 200 mW out, class-A external PA | Board delivers driver-level output to a PA; on-board GaN PA in a later revision |
| Uncalibrated MON, 3.3 V UART control | RMS power detector, temperature sensors, MCU over USB on the rotating head |
| +55 °C case, amateur-only sales terms | Own thermal design; distributor parts (subject to export terms) |

## Frequency plan (illustrative, not an approved frequency)

- LimeSDR IF: 1.20 GHz centre (chirp ≤ 20 MHz).
- LO: 8.95 GHz, fundamental from the synthesiser.
- RF: 10.15 GHz (LO + IF); image 7.75 GHz; LO 1.2 GHz below RF.
- Check: Lime TX harmonics (2.4, 3.6 GHz) mix to 6.55/11.35 GHz and
  5.35/12.55 GHz — out of band, removed by the RF band-pass filter.
- The RF filter needs strong rejection at 8.95 GHz (LO leakage) and 7.75 GHz
  (image); target ≥ 40 dB each, to be confirmed by EM simulation.

## Block diagram

```text
 10 MHz ref in ──► clock buffer ──► LMX2595 OSCin
                       └──────────► LimeSDR REF (CMOS, U.FL)

                LMX2595 8.95 GHz ── RFoutA ──► TX mixer LO
                                 └─ RFoutB ──► RX mixer LO

TX: Lime TX ─► LPF ─► IF blanking switch (HMC8038) ─► LTC5552 up
    ─► RF BPF ─► RF blanking switch (ADRF5020) ─► driver amp ─► RF BPF
    ─► coupler ─► TX OUT (SMA, to PA)          └─► LTC5596 detector
                                                └─► burst-sample port

RX: RX IN (SMA, from antenna/limiter) ─► RX blanking switch (ADRF5020)
    ─► CMD319C3 LNA ─► RF BPF ─► LTC5552 down ─► IF BPF ─► HMC8411 ─► Lime RX

Control: MCU (USB) ─ SPI LMX2595, switch drivers, PA enable/sequencing,
         TMP sensors, detector ADC, timing input from LimeSDR (TX gate)
Power:   48 V from slip ring ─► buck ─► LDOs (separate PLL, LNA, mixer rails)
```

## Candidate parts (Mouser Canada snapshot, CAD)

| Function | Part | Snapshot | Status |
|---|---|---|---|
| LO synthesiser | TI LMX2595RHAT (to 20 GHz, two outputs) | 2,521 stock, 265.95 | Available |
| Mixers ×2 | ADI LTC5552IUDB (3–20 GHz) | 10 stock, 65.92 | Low stock |
| LNA | Qorvo CMD319C3 (8–12 GHz) | 2,788 stock, 106.30 | Available |
| RF blanking ×2 | ADI ADRF5020 (SPDT, to 30 GHz) | 3,078 stock, 150.75 | Available |
| IF blanking | ADI HMC8038LP4CE (high-isolation, non-reflective) | 156 stock, 10.22 | Available; confirm range covers 1.2 GHz |
| IF gain | ADI HMC8411LP2FE (DC–8 GHz) | 1,432 stock, 99.88 | Available |
| Power detector | ADI LTC5596 (100 MHz–40 GHz RMS) | 3,315 stock, 104.62 | Available |
| **Driver amp** | HMC451LP3E / HMC441LP3E | 0 stock / restricted | **Open: no stocked X-band driver found** |
| PA (off-board, rev A) | Kuhne MKU PA 3CM-2W C, or Qorvo QPA2610 EVB | €505 / CAD 1,863 | Connectorised |
| PA (on-board, rev B) | Qorvo QPM2637 FEM (4 W, T/R switch, LNA) | restricted, 0 stock | Future |

Synthesiser output power, mixer LO-drive and conversion-loss figures must be
taken from the datasheets during schematic capture; the gain plan below uses
placeholders until then.

## Gain plan to fill in

| Stage | TX target | RX target |
|---|---|---|
| Lime port | ~0 dBm IF | to Lime RX ≤ −15 dBm peak |
| Mixer | conversion loss from datasheet | conversion loss from datasheet |
| Driver / LNA | reach +17 dBm at TX OUT (Kuhne PA P1dB input) | NF budget ≤ 2 dB at RX IN |
| Filters/switches | insertion loss from EM sim + datasheets | idem |

## Remaining physics: TX noise during listening

Even with a common LO, the PA radiates its own amplified noise between
pulses. A rough figure is −148 dBm/Hz at the PA output (≈6 dB NF, 20 dB
gain); through a ~20 dB circulator this is ~5 dB above the receiver floor.
Options: separate TX/RX antennas (preferred), or accept ~5 dB, or gate the PA
drain (slow; not a pulse gate). The board's RF blanking switch removes the
upstream converter noise.

FMCW becomes viable with a common LO, but LimeSDR TX and RX synthesisers are
separate; their residual phase noise at 1.2 GHz is not correlated. Measure
before choosing FMCW over pulse compression.

## PCB invariants (tool-neutral)

- 4-layer hybrid: L1 low-loss RF laminate (RO4350B-class, ~0.25 mm) over
  solid L2 ground; L3 power; L4 control.
- 50 Ω grounded coplanar waveguide; via fences ≤ λ/10 (~1.5 mm at 10 GHz in
  the dielectric — confirm with field solver).
- Separate shielded cavities: LO, TX, RX, IF, digital/power. Shield-can
  footprints on L1 ground walls.
- Printed edge-coupled or hairpin BPFs EM-simulated (e.g. openEMS), with
  tuning-pad allowances.
- Edge-launch SMA (or 2.92 mm) for TX OUT, RX IN, burst-sample and LO-test
  ports; SMA for IFs and reference.
- No digital routing under RF; MCU and switching regulator in their own can.
- Hardware TX inhibit: blanking switches default to isolation on power-up,
  MCU reset and loss of LO lock.

## Build vs buy ladder

Ordered from least custom design to most. Check prices, stock and export
terms at order time.

| Option | Custom design needed | Coherent TX/RX | Notes |
|---|---|---|---|
| **1. ADI EVAL-CN0566 "Phaser"** (10.0–10.5 GHz, Raspberry Pi hat, PlutoSDR IF ~2.2 GHz) | None for RF; software only | Yes (one LO for TX and RX) | Best first step. FMCW demos already exist. TX output is low power, and the on-board 8-element array is receive-only. Swap Pluto for the LimeSDR (2.2 GHz IF is in range) or keep Pluto. |
| **2. CN0566 + connectorised PA + dish/horn** | Interconnect, bias sequencer and rotating-head interface board | Yes | Gets range by bolting a Kuhne 2W C (or similar) on the TX port and a separate RX antenna. Least custom design that is still a radar. |
| **3. Connectorised Mini-Circuits-style chain** (e.g. ZX05-153MH-S+ 3.2–15 GHz mixers, ZX60-series amplifiers, cavity BPFs, LMX2595 or ADF4371-class synth module) | Only a power/control board | Yes, if one LO is split | Flexible and easy to measure; bulky and lossy, with many SMA joints that are a reliability risk when spinning. |
| **4. Two Kuhne MKU 10 G5 + PA** | Interface board | No (coherent on receive only) | See the [Kuhne evaluation](../../docs/kuhne-mku-10-g5-evaluation.md); amateur-only sales terms. |
| **5. This custom single board** | Full X-band PCB, filters and EM simulation | Yes, full duplex | Best final performance and size; highest risk and needs ≥12 GHz test equipment. |

**Recommendation:**
- **Buy the CN0566 first**, together with the off-board PA (option 2), to
  prove the signal chain, the software and the scan mechanics.
- **Design the rotating-head interface board**: PoE/48 V power, motor
  driver, PA sequencing and TX inhibit. This is the only board needed early,
  and it is all low-frequency work.
- **Move to option 5 only after measurements** show exactly which CN0566
  limits matter for rain detection: TX power path, IF bandwidth and
  receive-only array.

## Development stages

1. **Eval-board chain:** LMX2595EVM + LTC5552 evaluation boards + connectorised
   filters with the LimeSDR; measure leakage, phase noise, image.
2. **Rev A board:** LO, mixers, filters, switches, LNA, detector, MCU; PA
   off-board. Tests: S-parameters, conversion gain, image/LO rejection,
   blanking isolation and speed, coherence.
3. **Rev B board:** add on-board GaN PA/FEM once a part can be sourced.

Test equipment needed: spectrum analyser and VNA to ≥ 12 GHz, power sensor,
attenuators and 50 Ω loads rated ≥ 5 W. Transmission into an antenna remains
subject to [safety and regulatory](../../docs/safety-regulatory.md).
