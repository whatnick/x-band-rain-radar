# FreeCAD scan-head ideation

Status: editable FreeCAD **concept assembly** with Blender studio renders,
not a manufacturing, structural, waterproofing or RF design. CAD was built and
checked in FreeCAD 26.3.0 using built-in Part and Spreadsheet only.

![300 mm parabolic radar concept](exports/assembly-overview.png)

[Watch the full-HD scan animation](exports/scan-animation.mp4) |
[See the mechanism close-up](exports/mechanism-detail.png)

![Blender preview of the illustrative azimuth and elevation scan](exports/scan-animation.gif)

## Deliverables

- [Native FreeCAD assembly](scan-head-concept.FCStd): named parts, solid
  components, metadata, concept colours and expression-driven axis placements.
- [STEP export](exports/scan-head-concept.step): neutral solid geometry at
  azimuth 30 degrees / elevation 25 degrees; STEP does not preserve the
  kinematics, Spreadsheet expressions or animation.
- [Blender-rendered MP4](exports/scan-animation.mp4): 1920 × 1080 at 24 fps,
  two complete azimuth turns in 12 seconds and a smooth 5-to-85-to-5 degree
  elevation sweep. The first shot shows the ghosted radome; the second
  removes it to show the drive, reflector and feed. The inline GIF is a
  smaller preview derived from the same render.
- [Editable Blender scene](exports/scan-studio.blend): CAD-derived meshes,
  keyframed azimuth and elevation, lights, materials and both cameras.
- [Live FreeCAD animation macro](animate.FCMacro): run to start, rerun to
  pause. Uses the same trajectory as the Blender animation. Speed is illustrative, not a
  motor command, torque calculation or radar scan-performance claim.
- [Geometry checks](exports/validation.json),
  [GUI playback check](exports/gui-validation.json), and
  [animation metadata](exports/animation.json).

## Parallel work

This branch, `feature/freecad-scan-mechanics`, starts at merged main
`7735d31`, independently of `feature/pi-az-el-motor-control`.
Keep CAD, mechanical requirements and neutral exports under `mechanical/`.
The motor controller branch owns `hardware/poe-motor-hat/` and firmware.
Agree axis/encoder/motor interfaces before either branch freezes placement.

## Assembly and assumptions

| Item | Concept geometry |
|---|---|
| Reflector | 300 mm aperture, exact revolved quadratic paraboloid, f/D 0.4 |
| Feed | 120 mm focal length, illustrative prime-focus horn and three struts |
| Reflector depth | 46.875 mm; axial wall thickness 3 mm |
| Azimuth | Continuous-rotation concept, 420 mm platform, belt-drive envelopes |
| Elevation | 0-90 degree checked poses, axis 220 mm above base; two stub shafts avoid crossing the feed path |
| Feedback | Output-axis azimuth ring/readhead and elevation encoder envelopes, plus home/limit bracket envelopes |
| Electronics | Pi rotates in azimuth; SDR/converter/PA tilt with the reflector; Ethernet/DC joint at azimuth centre |
| Radome | 680 mm ID, 4 mm wall placeholder, 260 mm cylindrical skirt and hemispherical cap |

`FixedBase` contains the base, bearing, azimuth motor and joint;
`AzimuthStage` contains the platform, yoke, Pi/power bay and elevation drive;
its nested `ElevationPayload` contains the reflector/feed, cradle, RF/SDR
envelopes and heatsink. `RadomeEnvelope` remains fixed.

The dish is a **different RF/mechanical variant** from the CN0566 receive-array
plus separate TX-horn option. This one-feed depiction does not solve TX/RX
duplexing, receiver protection, isolation, feed illumination or PA integration;
it must not be interpreted as a drop-in CN0566 antenna connection. Dimensions
and mass properties of actual RF/drive/electronics hardware are still needed.

The shapes are generator-defined editable `Part::Feature` solids, not a
fully constrained Assembly-workbench mechanism or production feature tree.
Changing `azimuth_deg`, `elevation_deg` or `elevation_axis_height_mm` in the
Spreadsheet updates the native placements. To change other CSV dimensions,
regenerate with the script; several bracket/enclosure dimensions are still
explicit concept constants in the generator. Not every CSV edit is a
validated feasible design.

## Open, animate and regenerate

1. Open `scan-head-concept.FCStd` in FreeCAD. No third-party workbench is
   required.
2. Use **Macro -> Macros** to select `animate.FCMacro` in this directory and
   execute it. Re-execute to pause. Closing the document stops the timer.
   The macro restores concept colours; it does not save animated poses.
3. Use FreeCAD's bundled Python to regenerate and check the geometry, for
   example in PowerShell, replacing `$fc` with the installed `bin` directory:

```powershell
& "$fc\python.exe" .\build_assembly.py
& "$fc\python.exe" .\test_assembly.py
& "$fc\FreeCAD.exe" .\test_gui.FCMacro
```

`test_gui.FCMacro` is a bounded smoke test: it advances native placements,
checks pause/restart, restores the initial pose, saves appearance and closes
its FreeCAD instance. Run it in a dedicated instance with no unsaved work.
Check `exports\gui-validation.json` for the result.

Generate the studio stills and frames from `exports/assembly-mesh.json`
(the FreeCAD tessellation) with Blender 4.5 LTS and encode them with FFmpeg.
Run from this directory, replacing `$blender` with the Blender executable:

```powershell
& $blender -b --python-exit-code 1 --python .\render_blender.py -- --output .\render-output
ffmpeg -framerate 24 -start_number 1 -i .\render-output\frames\scan-%04d.png -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart .\render-output\scan-animation.mp4
ffmpeg -i .\render-output\scan-animation.mp4 -filter_complex "[0:v]fps=12,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" -loop 0 .\render-output\scan-animation.gif
```

Use `--draft --stills-only` for a quick composition check. The render output
is separate from the CAD; only the final scene, stills, animation and metadata
belong in `exports/`, not the frame sequence. The ghosted radome and studio
materials are visualization choices, not material specifications.

FreeCAD's core import initialises its Python environment, so the generator
imports it before loading standard-library helpers. A portable official
FreeCAD 26.3 Windows distribution was used for this build; no binaries from
that distribution are committed.

## Checks and boundaries

- All 52 component shapes are valid solids; native re-open, exact reflector
  samples, axis transforms, feed-path stub clearance and STEP round-trip
  are checked by five regression tests.
- 285 selected-pair interference tests cover the reflector, feed and RF box
  against the yoke/bridge and Pi/power enclosures at 5-degree elevation steps.
  An initial Pi/dish overlap was found and removed by moving electronics aft.
- Conservative moving-part bounding-box checks at those poses give at least
  43.061 mm radome margin and 5 mm above the base plane. Azimuth does not
  alter containment because the radome is axisymmetric.
- These are **sampled**, selected-object tests, not an exhaustive continuous
  collision proof. Contact between mounting parts, drive detailing,
  fasteners, cable flex and stop design are not validated.
- Belt teeth, drive tensions, payload balance, motor torque, brakes,
  electrical interconnects, feed design, thermal limits and tower loads
  remain design work. The shell's material/thickness has no RF or IP rating.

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
  isolation testing; they are not interchangeable with this dish/feed concept.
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
