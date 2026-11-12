#!/usr/bin/env python3
"""Verify an asset rebuild against the committed assets (stdlib only; Blender 5.3 sprint, FR-7).

  verify_rebuild.py --worktree DIR [--base REV] [--out report.json]

DIR is a git worktree in which `./tools/assets build --track <id>` has run (REV = HEAD: the uncommitted rebuild), or a checkout whose
committed state is compared with another revision (e.g. --base main --only assets/processed). Every file that differs from REV is compared:

  *.glb               BIN chunk must be byte-identical; the JSON chunk may differ only in asset.generator (exporter version string).
                      Anything else is reported as a HARD difference.
  build-manifest.json only the keys listed in ALLOWED_MANIFEST may differ (the module hash of the patched circuit_chunks.py and the
                      recorded Blender version); every other difference is HARD.
  anything else       reported as HARD (an unexpected file changed).

Exit 0: no HARD difference. Exit 1: at least one. The report lists per-file verdicts and the sha256 of both BIN chunks.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glbinfo import read_glb  # noqa: E402

ALLOWED_MANIFEST = {("modules_sha256", "circuit_chunks"), ("blender_version",)}


def git(worktree, *args, text=True):
    r = subprocess.run(["git", "-C", str(worktree), *args], capture_output=True, text=text)
    if r.returncode:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.strip() if text else r.stderr))
    return r.stdout


def committed_bytes(worktree, rev, rel):
    r = subprocess.run(["git", "-C", str(worktree), "show", "%s:%s" % (rev, rel)], capture_output=True)
    if r.returncode:
        raise RuntimeError("cannot read %s at %s: %s" % (rel, rev, r.stderr.decode(errors="replace").strip()))
    return r.stdout


def parse_glb_bytes(data, label):
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".glb") as tmp:
        tmp.write(data)
        tmp.flush()
        return read_glb(tmp.name)


def json_diff(a, b, path=()):
    """Paths at which two JSON values differ (leaf-level)."""
    if type(a) is not type(b):
        return [path]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(path + (k,))
            else:
                out += json_diff(a[k], b[k], path + (k,))
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [path + ("<len>",)]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += json_diff(x, y, path + (i,))
        return out
    return [] if a == b else [path]


def check_glb(worktree, rev, rel):
    old_js, old_bin, old_size = parse_glb_bytes(committed_bytes(worktree, rev, rel), rel)
    new_js, new_bin, new_size = read_glb(worktree / rel)
    diffs = json_diff(old_js, new_js)
    other = [d for d in diffs if d != ("asset", "generator")]
    verdict = {
        "file": rel,
        "bin_identical": old_bin == new_bin,
        "bin_sha256": hashlib.sha256(new_bin).hexdigest(),
        "bin_sha256_committed": hashlib.sha256(old_bin).hexdigest(),
        "json_other_differences": ["/".join(map(str, d)) for d in other[:10]],
        "generator_before": old_js.get("asset", {}).get("generator"),
        "generator_after": new_js.get("asset", {}).get("generator"),
        "size_before": old_size,
        "size_after": new_size,
    }
    verdict["hard"] = (not verdict["bin_identical"]) or bool(other)
    return verdict


def check_manifest(worktree, rev, rel):
    old = json.loads(committed_bytes(worktree, rev, rel))
    new = json.loads((worktree / rel).read_text())
    diffs = json_diff(old, new)
    hard = [d for d in diffs if d not in ALLOWED_MANIFEST]
    return {"file": rel, "differences": ["/".join(map(str, d)) for d in diffs], "hard": bool(hard),
            "hard_differences": ["/".join(map(str, d)) for d in hard]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--worktree", required=True)
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--only", default="", help="only look at modified paths below this prefix (e.g. assets/processed)")
    ap.add_argument("--out")
    a = ap.parse_args()
    wt = Path(a.worktree).resolve()
    # everything that differs from BASE: committed or uncommitted changes of tracked files, plus untracked files
    changed = git(wt, "diff", "--name-only", a.base).splitlines() + git(wt, "ls-files", "--others", "--exclude-standard").splitlines()
    changed = sorted({c for c in changed if c.startswith(a.only)})
    results, hard = [], 0
    for rel in changed:
        if rel.endswith(".glb"):
            v = check_glb(wt, a.base, rel)
        elif rel.endswith("build-manifest.json"):
            v = check_manifest(wt, a.base, rel)
        else:
            v = {"file": rel, "hard": True, "note": "unexpected modified file"}
        hard += bool(v["hard"])
        results.append(v)
    glbs = [r for r in results if r["file"].endswith(".glb")]
    summary = {"worktree": str(wt), "base": a.base, "modified_files": len(changed), "glb": len(glbs),
               "glb_bin_identical": sum(1 for r in glbs if r.get("bin_identical")),
               "manifests": sum(1 for r in results if r["file"].endswith("build-manifest.json")),
               "hard_differences": hard, "files": results}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(summary, indent=1))
    print("modified=%d glb=%d (BIN identical: %d) manifests=%d HARD=%d"
          % (summary["modified_files"], summary["glb"], summary["glb_bin_identical"], summary["manifests"], hard))
    for r in results:
        if r["hard"]:
            print("HARD", r["file"], {k: v for k, v in r.items() if k not in ("file", "hard") and v not in (None, [], False)})
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
