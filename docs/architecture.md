# System architecture

## Objectives and scope

- Experimentally observe precipitation in azimuth, with optional elevation
  scans and Doppler, from a tower-mounted, weather-protected installation.
- Use a LimeSDR Mini 2.0 with a Raspberry Pi host and external X-band RF
  conversion; log raw data and produce calibrated weather-radar products.
- Reuse experience from a previously modified Furuno marine radar on a
  telecommunications tower. Its precise model, changes, antenna and pedestal
  interfaces remain unknown; no compatibility is assumed.
- Build an open, reproducible prototype, not an operational safety service.

## Frequency and signal chain

The manufacturer's specification lists 10 MHz to 3.5 GHz, one TX and one RX,
30.72 MSPS, up to 40 MHz RF bandwidth and a USB 3.0 **Type-A plug**. An
adapter or cable is required for a Type-C-based rotary interconnect.

Illustrative frequency plan, not an approved operating frequency:

| Signal | Example |
|---|---:|
| Lime complex IF centre | 1.20 GHz |
| Common conversion LO | 8.95 GHz |
| Desired upper sideband | 10.15 GHz |
| Other sideband | 7.75 GHz |
| Illustrative signal bandwidth | 20 MHz |

The proposed converter has filtered TX upconversion, a PA and directional
monitoring; a protected RX path has an LNA, filtering and downconversion.
Selection of mixer, PA, LNA, filter, limiter, antenna and PCB stackup requires
10.15 GHz specifications, measured interface levels, thermal design, harmonic
and image budgets, and supplier availability. Shared reference clocks do not
by themselves guarantee deterministic phase or low leakage.

Candidate RF architectures:

1. **Pulse compression:** transmit chirped pulses through a suitable antenna
   switch or circulator, protect/blank the receiver during transmit, then
   matched-filter the return. Pulses cause a near-range blind interval.
2. **FMCW:** continuous TX and RX, with analog or digital dechirp. Strong
   leakage, reflections and phase noise may mask weak returns; SDR ADC clipping
   cannot be repaired by subsequent digital subtraction.

Neither a shared antenna nor any amplifier or switch is assumed compatible
until return loss, power handling, recovery time and isolation are measured.
Transmit gating must use a supported fast RF-enable or input switch; do not
assume an amplifier supply can be switched at pulse rate. The PA must default
off if control, power, clock, temperature or RF protection is lost.

## Data and control

- Keep a continuous, integrity-checked sample stream with sample counters,
  timestamp mapping, configuration, calibrated encoder angle and health data.
- Resolve waveform generation, USB throughput, sample loss reporting and timing
  support on the actual LimeSuite/gateware version before committing to a PRF.
- A common frequency reference is a candidate; verify the Mini's allowed
  reference input and phase stability across the entire chain. GPS time/PPS
  and per-pulse timing are separate requirements.
- Range compression, clutter rejection, Doppler estimation and calibration
  run in host software or, if needed, in FPGA gateware. Store raw IQ locally
  first; weather products can be uploaded over 5G later.

## Physical boundaries

- **Rotating:** LimeSDR, converter, amplifier, antenna and RF protection.
- **Fixed:** Pi, motor/power interface and 5G backhaul; USB and power cross
  the azimuth rotary joint. Elevation motion uses rated flexible cabling.
- **Fallback:** Pi and SDR both rotate; PoE/Ethernet or separate DC/Ethernet
  crosses an Ethernet-rated rotary joint, avoiding USB across it.

Document actual pinouts, frame datums, impedance, power and thermal interfaces
independently of a CAD package before creating schematic or mechanical files.
