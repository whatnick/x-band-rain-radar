# Pan-tilt driver: tool-neutral design invariants

These rules let the board be rebuilt in another KiCad release or ECAD tool.
[`kicad/generate_schematic.py`](kicad/generate_schematic.py) is the
net-level source of truth; the `.kicad_sch` files are generated from it.

## Rails

| Net | Source | Limits |
|---|---|---|
| `VIN_RAW` → `VIN_FUSED` → `VIN_PROT` | 24 V terminal, 5 A fuse, P-FET reverse protection (15 V gate clamp), SMBJ26A | Regulated 24 V only: TMC2209 VS ≤ 29 V, AP63205 VIN ≤ 32 V. |
| `+24V` | `VIN_PROT` via 10 mΩ INA226 shunt | Motors, brake, safety loops (via 4k7) and home sensors (via 100 mA PTC). |
| `+5V` | AP63205 buck | Encoders (200 mA PTC each), Pico VSYS through Schottky. |
| `+3V3` | Pico on-board regulator | All logic. Do not exceed the Pico 3V3 output budget. |

## Hardware safety logic (must survive any re-implementation)

```
MOTION_OK   = WDO_N AND ESTOP_OK
AZ_DRIVE_OK = AZ_EN_REQ AND MOTION_OK            -> BSS138 pulls TMC ENN low
EL_DRIVE_OK = EL_EN_REQ AND MOTION_OK AND EL_LIMIT_OK
BRAKE_ON    = EL_DRIVE_OK AND BRAKE_REQ           -> low-side FET releases brake
TX_PERMIT   = TX_REQ AND MOTION_OK                -> isolated TLP291 output
```

- Every `*_REQ` has a 100 k pull-down; `ENN` has a pull-up (driver off).
- `ESTOP` and `EL_LIMIT` are normally-closed loops; open = fault.
- `WDO_N` also drives Pico `RUN`.

## MCU pin map (Pico 2 GPIO)

| GPIO | Net | GPIO | Net |
|---|---|---|---|
| 0/1 | AUX485 TX/RX | 14/15 | EL encoder CLK/DATA |
| 2/3 | AZ STEP/DIR | 16 | Watchdog WDI |
| 4/5 | EL STEP/DIR | 17 | BRAKE_REQ |
| 6/7 | AZ/EL EN_REQ | 18 | TX_REQ |
| 8/9 | TMC UART TX (1 k) / RX | 19 | PPS_SYNC |
| 10/11 | AZ/EL DIAG | 20 | AUX485 DE |
| 12/13 | AZ encoder CLK/DATA | 21/22 | AZ/EL HOME |
| 26/27 | I²C SDA/SCL | 28 | PULSE_SYNC |

I²C: INA226 at 0x40, TCA9534 at 0x20. TMC2209 UART addresses: AZ 0, EL 1.

## Connectors

| Ref name | Pins |
|---|---|
| `24V_IN` (5.08 mm terminal) | VIN, GND |
| `AZ_MOTOR`, `EL_MOTOR` (XH-4) | A1, A2, B1, B2 |
| `AZ_ENCODER`, `EL_ENCODER` (GH-6) | 5V, GND, CLK+, CLK−, DATA+, DATA− |
| `ESTOP`, `ELLIM` (XH-2) | loop source, loop return |
| `AZHOME`, `ELHOME` (XH-3) | +24V_SENS, signal, GND |
| `EL_BRAKE` (XH-2) | +24V, BRAKE_N |
| `TX_PERMIT` (XH-2) | isolated collector, emitter |
| `SYNC` (GH-4) | PULSE, GND, PPS, GND |
| `AUX_RS485` (XH-3) | A, B, GND |
| `I2C_BENCH` (GH-4, Qwiic order) | 3V3, SDA, SCL, GND |

## Layout invariants (for the next step)

Group the 24 V input, drivers and motor connectors on one edge with a solid
GND plane. Keep encoder, sync and safety connectors on the opposite edge.
Place the TMC2209 thermal pads over vias to an inner plane. Keep
`TX_PERMIT` creepage across the isolator.
