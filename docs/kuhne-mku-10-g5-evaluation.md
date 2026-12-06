# Kuhne MKU 10 G5 evaluation for the rain radar

**Verdict:** usable as an off-the-shelf X-band converter, but **not as a
single radar front end**. It is a half-duplex amateur transverter with one
shared IF port and millisecond PTT sequencing. The workable arrangement is
**two units** — one held permanently in transmit, one permanently in receive —
sharing a 10 MHz reference, with **separate TX and RX antennas** and pulse
compression timed by the LimeSDR. Everything below is from Kuhne documents
(see [datasheets](datasheets/kuhne-mku-10-g5/README.md)) plus our analysis;
nothing has been measured.

## Key specifications (manual V1.3, 02.05.2023)

| Parameter | Value | Radar relevance |
|---|---|---|
| RF range | 10000–10500 MHz, 1 MHz steps via serial | Covers the chosen band |
| IF range | 28–440 MHz, 1 MHz steps; RX and TX set independently | LimeSDR Mini 2.0 covers this directly |
| Usable bandwidth | **70 MHz**, set by 2nd-IF filter at 2400 MHz | Ample for a 20 MHz chirp |
| Conversion | Double conversion IF → 2400 MHz → RF | Spur plan must be checked for the chosen IF |
| IF ports | **One shared IF in/out SMA** | Single unit cannot TX and RX simultaneously |
| RF ports | Separate RF OUT (TX) and RF IN (RX) SMA | Convenient for separate antennas |
| IF drive | 0.5–5 W standard; **~1 mW for 200 mW out in low-power IF mode** (CON1 pin 13 to GND) | Use low-power mode with the LimeSDR |
| TX output | min. 200 mW (+23 dBm) | Needs external PA for watts |
| TX harmonics / spurious | typ. 48 dB / 50 dB at 200 mW | Output filter likely needed |
| TX IM3 | 39 dBc @ 50 mW, 20 dBc @ 200 mW PEP | Constant-envelope chirp tolerates compression; back off for cleaner spectrum |
| RX gain / NF | typ. 25 dB / 1.3 dB | Good; external LNA only for long feed runs |
| Image rejection | typ. 60 / 70 / 80 dB at 28 / 144 / 432 MHz IF | Favour a high IF (≈370–440 MHz) |
| RX OIP3 | typ. +5 dBm | Strong leakage/clutter can compress; check |
| LO phase noise | −94 @1 kHz, −103 @10 kHz, −105 @100 kHz, −123 dBc/Hz @1 MHz | Sets Doppler and leakage-noise limits (below) |
| LO stability | ±0.5 ppm without reference | Lock to external reference |
| Ext. reference | 10 MHz, 2–10 mW into 50 Ω, sine or square, max 2.0 Vpp, SMA | Different level from LimeSDR input (below) |
| Status outputs | LD (PLL lock, 3.3 V via 330 Ω), MON (uncalibrated forward-power DC) | Log both per scan |
| Control | PTT to GND (max 3.3 V) or DC on IF centre; UART 3.3 V 9600 8N1 | Needs a head controller |
| Sequencer | SW OUT1 (+12 V, 0.4 A) and SW OUT2 (to GND, 0.4 A), **20–99 ms** delay | Far too slow for pulse gating |
| Supply | 12–14 V; typ. 300 mA RX / 500 mA TX (shop page says typ. 580 mA) | ≈4–8 W per unit |
| Thermal | max case **+55 °C**; TX disabled above +65 °C | Critical inside a sun-loaded radome |
| Mechanics | 100 × 80 × 14 mm milled aluminium, 370 g, 3.2 mm holes, 2.54 mm headers | Fits the rotating head |
| Price | €749 incl. 19% VAT (€629.41 net), in stock (2026-12-05) | Export price is net + freight/import |

Serial configuration (manual pp. 11–13): IF is three digits then `IR`/`IT` and
the setting number (e.g. `038IR2`); RF is five digits then `RR`/`RT` (e.g.
`10450RR1`); sequencer delays `D1`–`D4` (e.g. `40D1`); `s` returns status and
`v` firmware version. Frequencies are configured by the **lower band edge**;
the usable span is the next 70 MHz. The setting in use is selected by the
CON1 pin 17–26 straps, separately for RX and TX.

## Why one unit is not enough

- **Shared IF port.** In low-power IF mode the TX drive is routed through the
  RX IF path, so RX and TX cannot run at the same time.
- **Switching speed.** TX/RX changes the LO setting and switches an IF relay;
  the external sequencer runs at 20–99 ms. Pulse radar needs microsecond
  transitions (a 20 ms switch would blank ~3,000 km of range).
- **FMCW through one unit** is impossible for the same reason.

## Recommended configuration: two units, pulse compression

```text
                       10 MHz GPSDO/OCXO + distribution
                    /              |                  \
           LimeSDR REF in    MKU#1 REF          MKU#2 REF
LimeSDR TX -> LPF -> pad -> MKU#1 IF (TX held, low-power IF)
             MKU#1 RF OUT -> pad -> PA 3CM-2W C -> coupler -> BPF -> TX antenna
                                                    |
                                     burst sample (heavily padded) --+
RX antenna -> limiter -> (combiner) <--------------------------------+
           -> MKU#2 RF IN (RX held) -> MKU#2 IF -> filter -> LimeSDR RX
```

- **Pulse gating by waveform.** Keep MKU#1 in TX for the whole scan; the
  LimeSDR sends zero amplitude between chirped pulses. No PTT activity per
  pulse.
- **Coherent-on-receive.** The two units have independent LO PLLs locked to
  the same reference, so their relative phase wanders. Feed a small coupled
  sample of each transmitted pulse into the RX path (or use the measured
  antenna leakage) and correct each pulse's phase in software, as Doppler
  magnetron radars do. A rough integration of the published phase-noise
  curve over one pulse-repetition interval (PRF ≈ 2.75 kHz) suggests well
  under 1° rms per unit — small for weather Doppler — but **must be measured**.
- **Separate antennas.** In the listen period the TX chain still radiates its
  amplified noise floor. A rough estimate puts the TX-chain output noise near
  −120 dBm/Hz; a circulator's ~20 dB isolation would leave it ~30 dB above
  the receiver's thermal floor (≈ −173 dBm/Hz with 1.3 dB NF). About 60 dB
  antenna-to-antenna isolation brings it below the floor. Alternatively add a
  fast TX blanking switch ahead of the PA, accepting some residual PA noise.
- **FMCW is not recommended** with this hardware: with uncorrelated LOs there
  is no range-correlation cancellation, so leakage × phase noise (e.g.
  −27 dBm leakage × −105 dBc/Hz) sits ~40 dB above thermal noise.

## Interface mismatches to solve

| Item | Kuhne | LimeSDR Mini 2.0 / PA | Action |
|---|---|---|---|
| 10 MHz reference | 2–10 mW into 50 Ω, ≤2 Vpp, SMA | U.FL input, 10–52 MHz, 1.8–3.3 V logic ([docs](https://myriadrf.org/projects/limesdr-mini-2-0/user/clock.html)) | Distribution with one CMOS and two 50 Ω outputs; confirm LimeSuiteNG external-reference setting |
| IF drive | ~1 mW (0 dBm) in low-power mode | Lime TX output exceeds this | Fixed pad + LPF for Lime harmonics |
| Transverter → PA | +23 dBm out | PA 3CM-2W C: P1dB input typ. +17 dBm, **max +20 dBm** | ≥6 dB 1 W pad or reduce TX-gain pot; verify with power meter |
| PTT via IF centre | +3–12 V DC on IF triggers TX | Lime ports | DC block on IF; use the PTT pin instead |
| Control | 3.3 V UART, PTT, LD, MON, pin 13 | Pi is fixed below the rotary joint | Head controller on the rotating USB hub |

## Other parts needed

| Item | Qty | Candidate / note | Indicative cost |
|---|---|---|---|
| MKU 10 G5 transverter | 2 | TX unit + RX unit | €629 net each |
| PA | 1 | **MKU PA 3CM-2W C**: 10.0–10.5 GHz, ≥2 W sat, 20 dB gain, class A, max 1.5 A at 9–14 V, 50 × 30 × 17 mm, over-temp shutdown 65 °C, lead time on request | €424 net |
| PA (rejected) | – | MKU PA 3CM-8W A: only 10300–10400 MHz, ~4 A at 13.8 V — too much head power | €999 net |
| 10 MHz reference + distribution | 1 | GPSDO or OCXO; 3 outputs with levels above | A$150–450 |
| Antennas | 2 | TX and RX dishes/horns side-by-side on the elevation axis; ≥60 dB isolation target | A$400–1,600 (replaces single dish) |
| RX limiter | 1 | X-band SMA limiter ahead of MKU#2 (RX max input not specified by Kuhne) | A$150–500 |
| TX output BPF | 1 | Cavity/waveguide BPF to improve 40–50 dB harmonic/spur figures | A$150–600 |
| Directional coupler + pads | 1 set | Burst sample for coherent-on-receive, PA forward monitor | A$150–400 |
| IF filters, pads, DC blocks | set | LPF on Lime TX, BPF on RX IF, 0 dBm drive pad, 6 dB 1 W PA pad | A$150–350 |
| Head controller | 1 | USB hub + MCU (or 2 × 3.3 V USB-UART); drives PTT, pin 13, PA enable; reads LD/MON/temperature | custom PCB |
| Head power | 1 | 48 V across slip ring → 13.8 V buck (~4 A) with soft-start and fusing | custom PCB |
| Thermal | set | Heatsinks + fans for both transverters and PA; keep cases <55 °C in radome | A$100–300 |
| RF cabling | set | 10 GHz-rated semi-rigid/flex SMA | A$150–400 |

Head power estimate: 2 × transverter (~4–7 W each) + PA (≤21 W class A,
continuous) + LimeSDR + controller ≈ **35–45 W** on the rotating head, before
conversion losses. This fits inside a PoE Type 4 budget only with careful
motor/Pi budgeting; consider disabling the PA supply between scans (not per
pulse).

At 2 W instead of the 4 W baseline, sensitivity falls by 3 dB.

## Revised converter/PA cost (off-the-shelf route)

2 × MKU 10 G5 + MKU PA 3CM-2W C ≈ €1,683 net (≈ A$2,800–3,000 at
1.65–1.75 AUD/EUR), before freight, import GST and the ancillary parts
above. This replaces the custom converter and GaN PA lines of the earlier
estimate.

## Licensing and supplier conditions

- Kuhne states MKU transverters and PAs are **sold only to licensed radio
  amateurs or EMC-competent companies**, are intended for amateur radio, and
  are "not designed for industrial applications" (special versions on
  request).
- A weather-sensing purpose may not fall within amateur licence conditions.
  Resolve this with ACMA before any radiated test; see
  [safety and regulatory](safety-regulatory.md).

## Effect on the KiCad branch

With Kuhne modules handling 10 GHz conversion, the first board to design is a
low-frequency **rotating-head interface board** (USB hub, MCU, 13.8 V supply,
PA enable, reference distribution, transverter control headers), not an X-band
converter. The custom X-band board remains a later option.

## Bench tests before purchase commitment of the full set

1. Single unit into a dummy load: TX spectrum with a 20 MHz chirp at the
   chosen IF, spurs, harmonics, MON curve.
2. Two units on a shared reference: relative phase drift per PRI and over
   minutes; LD behaviour on reference loss.
3. TX-chain output noise during zero-amplitude intervals; antenna isolation.
4. Thermal: case temperature vs. ambient at full TX duty in a closed radome.
5. Lime → MKU drive level and PA drive margin (≤ +20 dBm input).
