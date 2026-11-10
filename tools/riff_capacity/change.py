"""Controlled game.project changes: propose -> reviewable diff -> explicitly approved apply -> logged, reversible.

Nothing here approves anything. `plan` only computes a diff; `apply` refuses without `--approve key=value` for every change
and an `--approved-by` statement, and without `--write` it is a dry run. Only the value line of the named key is edited (or the
key is added to its section), every other byte of game.project is kept. Each applied change appends to the change log with the old value.
"""
import difflib
import json
import re
import time
from pathlib import Path

LOG = 'build/capacity/changes.jsonl'


class NotApproved(RuntimeError):
    pass


def set_value(text, key, value):
    """Return text with `section.key = value`: edit the line, or append to the section, or add the section."""
    section, name = key.split('.', 1)
    lines, current, found_section, last_in_section = text.split('\n'), None, False, None
    for i, line in enumerate(lines):
        m = re.match(r'\s*\[([^\]]+)\]\s*$', line)
        if m:
            current = m.group(1)
            found_section = found_section or current == section
            continue
        if current == section:
            if line.strip():
                last_in_section = i
            if re.match(r'\s*%s\s*=' % re.escape(name), line):
                lines[i] = '%s = %s' % (name, value)
                return '\n'.join(lines)
    if found_section and last_in_section is not None:
        lines.insert(last_in_section + 1, '%s = %s' % (name, value))
        return '\n'.join(lines)
    body = text if text.endswith('\n') else text + '\n'
    return body + '\n[%s]\n%s = %s\n' % (section, name, value)


def plan(project, recommendations):
    """{'diff': unified diff text, 'changes': [{key, old, new, why}]} for recommended values; game.project is not touched."""
    text, changes = project.text, []
    for key, (new, why) in sorted(recommendations.items()):
        old = project.values.get(key)
        text = set_value(text, key, new)
        changes.append({'key': key, 'old': old, 'new': new, 'why': why})
    diff = ''.join(difflib.unified_diff(project.text.splitlines(True), text.splitlines(True), 'game.project', 'game.project (proposed)'))
    return {'diff': diff, 'changes': changes, 'text': text}


def apply(project, approvals, approved_by, why, root, write=False):
    """Apply exactly the approved key=value pairs. Dry run unless write=True. Returns the diff."""
    if not approvals:
        raise NotApproved('no --approve key=value given: nothing is changed')
    if not approved_by or not approved_by.strip():
        raise NotApproved('--approved-by is required: say who approved the change (and where)')
    text, entries = project.text, []
    for key, value in approvals.items():
        if not re.fullmatch(r'\d+', str(value)):
            raise NotApproved('%s: only whole numbers are applied' % key)
        entries.append({'key': key, 'old': project.values.get(key), 'new': int(value)})
        text = set_value(text, key, int(value))
    diff = ''.join(difflib.unified_diff(project.text.splitlines(True), text.splitlines(True), 'game.project', 'game.project (approved)'))
    if write:
        project.path.write_text(text)
        log = Path(root) / LOG
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('a') as stream:
            for e in entries:
                stream.write(json.dumps(dict(e, approved_by=approved_by, why=why, at=time.strftime('%Y-%m-%dT%H:%M:%S%z'))) + '\n')
    return diff


def rollback_values(root, last=None):
    """Previous values of the most recent apply (or the last `last` log entries): {key: old}. old None means the key was not set (remove it)."""
    log = Path(root) / LOG
    entries = [json.loads(line) for line in log.read_text().splitlines()] if log.is_file() else []
    entries = entries[-last:] if last else entries
    return {e['key']: e['old'] for e in reversed(entries)}
