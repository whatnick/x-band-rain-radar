"""Build an editable Blender scene from the FreeCAD tessellation."""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from scan_motion import PERIOD_SECONDS, scan_angles


FPS = 24
COUNT = round(PERIOD_SECONDS * FPS)
SIZE = (1920, 1080)
CAD_SCALE = 0.001


def material(name, color, metallic=0, roughness=0.4):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat


def ghost_material():
    mat = bpy.data.materials.new("Radome | ghosted for illustration")
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    tree = mat.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    mix = tree.nodes.new("ShaderNodeMixShader")
    fresnel = tree.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.15
    level = tree.nodes.new("ShaderNodeMath")
    level.operation = "MULTIPLY_ADD"
    level.inputs[1].default_value = 0.22
    level.inputs[2].default_value = 0.018
    glow = tree.nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0.18, 0.65, 1.0, 1)
    glow.inputs["Strength"].default_value = 1.4
    tree.links.new(fresnel.outputs[0], level.inputs[0])
    tree.links.new(level.outputs[0], mix.inputs[0])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    tree.links.new(glow.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], output.inputs["Surface"])
    return mat


def emission(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    glow = tree.nodes.new("ShaderNodeEmission")
    glow.inputs[0].default_value = (*color, 1)
    tree.links.new(glow.outputs[0], tree.nodes.get("Material Output").inputs["Surface"])
    return mat


def camera(scene, name, location, target, scale, shift=0):
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = scale
    data.shift_x = shift
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def area(scene, name, location, target, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = energy, size, color
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def text(scene, cam, name, body, x, y, size, mat):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body, curve.size, curve.extrude = body, size, 0
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.parent = cam
    obj.location = (x, y, -0.8)
    obj.data.materials.append(mat)
    return obj


def shot_visibility(obj, detail_only):
    for frame, detail_active in ((1, False), (COUNT // 2 + 1, True)):
        obj.hide_render = detail_active != detail_only
        obj.keyframe_insert(data_path="hide_render", frame=frame)


def animation_rig(scene, pivot):
    az = bpy.data.objects.new("AZ | +Z rotation", None)
    el = bpy.data.objects.new("EL | local -Y rotation", None)
    for axis in (az, el):
        scene.collection.objects.link(axis)
        axis.empty_display_type = "PLAIN_AXES"
        axis.empty_display_size = 0.04
    el.parent = az
    el.location.z = pivot
    for index in range(COUNT + 1):
        bearing, tilt = scan_angles(index / COUNT)
        # Preserve unwrapped azimuth at the closing key.
        az.rotation_euler.z = math.radians(720 if index == COUNT else bearing)
        el.rotation_euler.y = -math.radians(tilt)
        az.keyframe_insert(data_path="rotation_euler", index=2, frame=index + 1)
        el.keyframe_insert(data_path="rotation_euler", index=1, frame=index + 1)
    for axis in (az, el):
        for curve in axis.animation_data.action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
    return {"fixed": None, "azimuth": az, "elevation": el}


def cad_objects(scene, source, axes):
    collection = bpy.data.collections.new("FreeCAD components | dimensions in metres")
    scene.collection.children.link(collection)
    radome = ghost_material()
    palette = {
        "reflector": material("Reflector | satin aluminium", (0.51, 0.57, 0.63), 0.76, 0.27),
        "feed": material("Feed | machined brass", (0.53, 0.26, 0.06), 0.72, 0.25),
        "encoder": material("Encoder housings | copper", (0.46, 0.23, 0.08), 0.55),
        "mount": material("Pedestal | powder coat", (0.075, 0.092, 0.13), 0.37),
        "motor": material("Motor | graphite", (0.035, 0.041, 0.048), 0.39),
        "rf": material("RF housing | amber anodised", (0.49, 0.12, 0.021), 0.46),
        "thermal": material("Heatsink | dark anodised", (0.06, 0.073, 0.09), 0.55),
    }
    fallback = {}
    shell = None
    for item in source["objects"]:
        mesh = bpy.data.meshes.new(item["name"])
        mesh.from_pydata([tuple(v * CAD_SCALE for v in point) for point in item["vertices"]],
                         [], item["triangles"])
        mesh.update()
        obj = bpy.data.objects.new(item["name"], mesh)
        collection.objects.link(obj)
        obj["FreeCAD label"] = item["label"]
        obj.parent = axes[item["frame"]]
        if item["name"] == "RadomeShell":
            shell = obj
            mat = radome
            obj.visible_shadow = False
        elif item["role"] in palette:
            mat = palette[item["role"]]
        else:
            color = tuple(item["color"])
            if color not in fallback:
                fallback[color] = material(f"CAD finish {len(fallback) + 1}",
                                           tuple(v ** 1.7 for v in color), 0.35)
            mat = fallback[color]
        mesh.materials.append(mat)
        for poly in mesh.polygons:
            poly.use_smooth = True
        weld = obj.modifiers.new("Join CAD face seams", "WELD")
        weld.merge_threshold = 1e-6
        split = obj.modifiers.new("Preserve machined edges", "EDGE_SPLIT")
        split.split_angle = math.radians(35)
    return shell


def setup(source, engine, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.render.engine = engine
    if engine == "CYCLES":
        scene.cycles.samples = 8 if draft else 24
        scene.cycles.use_denoising = True
    else:
        scene.eevee.taa_render_samples = 12 if draft else 40
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 50 if draft else 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, COUNT
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Studio ambience")
    scene.world.use_nodes = True
    ambient = scene.world.node_tree.nodes.get("Background")
    ambient.inputs[0].default_value = (0.18, 0.24, 0.36, 1)
    ambient.inputs[1].default_value = 0.32
    target = (0, 0, 0.23)
    area(scene, "Large softbox | key", (0.9, -0.9, 1.3), target, 155, 1.05, (1, 0.86, 0.72))
    area(scene, "Softbox | fill", (0.7, 0.95, 0.75), target, 90, 0.85, (0.62, 0.79, 1))
    area(scene, "Strip | rim", (-0.75, 0.25, 1.05), target, 150, 0.7, (0.51, 0.73, 1))
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.070))
    floor = bpy.context.object
    floor.name = "Studio ground"
    floor.data.materials.append(material("Studio | deep navy", (0.009, 0.014, 0.024), 0.0, 0.66))

    pivot = source["parameters"]["elevation_axis_height_mm"] * CAD_SCALE
    shell = cad_objects(scene, source, animation_rig(scene, pivot))
    wide = camera(scene, "01 | sweep", (1.3, -1.05, 0.88), (0, 0, 0.265), 1.65, -0.18)
    detail = camera(scene, "02 | mechanism detail", (1.24, -0.35, 0.61),
                    (0, 0, 0.19), 1.22, -0.18)
    ink = emission("Typography | silver", (0.72, 0.83, 0.95))
    accent = emission("Typography | ice blue", (0.15, 0.68, 1))
    muted = emission("Typography | slate", (0.36, 0.51, 0.68))
    for cam, tag, note in (
        (wide, "01  /  SCAN ASSEMBLY", "Ghosted radome  /  dual-axis sweep"),
        (detail, "02  /  MECHANISM DETAIL", "Radome hidden  /  feed and yoke"),
    ):
        s = cam.data.ortho_scale / 1.65
        left = -1.036 * s
        for label, body, y, size, finish in (
            ("section", tag, 0.285, 0.019, accent),
            ("title", "X-BAND\nRAIN RADAR", 0.20, 0.069, ink),
            ("aperture", "300 mm  /  PRIME FOCUS", 0.008, 0.024, ink),
            ("view", note, -0.048, 0.020, muted),
            ("disclaimer", "MECHANICAL CONCEPT  /  ILLUSTRATIVE MOTION", -0.377, 0.016, accent),
        ):
            overlay = text(scene, cam, f"{tag} | {label}", body, left, y * s, size * s, finish)
            shot_visibility(overlay, cam == detail)
    scene.camera = wide
    scene.timeline_markers.new("Complete system", frame=1).camera = wide
    scene.timeline_markers.new("Mechanism detail", frame=COUNT // 2 + 1).camera = detail
    shot_visibility(shell, False)
    shot_visibility(bpy.data.objects["RadomeFlange"], False)
    scene.frame_set(1)
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--engine", choices=("BLENDER_EEVEE_NEXT", "CYCLES"),
                        default="BLENDER_EEVEE_NEXT")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--stills-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    source = json.loads((ROOT / "exports" / "assembly-mesh.json").read_text(encoding="utf-8"))
    scene = setup(source, args.engine, args.draft)
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "scan-studio.blend"), compress=True)
    for name, frame in (("assembly-overview", 1), ("mechanism-detail", 174)):
        scene.frame_set(frame)
        scene.render.filepath = str(output / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    if not args.stills_only:
        frames = output / "frames"
        frames.mkdir(exist_ok=True)
        scene.render.filepath = str(frames / "scan-")
        bpy.ops.render.render(animation=True)
    (output / "animation.json").write_text(json.dumps({
        "renderer": f"Blender {bpy.app.version_string} / {args.engine}",
        "frames": COUNT, "fps": FPS, "duration_ms": round(PERIOD_SECONDS * 1000),
        "size": [dimension * scene.render.resolution_percentage // 100 for dimension in SIZE],
        "azimuth_turns": 2, "elevation_range_deg": [5, 85],
        "trajectory": "scan_motion.scan_angles",
        "geometry": "FreeCAD Part tessellation, assembly-mesh.json",
        "shots": ["Ghosted radome", "Mechanism detail"],
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
