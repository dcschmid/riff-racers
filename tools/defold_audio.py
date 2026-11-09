"""Defold 1.14.0 archive workaround: cached audio loses UNCOMPRESSED output flags.

CopyBuilders/WavBuilder and OggBuilder add those flags only in build(), not
create(). Bob skips build() for cached outputs. Streamed reads cannot decompress
archive chunks. Refresh only compiled audio in the selected build output before
Bob runs; source audio and every unrelated compiled resource remain untouched.
"""
import configparser
from pathlib import Path


def refresh_streaming_outputs(root, output):
    root=Path(root).resolve();output=Path(output).resolve()
    if not output.is_relative_to(root/'build') or output==root/'build':
        raise ValueError('compiled audio refresh requires a specific build output')
    settings=configparser.ConfigParser(interpolation=None,strict=False)
    settings.read(root/'game.project')
    if settings.get('sound','stream_enabled',fallback='0').lower() not in ('1','true'):
        return 0
    files=list(output.rglob('*.wavc'))+list(output.rglob('*.oggc')) if output.exists() else []
    for path in files:
        if path.is_file() and not path.is_symlink():path.unlink()
    return len(files)
