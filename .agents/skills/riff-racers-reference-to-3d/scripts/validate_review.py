#!/usr/bin/env python3
"""Evidence/schema/score gate checker; NEVER automatic visual likeness evaluation."""
import argparse
import datetime
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import view_geometry  # noqa: E402  objective camera-direction checks (no image analysis)

MAIN_WEIGHTS = {
    "silhouette_proportions": .25,
    "distinctive_details": .25,
    "geometry_accuracy": .20,
    "materials_colors": .20,
    "identity": .10,
}
FACE_WEIGHTS = {
    "head_shape": .25,
    "eyes_brows": .20,
    "nose_mouth": .20,
    "hair_hairline": .20,
    "skin_surface": .15,
}
REQUIRED = {
    "driver": ("front", "side", "back", "threequarter"),
    "kart": ("front", "side", "back", "top", "threequarter"),
    "track": ("top", "gameplay", "threequarter"),
    "major_environment": ("front", "threequarter"),
    "minor_environment": ("front", "threequarter"),
}


def evaluate(doc, base, require_camera=False):
    problems, notes = [], []
    camera_verified = []
    kind = doc.get("asset_type")
    if kind not in REQUIRED:
        problems.append(f"Invalid asset_type: {kind!r}")
        kind = "driver"
    if doc.get("schema_version") != 2:
        problems.append("Expected schema_version=2; migrate v1 manifest first")
    if not doc.get("asset_id"):
        problems.append("Missing asset_id")

    review = doc.get("assessment") if isinstance(doc.get("assessment"), dict) else {}
    reviewer = review.get("reviewer")
    if not isinstance(reviewer, str) or not reviewer.strip():
        problems.append("Missing assessment.reviewer")
    kind_reviewer = review.get("reviewer_type")
    if kind_reviewer not in ("human", "ai"):
        problems.append("assessment.reviewer_type must be human or ai")
    try:
        datetime.date.fromisoformat(review.get("date"))
    except (TypeError, ValueError):
        problems.append("assessment.date must be YYYY-MM-DD")

    def checked_path(value, label):
        if not isinstance(value, str) or not value:
            problems.append(f"Missing evidence path: {label}")
            return False
        target = Path(value)
        if not target.is_absolute():
            target = base / target
        if not target.is_file() or target.stat().st_size == 0:
            problems.append(f"Missing/empty evidence: {label}: {target}")
            return False
        return True

    checked_path(doc.get("hero_reference"), "hero_reference")

    def score(x, label):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not 0 <= x <= 100:
            problems.append(f"Invalid 0..100 score: {label}: {x!r}")
            return None
        return float(x)

    def aggregate(vals, weights, label):
        if not isinstance(vals, dict):
            problems.append(f"Missing score map: {label}")
            return None
        numbers = {k: score(vals.get(k), f"{label}.{k}") for k in weights}
        if any(x is None for x in numbers.values()):
            return None
        return round(sum(numbers[k]*w for k,w in weights.items()), 2)

    overall = aggregate(doc.get("scores"), MAIN_WEIGHTS, "scores")
    target = 80 if kind == "minor_environment" else 90
    if overall is not None and overall < target:
        problems.append(f"Overall review score {overall} below {target}")

    def views_validate(items, required, label):
        if not isinstance(items, list):
            problems.append(f"Missing view list: {label}")
            return
        names = []
        for v in items:
            if not isinstance(v, dict):
                problems.append(f"Invalid view entry: {label}")
                continue
            name = v.get("name")
            names.append(name)
            if name not in required:
                notes.append(f"Additional diagnostic view: {label}.{name}")
            paths = [v.get(x) for x in ("reference", "render", "overlay")]
            for field, path in zip(("reference", "render", "overlay"), paths):
                checked_path(path, f"{label}.{name}.{field}")
            if all(isinstance(p, str) and p for p in paths) and len(set(paths)) != len(paths):
                problems.append(f"Reused same reference/render/overlay path: {label}.{name}")
            if v.get("camera_match_confirmed") is not True:
                problems.append(f"Camera matching not confirmed: {label}.{name}")
            if v.get("orientation_confirmed") is not True:
                problems.append(f"Reference view orientation not confirmed: {label}.{name}")
            # Objective check: the recorded render camera must match the declared view; file names are only a hint.
            cam = v.get("camera")
            if cam is not None:
                res = view_geometry.check_view(str(name), cam, v.get("reference_front_in_image"))
                problems.extend(f"{label}.{p}" for p in res["problems"])
                notes.extend(f"{label}.{n}" for n in res["notes"])
                if not res["problems"]:
                    camera_verified.append(f"{label}.{name}")
            elif require_camera:
                problems.append(f"No recorded render camera (camera) for {label}.{name}; see references/CAMERA_CAPTURE.md")
            else:
                notes.append(f"{label}.{name}: camera direction NOT objectively verified (no camera record); only the self-declared confirmations apply")
            notes.extend(f"{label}.{n}" for n in view_geometry.filename_conflicts(str(name), {"reference": v.get("reference"), "render": v.get("render"), "overlay": v.get("overlay")}))
            if not isinstance(v.get("rationale"), str) or len(v["rationale"].strip()) < 12:
                problems.append(f"No useful review rationale: {label}.{name}")
            value = score(v.get("score"), f"{label}.{name}.score")
            if value is not None and value < 80:
                problems.append(f"{label}.{name} score {value} below view minimum 80")
        for name in required:
            if name not in names:
                problems.append(f"Missing required {label} view: {name}")
        for name in names:
            if names.count(name) > 1:
                problems.append(f"Duplicate {label} view: {name}")

    views_validate(doc.get("views"), REQUIRED[kind], "views")
    face_score = None
    if kind == "driver":
        face = doc.get("face") if isinstance(doc.get("face"), dict) else {}
        face_score = aggregate(face.get("scores"), FACE_WEIGHTS, "face.scores")
        if face_score is not None and face_score < 90:
            problems.append(f"Neutral face likeness score {face_score} below 90")
        views_validate(face.get("views"), ("face_front", "face_threequarter"), "face.views")
        if face.get("blocking_issues"):
            problems.append("Face blocking issues unresolved")
        if face.get("neutral_expression_checked") is not True:
            problems.append("Neutral face expression not independently checked")
    if doc.get("blocking_issues"):
        problems.append("Blocking issues unresolved")

    visual = not problems
    if visual:
        status = "PRELIMINARY_VISUAL" if kind_reviewer == "ai" else "VISUAL_READY"
    else:
        status = "NOT_READY"

    # Higher-stage results require EVIDENCE files, not simple self-declared booleans.
    technical = doc.get("technical") if isinstance(doc.get("technical"), dict) else {}
    tech_keys = ["geometry_qa", "export_roundtrip", "defold_validation"]
    if kind == "track":
        tech_keys.extend(["topology_qa", "collision_qa"])
    ready = {}
    for key in tech_keys:
        section = technical.get(key)
        if not isinstance(section, dict) or section.get("passed") is not True:
            ready[key] = False
            if visual:
                notes.append(f"{key} not yet passed")
            continue
        val = section.get("evidence")
        path = Path(val) if isinstance(val, str) and val else None
        if path is not None and not path.is_absolute():
            path = base / path
        if path is None or not path.is_file() or path.stat().st_size == 0:
            problems.append(f"{key}.passed=true without nonempty evidence report")
            ready[key] = False
        else:
            ready[key] = True

    if problems:
        status = "NOT_READY"
    elif status == "VISUAL_READY":
        geometrical = ready["geometry_qa"] and (kind != "track" or (ready["topology_qa"] and ready["collision_qa"]))
        if geometrical and ready["export_roundtrip"]:
            status = "ENGINE_VALIDATED" if ready["defold_validation"] else "DELIVERY_READY"
        elif ready["defold_validation"]:
            problems.append("Defold validation cannot be final without geometry and export round-trip evidence")
            status = "NOT_READY"

    return {
        "schema_version": 2,
        "asset_id": doc.get("asset_id"), "asset_type": kind, "status": status,
        "overall_assessed_score": overall, "neutral_face_assessed_score": face_score,
        "reviewer_type": kind_reviewer,
        "score_method": "Human- or AI-supplied assessment supported by actual view files; NOT measured likeness",
        "metrics_are_nonidentity": True, "technical_evidence": ready,
        "camera_verified_views": camera_verified,
        "problems": problems, "notes": notes,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--require-camera-data", action="store_true", help="every view must carry a recorded render camera (objective direction check)")
    args = ap.parse_args()
    try:
        path = args.manifest.resolve()
        data = evaluate(json.loads(path.read_text(encoding="utf-8")), path.parent, require_camera=args.require_camera_data)
    except (OSError, TypeError, ValueError, KeyError) as exc:
        ap.error(str(exc))
    result = json.dumps(data, indent=2, ensure_ascii=False)
    print(result)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result + "\n", encoding="utf-8")
    return 1 if data["status"] == "NOT_READY" else 0


if __name__ == "__main__":
    raise SystemExit(main())
