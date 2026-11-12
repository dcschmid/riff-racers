#!/usr/bin/env python3
"""Objective camera-direction checks for review views. Pure arithmetic on recorded camera data; NO image analysis, NO likeness claim.

Why: the review manifest used to rely on two self-declared booleans (`camera_match_confirmed`, `orientation_confirmed`). A review sheet whose
"back" render was really taken from the front (or whose side reference is mirrored relative to the render) passed as long as someone ticked the
boxes, and file names such as `front.png` were trusted as-is. This module checks the *recorded camera of the render* against the canonical
direction of the declared view and, when the reference's own orientation is declared, whether render and reference face the same way.

Conventions (Blender world axes, the project's authoring frame; glTF Y-up/+Z-forward is produced at export):
  * the asset's FRONT faces -Y, its UP is +Z, its right-hand side is -X;
  * a camera looks along its local -Z (`forward`), its local +Y is `up`, its local +X is image-right (`right = forward x up`).

Camera record (per view, written by `references/CAMERA_CAPTURE.md`, a JSON object):
  {"forward": [x, y, z], "up": [x, y, z], "type": "ORTHO"|"PERSP"}          or   {"matrix_world": [[...4 rows...]], "type": ...}

CLI:  view_geometry.py VIEW CAMERA.json [--reference-front-in-image left|right|up|down|toward_camera|away_from_camera]
"""
import json
import math
import re
import sys

ASSET_FRONT = (0.0, -1.0, 0.0)
ASSET_UP = (0.0, 0.0, 1.0)
ORTHO_TOLERANCE_DEG = 5.0
THREEQUARTER_AZIMUTH_DEG = (25.0, 65.0)     # horizontal angle between the asset front and the direction to the camera
THREEQUARTER_ELEVATION_DEG = (-5.0, 40.0)

# view name -> expected camera forward vector(s) (the camera looks along this); face views use the same directions
EXPECTED_FORWARD = {
    "front": [(0.0, 1.0, 0.0)],
    "back": [(0.0, -1.0, 0.0)],
    "side": [(-1.0, 0.0, 0.0), (1.0, 0.0, 0.0)],       # either profile; the record says which side is shown
    "top": [(0.0, 0.0, -1.0)],
}
ALIASES = {"face_front": "front", "face_side": "side", "face_back": "back", "rear": "back", "left": "side", "right": "side",
           "face_threequarter": "threequarter", "three_quarter": "threequarter", "3q": "threequarter"}
VIEW_TOKENS = {"front": ("front",), "back": ("back", "rear"), "side": ("side", "profile", "left", "right"), "top": ("top", "plan", "overhead"),
               "threequarter": ("threequarter", "three_quarter", "three-quarter", "3q", "34", "hero")}


def canonical(name):
    return ALIASES.get(name, name)


def _norm(v):
    n = math.sqrt(sum(c * c for c in v))
    if n < 1e-9:
        raise ValueError("zero-length direction vector")
    return tuple(c / n for c in v)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _angle_deg(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, _dot(_norm(a), _norm(b))))))


def vectors(camera):
    """(forward, up) unit vectors from a camera record."""
    if not isinstance(camera, dict):
        raise ValueError("camera record must be an object")
    for key in ("forward", "up"):
        if key in camera and (not isinstance(camera[key], (list, tuple)) or len(camera[key]) != 3
                              or any(isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c) for c in camera[key])):
            raise ValueError(f"camera.{key} must be three finite numbers")
    if "forward" in camera and "up" in camera:
        fwd, up = _norm(camera["forward"]), _norm(camera["up"])
    elif "matrix_world" in camera:
        m = camera["matrix_world"]
        if not (isinstance(m, (list, tuple)) and len(m) >= 3 and all(isinstance(r, (list, tuple)) and len(r) >= 3 for r in m[:3])):
            raise ValueError("camera.matrix_world must be a 4x4 (or 3x3) nested list")
        fwd = _norm(tuple(-m[r][2] for r in range(3)))           # local -Z in world space (columns are the object axes)
        up = _norm(tuple(m[r][1] for r in range(3)))
    else:
        raise ValueError("camera record needs forward+up or matrix_world")
    if abs(_dot(fwd, up)) > 0.05:
        raise ValueError("camera forward and up are not perpendicular (|dot| > 0.05); record the real camera matrix")
    return fwd, up


def front_in_image(camera):
    """Where the asset's front points in the rendered image: left/right/up/down, or toward_camera/away_from_camera for front/back/top-like views."""
    fwd, up = vectors(camera)
    right = _cross(fwd, up)
    x, y, z = _dot(ASSET_FRONT, right), _dot(ASSET_FRONT, up), _dot(ASSET_FRONT, fwd)
    if abs(z) >= 0.7:
        return "toward_camera" if z < 0 else "away_from_camera"
    if abs(x) >= abs(y):
        return "right" if x > 0 else "left"
    return "up" if y > 0 else "down"


def check_view(name, camera, reference_front_in_image=None, ortho_tolerance=ORTHO_TOLERANCE_DEG):
    """Return {"problems": [...], "notes": [...], "computed": {...}} for one declared view name and its recorded render camera."""
    problems, notes, computed = [], [], {}
    view = canonical(name)
    try:
        fwd, up = vectors(camera)
    except ValueError as exc:
        return {"problems": [f"{name}: {exc}"], "notes": [], "computed": {}}
    to_camera = tuple(-c for c in fwd)
    horizontal = (to_camera[0], to_camera[1], 0.0)
    elevation = math.degrees(math.asin(max(-1.0, min(1.0, to_camera[2]))))
    computed.update(forward=[round(c, 4) for c in fwd], front_in_image=front_in_image(camera), elevation_deg=round(elevation, 2))
    if view in EXPECTED_FORWARD:
        best = min(EXPECTED_FORWARD[view], key=lambda e: _angle_deg(fwd, e))
        err = _angle_deg(fwd, best)
        computed["angle_to_canonical_deg"] = round(err, 2)
        if err > ortho_tolerance:
            others = [v for v, exp in EXPECTED_FORWARD.items() if v != view and any(_angle_deg(fwd, e) <= ortho_tolerance for e in exp)]
            hint = f" (this camera actually shows the {others[0]} view)" if others else ""
            problems.append(f"{name}: camera direction is {err:.1f} deg off the canonical '{view}' view (limit {ortho_tolerance} deg){hint}")
        if view == "side":
            computed["shows_asset_side"] = "right" if _dot(fwd, (1.0, 0.0, 0.0)) > 0 else "left"
        if view == "top":
            # a plan view must be looked at with the asset's front pointing up or down in the image, not sideways
            if front_in_image(camera) not in ("up", "down"):
                notes.append(f"{name}: top view has the asset front pointing {front_in_image(camera)} in the image; record it in reference_front_in_image")
    elif view == "threequarter":
        if math.hypot(horizontal[0], horizontal[1]) < 1e-6:
            problems.append(f"{name}: three-quarter camera looks straight along the vertical axis")
        else:
            az = _angle_deg(horizontal, ASSET_FRONT)
            computed["azimuth_from_front_deg"] = round(az, 2)
            lo, hi = THREEQUARTER_AZIMUTH_DEG
            if not lo <= az <= hi:
                problems.append(f"{name}: three-quarter azimuth {az:.1f} deg from the asset front is outside {lo:.0f}..{hi:.0f} deg")
            elo, ehi = THREEQUARTER_ELEVATION_DEG
            if not elo <= elevation <= ehi:
                problems.append(f"{name}: three-quarter elevation {elevation:.1f} deg is outside {elo:.0f}..{ehi:.0f} deg")
            computed["shows_asset_side"] = "right" if horizontal[0] < 0 else "left"       # camera on the -X side sees the asset's right side
    else:
        notes.append(f"{name}: no canonical direction defined for this view name; camera recorded but not judged")
    if reference_front_in_image is not None:
        if reference_front_in_image not in ("left", "right", "up", "down", "toward_camera", "away_from_camera"):
            problems.append(f"{name}: reference_front_in_image must be left/right/up/down/toward_camera/away_from_camera, got {reference_front_in_image!r}")
        elif computed["front_in_image"] != reference_front_in_image:
            problems.append(f"{name}: render shows the asset front pointing {computed['front_in_image']} but the reference faces {reference_front_in_image} "
                            "(mirrored, rotated or wrong-side reference/render pair)")
    else:
        notes.append(f"{name}: reference orientation not declared (reference_front_in_image); render/reference facing not cross-checked")
    return {"problems": problems, "notes": notes, "computed": computed}


def filename_conflicts(name, paths):
    """File names are only a hint and never proof, but a name that announces a different view than the declared one is a red flag (reported as a note)."""
    view = canonical(name)
    out = []
    for field, path in paths.items():
        if not isinstance(path, str) or not path:
            continue
        base = re.sub(r"[^a-z0-9]+", "_", path.replace("\\", "/").rsplit("/", 1)[-1].lower())
        hits = {v for v, tokens in VIEW_TOKENS.items()
                if any(re.search(r"(^|_)" + re.escape(tok.replace("-", "_")) + r"(_|$)", base) for tok in tokens)}
        if hits and view not in hits:
            out.append(f"{name}.{field}: file name '{path.rsplit('/', 1)[-1]}' suggests the {'/'.join(sorted(hits))} view, not '{name}'")
    return out


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cam = json.load(open(argv[2]))
    ref = argv[argv.index("--reference-front-in-image") + 1] if "--reference-front-in-image" in argv else None
    res = check_view(argv[1], cam, ref)
    print(json.dumps(res, indent=2))
    return 1 if res["problems"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
