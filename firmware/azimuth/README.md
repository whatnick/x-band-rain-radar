# Continuous azimuth bench controller

The Pico generates STEP with hardware PWM and samples an AS5600 on the
**output axis** every 20 ms. The Pi sends speed commands and logs measured
angle, signed continuous counts and speed. The step rate ramps to the
requested velocity; encoder feedback checks following error but does not
trim the setpoint. This is a one-axis, low-energy bench prototype, not an
elevation, PoE, PA-enable, or tower-ready controller.

## Bench hardware

Use an [RP2040 Pico](https://micropython.org/download/RPI_PICO/) with
MicroPython, a [DRV8825 carrier](https://www.pololu.com/product/2133), a
printer-market bipolar stepper, a belt reduction and a 3.3 V-compatible
[AS5600 breakout](https://www.mouser.com/datasheet/2/588/AMS_AS5600_Datasheet_EN_v1-372293.pdf)
with a diametrically magnetized, centred magnet on the driven shaft. Keep
I²C local. If an annular ring or through-bore makes the on-axis magnet
impractical, a ring encoder with A/B/index and a hardware counter is the
better fit; it is not implemented here.

| Pico GPIO | Bench connection |
|---|---|
| GP14 / GP15 | Driver STEP / DIR |
| GP16 | Driver active-low ENABLE |
| GP17 | Carrier nSLEEP and nRESET tied together, with external 10 kΩ pull-down so the driver sleeps with the Pico absent or in reset |
| GP4 / GP5 | AS5600 SDA / SCL, pulled up to 3.3 V, not 5 V |
| GP0 / GP1 | UART TX / RX to a 3.3 V USB-to-UART adapter on the Pi (cross TX/RX) |

Use a shared logic ground and a separate, current-limited bench motor rail
with a physical power cut-off. Follow the carrier instructions for local
VMOT decoupling and coil current setup. For the Pololu DRV8825, leave nFAULT
unconnected in this wiring; do not strap nSLEEP to a permanent logic rail.
Check with the motor supply on and the Pico unpowered that the drive remains
off. Do not connect this bench circuit to the raw PoE rail or test with the
mounted dish until the stopping and load behaviour have been characterized.

## Commissioning and operation

1. Copy `controller.py` and `main.py` to the Pico. The checked-in configuration
   refuses `ARM`. With the drive supply off, turn the axis by hand and use
   `python software/azimuth_bench.py /dev/ttyUSB0` in a Pi environment with
   `pyserial` to check health, fixture zero and sign without arming. Use positive
   rotation about +Z as in the [mechanical model](../../mechanical/freecad/README.md).
2. Verify DIR, the actual motor steps × microsteps × reduction per output turn,
   encoder fixture zero, and encoder sign. The checked-in 12,800 steps/turn
   is an example, not the mechanical concept's measured reduction. Set
   `MOTION_COMMISSIONED = True` on the bench only after checking these
   settings, the power cut-off, and the idle STEP/enable levels.
3. Run the short, unloaded test below. Use `--seconds 0` to run until Ctrl-C
   only after checking the rig can rotate without twisting cables.
   Start at 0.5 RPM.

```text
python software/azimuth_bench.py /dev/ttyUSB0 0.5 --seconds 5
```

Protocol: 115200 baud, 8N1, LF-terminated `STATUS`, `ARM`, `RUN <rpm>`,
`PING` and `STOP`. `STATUS` returns `STATE state ticks_ms continuous_counts
wrapped_degrees measured_rpm step_hz`. The timestamp is the Pico's wrapping
local tick counter for the last accepted sample, not synchronized to the SDR.
The speed estimate is sample-to-sample and quantized. The encoder gives
single-turn absolute angle at startup; whole turns are accumulated only
while powered and tracking. A diagnostic `FAULT` report freezes the last
valid sample and requires reset after the cause has been cleared.

The driver comes up disarmed. `ARM` starts a 750 ms lease renewed by `PING`;
steps and drive enable drop on an expired lease, encoder I/O or magnet error,
sample gap, implausible jump, following error or `STOP`. The following test
uses a 500 ms window. A separate Pico watchdog resets the MCU if the loop
stalls. Disabling coils may let the axis coast: do not use this stop behaviour
on the gravity-loaded elevation axis. There is no safety-rated interlock.

Host-side verification: `python -m unittest discover -s tests -p test_azimuth.py`.
Physical validation still needs a scope or logic analyzer and a low-energy
jig: verify STEP timing, direction, one full encoder revolution, slip/stall
response, UART disconnect, power-cycle and independently removing Pico power.
