#!/usr/bin/env python3
"""Compare manually recorded normalized facial/object landmarks in two registered views."""
import argparse
import json
import math
from pathlib import Path


def compare(doc):
    if doc.get("schema_version") != 1:
        raise ValueError("landmark schema_version must be 1")
    ref, model = doc.get("reference"), doc.get("render")
    if not isinstance(ref, dict) or not isinstance(model, dict):
        raise ValueError("reference and render landmark maps are required")
    if ref.keys() != model.keys():
        raise ValueError("reference and render must share exactly the same landmark names")
    if len(ref) < 5:
        raise ValueError("At least 5 independent landmark pairs required (12+ recommended for face)")
    rows=[]
    for name in ref:
        rp, mp = ref[name], model[name]
        for pt in (rp, mp):
            if not isinstance(pt, list) or len(pt)!=2 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<0 or x>1 for x in pt):
                raise ValueError(f"{name}: coordinates must be finite normalized [u,v] pairs")
        du, dv = mp[0]-rp[0],mp[1]-rp[1]
        rows.append({"name":name, "delta_u":round(du,5),"delta_v":round(dv,5),
                     "distance_fraction_of_frame_diagonal":round(math.hypot(du,dv)/math.sqrt(2),5)})
    rows.sort(key=lambda x:x["distance_fraction_of_frame_diagonal"],reverse=True)
    return {"view":doc.get("view", "unknown"), "pair_count":len(rows),
            "mean_error_fraction_of_frame_diagonal":round(sum(r["distance_fraction_of_frame_diagonal"] for r in rows)/len(rows),5),
            "worst":rows[:3],"all":rows,
            "warning":"Manually annotated landmarks are diagnostic only; points without calibrated view correspondence are misleading. This is NOT identity or likeness scoring."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--annotations", type=Path, required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    try:
        data=compare(json.loads(args.annotations.read_text(encoding="utf-8")))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        p.error(str(exc))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"Compared {data['pair_count']} landmark pairs; three worst mismatches saved to {args.output}")


if __name__ == "__main__":
    main()
