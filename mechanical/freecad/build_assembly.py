"""Build a native FreeCAD concept plus neutral and animation geometry.

Run with FreeCAD's bundled Python, or exec this file from its Python console.
Only FreeCAD's built-in Part and Spreadsheet modules are required.
"""

import FreeCAD as App
import Part

import csv
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
V = App.Vector
COLORS = {
    "metal": (0.65, 0.72, 0.79),
    "dark": (0.16, 0.21, 0.28),
    "blue": (0.12, 0.42, 0.68),
    "green": (0.10, 0.54, 0.36),
    "gold": (0.92, 0.65, 0.20),
    "orange": (0.94, 0.35, 0.12),
    "white": (0.84, 0.90, 0.96),
}


def load_parameters():
    with (ROOT / "parameters.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    values = {row["parameter"]: float(row["value"]) for row in rows}
    if len(values) != len(rows):
        raise ValueError("Duplicate parameter names")
    for key in ("dish_diameter_mm", "dish_thickness_mm", "dish_focal_ratio",
                "radome_inner_radius_mm", "radome_wall_mm"):
        if values[key] <= 0:
            raise ValueError(f"{key} must be positive")
    if values["elevation_min_deg"] > values["elevation_max_deg"]:
        raise ValueError("Reversed elevation limits")
    return rows, values


def box(x, y, z, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x, y, z))


def cylinder(radius, length, point=(0, 0, 0), axis=(0, 0, 1)):
    return Part.makeCylinder(radius, length, V(*point), V(*axis))


def ring(outer, inner, length, point=(0, 0, 0), axis=(0, 0, 1)):
    return cylinder(outer, length, point, axis).cut(
        cylinder(inner, length, point, axis)
    )


def rod(start, end, radius):
    direction = V(*end) - V(*start)
    return Part.makeCylinder(radius, direction.Length, V(*start), direction)


def quadratic(points):
    curve = Part.BezierCurve()
    curve.setPoles([V(*point) for point in points])
    return curve.toShape()


def reflector(diameter, focal_ratio, thickness, vertex):
    # Exact quadratic Bezier meridian: x = r^2/(4*f), revolved about +X.
    radius = diameter / 2
    depth = radius * radius / (4 * diameter * focal_ratio)
    front = quadratic([(vertex, 0, 0), (vertex, radius / 2, 0),
                       (vertex + depth, radius, 0)])
    back = quadratic([(vertex + depth - thickness, radius, 0),
                      (vertex - thickness, radius / 2, 0),
                      (vertex - thickness, 0, 0)])
    rim = Part.makeLine(V(vertex + depth, radius, 0),
                        V(vertex + depth - thickness, radius, 0))
    root = Part.makeLine(V(vertex - thickness, 0, 0), V(vertex, 0, 0))
    return Part.Face(Part.Wire([front, rim, back, root])).revolve(
        V(0, 0, 0), V(1, 0, 0), 360
    )


def belt_outline(large, small, distance, height=3):
    """Smooth belt envelope around two coplanar pulleys; no tooth model."""
    angle = math.acos((large - small) / distance)

    def contour(inset):
        points = []
        for i in range(49):
            theta = angle + (2 * math.pi - 2 * angle) * i / 48
            points.append(V((large - inset) * math.cos(theta),
                            (large - inset) * math.sin(theta), 0))
        for i in range(25):
            theta = -angle + 2 * angle * i / 24
            points.append(V(distance + (small - inset) * math.cos(theta),
                            (small - inset) * math.sin(theta), 0))
        return Part.Face(Part.makePolygon(points + [points[0]]))

    return contour(0).cut(contour(2)).extrude(V(0, 0, height))


def pose(azimuth, elevation, pivot):
    az = App.Placement(V(0, 0, 0), App.Rotation(V(0, 0, 1), azimuth))
    el = App.Placement(V(0, 0, pivot), App.Rotation(V(0, -1, 0), elevation))
    return az, az.multiply(el)


def set_pose(doc, azimuth, elevation):
    doc.Parameters.set(doc.Parameters.getCellFromAlias("azimuth_deg"), str(azimuth))
    doc.Parameters.set(doc.Parameters.getCellFromAlias("elevation_deg"), str(elevation))
    doc.recompute()


def build():
    rows, p = load_parameters()
    if App.ActiveDocument and App.ActiveDocument.Name == "ScanHeadConcept":
        raise RuntimeError("Close ScanHeadConcept before rebuilding")
    doc = App.newDocument("ScanHeadConcept")
    doc.Label = "300 mm X-band scan head - CONCEPT"
    sheet = doc.addObject("Spreadsheet::Sheet", "Parameters")
    for col, value in zip("ABCD", ("Parameter", "Value", "Unit", "Status")):
        sheet.set(f"{col}1", value)
    for index, row in enumerate(rows, 2):
        key = row["parameter"]
        sheet.set(f"A{index}", key)
        sheet.set(f"B{index}", row["value"])
        sheet.set(f"C{index}", row["unit"])
        sheet.set(f"D{index}", row["status"])
        sheet.setAlias(f"B{index}", key)
    doc.recompute()
    fixed = doc.addObject("App::Part", "FixedBase")
    az = doc.addObject("App::Part", "AzimuthStage")
    payload = doc.addObject("App::Part", "ElevationPayload")
    az.addObject(payload)
    az.Placement = pose(p["azimuth_deg"], 0, 0)[0]
    az.setExpression("Placement.Rotation.Angle", "Parameters.azimuth_deg")
    payload.Placement = App.Placement(
        V(0, 0, p["elevation_axis_height_mm"]),
        App.Rotation(V(0, -1, 0), p["elevation_deg"]),
    )
    payload.setExpression("Placement.Base.z", "Parameters.elevation_axis_height_mm")
    payload.setExpression("Placement.Rotation.Angle", "Parameters.elevation_deg")
    dome = doc.addObject("App::Part", "RadomeEnvelope")
    objects = []

    def add(name, label, shape, parent, frame, color, role, opacity=1):
        if shape.isNull() or not shape.isValid() or not shape.Solids:
            raise ValueError(f"Invalid solid: {name}")
        obj = doc.addObject("Part::Feature", name)
        obj.Label = label
        obj.Shape = shape
        parent.addObject(obj)
        obj.addProperty("App::PropertyString", "Role", "Concept")
        obj.Role = role
        obj.addProperty("App::PropertyString", "MotionFrame", "Concept")
        obj.MotionFrame = frame
        obj.addProperty("App::PropertyColor", "ConceptColor", "Concept")
        obj.ConceptColor = COLORS[color]
        obj.addProperty("App::PropertyFloat", "ConceptOpacity", "Concept")
        obj.ConceptOpacity = opacity
        if obj.ViewObject:
            obj.ViewObject.ShapeColor = COLORS[color]
            obj.ViewObject.Transparency = int(100 * (1 - opacity))
            obj.ViewObject.LineColor = (0.12, 0.15, 0.20)
        objects.append(obj)
        return obj

    thickness = p["base_plate_thickness_mm"]
    add("BasePlate", "Fixed base plate", ring(p["base_radius_mm"], 36, thickness,
        (0, 0, -thickness)), fixed, "fixed", "dark", "mount")
    add("MountSpigot", "Tower adapter envelope - not structural design",
        ring(65, 55, 60, (0, 0, -68)), fixed, "fixed", "metal", "mount")
    add("AzBearing", "Azimuth bearing envelope", ring(115, 90, 18),
        fixed, "fixed", "metal", "bearing")
    add("AzEncoderRing", "Output-axis encoder ring envelope",
        ring(85, 78, 4, (0, 0, 8)), fixed, "fixed", "gold", "encoder")
    add("AzReadhead", "Azimuth encoder readhead envelope",
        box(80, -10, 12, 22, 20, 12), az, "azimuth", "green", "encoder")
    add("EthernetJoint", "Ethernet and DC rotary-joint envelope",
        cylinder(p["rotary_joint_keepout_radius_mm"],
                 p["rotary_joint_keepout_height_mm"], (0, 0, -50)),
        fixed, "fixed", "orange", "rotary-joint")
    add("AzPlatform", "Rotating azimuth platform",
        ring(p["azimuth_platform_radius_mm"], 36, 10, (0, 0, 20)),
        az, "azimuth", "blue", "structure")
    add("AzPulley", "Azimuth driven pulley envelope",
        ring(163, 145, 10, (0, 0, 5)), az, "azimuth", "metal", "drive")
    az_belt = belt_outline(165, 12, 200)
    az_belt.translate(V(0, 0, 8))
    add("AzBelt", "Azimuth belt envelope - no teeth",
        az_belt, fixed, "fixed", "dark", "drive")
    add("AzStepper", "Printer-market azimuth stepper envelope",
        box(179, -21, -48, 42, 42, 40), fixed, "fixed", "dark", "motor")
    add("AzDriveShaft", "Azimuth motor shaft",
        cylinder(3, 25, (200, 0, -8)), fixed, "fixed", "metal", "drive")
    add("AzSmallPulley", "Azimuth motor pulley envelope",
        cylinder(10, 10, (200, 0, 5)), fixed, "fixed", "gold", "drive")
    add("AzHome", "Azimuth home switch envelope",
        box(-185, -12, 2, 20, 24, 16), fixed, "fixed", "green", "home")
    add("AzHomeFlag", "Azimuth home target",
        box(-180, -6, 14, 8, 12, 6), az, "azimuth", "orange", "home")
    half = p["yoke_half_spacing_mm"]
    pivot = p["elevation_axis_height_mm"]
    add("YokeBridge", "Yoke bridge",
        box(-35, -half - 12, 30, 70, 2 * half + 24, 20),
        az, "azimuth", "blue", "structure")
    for sign, side in ((-1, "Left"), (1, "Right")):
        y = sign * half - 10
        add(f"Yoke{side}", f"{side} elevation upright",
            box(-25, y, 50, 50, 20, pivot - 30),
            az, "azimuth", "blue", "structure")
        add(f"Bearing{side}", f"{side} elevation bearing envelope",
            ring(24, 8, 26, (0, sign * half - 13, pivot), (0, 1, 0)),
            az, "azimuth", "metal", "bearing")
    for sign, side in ((-1, "Left"), (1, "Right")):
        start = -half - 18 if sign < 0 else half - 20
        add(f"ElevationShaft{side}", f"{side} elevation stub shaft",
            cylinder(8, 38, (0, start, 0), (0, 1, 0)),
            payload, "elevation", "metal", "drive")
    add("ElEncoder", "Elevation output-axis encoder envelope",
        cylinder(20, 8, (0, -half - 25, pivot), (0, 1, 0)),
        az, "azimuth", "gold", "encoder")
    add("ElHomeLimits", "Elevation home/limit bracket envelope",
        box(-30, -half - 35, pivot - 45, 60, 10, 25),
        az, "azimuth", "green", "home")
    add("ElStepper", "Printer-market elevation stepper envelope",
        box(69, half + 25, pivot - 101, 42, 42, 42),
        az, "azimuth", "dark", "motor")
    add("ElLargePulley", "Elevation driven pulley envelope",
        ring(45, 10, 10, (0, half + 15, 0), (0, 1, 0)),
        payload, "elevation", "metal", "drive")
    add("ElSmallPulley", "Elevation motor pulley envelope",
        cylinder(10, 10, (90, half + 15, pivot - 80), (0, 1, 0)),
        az, "azimuth", "gold", "drive")
    distance = math.hypot(90, 80)
    el_belt = belt_outline(47, 12, distance)
    orientation = App.Rotation(V(0, 0, 1), V(0, 1, 0)).multiply(
        App.Rotation(V(0, 0, 1), math.degrees(math.atan2(80, 90)))
    )
    el_belt.Placement = App.Placement(V(0, half + 18, pivot), orientation)
    add("ElBelt", "Elevation belt envelope - no teeth",
        el_belt, az, "azimuth", "dark", "drive")
    add("PayloadCradle", "Tilting payload backing and trunnion cradle",
        box(-145, -half + 20, -12, 80, 2 * half - 40, 24),
        payload, "elevation", "blue", "structure")
    for sign in (-1, 1):
        add(f"CradleArm{'P' if sign > 0 else 'N'}", "Cradle shaft arm",
            box(-130, sign * (half - 20) - 6, -12, 138, 12, 24),
            payload, "elevation", "blue", "structure")
    dish = reflector(p["dish_diameter_mm"], p["dish_focal_ratio"],
                     p["dish_thickness_mm"], p["dish_vertex_offset_mm"])
    add("Reflector300", "300 mm parabolic reflector - f/D 0.4 concept",
        dish, payload, "elevation", "white", "reflector")
    depth = (p["dish_diameter_mm"] / 2) ** 2 / (
        4 * p["dish_diameter_mm"] * p["dish_focal_ratio"])
    vertex = p["dish_vertex_offset_mm"]
    focus = vertex + p["dish_diameter_mm"] * p["dish_focal_ratio"]
    radius = p["dish_diameter_mm"] / 2
    add("DishRim", "Reflector rim envelope",
        ring(radius + 3, radius, 6, (vertex + depth - 6, 0, 0), (1, 0, 0)),
        payload, "elevation", "metal", "structure")
    for sign in (-1, 1):
        x_back = vertex + 65 ** 2 / (
            4 * p["dish_diameter_mm"] * p["dish_focal_ratio"]
        ) - p["dish_thickness_mm"]
        add(f"DishMount{'P' if sign > 0 else 'N'}", "Reflector mounting standoff",
            rod((-70, sign * 65, 0), (x_back, sign * 65, 0), 5),
            payload, "elevation", "metal", "structure")
    add("FeedHorn", "Prime-focus X-band feed envelope - not RF designed",
        Part.makeCone(20, 7, 35, V(focus - 15, 0, 0), V(1, 0, 0)),
        payload, "elevation", "gold", "feed")
    for index in range(3):
        theta = math.radians(90 + index * 120)
        add(f"FeedStrut{index + 1}", "Feed support strut",
            rod((vertex + depth, radius * math.cos(theta), radius * math.sin(theta)),
                (focus + 20, 10 * math.cos(theta), 10 * math.sin(theta)), 2.5),
            payload, "elevation", "metal", "structure")
    add("RFEnclosure", "Converter and PA enclosure envelope",
        box(-140, -60, 15, 65, 120, 55),
        payload, "elevation", "orange", "rf")
    for index in range(7):
        add(f"HeatsinkFin{index}", "PA heatsink fin envelope",
            box(-150, -60 + index * 18, 15, 10, 3, 55),
            payload, "elevation", "dark", "thermal")
    add("LimeSDR", "LimeSDR envelope - dimensions unverified",
        box(-135, -60, -55, 55, 90, 12),
        payload, "elevation", "green", "electronics")
    add("PiEnclosure", "Rotating Pi and storage envelope",
        box(-190, -60, 45, 90, 80, 35),
        az, "azimuth", "green", "electronics")
    add("PowerControl", "Power and controller envelope",
        box(-170, 35, 45, 70, 60, 25),
        az, "azimuth", "orange", "electronics")
    add("ElevationCable", "Elevation cable-service loop envelope",
        Part.makeTorus(38, 4, V(0, -half + 38, pivot), V(0, 1, 0),
                       0, 360, 270),
        az, "azimuth", "orange", "cable")
    radius = p["radome_inner_radius_mm"]
    skirt = p["radome_skirt_height_mm"]
    wall = p["radome_wall_mm"]
    shell = ring(radius + wall, radius, skirt)
    cap = Part.makeSphere(radius + wall, V(0, 0, skirt),
                          V(0, 0, 1), 0, 90, 360).cut(
        Part.makeSphere(radius, V(0, 0, skirt), V(0, 0, 1), 0, 90, 360)
    )
    add("RadomeShell", f"{2 * radius:g} mm ID radome - unqualified material",
        shell.fuse(cap).removeSplitter(), dome, "fixed", "white", "radome", 0.12)
    add("RadomeFlange", "Radome sealing flange envelope",
        ring(radius + 22, radius, 10), dome, "fixed", "metal", "radome")
    doc.recompute()
    # Test the expression-driven native kinematics, not just renderer transforms.
    set_pose(doc, 90, 45)
    assert abs(az.Placement.Rotation.Angle - math.pi / 2) < 1e-8
    assert abs(payload.Placement.Rotation.Angle - math.pi / 4) < 1e-8
    set_pose(doc, p["azimuth_deg"], p["elevation_deg"])
    doc.recompute()
    validate_and_export(doc, objects, p, depth, focus)
    return doc


def validate_and_export(doc, objects, p, depth, focus):
    output = ROOT / "exports"
    output.mkdir(exist_ok=True)
    mesh_objects = []
    for obj in objects:
        vertices, triangles = obj.Shape.tessellate(1.0)
        mesh_objects.append({
            "name": obj.Name, "label": obj.Label, "frame": obj.MotionFrame,
            "role": obj.Role, "color": list(obj.ConceptColor[:3]),
            "opacity": obj.ConceptOpacity,
            "vertices": [[v.x, v.y, v.z] for v in vertices],
            "triangles": [list(t) for t in triangles],
        })
    # Rotation-invariant containment: the dome is axisymmetric, so azimuth
    # does not change clearance. Check elevation in 5-degree increments.
    radius = p["radome_inner_radius_mm"]
    skirt = p["radome_skirt_height_mm"]
    minimum = float("inf")
    floor_margin = float("inf")
    for elevation in range(int(p["elevation_min_deg"]),
                           int(p["elevation_max_deg"]) + 1, 5):
        az, el = pose(0, elevation, p["elevation_axis_height_mm"])
        for obj in objects:
            if obj.MotionFrame == "fixed":
                continue
            transform = el if obj.MotionFrame == "elevation" else az
            # Bounding-box corners conservatively enclose the entire solid.
            bounds = obj.Shape.BoundBox
            for corner in itertools.product((bounds.XMin, bounds.XMax),
                                            (bounds.YMin, bounds.YMax),
                                            (bounds.ZMin, bounds.ZMax)):
                point = transform.multVec(V(*corner))
                distance = math.sqrt(point.x ** 2 + point.y ** 2
                                     + max(0, point.z - skirt) ** 2)
                minimum = min(minimum, radius - distance)
                floor_margin = min(floor_margin, point.z)
    if minimum < p["service_clearance_mm"]:
        raise ValueError(f"Radome envelope margin only {minimum:.2f} mm")
    if floor_margin < 0:
        raise ValueError(f"Moving assembly below base plane by {-floor_margin:.2f} mm")
    # Representative interference checks between reflector/feed and fixed yoke.
    obstacle_names = ("YokeLeft", "YokeRight", "YokeBridge", "PiEnclosure",
                      "PowerControl")
    collision_checks = 0
    for elevation in range(0, 91, 5):
        _, transform = pose(0, elevation, p["elevation_axis_height_mm"])
        for name in ("Reflector300", "FeedHorn", "RFEnclosure"):
            shape = doc.getObject(name).Shape.copy()
            shape.Placement = transform.multiply(shape.Placement)
            for obstacle_name in obstacle_names:
                obstacle = doc.getObject(obstacle_name).Shape
                overlap = shape.common(obstacle).Volume
                collision_checks += 1
                if overlap > 0.01:
                    raise ValueError(
                        f"{name}/{obstacle_name}: {overlap:.2f} mm3 at {elevation} deg"
                    )
    metadata = {
        "status": "concept-only, not a fabrication or RF design",
        "freecad_version": ".".join(App.Version()[:3]),
        "units": "mm, degrees",
        "objects": len(objects),
        "solid_count": sum(len(obj.Shape.Solids) for obj in objects),
        "all_shapes_valid": all(obj.Shape.isValid() for obj in objects),
        "dish_diameter_mm": p["dish_diameter_mm"],
        "dish_focal_length_mm": p["dish_diameter_mm"] * p["dish_focal_ratio"],
        "dish_depth_mm": depth,
        "focus_local_x_mm": focus,
        "elevation_sample_step_deg": 5,
        "conservative_radome_margin_mm": round(minimum, 3),
        "moving_part_floor_margin_mm": round(floor_margin, 3),
        "sampled_interference_checks": collision_checks,
        "limitations": [
            "Selected-pair interference checks only; fasteners/drives/cables not qualified",
            "Bounding-box radome checks sampled in elevation, not continuous motion",
            "Single-feed mechanical concept; duplexing/isolation and RF design unresolved",
            "No structural, thermal, waterproofing or manufacturing validation",
        ],
    }
    doc.saveAs(str(ROOT / "scan-head-concept.FCStd"))
    export_shapes = []
    az, el = pose(p["azimuth_deg"], p["elevation_deg"],
                  p["elevation_axis_height_mm"])
    for obj in objects:
        shape = obj.Shape.copy()
        if obj.MotionFrame != "fixed":
            transform = el if obj.MotionFrame == "elevation" else az
            shape.Placement = transform.multiply(shape.Placement)
        export_shapes.append(shape)
    Part.makeCompound(export_shapes).exportStep(str(output / "scan-head-concept.step"))
    (output / "assembly-mesh.json").write_text(json.dumps({
        "parameters": p, "objects": mesh_objects,
    }, separators=(",", ":")), encoding="utf-8")
    (output / "validation.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, indent=2), flush=True)


if __name__ == "__main__":
    build()
