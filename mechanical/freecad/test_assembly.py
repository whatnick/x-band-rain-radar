"""Focused geometry/kinematics regression checks with FreeCAD's Python."""

import FreeCAD as App
import Part

import math
from pathlib import Path
import unittest

from build_assembly import set_pose
from scan_motion import scan_angles


ROOT = Path(__file__).resolve().parent


class AssemblyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = App.openDocument(str(ROOT / "scan-head-concept.FCStd"))

    @classmethod
    def tearDownClass(cls):
        App.closeDocument(cls.doc.Name)

    def test_reflector_is_valid_300_mm_solid(self):
        shape = self.doc.Reflector300.Shape
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids), 1)
        self.assertAlmostEqual(shape.BoundBox.YLength, 300, places=4)
        self.assertAlmostEqual(shape.BoundBox.ZLength, 300, places=4)
        # Cross-section volume = integral(2*pi*r*thickness dr).
        self.assertAlmostEqual(shape.Volume, math.pi * 150 ** 2 * 3, places=3)
        for radius in (0, 30, 75, 120, 150):
            point = Part.Vertex(App.Vector(-60 + radius ** 2 / (4 * 120), radius, 0))
            self.assertLess(shape.distToShape(point)[0], 1e-6)

    def test_expression_driven_kinematics_after_reopen(self):
        for azimuth, elevation in ((0, 0), (90, 45), (270, 90)):
            set_pose(self.doc, azimuth, elevation)
            point = self.doc.ElevationPayload.getGlobalPlacement().multVec(
                App.Vector(100, 0, 0))
            az, el = math.radians(azimuth), math.radians(elevation)
            self.assertAlmostEqual(point.x, 100 * math.cos(el) * math.cos(az), places=5)
            self.assertAlmostEqual(point.y, 100 * math.cos(el) * math.sin(az), places=5)
            self.assertAlmostEqual(point.z, 220 + 100 * math.sin(el), places=5)

    def test_step_round_trip(self):
        shape = Part.read(str(ROOT / "exports" / "scan-head-concept.step"))
        self.assertTrue(shape.isValid())
        originals = [obj for obj in self.doc.Objects if obj.TypeId == "Part::Feature"]
        self.assertEqual(len(shape.Solids), len(originals))
        self.assertAlmostEqual(shape.Volume, sum(obj.Shape.Volume for obj in originals),
                               delta=0.1)

    def test_animation_limits_and_loop(self):
        for i in range(145):
            azimuth, elevation = scan_angles(i / 144)
            self.assertTrue(0 <= azimuth < 720)
            self.assertTrue(5 <= elevation <= 85)
        self.assertEqual(scan_angles(0), scan_angles(1))

    def test_stub_shafts_do_not_cross_the_feed_path(self):
        boresight = Part.makeCylinder(10, 100, App.Vector(-40, 0, 0),
                                     App.Vector(1, 0, 0))
        for side in ("Left", "Right"):
            shaft = self.doc.getObject(f"ElevationShaft{side}").Shape
            self.assertAlmostEqual(shaft.common(boresight).Volume, 0, places=5)
        self.assertAlmostEqual(
            self.doc.PayloadCradle.Shape.common(self.doc.Reflector300.Shape).Volume,
            0, places=5,
        )


if __name__ == "__main__":
    unittest.main()
