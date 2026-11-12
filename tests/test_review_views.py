"""Objective camera-direction checks of the reference-to-3D review gate (.agents/skills/riff-racers-reference-to-3d/scripts)."""
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / ".agents/skills/riff-racers-reference-to-3d/scripts"
sys.path.insert(0, str(SCRIPTS))
import view_geometry as vg  # noqa: E402

spec = importlib.util.spec_from_file_location("validate_review", SCRIPTS / "validate_review.py")
validate_review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_review)

UP = [0, 0, 1]
CAMS = {  # Blender world axes: asset front faces -Y
    "front": {"forward": [0, 1, 0], "up": UP},
    "back": {"forward": [0, -1, 0], "up": UP},
    "side_right": {"forward": [1, 0, 0], "up": UP},     # camera at -X looks +X: shows the asset's right side
    "side_left": {"forward": [-1, 0, 0], "up": UP},
    "top": {"forward": [0, 0, -1], "up": [0, -1, 0]},     # plan view, asset front up in the image
}


class ViewGeometryTests(unittest.TestCase):
    def test_canonical_views_pass(self):
        for view, cam in (("front", "front"), ("back", "back"), ("side", "side_right"), ("side", "side_left"), ("top", "top")):
            res = vg.check_view(view, CAMS[cam])
            self.assertEqual(res["problems"], [], (view, cam))

    def test_back_render_taken_from_the_front_is_caught_and_named(self):
        res = vg.check_view("back", CAMS["front"])
        self.assertEqual(len(res["problems"]), 1)
        self.assertIn("actually shows the front view", res["problems"][0])

    def test_front_in_image_follows_the_camera(self):
        self.assertEqual(vg.front_in_image(CAMS["front"]), "toward_camera")
        self.assertEqual(vg.front_in_image(CAMS["back"]), "away_from_camera")
        self.assertEqual(vg.front_in_image(CAMS["side_left"]), "left")     # camera at +X: asset front (-Y) is image-left
        self.assertEqual(vg.front_in_image(CAMS["side_right"]), "right")
        self.assertEqual(vg.front_in_image(CAMS["top"]), "up")

    def test_mirrored_reference_is_rejected(self):
        ok = vg.check_view("side", CAMS["side_left"], reference_front_in_image="left")
        self.assertEqual(ok["problems"], [])
        bad = vg.check_view("side", CAMS["side_left"], reference_front_in_image="right")
        self.assertTrue(any("mirrored" in p for p in bad["problems"]))

    def test_tolerance_boundaries(self):
        import math
        for deg, expect_ok in ((4.0, True), (6.0, False)):
            r = math.radians(deg)
            cam = {"forward": [math.sin(r), math.cos(r), 0], "up": UP}
            self.assertEqual(vg.check_view("front", cam)["problems"] == [], expect_ok, deg)

    def test_three_quarter_azimuth_and_elevation(self):
        import math
        def cam(az, el):          # camera on the front side, rotated az degrees toward +X, raised el degrees
            a, e = math.radians(az), math.radians(el)
            to_cam = (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
            fwd = tuple(-c for c in to_cam)
            right = vg._cross(fwd, UP)
            up = vg._cross(right, fwd)
            return {"forward": list(fwd), "up": list(up)}
        self.assertEqual(vg.check_view("threequarter", cam(40, 20))["problems"], [])
        self.assertTrue(vg.check_view("threequarter", cam(10, 20))["problems"])      # almost a front view
        self.assertTrue(vg.check_view("threequarter", cam(90, 20))["problems"])      # a side view
        self.assertTrue(vg.check_view("threequarter", cam(40, 70))["problems"])      # too steep
        self.assertTrue(vg.check_view("threequarter", cam(140, 20))["problems"])     # camera behind the asset

    def test_matrix_world_input_matches_forward_up(self):
        # Blender camera at -Y looking +Y: rotation 90 deg about X -> columns (1,0,0),(0,0,1),(0,-1,0); forward = -column 2 = (0,1,0)
        m = [[1, 0, 0, 0], [0, 0, -1, -5], [0, 1, 0, 1], [0, 0, 0, 1]]
        self.assertEqual(vg.check_view("front", {"matrix_world": m})["problems"], [])
        self.assertEqual(vg.front_in_image({"matrix_world": m}), "toward_camera")

    def test_invalid_records_are_problems_not_crashes(self):
        self.assertTrue(vg.check_view("front", {"forward": [0, 1, 0]})["problems"])
        self.assertTrue(vg.check_view("front", {"forward": [0, 0, 0], "up": UP})["problems"])
        self.assertTrue(vg.check_view("front", {"forward": [0, 1, 0], "up": [0, 1, 0]})["problems"])     # not perpendicular
        self.assertTrue(vg.check_view("front", {"forward": [float("nan"), 1, 0], "up": UP})["problems"])
        self.assertTrue(vg.check_view("front", "front")["problems"])

    def test_filename_conflicts_are_hints(self):
        self.assertEqual(vg.filename_conflicts("back", {"render": "review/back_render.png"}), [])
        self.assertTrue(vg.filename_conflicts("back", {"reference": "ref/imani_front.png"}))
        self.assertEqual(vg.filename_conflicts("threequarter", {"reference": "ref/imani_hero.png"}), [])
        self.assertEqual(vg.filename_conflicts("front", {"render": "r/frontal_wheel.png"}), [])


class ValidateReviewIntegrationTests(unittest.TestCase):
    def manifest(self, tmp):
        names = ("front", "side", "back", "threequarter")
        views = []
        for n in names:
            for kind in ("ref", "review"):
                (tmp / kind).mkdir(exist_ok=True)
            for f in (f"ref/{n}.png", f"review/{n}_render.png", f"review/{n}_compare.png"):
                (tmp / f).write_bytes(b"x")
            views.append({"name": n, "reference": f"ref/{n}.png", "render": f"review/{n}_render.png", "overlay": f"review/{n}_compare.png", "score": 92,
                          "camera_match_confirmed": True, "orientation_confirmed": True, "rationale": "matched against registered crop",
                          "camera": {"front": CAMS["front"], "side": CAMS["side_left"], "back": CAMS["back"],
                                     "threequarter": {"forward": [-0.55, 0.75, -0.36], "up": [-0.2, 0.28, 0.93]}}[n]})
        (tmp / "ref/hero.png").write_bytes(b"x")
        face_views = [{"name": n, "reference": f"ref/{n}.png", "render": f"review/{n}_r.png", "overlay": f"review/{n}_o.png", "score": 92,
                       "camera_match_confirmed": True, "orientation_confirmed": True, "rationale": "face close-up matched"} for n in ("face_front", "face_threequarter")]
        for v in face_views:
            for k in ("reference", "render", "overlay"):
                (tmp / v[k]).write_bytes(b"x")
        return {"schema_version": 2, "asset_id": "T", "asset_type": "driver", "hero_reference": "ref/hero.png",
                "assessment": {"reviewer": "t", "reviewer_type": "human", "date": "2026-11-11"},
                "scores": {"silhouette_proportions": 92, "distinctive_details": 92, "geometry_accuracy": 92, "materials_colors": 92, "identity": 92},
                "views": views,
                "face": {"neutral_expression_checked": True, "scores": {"head_shape": 92, "eyes_brows": 92, "nose_mouth": 92, "hair_hairline": 92, "skin_surface": 92},
                         "views": face_views, "blocking_issues": []},
                "blocking_issues": [], "technical": {}}

    def test_verified_cameras_pass_and_are_listed(self):
        with tempfile.TemporaryDirectory() as d:
            doc = self.manifest(Path(d))
            res = validate_review.evaluate(doc, Path(d), require_camera=False)
            self.assertEqual(res["problems"], [])
            self.assertEqual(sorted(res["camera_verified_views"]), ["views.back", "views.front", "views.side", "views.threequarter"])
            self.assertTrue(any("NOT objectively verified" in n for n in res["notes"]))      # the face views carry no camera record

    def test_declared_back_view_with_a_front_camera_fails_despite_the_checkbox(self):
        with tempfile.TemporaryDirectory() as d:
            doc = self.manifest(Path(d))
            bad = copy.deepcopy(doc)
            next(v for v in bad["views"] if v["name"] == "back")["camera"] = CAMS["front"]
            res = validate_review.evaluate(bad, Path(d))
            self.assertEqual(res["status"], "NOT_READY")
            self.assertTrue(any("actually shows the front view" in p for p in res["problems"]))

    def test_mirrored_side_reference_fails(self):
        with tempfile.TemporaryDirectory() as d:
            doc = self.manifest(Path(d))
            side = next(v for v in doc["views"] if v["name"] == "side")
            side["reference_front_in_image"] = "right"      # the render (camera at +X) faces left
            res = validate_review.evaluate(doc, Path(d))
            self.assertTrue(any("mirrored" in p for p in res["problems"]))

    def test_require_camera_data_flag(self):
        with tempfile.TemporaryDirectory() as d:
            doc = self.manifest(Path(d))
            self.assertEqual(validate_review.evaluate(doc, Path(d), require_camera=False)["problems"], [])
            strict = validate_review.evaluate(doc, Path(d), require_camera=True)
            self.assertTrue(any("No recorded render camera" in p for p in strict["problems"]))      # face views lack a record

    def test_old_manifests_without_camera_still_evaluate(self):
        with tempfile.TemporaryDirectory() as d:
            doc = self.manifest(Path(d))
            for v in doc["views"]:
                v.pop("camera")
            res = validate_review.evaluate(doc, Path(d))
            self.assertEqual(res["problems"], [])
            self.assertEqual(res["camera_verified_views"], [])

    def test_template_manifest_has_the_new_optional_fields(self):
        tpl = json.loads((ROOT / ".agents/skills/riff-racers-reference-to-3d/examples/quality-manifest-template.json").read_text())
        for v in tpl["views"]:
            self.assertIn("camera", v)
            self.assertIn("reference_front_in_image", v)


if __name__ == "__main__":
    unittest.main()
