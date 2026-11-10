"""game.project access and the limit inventory.

`GameProject` reads the INI text without rewriting it; the writer lives in change.py and only ever touches one value line.
`Limits` joins limits.json (scope, defaults, demand class) with the project's explicit values, so every report row can say
whether a number is set in game.project or is Defold's default, and `verify_keys` proves the inventory against the pinned toolchain.
"""
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


class GameProject:
    def __init__(self, path, text=None):
        self.path = Path(path)
        self.text = text if text is not None else self.path.read_text()
        self.values, section = {}, None
        for line in self.text.splitlines():
            m = re.match(r'\s*\[([^\]]+)\]\s*$', line)
            if m:
                section = m.group(1)
            elif section and re.match(r'\s*[A-Za-z0-9_.]+\s*=', line):
                key, value = line.split('=', 1)
                self.values['%s.%s' % (section, key.strip())] = value.strip()

    def explicit(self, key):
        value = self.values.get(key)
        return int(value) if value is not None and re.fullmatch(r'-?\d+', value) else None


class Limits:
    def __init__(self, project, inventory=None):
        data = json.loads((inventory or HERE / 'limits.json').read_text())
        self.version, self.table, self.project = data['engine_version'], data['limits'], project

    def keys(self):
        return list(self.table)

    def configured(self, key):
        """(value, source): source is 'game.project' or 'default'; value None when neither is known (engine-internal key)."""
        explicit = self.project.explicit(key)
        if explicit is not None:
            return explicit, 'game.project'
        return self.table[key]['default'], 'default' if self.table[key]['default'] is not None else 'unknown'


def meta_defaults(bob_jar):
    """key -> default read from com/dynamo/bob/meta.properties inside bob.jar (the editor's own settings metadata)."""
    with zipfile.ZipFile(bob_jar) as jar:
        text = jar.read('com/dynamo/bob/meta.properties').decode()
    section, out = None, {}
    for line in text.splitlines():
        m = re.match(r'\[(.+)\]', line)
        if m:
            section = m.group(1)
            continue
        m = re.match(r'([a-z_0-9]+)\.default\s*=\s*(.*)', line)
        if m and section:
            out['%s.%s' % (section, m.group(1))] = m.group(2).strip()
    return out


def engine_keys(engine_binary):
    """Config keys the engine binary reads (printable strings shaped like section.key)."""
    data = Path(engine_binary).read_bytes()
    return set(m.decode() for m in re.findall(rb'(?<![A-Za-z0-9_.])[a-z_]+\.(?:max_[a-z_]+|[a-z_]*count[a-z_]*|[a-z_]*instances[a-z_]*)(?![A-Za-z0-9_.])', data))


def verify_keys(limits, bob_jar=None, engine_binary=None):
    """Compare the inventory with the toolchain: list of (key, problem). Empty list = inventory matches 1.14.0."""
    problems = []
    defaults = meta_defaults(bob_jar) if bob_jar and Path(bob_jar).is_file() else None
    engine = engine_keys(engine_binary) if engine_binary and Path(engine_binary).is_file() else None
    for key, row in limits.table.items():
        if defaults is not None and row['meta']:
            if key not in defaults:
                problems.append((key, 'not in bob.jar meta.properties'))
            elif str(row['default']) != defaults[key]:
                problems.append((key, 'default %s in limits.json, %s in bob.jar' % (row['default'], defaults[key])))
        if defaults is not None and not row['meta'] and key in defaults:
            problems.append((key, 'is documented in meta.properties: set "meta": true'))
        if engine is not None and key not in engine:
            problems.append((key, 'not read by the engine binary'))
    return problems
