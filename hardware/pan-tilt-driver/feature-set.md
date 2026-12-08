# Radar pan-tilt driver: custom feature set

Status: requirements and a rev A schematic capture ([kicad/](kicad/)). It has
not been reviewed, laid out, built or safety-assessed.

## Why no COTS board fits

The [survey](../poe-motor-hat/off-the-shelf.md) found boards that cover parts
of the problem. None covers all of these needs together:

| Need | Printer boards (SKR Pico, Octopus) | Pi stepper HATs | Closed-loop steppers (S42B) | RoboClaw-class DC |
|---|---|---|---|---|
| Absolute encoder on the **driven axis** (after the belt) | No (endstops only) | No | Motor shaft only | Quadrature only, no absolute |
| Continuous azimuth with multi-turn tracking | Firmware is linear-axis | No | No | Partial |
| Gravity-safe elevation (brake, hardware limit gating) | No | No | No | No |
| Hardware watchdog removing drive and TX permit | No | No | No | Command timeout only |
| Isolated TX-permit output tied to motion health | No | No | No | No |
| Angle timestamped against radar pulse / PPS | No | No | No | No |

The board is therefore custom. It keeps proven power stages (TMC2209, as on
printer boards) and adds the radar-specific supervision around them.

## Rev A feature set

| Block | Feature | Rationale |
|---|---|---|
| Power | 24 V input, fuse, reverse-polarity P-FET, TVS, bulk capacitance | Fed from the head's PoE PD/converter; the board is not a PoE PD. |
| Power | INA226 input voltage/current telemetry with alert | Measures motion load against the PoE budget; detects stalls or brake faults. |
| Power | 24 V to 5 V buck, Schottky into Pico VSYS | Encoders and logic. |
| Control | Raspberry Pi Pico 2 (RP2350) module, USB to the head Pi | Reuses the [azimuth bench firmware](../../firmware/azimuth/README.md); PIO for step generation and SSI/BiSS. |
| Drives | Two TMC2209 channels (AZ, EL) on a shared UART | Quiet low-speed motion, StallGuard diagnostics and UART current setting; printer-market NEMA17 motors. |
| Feedback | Two SSI/BiSS-C absolute encoder ports over RS-422, PTC-fused 5 V | Driven-axis angle with cable noise immunity; magnetic ring or off-axis encoders accommodate the azimuth through-bore. |
| Feedback | AZ and EL home inputs (24 V PNP or switch, opto-isolated) | Independent index for turn counting and encoder commissioning. |
| Safety | Normally-closed E-stop and elevation final-limit current loops | An open or unplugged harness is a fault. |
| Safety | Window watchdog (TPS3430) resetting the MCU | Hardware removes motion and TX permit if firmware stalls. |
| Safety | Gate logic: `MOTION_OK = WDO_N & ESTOP_OK`; drives enabled only by request AND `MOTION_OK` (AND `EL_LIMIT_OK` for EL) | Firmware cannot override hardware faults. |
| Safety | Spring-applied elevation brake output, released only while EL drive is permitted | Power loss or fault does not drop the dish under gravity. |
| Safety | Opto-isolated `TX_PERMIT` output = `TX_REQ & MOTION_OK` | The PA chain is inhibited when the scanner is unhealthy; separate from pulse gating. |
| Timing | `PULSE_SYNC` and `PPS_SYNC` Schmitt inputs | Angle latched at each pulse/chirp and aligned to the Pi clock. |
| Comms | Auxiliary RS-485 (switchable termination) | Optional fixed-side azimuth node if the AZ motor sits below the slip ring. |
| Status | TCA9534 read-back of safety states, role straps, alert and LED | Firmware can report *why* motion is inhibited. |

## Deliberately excluded from rev A

- PoE PD, isolation and the head 12 V/5 V rails: belongs to the
  [PoE design brief](../poe-motor-hat/design-brief.md).
- BLDC/servo drive: revisit if stepper ripple or torque is unacceptable.
- Certified safety functions: the interlock is fail-safe by design but
  unverified; a site risk assessment decides what is required.

## Open decisions

1. Motor sizing from measured payload, inertia, belt ratio and scan rate.
   TMC2209 (about 2 A RMS) may be too small; TMC5160 with external FETs is the
   upgrade path.
2. Encoder product and protocol (SSI vs BiSS-C, resolution, through-bore).
3. Where the AZ motor sits relative to the slip ring (sets AUX RS-485 use).
4. Watchdog window capacitors, brake voltage/current, connector sealing and
   the enclosure. Then PCB layout and an unloaded bench bring-up.
