"""Static guard for the 18-unit minimum text height (docs/ui-design-system.md).

view.text and controls.fit enforce the minimum at run time; this test keeps the source honest, so a reader
never sees a literal like `13` and assumes that is what appears on the Steam Deck.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN = 18
CALL = re.compile(r'(?:text|label|kicker|caption)\([^()]*"[^"]*"[^()]*,\s*(\d+)\b\s*[,)]')
# Calls whose text argument is an expression: the size is the number right before a colour argument.
EXPR = re.compile(r'(?:text|display|text_right)\([^;]*?,\s*(\d+)\s*,\s*(?:P|T|view|M|hud|self\.accent|\{|WARN|tone|c\b)')
SIZE_KW = re.compile(r'\b(?:rank_|name_|)size\s*=\s*(\d+)\b')
SLASH22 = re.compile(r'set_scale\([^)]*?(\d+)/22')


def sources():
    for path in sorted((ROOT / "game/ui").rglob("*.lua")):
        if "/hud/" in path.as_posix() or "debug" in path.name:
            continue
        yield path


class UiTypeScale(unittest.TestCase):
    def test_no_literal_text_size_below_minimum(self):
        offenders = []
        for path in sources():
            for number, line in enumerate(path.read_text().splitlines(), 1):
                for pattern in (CALL, EXPR, SIZE_KW, SLASH22):
                    for match in pattern.finditer(line):
                        if int(match.group(1)) < MIN:
                            offenders.append(f"{path.relative_to(ROOT)}:{number}: {match.group(0)}")
        self.assertEqual(offenders, [], "text below the 18-unit minimum:\n" + "\n".join(offenders))

    def test_minimum_is_defined_once(self):
        tokens = (ROOT / "game/ui/common/tokens.lua").read_text()
        self.assertIn("min=18", tokens)
        view = (ROOT / "game/ui/common/view.lua").read_text()
        self.assertIn("type.min", view)


if __name__ == "__main__":
    unittest.main()
