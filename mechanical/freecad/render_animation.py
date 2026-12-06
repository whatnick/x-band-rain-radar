"""Render FreeCAD-tessellated solids using VTK and Pillow.

Run with a Python environment containing vtk and Pillow. No generated image
model is used: every solid comes from the native FreeCAD build.
"""

import json
import math
from pathlib import Path

import vtk
from PIL import Image
from vtk.util.numpy_support import vtk_to_numpy

from scan_motion import FRAMES_PER_SECOND, PERIOD_SECONDS, scan_angles


ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1100, 900


def matrix(azimuth, elevation, pivot, frame):
    az, el = math.radians(azimuth), math.radians(elevation)
    ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    result = vtk.vtkMatrix4x4()
    result.Identity()
    if frame == "fixed":
        return result
    rows = [[ca, -sa, 0, 0], [sa, ca, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    if frame == "elevation":
        rows = [[ca * ce, -sa, -ca * se, 0],
                [sa * ce, ca, -sa * se, 0],
                [se, 0, ce, pivot], [0, 0, 0, 1]]
    for i in range(4):
        for j in range(4):
            result.SetElement(i, j, rows[i][j])
    return result


def actor_for(item):
    points = vtk.vtkPoints()
    for point in item["vertices"]:
        points.InsertNextPoint(*point)
    cells = vtk.vtkCellArray()
    for triangle in item["triangles"]:
        cells.InsertNextCell(3, triangle)
    mesh = vtk.vtkPolyData()
    mesh.SetPoints(points)
    mesh.SetPolys(cells)
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputData(mesh)
    normals.SetFeatureAngle(55)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(normals.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*item["color"])
    prop.SetOpacity(item["opacity"])
    prop.SetSpecular(0.25)
    prop.SetSpecularPower(25)
    return actor


def text(renderer, value, x, y, size, color=(0.88, 0.93, 1)):
    actor = vtk.vtkTextActor()
    actor.SetInput(value)
    actor.SetDisplayPosition(x, y)
    prop = actor.GetTextProperty()
    prop.SetFontFamilyToArial()
    prop.SetFontSize(size)
    prop.SetColor(*color)
    renderer.AddViewProp(actor)
    return actor


def main():
    source = json.loads((ROOT / "exports" / "assembly-mesh.json").read_text())
    p = source["parameters"]
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.035, 0.055, 0.085)
    renderer.SetBackground2(0.12, 0.17, 0.23)
    renderer.GradientBackgroundOn()
    renderer.SetUseDepthPeeling(True)
    renderer.SetMaximumNumberOfPeels(30)
    renderer.SetOcclusionRatio(0.05)
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(True)
    window.SetAlphaBitPlanes(1)
    window.SetMultiSamples(0)
    window.SetSize(WIDTH, HEIGHT)
    window.AddRenderer(renderer)
    actors = []
    for item in source["objects"]:
        actor = actor_for(item)
        renderer.AddActor(actor)
        actors.append((item, actor))
    camera = renderer.GetActiveCamera()
    camera.SetPosition(920, -1200, 790)
    camera.SetFocalPoint(0, 0, 235)
    camera.SetViewUp(0, 0, 1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(445)
    renderer.ResetCameraClippingRange()
    text(renderer, "X-BAND RAIN RADAR", 36, 850, 30)
    text(renderer, "300 mm parabolic reflector | two-axis concept", 38, 818, 19)
    text(renderer, "GHOSTED FIXED RADOME", 38, 780, 14, (0.62, 0.73, 0.83))
    text(renderer, "Blue: rotating yoke / cradle   Gold: feed / encoders", 36, 100, 16)
    text(renderer, "Orange: RF / power / rotary joint   Green: Pi / SDR", 36, 76, 16)
    text(renderer, "CONCEPT ONLY - not RF, structural or weatherproof validation",
         36, 32, 16, (1, 0.65, 0.36))
    angle_label = text(renderer, "", 38, 740, 21, (0.42, 0.80, 1))
    text(renderer, "Illustrative motion - NOT commanded motor speed", 38, 713, 14)

    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.SetInputBufferTypeToRGB()
    capture.ReadFrontBufferOff()

    def frame(azimuth, elevation):
        for item, actor in actors:
            actor.SetUserMatrix(matrix(azimuth, elevation,
                                      p["elevation_axis_height_mm"], item["frame"]))
        angle_label.SetInput(f"AZ  {azimuth % 360:06.1f} deg     EL  {elevation:04.1f} deg")
        window.Render()
        capture.Modified()
        capture.Update()
        image = capture.GetOutput()
        pixels = vtk_to_numpy(image.GetPointData().GetScalars()).reshape(HEIGHT, WIDTH, 3)
        return Image.fromarray(pixels[::-1].copy())

    output = ROOT / "exports"
    frame(p["azimuth_deg"], p["elevation_deg"]).save(output / "assembly-overview.png")
    frames = []
    frame_count = int(PERIOD_SECONDS * FRAMES_PER_SECOND)
    for index in range(frame_count):
        frames.append(frame(*scan_angles(index / frame_count)))
        if index % 24 == 0:
            print(f"Rendered {index}/{frame_count}", flush=True)
    # A shared palette prevents frame-to-frame colour flicker.
    palette = frames[0].quantize(colors=192)
    indexed = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in frames]
    duration = [round((i + 1) * 100 / FRAMES_PER_SECOND) * 10
                - round(i * 100 / FRAMES_PER_SECOND) * 10 for i in range(frame_count)]
    indexed[0].save(output / "scan-animation.gif", save_all=True, append_images=indexed[1:],
                    duration=duration, loop=0, optimize=True, disposal=1)
    (output / "animation.json").write_text(json.dumps({
        "frames": frame_count, "duration_ms": sum(duration),
        "size": [WIDTH, HEIGHT], "azimuth_turns": 2,
        "elevation_range_deg": [5, 85],
        "trajectory": "scan_motion.scan_angles",
        "geometry": "FreeCAD Part tessellation, assembly-mesh.json",
    }, indent=2) + "\n")
    window.Finalize()
    print("Saved assembly-overview.png and scan-animation.gif", flush=True)


if __name__ == "__main__":
    main()
