"""Generate the pan-tilt driver rev A KiCad 10 schematic from a net-level description.

Every symbol pin must be assigned to a net or marked no-connect; generation
fails otherwise. Symbols are copied from the installed KiCad 10 libraries so the
connectivity here is the tool-neutral source of truth (see ../design-invariants.md).

Run with any Python 3.10+:  python generate_schematic.py
"""

import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
import sexpr  # noqa: E402
from sexpr import Sym, find, first  # noqa: E402

KICAD_SYMBOLS = os.environ.get(
    "KICAD10_SYMBOL_DIR", r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
PROJECT = "pan-tilt-driver"
OUT = os.path.dirname(os.path.abspath(__file__))
NS = uuid.UUID("0b6c1f0e-7a2d-4f43-9a51-5e8d3c2b1a00")
ROOT_UUID = str(uuid.uuid5(NS, "root"))
POWER_NETS = {"GND", "+3V3", "+5V", "+24V"}
NC = None

_lib_cache = {}


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def _lib(name):
    if name not in _lib_cache:
        path = os.path.join(KICAD_SYMBOLS, name + ".kicad_sym")
        with open(path, encoding="utf8") as fh:
            _lib_cache[name] = sexpr.parse(fh.read())[0]
    return _lib_cache[name]


def _raw_symbol(lib, name):
    for s in find(_lib(lib), "symbol"):
        if s[1] == name:
            return s
    raise KeyError(f"{lib}:{name} not found")


def flat_symbol(lib, name):
    """Return a flattened copy of a library symbol named 'lib:name'."""
    sym = _raw_symbol(lib, name)
    ext = first(sym, "extends")
    if not ext:
        out = [x for x in sym]
    else:
        parent = flat_symbol(lib, ext[1])
        pname = parent[1].split(":", 1)[1]
        props = {p[1]: p for p in find(sym, "property")}
        out = []
        for x in parent:
            if isinstance(x, list) and x and x[0] == "property" and x[1] in props:
                out.append(props.pop(x[1]))
            elif isinstance(x, list) and x and x[0] == "symbol":
                out.append([Sym("symbol"), x[1].replace(pname, name, 1)] + x[2:])
            else:
                out.append(x)
        out = out[:2] + list(props.values()) + out[2:]
    out = [Sym("symbol"), f"{lib}:{name}"] + out[2:]
    return out


def symbol_pins(flat):
    """{unit: [(number, x, y, angle, etype)]}, unit 0 is common to all units."""
    name = flat[1].split(":", 1)[1]
    units = {}
    for sub in find(flat, "symbol"):
        unit = int(sub[1][len(name) + 1:].split("_")[0])
        for p in find(sub, "pin"):
            at = first(p, "at")
            units.setdefault(unit, []).append(
                (first(p, "number")[1], float(at[1]), float(at[2]),
                 int(float(at[3])) if len(at) > 3 else 0, str(p[1])))
    return units


def eff(size=1.27, hide=False, justify=None):
    e = [Sym("effects"), [Sym("font"), [Sym("size"), size, size]]]
    if justify:
        e.append([Sym("justify")] + [Sym(j) for j in justify.split()])
    if hide:
        e.append([Sym("hide"), Sym("yes")])
    return e


class Sheet:
    def __init__(self, key, title, page):
        self.key, self.title, self.page = key, title, page
        self.file = f"{key}.kicad_sch"
        self.uuid = uid("sheet", key)
        self.items = []
        self.libs = {}
        self.n = 0

    def _id(self):
        self.n += 1
        return uid(self.key, self.n)

    def text(self, x, y, body, size=1.27):
        self.items.append([Sym("text"), body, [Sym("exclude_from_sim"), Sym("no")],
                           [Sym("at"), x, y, 0], eff(size, justify="left top"),
                           [Sym("uuid"), self._id()]])

    def _symbol(self, lib, name, ref, value, x, y, unit=1, fp="", props=None,
                power=False, in_bom=True):
        flat = flat_symbol(lib, name)
        self.libs[flat[1]] = flat
        path = f"/{ROOT_UUID}/{self.uuid}"
        node = [Sym("symbol"), [Sym("lib_id"), flat[1]], [Sym("at"), x, y, 0],
                [Sym("unit"), unit], [Sym("exclude_from_sim"), Sym("no")],
                [Sym("in_bom"), Sym("yes" if in_bom and not power else "no")],
                [Sym("on_board"), Sym("no" if power else "yes")],
                [Sym("dnp"), Sym("no")], [Sym("uuid"), self._id()]]
        lib_props = {p[1]: p[2] for p in find(flat, "property")}
        fields = {"Reference": ref, "Value": value,
                  "Footprint": fp or lib_props.get("Footprint", ""),
                  "Datasheet": lib_props.get("Datasheet", ""),
                  "Description": lib_props.get("Description", "")}
        fields.update(props or {})
        for i, (k, v) in enumerate(fields.items()):
            hide = power or k not in ("Reference", "Value")
            dy = -2.54 if k == "Reference" else 2.54 * i
            node.append([Sym("property"), k, v, [Sym("at"), x + 2.54, y + dy, 0],
                         eff(hide=hide, justify="left")])
        return flat, node, path

    def _finish(self, node, flat, ref, unit, path):
        for no, *_ in [p for u, ps in symbol_pins(flat).items() if u in (0, unit) for p in ps]:
            node.append([Sym("pin"), no, [Sym("uuid"), self._id()]])
        node.append([Sym("instances"), [Sym("project"), PROJECT,
                     [Sym("path"), path, [Sym("reference"), ref], [Sym("unit"), unit]]]])
        self.items.append(node)

    def part(self, lib, name, ref, value, x, y, nets, unit=1, fp="", props=None):
        flat, node, path = self._symbol(lib, name, ref, value, x, y, unit, fp, props)
        pins = [p for u, ps in symbol_pins(flat).items() if u in (0, unit) for p in ps]
        numbers = {p[0] for p in pins}
        missing = numbers - set(nets)
        extra = set(nets) - numbers
        if missing or extra:
            raise ValueError(f"{ref} {lib}:{name} unit {unit}: missing {sorted(missing)} "
                             f"unknown {sorted(extra)}")
        self._finish(node, flat, ref, unit, path)
        for no, px, py, ang, etype in pins:
            net = nets[no]
            ex, ey = x + px, y - py
            if net is NC:
                self.items.append([Sym("no_connect"), [Sym("at"), ex, ey],
                                   [Sym("uuid"), self._id()]])
                continue
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[ang]
            sx, sy = ex + dx * 2.54, ey + dy * 2.54
            self.items.append([Sym("wire"), [Sym("pts"), [Sym("xy"), ex, ey],
                               [Sym("xy"), sx, sy]],
                               [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]],
                               [Sym("uuid"), self._id()]])
            self.connect(net, sx, sy, (dx, dy))

    def connect(self, net, x, y, direction):
        if net in POWER_NETS:
            up = {(0, -1): 0, (0, 1): 180, (-1, 0): 90, (1, 0): 270}
            down = {(0, 1): 0, (0, -1): 180, (-1, 0): 270, (1, 0): 90}
            rot = (down if net == "GND" else up)[direction]
            self.power(net, x, y, rot)
            return
        ang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[direction]
        just = "right" if ang in (180, 270) else "left"
        self.items.append([Sym("global_label"), net, [Sym("shape"), Sym("bidirectional")],
                           [Sym("at"), x, y, ang], [Sym("fields_autoplaced"), Sym("yes")],
                           eff(justify=just), [Sym("uuid"), self._id()],
                           [Sym("property"), "Intersheetrefs", "${INTERSHEET_REFS}",
                            [Sym("at"), x, y, 0], eff(hide=True)]])

    def power(self, net, x, y, rot=0, flag=False):
        name = "PWR_FLAG" if flag else net
        self.n_pwr = getattr(self, "n_pwr", 0) + 1
        ref = f"#{'FLG' if flag else 'PWR'}{self.page:01d}{self.n_pwr:02d}"
        flat, node, path = self._symbol("power", name, ref, name, x, y, power=True)
        node[2] = [Sym("at"), x, y, rot]
        self._finish(node, flat, ref, 1, path)

    def flag(self, net, x, y):
        """PWR_FLAG on a net, joined by a short wire and the net's own symbol/label."""
        self.power(net, x, y, flag=True)
        self.items.append([Sym("wire"), [Sym("pts"), [Sym("xy"), x, y], [Sym("xy"), x, y + 2.54]],
                           [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]],
                           [Sym("uuid"), self._id()]])
        self.connect(net, x, y + 2.54, (0, 1))

    def write(self, title_rev):
        root = [Sym("kicad_sch"), [Sym("version"), Sym("20260306")],
                [Sym("generator"), "eeschema"], [Sym("generator_version"), "10.0"],
                [Sym("uuid"), self.uuid if self.key != "root" else ROOT_UUID],
                [Sym("paper"), "A3"], title_block(self.title, title_rev),
                [Sym("lib_symbols")] + list(self.libs.values())]
        root += self.items
        if self.key == "root":
            root.append([Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]])
        root.append([Sym("embedded_fonts"), Sym("no")])
        with open(os.path.join(OUT, self.file), "w", encoding="utf8", newline="\n") as fh:
            fh.write(sexpr.dump(root) + "\n")


def title_block(title, rev):
    return [Sym("title_block"), [Sym("title"), title], [Sym("date"), "2026-12-07"],
            [Sym("rev"), rev], [Sym("company"), "whatnick / x-band-rain-radar"],
            [Sym("comment"), 1, "Rev A capture - not reviewed, not built, not validated"],
            [Sym("comment"), 2, "Generated by generate_schematic.py; edit the generator, not this file"],
            [Sym("comment"), 3, "Licence: CERN-OHL-S-2.0 hardware / Apache-2.0 scripts"]]


# --------------------------------------------------------------------------- parts
FP_R = "Resistor_SMD:R_0603_1608Metric"
FP_R1206 = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_0603_1608Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"
FP_LED = "LED_SMD:LED_0603_1608Metric"
FP_SC70_5 = "Package_TO_SOT_SMD:SOT-353_SC-70-5"
FP_SC70_6 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"
FP_XH = "Connector_JST:JST_XH_B{n}B-XH-A_1x0{n}_P2.50mm_Vertical"
FP_GH = "Connector_JST:JST_GH_SM0{n}B-GHS-TB_1x0{n}-1MP_P1.25mm_Horizontal"


class Refs:
    def __init__(self):
        self.c = {}

    def __call__(self, prefix):
        self.c[prefix] = self.c.get(prefix, 0) + 1
        return f"{prefix}{self.c[prefix]}"


ref = Refs()


class Grid:
    """Row-major placement helper for two-pin passives."""

    def __init__(self, sheet, x0, y0, dx=10.16, per_row=12, dy=27.94):
        self.s, self.x0, self.y0, self.dx, self.per, self.dy = sheet, x0, y0, dx, per_row, dy
        self.i = 0

    def next(self):
        x = self.x0 + (self.i % self.per) * self.dx
        y = self.y0 + (self.i // self.per) * self.dy
        self.i += 1
        return x, y


def R(g, a, b, value, fp=FP_R, props=None):
    x, y = g.next()
    g.s.part("Device", "R", ref("R"), value, x, y, {"1": a, "2": b}, fp=fp, props=props)


def C(g, a, b, value, fp=FP_C, polarized=False):
    x, y = g.next()
    g.s.part("Device", "C_Polarized" if polarized else "C", ref("C"), value, x, y,
             {"1": a, "2": b}, fp=fp)


def LED(g, anode, cathode, value):
    x, y = g.next()
    g.s.part("Device", "LED", ref("D"), value, x, y, {"2": anode, "1": cathode}, fp=FP_LED)


def conn(s, n, x, y, nets, fp, value, mp=False):
    lib, name = (("Connector_Generic_MountingPin", f"Conn_01x0{n}_MountingPin") if mp
                 else ("Connector_Generic", f"Conn_01x0{n}"))
    pins = {str(i + 1): net for i, net in enumerate(nets)}
    if mp:
        pins["MP"] = NC
    s.part(lib, name, ref("J"), value, x, y, pins, fp=fp)


def and2(s, x, y, a, b, out, value="74LVC1G08"):
    s.part("74xGxx", "74LVC1G08", ref("U"), value, x, y,
           {"1": a, "2": b, "3": "GND", "4": out, "5": "+3V3"}, fp=FP_SC70_5)


# --------------------------------------------------------------------------- sheets
def sheet_power():
    s = Sheet("power", "Power input, protection, telemetry and 5 V", 2)
    s.text(20, 20, "POWER (rev A)\n"
           "24 V nominal input from upstream PoE PD/converter or bench supply - this board is not a PoE PD.\n"
           "Fuse -> reverse-polarity P-FET -> TVS -> INA226 shunt -> +24V (motors, brake, sensor loops).\n"
           "TMC2209 VS max 29 V and AP63205 VIN max 32 V: input must be a regulated 24 V rail.\n"
           "VSYS feeds the Pico through a Schottky as per Pico datasheet; the Pico regulator makes +3V3.")
    conn(s, 2, 30.48, 60.96, ["VIN_RAW", "GND"],
         "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
         "24V_IN")
    s.part("Device", "Fuse", ref("F"), "5A slow", 55.88, 60.96,
           {"1": "VIN_RAW", "2": "VIN_FUSED"}, fp="Fuse:Fuse_1812_4532Metric")
    s.part("Transistor_FET", "SUD50P06-15", ref("Q"), "SUD50P06-15", 81.28, 60.96,
           _pfet_nets("VIN_FUSED", "QREV_G", "VIN_PROT"))
    g = Grid(s, 30.48, 101.6)
    x, y = g.next()
    s.part("Device", "D_Zener", ref("D"), "15V", x, y, {"1": "VIN_PROT", "2": "QREV_G"},
           fp="Diode_SMD:D_SOD-123", props={"MPN": "BZT52C15"})
    R(g, "QREV_G", "GND", "100k")
    x, y = g.next()
    s.part("Device", "D_TVS", ref("D"), "SMBJ26A", x, y, {"1": "GND", "2": "VIN_PROT"},
           fp="Diode_SMD:D_SMB")
    R(g, "VIN_PROT", "+24V", "10m 1%", fp="Resistor_SMD:R_2512_6332Metric")
    C(g, "+24V", "GND", "100u 35V", fp="Capacitor_SMD:CP_Elec_8x10", polarized=True)
    C(g, "+24V", "GND", "100u 35V", fp="Capacitor_SMD:CP_Elec_8x10", polarized=True)
    C(g, "+24V", "GND", "10u 50V", fp=FP_C1206)
    C(g, "+3V3", "GND", "100n")
    R(g, "+3V3", "INA_ALERT_N", "10k")
    s.part("Sensor_Energy", "INA226", ref("U"), "INA226", 139.7, 60.96,
           {"1": "GND", "2": "GND", "3": "INA_ALERT_N", "4": "I2C_SDA", "5": "I2C_SCL",
            "6": "+3V3", "7": "GND", "8": "+24V", "9": "+24V", "10": "VIN_PROT"})
    s.part("Regulator_Switching", "AP63205WU", ref("U"), "AP63205WU", 198.12, 60.96,
           {"1": "+5V", "2": "+24V", "3": "+24V", "4": "GND", "5": "BUCK_SW", "6": "BUCK_BST"})
    g2 = Grid(s, 172.72, 101.6)
    C(g2, "+24V", "GND", "10u 50V", fp=FP_C1206)
    C(g2, "+24V", "GND", "100n 50V")
    C(g2, "BUCK_BST", "BUCK_SW", "100n")
    x, y = g2.next()
    s.part("Device", "L", ref("L"), "10u 2A", x, y, {"1": "BUCK_SW", "2": "+5V"},
           fp="Inductor_SMD:L_Bourns_SRN6045TA")
    C(g2, "+5V", "GND", "22u 10V", fp=FP_C1206)
    C(g2, "+5V", "GND", "22u 10V", fp=FP_C1206)
    x, y = g2.next()
    s.part("Device", "D_Schottky", ref("D"), "B5819W", x, y, {"2": "+5V", "1": "VSYS"},
           fp="Diode_SMD:D_SOD-123")
    R(g2, "+3V3", "PWR_LED", "1k")
    LED(g2, "PWR_LED", "GND", "green")
    for i, net in enumerate(["+24V", "+5V", "VSYS"]):
        s.flag(net, 30.48 + 15.24 * i, 170.18)
    return s


def _pfet_nets(drain, gate, source):
    flat = flat_symbol("Transistor_FET", "SUD50P06-15")
    pins = symbol_pins(flat)
    names = {}
    for sub in find(flat, "symbol"):
        for p in find(sub, "pin"):
            names[first(p, "number")[1]] = first(p, "name")[1]
    out = {}
    for no in [p[0] for ps in pins.values() for p in ps]:
        out[no] = {"D": drain, "G": gate, "S": source}[names[no]]
    return out


def sheet_mcu():
    s = Sheet("mcu", "Pico 2 controller, watchdog, I2C status", 3)
    s.text(20, 20, "MCU (rev A)\n"
           "Raspberry Pi Pico 2 (RP2350) castellated module; USB to the head Pi through the Pico connector.\n"
           "TPS3430 window watchdog: WDO_N resets the Pico and removes MOTION_OK in hardware.\n"
           "100k pull-downs hold every enable/permit request low while the MCU is reset or unprogrammed.\n"
           "TCA9534 reads back hardware safety states and role straps; slow signals only.")
    gp = {0: "AUX485_TX", 1: "AUX485_RX", 2: "AZ_STEP", 3: "AZ_DIR", 4: "EL_STEP",
          5: "EL_DIR", 6: "AZ_EN_REQ", 7: "EL_EN_REQ", 8: "TMC_TX", 9: "TMC_UART",
          10: "AZ_DIAG", 11: "EL_DIAG", 12: "AZ_ENC_CLK", 13: "AZ_ENC_DATA",
          14: "EL_ENC_CLK", 15: "EL_ENC_DATA", 16: "WDI", 17: "BRAKE_REQ", 18: "TX_REQ",
          19: "PPS_SYNC", 20: "AUX485_DE", 21: "AZ_HOME", 22: "EL_HOME", 26: "I2C_SDA",
          27: "I2C_SCL", 28: "PULSE_SYNC"}
    pico_pin = {0: 1, 1: 2, 2: 4, 3: 5, 4: 6, 5: 7, 6: 9, 7: 10, 8: 11, 9: 12, 10: 14,
                11: 15, 12: 16, 13: 17, 14: 19, 15: 20, 16: 21, 17: 22, 18: 24, 19: 25,
                20: 26, 21: 27, 22: 29, 26: 31, 27: 32, 28: 34}
    nets = {str(pico_pin[g]): n for g, n in gp.items()}
    for p in (3, 8, 13, 18, 23, 28, 38):
        nets[str(p)] = "GND"
    nets.update({"30": "WDO_N", "33": "PICO_AGND", "35": NC, "36": "+3V3", "37": NC,
                 "39": "VSYS", "40": NC})
    s.part("MCU_Module", "RaspberryPi_Pico", ref("U"), "Raspberry Pi Pico 2", 101.6, 88.9,
           nets, fp="Module:RaspberryPi_Pico_SMD",
           props={"MPN": "SC1631 (Pico 2, RP2350)"})
    s.part("Power_Supervisor", "TPS3430WDRC", ref("U"), "TPS3430WDRC", 200.66, 60.96,
           {"1": "+3V3", "10": "+3V3", "2": "WD_CWD", "3": "+3V3", "4": "WD_CRST",
            "5": "GND", "11": "GND", "6": "GND", "7": "WDI", "8": "WDO_N", "9": NC})
    s.part("Interface_Expansion", "TCA9534", ref("U"), "TCA9534", 200.66, 121.92,
           {"1": "GND", "2": "GND", "3": "GND", "4": "ESTOP_OK", "5": "EL_LIMIT_OK",
            "6": "MOTION_OK", "7": "WDO_N", "8": "GND", "9": "ROLE0", "10": "ROLE1",
            "11": "STATUS_LED_N", "12": "INA_ALERT_N", "13": NC, "14": "I2C_SCL",
            "15": "I2C_SDA", "16": "+3V3"}, fp="Package_SO:TSSOP-16_4.4x5mm_P0.65mm")
    g = Grid(s, 30.48, 177.8, per_row=16)
    R(g, "PICO_AGND", "GND", "0R")
    C(g, "WD_CWD", "GND", "TBD (window)")
    C(g, "WD_CRST", "GND", "TBD (reset)")
    R(g, "+3V3", "WDO_N", "10k")
    C(g, "+3V3", "GND", "100n")
    C(g, "+3V3", "GND", "100n")
    for net in ("AZ_EN_REQ", "EL_EN_REQ", "BRAKE_REQ", "TX_REQ"):
        R(g, net, "GND", "100k")
    R(g, "TMC_TX", "TMC_UART", "1k")
    R(g, "+3V3", "I2C_SDA", "4k7")
    R(g, "+3V3", "I2C_SCL", "4k7")
    for net in ("ROLE0", "ROLE1"):
        R(g, "+3V3", net, "10k")
        x, y = g.next()
        s.part("Jumper", "SolderJumper_2_Open", ref("JP"), f"{net}_GND", x, y,
               {"1": net, "2": "GND"}, fp="Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm")
    R(g, "+3V3", "STATUS_LED_A", "1k")
    LED(g, "STATUS_LED_A", "STATUS_LED_N", "amber")
    conn(s, 4, 279.4, 60.96, ["+3V3", "I2C_SDA", "I2C_SCL", "GND"], FP_GH.format(n=4),
         "I2C_BENCH", mp=True)
    return s


def sheet_drivers():
    s = Sheet("drivers", "Azimuth and elevation stepper drivers, brake", 4)
    s.text(20, 20, "DRIVERS (rev A)\n"
           "TMC2209 on +24V; VREF tied to GND - firmware sets I_scale_analog=0 and IRUN over UART before enable;\n"
           "confirm power-up current behaviour against the datasheet on the bench.\n"
           "Shared single-wire UART: AZ address 0, EL address 1. Sense resistors 0.11 R.\n"
           "Hardware enables: AZ = AZ_EN_REQ & MOTION_OK; EL = EL_EN_REQ & MOTION_OK & EL_LIMIT_OK.\n"
           "Brake output releases a spring-applied 24 V brake only while EL_DRIVE_OK & BRAKE_REQ.")
    for i, axis in enumerate(("AZ", "EL")):
        x0 = 76.2 + 165.1 * i
        s.part("Driver_Motor", "TMC2209-LA", ref("U"), "TMC2209-LA", x0, 76.2,
               {"1": f"{axis}_OB2", "2": f"{axis}_ENN", "3": "GND", "4": f"{axis}_CPO",
                "5": f"{axis}_CPI", "6": f"{axis}_VCP", "7": "GND", "8": f"{axis}_5VOUT",
                "9": "GND" if axis == "AZ" else "+3V3", "10": "GND", "11": f"{axis}_DIAG",
                "12": NC, "13": "GND", "14": "TMC_UART", "15": "+3V3", "16": f"{axis}_STEP",
                "17": "GND", "18": "GND", "19": f"{axis}_DIR", "20": "GND",
                "21": f"{axis}_OA2", "22": "+24V", "23": f"{axis}_BRA", "24": f"{axis}_OA1",
                "25": NC, "26": f"{axis}_OB1", "27": f"{axis}_BRB", "28": "+24V", "29": "GND"},
               props={"Note": f"{axis} axis, UART address {i}"})
        conn(s, 4, x0 + 60.96, 76.2,
             [f"{axis}_OA1", f"{axis}_OA2", f"{axis}_OB1", f"{axis}_OB2"], FP_XH.format(n=4),
             f"{axis}_MOTOR")
        g = Grid(s, x0 - 45.72, 132.08, per_row=12)
        C(g, f"{axis}_CPO", f"{axis}_CPI", "22n 50V")
        C(g, f"{axis}_VCP", "+24V", "100n 50V")
        C(g, f"{axis}_5VOUT", "GND", "2u2")
        C(g, f"{axis}_5VOUT", "GND", "100n")
        C(g, "+3V3", "GND", "100n")
        C(g, "+24V", "GND", "100n 50V")
        C(g, "+24V", "GND", "10u 50V", fp=FP_C1206)
        R(g, f"{axis}_BRA", "GND", "0R11 1%", fp=FP_R1206)
        R(g, f"{axis}_BRB", "GND", "0R11 1%", fp=FP_R1206)
        R(g, "+3V3", f"{axis}_ENN", "10k")
        x, y = g.next()
        s.part("Transistor_FET", "BSS138", ref("Q"), "BSS138", x, y,
               {"1": f"{axis}_DRIVE_OK", "2": "GND", "3": f"{axis}_ENN"})
        C(g, "+3V3", "GND", "100n")
    and2(s, 76.2, 203.2, "AZ_EN_REQ", "MOTION_OK", "AZ_DRIVE_OK")
    s.part("74xGxx", "74LVC1G11", ref("U"), "74LVC1G11", 241.3, 203.2,
           {"1": "EL_EN_REQ", "3": "MOTION_OK", "6": "EL_LIMIT_OK", "4": "EL_DRIVE_OK",
            "2": "GND", "5": "+3V3"}, fp=FP_SC70_6)
    and2(s, 307.34, 203.2, "EL_DRIVE_OK", "BRAKE_REQ", "BRAKE_ON")
    g = Grid(s, 284.48, 236.22, per_row=8)
    R(g, "BRAKE_ON", "BRAKE_G", "100R")
    R(g, "BRAKE_G", "GND", "100k")
    x, y = g.next()
    s.part("Transistor_FET", "DMN6075S", ref("Q"), "DMN6075S", x, y,
           {"1": "BRAKE_G", "2": "GND", "3": "BRAKE_N"})
    x, y = g.next()
    s.part("Device", "D_Schottky", ref("D"), "SS36", x, y, {"1": "+24V", "2": "BRAKE_N"},
           fp="Diode_SMD:D_SMA")
    C(g, "+3V3", "GND", "100n")
    C(g, "+3V3", "GND", "100n")
    C(g, "+3V3", "GND", "100n")
    conn(s, 2, 355.6, 236.22, ["+24V", "BRAKE_N"], FP_XH.format(n=2), "EL_BRAKE")
    return s


def sheet_encoders():
    s = Sheet("encoders_comms", "Axis encoders, aux RS-485 and sync inputs", 5)
    s.text(20, 20, "ENCODERS AND COMMS (rev A)\n"
           "Per axis: SSI/BiSS-C absolute encoder over RS-422 (CLK driver + DATA receiver), 5 V via PTC.\n"
           "Encoder reads the driven axis after the belt, never the motor shaft.\n"
           "AUX RS-485: optional link to a fixed-side azimuth node if the motor stays below the slip ring.\n"
           "PULSE_SYNC latches angle at the radar pulse/chirp; PPS_SYNC aligns MCU time to the Pi.")
    for i, axis in enumerate(("AZ", "EL")):
        x0 = 50.8 + 152.4 * i
        s.part("Interface_UART", "THVD1450D", ref("U"), "THVD1450D", x0, 76.2,
               {"1": NC, "2": "+3V3", "3": "+3V3", "4": f"{axis}_ENC_CLK", "5": "GND",
                "6": f"{axis}_CLK_P", "7": f"{axis}_CLK_N", "8": "+3V3"})
        s.part("Interface_UART", "THVD1450D", ref("U"), "THVD1450D", x0 + 50.8, 76.2,
               {"1": f"{axis}_ENC_DATA", "2": "GND", "3": "GND", "4": NC, "5": "GND",
                "6": f"{axis}_DAT_P", "7": f"{axis}_DAT_N", "8": "+3V3"})
        conn(s, 6, x0 + 101.6, 76.2,
             [f"{axis}_ENC_5V", "GND", f"{axis}_CLK_P", f"{axis}_CLK_N", f"{axis}_DAT_P",
              f"{axis}_DAT_N"], FP_GH.format(n=6), f"{axis}_ENCODER", mp=True)
        g = Grid(s, x0, 116.84, per_row=8)
        R(g, f"{axis}_DAT_P", f"{axis}_DAT_N", "120R")
        C(g, "+3V3", "GND", "100n")
        C(g, "+3V3", "GND", "100n")
        x, y = g.next()
        s.part("Device", "Polyfuse", ref("F"), "200mA", x, y, {"1": "+5V", "2": f"{axis}_ENC_5V"},
               fp="Fuse:Fuse_1206_3216Metric")
        C(g, f"{axis}_ENC_5V", "GND", "1u")
    s.part("Interface_UART", "THVD1450D", ref("U"), "THVD1450D", 50.8, 177.8,
           {"1": "AUX485_RX", "2": "AUX485_DE", "3": "AUX485_DE", "4": "AUX485_TX",
            "5": "GND", "6": "AUX_A", "7": "AUX_B", "8": "+3V3"})
    conn(s, 3, 101.6, 177.8, ["AUX_A", "AUX_B", "GND"], FP_XH.format(n=3), "AUX_RS485")
    g = Grid(s, 50.8, 215.9, per_row=8)
    R(g, "AUX_A", "AUX_TERM", "120R")
    x, y = g.next()
    s.part("Jumper", "SolderJumper_2_Open", ref("JP"), "AUX_TERM_EN", x, y,
           {"1": "AUX_TERM", "2": "AUX_B"}, fp="Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm")
    C(g, "+3V3", "GND", "100n")
    for j, (raw, out) in enumerate((("PULSE_IN", "PULSE_SYNC"), ("PPS_IN", "PPS_SYNC"))):
        s.part("74xGxx", "74LVC1G17", ref("U"), "74LVC1G17", 203.2 + 50.8 * j, 177.8,
               {"1": NC, "2": f"{raw}_BUF", "3": "GND", "4": out, "5": "+3V3"}, fp=FP_SC70_5)
        R(g, raw, f"{raw}_BUF", "100R")
        R(g, f"{raw}_BUF", "GND", "100k")
        C(g, "+3V3", "GND", "100n")
    conn(s, 4, 330.2, 177.8, ["PULSE_IN", "GND", "PPS_IN", "GND"], FP_GH.format(n=4), "SYNC",
         mp=True)
    return s


def sheet_safety():
    s = Sheet("safety_io", "Safety loops, limits, homes and TX permit", 6)
    s.text(20, 20, "SAFETY I/O (rev A)\n"
           "E-stop and elevation final-limit loops are normally-closed 24 V current loops; open or unplugged = fault.\n"
           "Loop source resistors limit a shorted harness to ~5 mA. Home inputs accept 24 V PNP sensors or switches.\n"
           "MOTION_OK = WDO_N & ESTOP_OK (hardware). TX_PERMIT = TX_REQ & MOTION_OK, isolated by TLP291.\n"
           "This logic is a fail-safe interlock, not a certified safety function; perform a risk assessment.")
    loops = [("ESTOP", "ESTOP_OK"), ("ELLIM", "EL_LIMIT_OK"), ("AZHOME", "AZ_HOME"),
             ("ELHOME", "EL_HOME")]
    led = {1: ("1", "2", "16", "15"), 2: ("3", "4", "14", "13"), 3: ("5", "6", "12", "11"),
           4: ("7", "8", "10", "9")}
    g = Grid(s, 30.48, 132.08, per_row=14)
    opto = ref("U")
    for unit, (name, out) in enumerate(loops, start=1):
        a, k, c, e = led[unit]
        s.part("Isolator", "TLP290-4", opto, "TLP290-4", 76.2 + 63.5 * (unit - 1), 76.2,
               {a: f"{name}_LED", k: "GND", c: "+3V3", e: out}, unit=unit,
               fp="Package_SO:SOP-16_4.55x10.3mm_P1.27mm")
        R(g, out, "GND", "10k")
        if name in ("ESTOP", "ELLIM"):
            R(g, "+24V", f"{name}_SRC", "4k7", fp=FP_R1206)
            conn(s, 2, 76.2 + 63.5 * (unit - 1) + 7.62, 101.6,
                 [f"{name}_SRC", f"{name}_LED"], FP_XH.format(n=2), name)
        else:
            R(g, f"{name}_IN", f"{name}_LED", "4k7", fp=FP_R1206)
            conn(s, 3, 76.2 + 63.5 * (unit - 1) + 7.62, 101.6,
                 ["+24V_SENS", f"{name}_IN", "GND"], FP_XH.format(n=3), name)
    x, y = g.next()
    s.part("Device", "Polyfuse", ref("F"), "100mA", x, y, {"1": "+24V", "2": "+24V_SENS"},
           fp="Fuse:Fuse_1206_3216Metric")
    and2(s, 76.2, 203.2, "WDO_N", "ESTOP_OK", "MOTION_OK")
    and2(s, 152.4, 203.2, "TX_REQ", "MOTION_OK", "TX_PERMIT_DRV")
    s.part("Isolator", "TLP291", ref("U"), "TLP291", 215.9, 203.2,
           {"1": "TX_PERMIT_LED", "2": "GND", "4": "TXP_C", "3": "TXP_E"},
           fp="Package_SO:SOIC-4_4.55x2.6mm_P1.27mm")
    conn(s, 2, 254.0, 203.2, ["TXP_C", "TXP_E"], FP_XH.format(n=2), "TX_PERMIT")
    g2 = Grid(s, 76.2, 236.22, per_row=10)
    R(g2, "TX_PERMIT_DRV", "TX_PERMIT_LED", "330R")
    R(g2, "MOTION_OK", "MOTION_LED", "1k")
    LED(g2, "MOTION_LED", "GND", "green")
    C(g2, "+3V3", "GND", "100n")
    C(g2, "+3V3", "GND", "100n")
    C(g2, "+3V3", "GND", "100n")
    return s


def sheet_root(children):
    s = Sheet("root", "Radar pan-tilt driver rev A", 1)
    s.text(20, 20, "RADAR PAN-TILT DRIVER - REV A CAPTURE\n"
           "Head-mounted controller for continuous azimuth + limited elevation with driven-axis absolute encoders.\n"
           "See ../feature-set.md (requirements, COTS gap) and ../design-invariants.md (tool-neutral nets).\n"
           "Status: generated, ERC-checked capture. No layout, review, prototype or safety validation yet.",
           size=2)
    for i, ch in enumerate(children):
        x, y = 30.48 + (i % 3) * 120.65, 76.2 + (i // 3) * 63.5
        s.items.append([Sym("sheet"), [Sym("at"), x, y], [Sym("size"), 101.6, 40.64],
                        [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")],
                        [Sym("on_board"), Sym("yes")], [Sym("dnp"), Sym("no")],
                        [Sym("fields_autoplaced"), Sym("yes")],
                        [Sym("stroke"), [Sym("width"), 0.1524], [Sym("type"), Sym("solid")]],
                        [Sym("fill"), [Sym("color"), 0, 0, 0, 0]],
                        [Sym("uuid"), ch.uuid],
                        [Sym("property"), "Sheetname", ch.title, [Sym("at"), x, y - 0.71, 0],
                         eff(justify="left bottom")],
                        [Sym("property"), "Sheetfile", ch.file,
                         [Sym("at"), x, y + 41.22, 0], eff(justify="left top")],
                        [Sym("instances"), [Sym("project"), PROJECT,
                         [Sym("path"), f"/{ROOT_UUID}", [Sym("page"), str(ch.page)]]]]])
    return s


def main():
    children = [sheet_power(), sheet_mcu(), sheet_drivers(), sheet_encoders(), sheet_safety()]
    for ch in children:
        ch.write("A0-capture")
    sheet_root(children).write("A0-capture")
    os.replace(os.path.join(OUT, "root.kicad_sch"), os.path.join(OUT, PROJECT + ".kicad_sch"))
    print("wrote", PROJECT + ".kicad_sch", "and", ", ".join(c.file for c in children))


if __name__ == "__main__":
    main()
