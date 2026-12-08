# Hardware

Planned boards; only the pan-tilt driver has a schematic capture (unreviewed). No PCB layouts exist yet.

| Directory | Intended design |
|---|---|
| [rf-converter-pa](rf-converter-pa/README.md) | Rotating 10 GHz converter, protected RX and PA |
| [poe-motor-hat](poe-motor-hat/README.md) | Fixed-side PoE PD, power and motor interface for Pi |
| [pan-tilt-driver](pan-tilt-driver/README.md) | Two-axis stepper driver, axis encoders, safety interlocks and TX permit (rev A schematic) |

Each future board should record its functional interfaces, stackup, mechanical
datums, source components, calibration and verification requirements in a
tool-neutral form alongside editable CAD sources. Avoid checking in
unvalidated Gerbers or claiming fabrication readiness.
