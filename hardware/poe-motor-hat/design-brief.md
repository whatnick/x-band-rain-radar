# Pi azimuth/elevation controller: initial design brief

Status: architecture and a single-axis [bench controller](../../firmware/azimuth/README.md).
No installed-system driver, schematic, HAT compliance, positioning accuracy
or outdoor suitability is established.

## Parallel development

- Electronics branch: `feature/pi-az-el-motor-control`.
- Mechanical branch: `feature/freecad-scan-mechanics`.
- Use the [merged mechanical concept](../../mechanical/freecad/README.md) for
  azimuth/elevation datums; it does not prescribe a reduction or drive.
- Keep electrical work here and in `firmware/`; mechanical ideation belongs
  under `mechanical/` on its branch. Agree interfaces before PCB placement.

## Baseline to investigate

Use two stepper axes for the first bench rig. Reuse 3D-printer-market motors,
timing belts, pulleys and homing switches where their torque, backlash and
lifetime are suitable. Do not select a motor from frame size alone.

The Pi handles scan plans, networking and angle logging; a separate MCU
generates step pulses, timestamps encoder readings, supervises faults and
will hold TX inhibit on reset or loss of the Pi heartbeat in the integrated
controller. Linux scheduling is not the motor pulse generator. The bench
uses a USB-to-UART adapter; the Pi-header/HAT interface remains undecided.

For mechanical exploration, investigate the recent rotating-Pi/Ethernet-joint
variant alongside the repository's fixed-Pi/USB-joint baseline. Do not mix
their wiring assumptions. With the Pi rotating, a stationary MCU and azimuth
driver avoid carrying motor phase wiring across the joint; the command/data
link to the rotating host and elevation electronics must then be designed.
Wi-Fi is not an assumed control link.

## Positioning choices

| Candidate | What it provides | Limitations and evaluation |
|---|---|---|
| Printer stepper, belt reduction, home switch | Low-cost motion prototype using available hardware | Open-loop step counts are not measured position; test missed steps, belt compliance and backlash. |
| Stepper plus output-axis magnetic absolute encoder | Measured angle after the belt/gearing; preferred prototype direction | Check magnet concentricity, shaft tilt, interference, latency and calibrated angular accuracy. Encoder bit depth is not accuracy. |
| Output-axis incremental optical/quadrature encoder plus index/home | High-rate relative position feedback | Home after startup; counter/timestamp capture belongs in MCU hardware. Protect optics from condensation. |
| Integrated closed-loop stepper drive plus output-axis encoder | Off-the-shelf motor-loop closure reduces custom driver work | Motor-shaft feedback alone cannot measure belt/gear errors; check status output and deterministic command interface. |
| BLDC servo with absolute output feedback | Candidate for smoother continuous azimuth motion | More cost and tuning; validate low-speed cogging, holding torque, EMI and braking. |
| Absolute optical ring encoder | Higher-end axis feedback candidate | Cost, mounting runout, contamination and calibration requirements. |

Printer driver modules (for example TMC2209-class), higher-voltage external
stepper drives and integrated servo drives are candidates, not selected
parts. Obtain current datasheets and motor curves before committing supply
voltage, current limits, logic levels or cooling.

## Motor and feedback interfaces to freeze with mechanics

| Interface | Initial invariant / open decision |
|---|---|
| Axes | Z-up azimuth; elevation about local Y. Record positive direction, zero and calibration convention explicitly. |
| Azimuth | Continuous travel candidate; output bearing encoder plus independent home/index. Track turn count separately from single-turn absolute position. |
| Elevation | Limited travel with output encoder, independent end limits and mechanical stops. Choose range from antenna/cable sweep. |
| Motors | Record winding current, inductance, torque-speed curve, shaft/pulley, reduction and mounting pattern. |
| Feedback | Position measured at driven axis, not inferred from commanded microsteps. Define timestamp uncertainty and angle-at-sample alignment. |
| Cabling | Keep encoder and RF wiring clear of motor phases; choose differential signalling or local conversion for long/noisy runs. |
| Failure state | TX inhibit, controlled stop where possible, then safe holding/brake strategy. Removing power must not drop elevation under gravity. |
| Homing | Low-speed approach, release/re-approach and bounded timeout/travel; no blind full-speed search. |

Motor sizing requires payload mass, centre-of-gravity offset, inertia,
friction, acceleration, belt ratio/efficiency and external loads. Calculate
elevation gravity torque as `m * g * offset * sin(angle)` with the angle
convention stated; add acceleration `J * alpha` and friction before margin.
Balance the payload first. A stationary radome carries wind load, but the
pedestal still needs a structural assessment.

## Power and safety partition

- Negotiate PoE before enabling loads. Derive separate protected Pi, head and
  motor rails; do not connect a nominal 48 V input to a driver without checking
  its operating and transient voltage ratings.
- Measure simultaneous motion, holding-current, SDR and PA load against the
  usable PD budget after conversion losses. Include motor regeneration,
  brownout, inrush and load shedding.
- Default driver enables and PA permit to the safe state in hardware.
  Independent limits, watchdog and overtemperature handling must not rely
  solely on a Pi application.
- Define encoder-disconnect, implausible position, motor stall, limit fault,
  communication loss and emergency-stop responses before writing firmware.
- Keep PA pulse gating separate from a motion/health TX-permit signal.

## Next design gates

1. Measure available printer hardware and build a stationary, low-energy
   single-axis test jig with an output-axis encoder.
2. Freeze payload, angular speed/acceleration, dwell time, pointing-error
   budget, elevation travel and rotary-joint placement with mechanics.
3. Compare a purchased MCU/driver assembly against a custom Pi interface
   carrier; minimise custom power-stage design for the first prototype.
4. Capture schematic only after motor/driver/encoder, rail and fault-interface
   selection. Confirm the occupied Pi header if a CN0566 kit is used.
5. Test homing repeatability, missed-motion detection, backlash, timestamp
   alignment, thermal behaviour and safe stops before integrating RF.

See [power budget](../../docs/power-networking.md) and
[mechanical constraints](../../docs/mechanics.md).
