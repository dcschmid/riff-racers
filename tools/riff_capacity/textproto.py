"""Reader for the Defold text format (.collection, .go, .factory, ... are protobuf text messages).

Every key maps to a list because any field may repeat; nested messages are dicts of the same shape.
Strings keep Defold's escapes resolved, which matters for `embedded_instances { data: "..." }`
because that value is itself a text message that is parsed again.
"""
import re

_TOKEN = re.compile(r'\s*(?:#[^\n]*\n\s*)*(?:(?P<key>[A-Za-z_][A-Za-z_0-9]*)\s*(?P<sep>[:{])?|(?P<close>\})|(?P<end>$))')
_ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', "'": "'", '\\': '\\'}


class TextProtoError(ValueError):
    pass


def _string(text, i):
    quote = text[i]
    out = []
    i += 1
    while i < len(text):
        c = text[i]
        if c == quote:
            return ''.join(out), i + 1
        if c == '\\':
            i += 1
            e = text[i]
            if e in _ESCAPES:
                out.append(_ESCAPES[e])
            elif e in '01234567':
                j = i
                while j < min(i + 3, len(text)) and text[j] in '01234567':
                    j += 1
                out.append(chr(int(text[i:j], 8)))
                i = j - 1
            elif e == 'x':
                out.append(chr(int(text[i + 1:i + 3], 16)))
                i += 2
            else:
                out.append(e)
        else:
            out.append(c)
        i += 1
    raise TextProtoError('unterminated string')


def _scalar(text, i):
    while i < len(text) and text[i] in ' \t\r\n':
        i += 1
    if i >= len(text):
        raise TextProtoError('missing value')
    if text[i] in '"\'':
        value, i = _string(text, i)
        # adjacent string literals concatenate
        while True:
            j = i
            while j < len(text) and text[j] in ' \t\r\n':
                j += 1
            if j < len(text) and text[j] in '"\'':
                more, i = _string(text, j)
                value += more
            else:
                return value, i
    m = re.compile(r'[^\s{}:]+').match(text, i)
    if not m:
        raise TextProtoError('bad value at %d' % i)
    word = m.group(0)
    if word in ('true', 'false'):
        return word == 'true', m.end()
    try:
        return (int(word) if re.fullmatch(r'-?\d+', word) else float(word)), m.end()
    except ValueError:
        return word, m.end()                       # enum identifier


def _message(text, i, nested):
    out = {}
    while True:
        m = _TOKEN.match(text, i)
        if not m:
            raise TextProtoError('syntax error near %r' % text[i:i + 30])
        i = m.end()
        if m.group('end') is not None and m.group('key') is None and m.group('close') is None:
            if nested:
                raise TextProtoError('unexpected end of message')
            return out, i
        if m.group('close'):
            if not nested:
                raise TextProtoError('unbalanced }')
            return out, i
        key, sep = m.group('key'), m.group('sep')
        if sep == '{':
            value, i = _message(text, i, True)
        else:
            if sep is None:                         # `key { ... }` may also be written `key: { ... }`; bare `key value` is invalid
                raise TextProtoError('missing separator after %s' % key)
            probe = i
            while probe < len(text) and text[probe] in ' \t\r\n':
                probe += 1
            if probe < len(text) and text[probe] == '{':
                value, i = _message(text, probe + 1, True)
            else:
                value, i = _scalar(text, i)
        out.setdefault(key, []).append(value)


def parse(text):
    message, _ = _message(text, 0, False)
    return message


def one(message, key, default=None):
    values = message.get(key)
    return values[0] if values else default
