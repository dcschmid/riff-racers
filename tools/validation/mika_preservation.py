#!/usr/bin/env python3
"""Prove a Mika-only refinement changed nothing else: compare a recorded hash manifest with the working tree.

Usage: mika_preservation.py <baseline-manifest.json> <output.json>
The baseline is a {path: {sha256, bytes}} map recorded before the pass (e.g. final-hashes.json of the previous pass).
Exits non-zero if any path other than Mika's two production files changed or went missing.
"""
import hashlib,json,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
MIKA={'assets/blender/drivers/mika-blaze.blend','assets/processed/drivers/mika-blaze.glb'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    baseline=json.loads(Path(sys.argv[1]).read_text());changed=[];unchanged=[];missing=[]
    for name,record in baseline.items():
        path=ROOT/name
        if not path.exists():missing.append(name);continue
        (unchanged if digest(path)==record['sha256'] else changed).append(name)
    unexpected=[n for n in changed if n not in MIKA]+missing
    report=dict(baseline=str(Path(sys.argv[1])),changed=sorted(changed),unchanged=sorted(unchanged),missing=missing,
                only_mika_changed=not unexpected,
                other_drivers_karts_wheels_unchanged=all(n in unchanged for n in baseline if n.startswith(('assets/blender/karts','assets/processed/karts'))
                    or (n.startswith(('assets/blender/drivers','assets/processed/drivers')) and 'mika' not in n)),
                # Select recorded paths so historical manifests still check renamed shaders.
                shared_shader_and_hero_material_unchanged=all(n in unchanged for n in baseline
                    if n.startswith('game/render/') and (n.endswith('.fp') or n.endswith('/hero.material'))),
                assets_source_archive_unchanged=all(n in unchanged for n in baseline if n.startswith('assets/source')),
                final_hashes={n:dict(sha256=digest(ROOT/n),bytes=(ROOT/n).stat().st_size) for n in baseline if (ROOT/n).exists()})
    Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+'\n')
    print('MIKA_PRESERVATION',json.dumps({k:v for k,v in report.items() if k!='final_hashes' and k!='unchanged'}))
    sys.exit(1 if unexpected else 0)


if __name__=='__main__':main()
