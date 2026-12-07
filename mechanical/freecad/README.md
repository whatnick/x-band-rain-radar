# 300 mm X-band scan-head concept

![300 mm parabolic reflector inside a ghosted radome](exports/assembly-overview.png)

[Blender animation (1080p)](exports/scan-animation.mp4) ·
[Mechanism close-up](exports/mechanism-detail.png) ·
[Blender scene](exports/scan-studio.blend) ·
[FreeCAD assembly](scan-head-concept.FCStd) ·
[STEP, static pose](exports/scan-head-concept.step)

The concept uses a 300 mm parabolic reflector (f/D 0.4, 120 mm focal length,
46.875 mm depth), output-axis encoder envelopes, and a fixed 680 mm-ID radome.
The Pi rotates in azimuth, the SDR and RF electronics tilt with the dish, and
an Ethernet/DC rotary joint keeps USB local. The single-feed dish is **not**
a drop-in replacement for the CN0566 receive array and TX horn.

## Datums and checks

- Units are millimetres and degrees. The origin is at the azimuth-axis centre
  on the fixed base's top surface. Positive azimuth rotates about +Z; positive
  elevation rotates about local −Y, lifting zero-pose boresight from +X toward
  +Z. The elevation pivot is 220 mm above base; zero azimuth is a fixture
  datum, not surveyed north.
- `FixedBase` and `RadomeEnvelope` stay fixed. `AzimuthStage` carries the
  yoke, platform and Pi; nested `ElevationPayload` carries the dish and RF
  enclosures. Edit the angle/pivot Spreadsheet aliases for poses; rebuild
  from [parameters.csv](parameters.csv) for other dimensions.
- [Geometry checks](exports/validation.json) cover 52 valid solids,
  285 selected-pair interference tests, and at least 43 mm radome margin
  at 5° elevation intervals from 0° to 90°. This is not a continuous collision
  check or validation of cabling, loads, RF feed/isolation, or weather sealing.
  The animation's speed is illustrative, not a motor profile.

## Replay and regenerate

Open the native assembly in FreeCAD and run [animate.FCMacro](animate.FCMacro);
run it again to pause. FreeCAD 26.3 uses standard Part and Spreadsheet only.
Run the GUI smoke test in a dedicated FreeCAD instance: it saves the initial
appearance, writes a [report](exports/gui-validation.json), and exits.

```powershell
& "$fc\python.exe" .\build_assembly.py
& "$fc\python.exe" .\test_assembly.py
& "$fc\FreeCAD.exe" .\test_gui.FCMacro
```

Render from the generated FreeCAD mesh with Blender 4.5 LTS, then encode with
FFmpeg. `--draft --stills-only` checks composition without rendering the sweep.
Publish the final exports, not the intermediate frames.

```powershell
& $blender -b --python-exit-code 1 --python .\render_blender.py -- --output .\render-output
ffmpeg -framerate 24 -start_number 1 -i .\render-output\frames\scan-%04d.png -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart .\render-output\scan-animation.mp4
ffmpeg -i .\render-output\scan-animation.mp4 -filter_complex "[0:v]fps=12,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=192[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" -loop 0 .\render-output\scan-animation.gif
```
