# Radar pan-tilt driver (rev A capture)

A head-mounted controller for continuous azimuth and gravity-loaded elevation:
two TMC2209 stepper drives, driven-axis absolute encoders, hardware watchdog,
E-stop/limit loops, elevation brake, and an isolated radar TX permit.

- [Feature set and COTS gap](feature-set.md)
- [Tool-neutral design invariants](design-invariants.md)
- [KiCad 10 project](kicad/pan-tilt-driver.kicad_pro)

Status: generated schematic, KiCad 10 ERC clean (0 violations). Not
reviewed, laid out, built or tested. Component values marked `TBD` are
unresolved.

Regenerate and check:

```powershell
cd kicad
python generate_schematic.py
kicad-cli sch erc --severity-all pan-tilt-driver.kicad_sch
```

Set `KICAD10_SYMBOL_DIR` if KiCad 10 is not in `C:\Program Files\KiCad\10.0`.
