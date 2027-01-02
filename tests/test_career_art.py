"""Portraits must follow the real registry and retain verifiable source provenance."""
import hashlib
import json
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CareerArt(unittest.TestCase):
    def test_canonical_portraits(self):
        roster = json.loads((ROOT / "game/content/racers.json").read_text())
        art = json.loads((ROOT / "assets/processed/ui/career-art.json").read_text())
        self.assertEqual(set(art["drivers"]), set(roster["drivers"]))
        self.assertEqual(len(art["drivers"]), 12)
        for driver_id, driver in roster["drivers"].items():
            with self.subTest(driver=driver_id):
                expected = driver["driver_asset"]
                record = art["drivers"][driver_id]
                self.assertEqual(record["asset_id"], expected)
                source = roster["driver_assets"][expected]["model"]
                self.assertEqual(record["source"], source)
                self.assertEqual(art["inputs"][source], hashlib.sha256((ROOT / source).read_bytes()).hexdigest())
                for kind, dimensions in (("portrait", (384, 512)), ("headshot", (192, 192))):
                    data = (ROOT / "assets/processed/ui/drivers" / record[kind]).read_bytes()
                    self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                    self.assertEqual(struct.unpack(">II", data[16:24]), dimensions)

    def test_registered_checksums_and_atlas(self):
        path = ROOT / "assets/processed/ui/career-art.json"
        art = json.loads(path.read_text())
        registry = json.loads((ROOT / "assets/licenses/registry.json").read_text())
        entries = [p for p in registry["local_assets"] if p["id"] == "riff-career-presentation"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["source"], str(path.relative_to(ROOT)))
        self.assertEqual(entries[0]["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        atlas = (ROOT / "game/ui/championship/art.atlas").read_text()
        self.assertEqual(len(art["outputs"]), 25)
        for name, expected in art["outputs"].items():
            with self.subTest(output=name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected)
                if name.endswith(".png"):
                    self.assertIn('"/' + name + '"', atlas)
        trophies = json.loads((ROOT / "assets/processed/ui/trophies.json").read_text())                 # docs/trophies.md: every track and the world, in three medals
        tracks = [track["id"] for track in json.loads((ROOT / "game/content/tracks.json").read_text())]
        names = {"assets/processed/ui/trophies/trophy-%s-%s.png" % (track, medal) for track in tracks for medal in ("gold", "silver", "bronze")}
        names |= {"assets/processed/ui/trophies/trophy-metal_champion-%s.png" % medal for medal in ("gold", "silver", "bronze")}
        self.assertEqual(set(trophies["outputs"]), names)
        self.assertEqual(hashlib.sha256((ROOT / trophies["source"]).read_bytes()).hexdigest(), trophies["source_sha256"])
        for name, expected in trophies["outputs"].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected, name)
            self.assertIn('"/' + name + '"', atlas)

        banner_path = ROOT / "assets/processed/ui/metal-career-banner.json"
        banner = json.loads(banner_path.read_text())
        entry = next(p for p in registry["local_assets"] if p["id"] == "riff-metal-career-key-art")
        self.assertEqual(entry["sha256"], hashlib.sha256(banner_path.read_bytes()).hexdigest())
        self.assertEqual(banner["sha256"], hashlib.sha256((ROOT / banner["output"]).read_bytes()).hexdigest())
        self.assertEqual(banner["model_license"], "Apache-2.0")
        self.assertIn(banner["output"], atlas)
        cups = json.loads((ROOT / "game/content/foundation/championships.json").read_text())
        for cup in cups.values():
            if cup.get("presentation_art"):
                self.assertIn('/' + cup["presentation_art"] + '.png', atlas)


if __name__ == "__main__":
    unittest.main()
