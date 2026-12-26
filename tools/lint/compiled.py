#!/usr/bin/env python3
"""How big a .gek script gets when xNVSE compiles it, and whether its loops keep their end.

xNVSE 6.4.9 compiles into a buffer of 16384 bytes and moves on to one of twice the size when a script outgrows it. A While / ForEach that
is open at that moment loses its end: the place is written into the old buffer, the script keeps 0. The loop runs as it should, and when
it is over the script goes on at its first line instead of behind the loop (docs/NOTES.md 2026-12-26: no marks on the compass, 1.4.3).

    python3 tools/lint/compiled.py FILE.gek ...               estimate: size, and each loop near the edge (gek_lint.py uses this)
    python3 tools/lint/compiled.py --cache CACHE FOLDER ...   the truth: what the game compiled at its last start. CACHE is
                                                              script_data_cache.bin beside FalloutNV.exe; FOLDERs hold the scripts
    python3 tools/lint/compiled.py --fit CACHE FOLDER ...     the numbers of the estimate (compiled.json) anew from such a file"""
import collections, json, os, re, struct, sys

EDGE = 0x4000
NEAR = 250          # the estimate was at most 132 bytes off on scripts over 13000 (2026-12-26, 546 scripts)
NUMBERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'compiled.json')
DECL = re.compile(r'^(float|int|short|long|ref|reference|string_var|array_var)\s+(\w+)\s*$', re.I)
TOK = re.compile(r'"[^"]*"|\d+\.?\d*|\.\d+|[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*|:=|[-+*/<>=!|&:]+|[()\[\],{}$]')
OWN = ('let', 'call', 'while', 'foreach', 'loop', 'else', 'endif', 'return', 'begin', 'end', 'setfunctionvalue')


def code(line):
    q, out = False, ''
    for ch in line:
        if ch == '"':
            q = not q
        if ch == ';' and not q:
            break
        out += ch
    return out.strip()


def statements(text):
    """[(line, code)] up to End, and the kind of each variable: n number, s string, a array, r ref"""
    out, var = [], {}
    for n, raw in enumerate(text.replace('\r', '').split('\n'), 1):
        s = code(raw)
        m = DECL.match(s)
        if m:
            k = m.group(1)[0].lower()
            var[m.group(2).lower()] = k if k in 'sar' and m.group(1).lower() != 'short' else 'n'
        elif s:
            out.append((n, s))
            if s.lower() == 'end':
                break
    return out, var


def measure(s, var):
    """the kind of a statement and what its size hangs on"""
    t = TOK.findall(s)
    k, sub = t[0].lower(), t[1].lower() if len(t) > 1 else ''
    if k in ('if', 'elseif'):
        k = 'ifeval' if sub == 'eval' else 'if'
    elif k == 'let' and var.get(sub) == 's':
        k = 'lets'
    elif k not in OWN:
        k = 'set' if sub in ('=', '+=') else 'cmd'
    st = [x for x in t if x[0] == '"']
    nm = [x for x in t if x[0].isdigit() or x[0] == '.']
    whole = [int(x) for x in nm if '.' not in x]
    va = [x for x in t if x.lower() in var]
    idn = [x for x in t if (x[0].isalpha() or x[0] == '_') and x.lower() not in var]
    fn = [x for x in idn if x.lower() not in ('eval', 'call', 'compilescript')]
    args = 0                                    # what stands behind a command inside a line, up to an operator
    for i, x in enumerate(t):
        if i and x in fn:
            j = i + 1
            while j < len(t) and (t[j][0] in '"_(' or t[j][0].isalnum()):
                if t[j] == '(':
                    deep = 0
                    while j < len(t):
                        deep += (t[j] == '(') - (t[j] == ')')
                        j += 1
                        if not deep:
                            break
                else:
                    j += 1
                args += 1
    return k, [sum(var[x.lower()] == q for x in va) for q in 'nsar'] + [
        sum(x < 256 for x in whole), sum(256 <= x < 65536 for x in whole), len(nm) - len(whole), len(fn), args,
        sum(x.lower() == 'call' for x in idn), sum(x.lower() == 'compilescript' for x in idn), t.count('-'),
        1, len(st), sum(len(x) - 2 for x in st), len(nm), sum(map(len, nm)), len(va), len(idn),
        sum(x[0] in '-+*/<>=!|&:' for x in t), t.count('('), t.count('['), t.count(',')]


_numbers = None


def estimate(text):
    """(bytes of the compiled script, [(line of While, line of Loop, first byte, byte behind Loop)])"""
    global _numbers
    if _numbers is None:
        _numbers = json.load(open(NUMBERS))
    st, var = statements(text)
    at, open_, loops = 4.0, [], []
    for n, s in st:
        k, x = measure(s, var)
        if k in ('while', 'foreach'):
            open_.append((n, at))
        at += sum(a * b for a, b in zip(_numbers.get(k, _numbers['cmd']), x))
        if k == 'loop' and open_:
            a = open_.pop()
            loops.append((a[0], n, int(a[1]), int(at)))
    return int(at), loops


def edges(size):
    e = EDGE
    while e < size + NEAR:
        yield e
        e *= 2


def lost(text, near=NEAR):
    """loops that are open, or nearly (near: bytes), where the compiled script outgrows the buffer: [(line of While, line of Loop, first byte,
    byte behind Loop, the edge)]"""
    size, loops = estimate(text)
    return [(a, b, s, e, x) for a, b, s, e in loops for x in edges(size) if s - near < x < e + near]


# ------------------------------------------------------------------------------------------------ what the game compiled
M = (1 << 64) - 1
P1, P2, P3, P4, P5 = 11400714785074694791, 14029467366897019727, 1609587929392839161, 9650029242287828579, 2870177450012600261


def xxh64(b):
    rl = lambda x, r: ((x << r) | (x >> (64 - r))) & M
    rnd = lambda a, i: rl((a + i * P2) & M, 31) * P1 & M
    n, p = len(b), 0
    if n >= 32:
        v = [(P1 + P2) & M, P2, 0, -P1 & M]
        while p <= n - 32:
            v = [rnd(a, i) for a, i in zip(v, struct.unpack_from('<4Q', b, p))]
            p += 32
        h = sum(rl(a, r) for a, r in zip(v, (1, 7, 12, 18))) & M
        for a in v:
            h = ((h ^ rnd(0, a)) * P1 + P4) & M
    else:
        h = P5
    h = (h + n) & M
    while p + 8 <= n:
        h = (rl(h ^ rnd(0, struct.unpack_from('<Q', b, p)[0]), 27) * P1 + P4) & M
        p += 8
    if p + 4 <= n:
        h = (rl(h ^ (struct.unpack_from('<I', b, p)[0] * P1 & M), 23) * P2 + P3) & M
        p += 4
    while p < n:
        h = rl(h ^ (b[p] * P5 & M), 11) * P1 & M
        p += 1
    h = (h ^ h >> 33) * P2 & M
    h = (h ^ h >> 29) * P3 & M
    return h ^ h >> 32


class Cache:
    """xNVSE's script_data_cache.bin (ScriptDataCache.cpp, version 4): every script of user_defined_functions as compiled, found by its text"""

    def __init__(self, path):
        self.b = open(path, 'rb').read()
        magic, version, n, at = struct.unpack_from('<4I', self.b, 0)
        if version != 4:
            raise ValueError('%s: version %d, this reads 4' % (path, version))
        self.e = {(h, l): o for h, l, o, _ in (struct.unpack_from('<QIII', self.b, at + 20 * i) for i in range(n))}

    def get(self, raw):
        raw = raw.replace(b'\r\n', b'\n')
        o = self.e.get((xxh64(raw), len(raw)))
        return None if o is None else self.b[o + 20:o + 20 + struct.unpack_from('<I', self.b, o + 8)[0]]


def walk(d):
    """the statements of a compiled script: (first byte, opcode, first byte of its data, byte behind it)"""
    p = 0
    while p + 4 <= len(d):
        a = p
        op, n = struct.unpack_from('<HH', d, p)
        if op == 0x1c:                          # a ref before the command
            p += 4
            op, n = struct.unpack_from('<HH', d, p)
        yield a, op, p + 4, p + 4 + n
        p += 4 + n


WHILE, LOOP, FOREACH = 0x153b, 0x153c, 0x153d


def real(d):
    """the loops of a compiled script: (first byte, byte behind Loop, the end it has kept)"""
    open_, out = [], []
    for a, op, p, e in walk(d):
        if op in (WHILE, FOREACH):
            open_.append((a, struct.unpack_from('<I', d, p)[0]))
        elif op == LOOP and open_:
            s, kept = open_.pop()
            out.append((s, e, kept))
    return out


def scripts(folders):
    for f in folders:
        if os.path.isfile(f):
            yield f
        for d, _, names in sorted(os.walk(f)):
            for n in sorted(names):
                if n.lower().endswith('.gek'):
                    yield os.path.join(d, n)


def check(cache, folders):
    """([(script, first byte, byte behind Loop, kept)] with a wrong end, scripts found in the cache, scripts not in it)"""
    c, bad, seen, missing = Cache(cache), [], [], []
    for f in scripts(folders):
        d = c.get(open(f, 'rb').read())
        if d is None:
            missing.append(f)
            continue
        seen.append((f, len(d)))
        bad += [(f, s, e, k) for s, e, k in real(d) if k != e]
    return bad, seen, missing


def fit(cache, folders):
    import numpy as np
    c, rows, n = Cache(cache), collections.defaultdict(list), 0
    for f in scripts(folders):
        raw = open(f, 'rb').read()
        d = c.get(raw)
        if d is None:
            continue
        st, var = statements(raw.decode('latin-1'))
        w = list(walk(d))[1:]
        if len(w) == len(st):
            n += 1
            for (_, s), y in zip(st, w):
                k, x = measure(s, var)
                rows[k].append((x, y[3] - y[0]))
    out = {k: [round(float(v), 4) for v in np.linalg.lstsq(np.array([a for a, _ in r], float), np.array([b for _, b in r], float), rcond=None)[0]]
           for k, r in rows.items()}
    json.dump(out, open(NUMBERS, 'w'), indent=0)
    print('%d scripts' % n)


def main(a):
    if a[:1] == ['--fit']:
        fit(a[1], a[2:])
        return 0
    if a[:1] == ['--cache']:
        bad, seen, missing = check(a[1], a[2:])
        for f, s, e, k in bad:
            print('%s: the loop in bytes %d..%d ends at %d' % (f, s, e, k))
        print('%d scripts as the game compiled them, %d not in the file, %d loops with a wrong end' % (len(seen), len(missing), len(bad)))
        return 1 if bad or not seen else 0
    for f in scripts(a):
        t = open(f, encoding='latin-1').read()
        size, loops = estimate(t)
        print('%s: about %d bytes%s' % (f, size, ''.join('\n    loop of lines %d-%d: %d..%d, the edge is at %d' % x for x in lost(t))))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
