#!/usr/bin/env python3
"""Give every InjectUIComponent's XML string a trailing space (2026-12-19, live skin switch crashes).

Why: the engine's LoadCompressedXML (0xA1CE70, reached by JIP InjectUIComponent through UI Organizer, and by the
jip_temp.xml path too) allocates strlen(xml) bytes - no room for the terminator - copies the XML while dropping
removable whitespace, then writes the 0 terminator at [copied length]. A compact one-line XML loses nothing, so the
0 lands one byte PAST the block. Psycho Engine Fixes' heap packs blocks with no header, so that byte zeroed the
first byte of the next block (twice caught: a tile's values array, slot 0 = x, low pointer byte -> 0), and over a
skin switch (thousands of injects) one of them eventually hits a pointer -> crash.
A space after the closing '>' is one of the characters the copy drops, so the terminator then stays inside the block.

    python3 tools/inject_pad.py FILE...          fix the files in place, print each changed line
    python3 tools/inject_pad.py --check FILE...  only list the lines that still need it (exit 1 if any)
"""
import re
import sys

HEAD = re.compile(r'^(\s*InjectUIComponent\s+)', re.I)


def split_arg(s):
    """(argument, rest) for the first script argument in s: a "string", a (bracketed expression) or a word."""
    if s.startswith('"'):
        end = s.index('"', 1)
        return s[:end + 1], s[end + 1:]
    if s.startswith('('):
        depth, q = 0, False
        for i, ch in enumerate(s):
            if ch == '"':
                q = not q
            elif not q and ch == '(':
                depth += 1
            elif not q and ch == ')':
                depth -= 1
                if depth == 0:
                    return s[:i + 1], s[i + 1:]
        raise ValueError('brackets do not close')
    m = re.match(r'\S+', s)
    return m.group(0), s[m.end():]


def pad_line(line):
    """The line with the XML (format) string ending in a space, or None when nothing needs changing."""
    m = HEAD.match(line)
    if not m or line.lstrip().startswith(';'):
        return None
    rest = line[m.end():]
    path, rest = split_arg(rest)
    gap = re.match(r'\s*', rest).group(0)
    rest = rest[len(gap):]
    if not rest.startswith('"'):
        raise ValueError('the XML argument is not a "string"')
    fmt, tail = split_arg(rest)
    body = fmt[1:-1]
    if body.endswith(' ') or body.endswith('%r'):
        return None
    return line[:m.end()] + path + gap + '"' + body + ' "' + tail


def main():
    args = sys.argv[1:]
    check = bool(args) and args[0] == '--check'
    if check:
        args = args[1:]
    bad = 0
    for path in args:
        raw = open(path, 'rb').read()
        text = raw.decode('latin-1')
        nl = '\r\n' if '\r\n' in text else '\n'
        lines = text.split(nl)
        changed = False
        for i, line in enumerate(lines):
            try:
                new = pad_line(line)
            except ValueError as e:
                print('%s:%d: CANNOT PARSE (%s): %s' % (path, i + 1, e, line.strip()))
                bad += 1
                continue
            if new is None:
                continue
            bad += 1
            print('%s:%d: %s' % (path, i + 1, new.strip()[:160]))
            lines[i] = new
            changed = True
        if changed and not check:
            open(path, 'wb').write(nl.join(lines).encode('latin-1'))
    if check and bad:
        sys.exit(1)


if __name__ == '__main__':
    main()
