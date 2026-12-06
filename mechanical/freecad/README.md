# FreeCAD scan-head ideation

Status: design workspace and parameter seed only. No FreeCAD solid model,
manufacturing geometry, collision result, IP rating or structural validation
exists yet.

## Parallel work

This branch, `feature/freecad-scan-mechanics`, starts at merged main
`7735d31`, independently of `feature/pi-az-el-motor-control`.
Keep CAD, mechanical requirements and neutral exports under `mechanical/`.
The motor controller branch owns `hardware/poe-motor-hat/` and firmware.
Agree axis/encoder/motor interfaces before either branch freezes placement.

## First FreeCAD document

Create `scan-head-concept.FCStd` here. Start with a Spreadsheet named
`Parameters`, importing the values from [parameters.csv](parameters.csv)
with millimetres and degrees explicitly assigned. Use parameter aliases in
expressions; keep assembly datums and envelopes editable. The CSV contains
exploratory dimensions, not measured hardware or supplier dimensions.

Use separate named groups/bodies:

1. `FixedBase`: mounting plate, azimuth bearing envelope and axis encoder
   bracket; tower attachment is not a designed interface yet.
2. `AzimuthStage`: pulley/ring drive, rotating platform and central
   rotary-joint keepout.
3. `ElevationYoke`: balanced payload supports, shaft/bearings, output encoder,
   home/limit brackets and adjustable mechanical stops.
4. `PayloadEnvelopes`: Pi/SDR/RF/antenna/heatsink placeholders; replace with
   measured or manufacturer models, preserving provenance.
5. `Cabling`: stationary-to-rotating joint and elevation flex-loop swept
   keepouts, bend radii and service access.
6. `RadomeEnvelope`: fixed shell, flange, seal and service-removal keepouts.

FreeCAD runtime availability must be checked before model generation.
The discovered `C:\Program Files\FreeCAD 0.19` directory has no
`FreeCAD.exe` or `FreeCADCmd.exe` in its `bin` directory during this setup;
an executable installation is still needed for CAD validation.

## Tool-neutral datums and kinematics

- Units: mm, degrees, kg; right-handed coordinate frame.
- Origin: azimuth-axis centre at the top surface of the fixed base plate.
- Z: up along azimuth shaft. X: nominal boresight at azimuth/elevation zero.
- Positive azimuth: right-hand rotation about +Z.
- Elevation axis: local Y at `elevation_axis_height_mm` above the origin.
  Positive elevation lifts boresight toward +Z (rotation about local -Y).
- Zero elevation: horizontal boresight. Zero azimuth: a fixture datum, not
  geographical north until a surveyed installation calibration exists.
- Continuous azimuth is a candidate, not established by a slip-ring placeholder.
- Record datum names, offsets, transformation order, measured mounting
  patterns, cable routes and material/fastener choices independently of
  generated object IDs.

## Printer hardware vs modern mechanisms

Explore printer-market stepper motors, timing belts/pulleys, shaft supports
and home switches for an inexpensive bench jig. Motor mounts and bearing
stacks must use measured dimensions, not a generic printer assumption.
Printed brackets are fit-check prototypes, not qualified tower hardware.

Prefer an independent encoder on each output axis to expose belt slip,
backlash and lost steps. Reserve adjustable magnetic-encoder alignment or an
optical ring mount, plus independent home/limit features. Compare these with
an integrated closed-loop stepper or servo without assuming the motor's own
encoder measures actual antenna angle.

## Decisions before detailed CAD

- Compare fixed Pi/USB rotary coupling with rotating Pi/Ethernet coupling.
  For the latter, keep USB local; define controller and motor locations on
  each side of the rotary joint with the electronics branch.
- Establish RF payload dimensions, mass, centre of gravity and beam clearance.
  A CN0566 receive array and TX horn need co-boresighting, separation and
  isolation testing; they are not interchangeable with a dish envelope.
- Set elevation range, speed, acceleration, cable flex allowance and a
  gravity-safe parked state.
- Size bearings, reduction and support stiffness from actual loads. Put the
  elevation axis close to payload centre of gravity.
- Check the full rotated/tilted assembly and cable sweep against the radome,
  not just the zero-angle pose. Verify radome material at the RF band dry/wet.

## File discipline and checks

- Commit editable `.FCStd` sources when created; export STEP for solids and
  dimensioned PDF/SVG for interfaces. Mesh exports are visualisation only.
- Record FreeCAD version, workbench dependencies and export settings.
- Avoid external linked paths; keep supplied component models local with
  their source/licence, or link to restricted originals instead of copying.
- Validate solid geometry, assembly clearances and full motion/cable
  envelopes in FreeCAD before describing a design as mechanically checked.
- No assumption of tower approval, water sealing, thermal adequacy or
  production-ready printing/machining follows from this concept.
