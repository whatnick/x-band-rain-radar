# Off-the-shelf motion control

Separate motor drive from output-angle measurement. A printer board knows
how many steps it sent. Even a closed-loop motor-shaft encoder cannot detect
belt slip or backlash at the reflector; keep the axis encoder independent.

| Hardware | What it provides | Fit |
|---|---|---|
| [Waveshare Stepper Motor HAT](https://www.waveshare.com/wiki/Stepper_Motor_HAT) | Stack-on Pi board with two DRV8825 stepper channels | Power stage only for this purpose; no documented axis encoder interface. Check 40-pin header and Pi power conflicts if using CN0566. |
| [BIGTREETECH SKR Pico](https://github.com/bigtreetech/SKR-Pico) | RP2040 3D-printer board with four onboard TMC2209 drivers and USB to the Pi | Best printer-board candidate for integrated stepper power stages. Stock printer configuration does not provide our output-axis tracking or continuous scan protocol. Verify spare inputs, watchdog and a board-specific firmware port first. |
| [BIGTREETECH S42B](https://github.com/bigtreetech/BIGTREETECH-Stepper-Motor-Driver/tree/master/S42B) | Closed-loop stepper drive with motor-shaft feedback | Can reduce lost motor steps, but does not measure dish angle after the belt. Not a Pi HAT. |
| [DFRobot DFR0592](https://wiki.dfrobot.com/dfr0592/docs/19834) | Pi HAT with two brushed DC PWM outputs and encoder inputs; 7–12 V, 1.2 A continuous per channel | Closest stack-on DC option for a light jig. The published API reports encoder speed; do not assume it exposes unwrapped position or has the required stop behaviour. |
| [Basicmicro RoboClaw 2×7 A](https://www.basicmicro.com/roboclaw-2x7a-motor-controller_p_55.html) | USB/serial brushed DC controller with two quadrature inputs and local closed-loop speed/position modes | If using a geared DC motor, this is a closer ready-made feedback solution than a printer board. Use an output-axis encoder if the loop can tolerate the drivetrain backlash; verify command timeout, current, regeneration and tuning. Not a stack-on HAT. |

For the [first bench implementation](../../firmware/azimuth/README.md),
use the Pico, a standalone step/dir carrier and an AS5600. That leaves the
Pi header free, reuses printer motors/belts, and lets the team characterize
the axis encoder independently of printer firmware. Move to SKR Pico if
driver integration is valuable, or revisit a geared DC servo if continuous
low-speed ripple, noise or loaded torque makes the stepper a poor fit.
