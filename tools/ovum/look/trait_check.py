#!/usr/bin/env python3
"""trait_check (0.59.1): every trait O.V.U.M. talks through must exist in the game's tile tree.

xNVSE's SetUIFloat / SetUIString do NOT make a trait the XML did not declare (NOTES 2026-12-01): the write is lost
and a GetUI* of it gives 0. O.V.U.M. 0.57 - 0.59 lost the nine channels of OVUM:Data that way (the DATA page and
RECORDS / REPUTATION were never filled and took no hover or click, Bald 2026-12-31 00:32).

What it checks, against the tree the real build scripts make (gekplay, check.run_game: Build.gek, every page's
build, DtBuild.gek, the five views of SubBuild.gek):
  1. every SetUIFloat / SetUIString / GetUIFloat / GetUIString of an underscore trait under HUDMainMenu/HSF_Root/OVUM
     in every O.V.U.M. script - also paths built at run time (sVar + "/_x", "R" + $i + "/_has"): a string var is
     followed through its Let := / += lines, a number or unknown part matches any one name;
  2. the DLL (editor/ovum/*.h, ovum.cpp): every underscore trait it reads (GetF / GetS) that it never writes itself
     (SetF / SetS / SetNum - the engine's Tile::Set 0x00A012D0 / 0x00A01350 makes a missing trait) must be declared
     on some tile of the tree.
Exit 1 with the list when something is missing.
"""
import os, re, sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
UDF = os.path.join(REPO, 'ovum', 'NVSE', 'user_defined_functions', 'OVUM')
DLL = os.path.join(REPO, 'editor', 'ovum')
ROOT = 'hudmainmenu/hsf_root/ovum'
sys.path.insert(0, HERE)
TILE_TAGS = ('rect', 'image', 'text', 'menu', 'nif', 'radial', 'template')


def build_tree():
    import check, make, lookenv
    made = make.make_all(None, quiet=True)
    env = lookenv.Env(None)
    looks = {p: v[0] for p, v in made.items() if p in check.PAGES}
    r = check.Report()
    pl = check.run_game(env, looks, r)
    if pl is None:
        raise SystemExit('the build scripts did not run: %s' % r.err)
    return pl


def declared(pl):
    """'path/_trait' (lower case) of every underscore trait in the tree, and the set of trait names"""
    have, names = set(), set()
    def walk(el, path):
        for c in el:
            if c.tag in TILE_TAGS:
                walk(c, path + '/' + (c.get('name') or '').lower())
            elif c.tag.startswith('_'):
                have.add(path + '/' + c.tag.lower())
                names.add(c.tag.lower())
    for top in pl.ui.root:
        walk(top, '/' + (top.get('name') or '').lower()) if top.tag in TILE_TAGS else None
    # the UI root holds HUDMainMenu as its first tile
    return {h.lstrip('/') for h in have}, names


# ------------------------------------------------------------------ the scripts' trait paths
STR = re.compile(r'"([^"]*)"')


def split_plus(e):
    """an expression into its + parts (outside strings and parentheses)"""
    parts, depth, cur, q = [], 0, '', False
    for ch in e:
        if ch == '"':
            q = not q
        if not q:
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
            elif ch == '+' and depth == 0:
                parts.append(cur.strip())
                cur = ''
                continue
        cur += ch
    parts.append(cur.strip())
    return parts


def strip_parens(e):
    e = e.strip()
    while e.startswith('(') and e.endswith(')'):
        d = 0
        for i, ch in enumerate(e):
            d += ch == '('
            d -= ch == ')'
            if d == 0 and i < len(e) - 1:
                return e
        e = e[1:-1].strip()
    return e


def patterns(e, svars, depth=0):
    """the paths an expression can give: a list of patterns, '\\x00' = any one name part"""
    e = strip_parens(e)
    if depth > 6:
        return ['\x00']
    out = ['']
    for p in split_plus(e):
        p = strip_parens(p)
        m = re.fullmatch(r'"([^"]*)"', p)
        if m:
            alts = [m.group(1)]
        elif p.lower() in svars:
            alts = []
            for x in svars[p.lower()]:
                alts += patterns(x, {k: v for k, v in svars.items() if k != p.lower()}, depth + 1)
            alts = alts or ['\x00']
        elif re.fullmatch(r'"\x00"', p):
            alts = ['\x00']
        else:
            alts = ['\x00']
        out = [a + b for a in out for b in alts][:64]
    return out


def arg_of(line, at):
    """the first argument after a command at index at: "..." / (balanced) / a name"""
    s = line[at:].lstrip()
    if s.startswith('"'):
        j = s.index('"', 1)
        return s[:j + 1]
    if s.startswith('('):
        d = 0
        for i, ch in enumerate(s):
            d += ch == '('
            d -= ch == ')'
            if d == 0:
                return s[:i + 1]
    m = re.match(r'[\w$]+', s)
    return m.group(0) if m else ''


CMD = re.compile(r'\b(SetUIFloat|SetUIString|GetUIFloat|GetUIString)\b', re.I)


def script_uses():
    uses = []
    for fn in sorted(os.listdir(UDF)):
        if not fn.lower().endswith('.gek'):
            continue
        text = open(os.path.join(UDF, fn), encoding='cp1252', errors='replace').read()
        lines = [l.split(';', 1)[0] if '"' not in l.split(';', 1)[0] else l for l in text.splitlines()]
        # follow the string vars line by line: := sets, += adds; the branches of an If chain are each followed
        # from the state before the If and joined at EndIf (a var then has every value one of them gave)
        svars, stack = {}, []
        for n, l in enumerate(lines, 1):
            w = l.strip().split(' ', 1)[0].lower() if l.strip() else ''
            if w == 'if':
                stack.append({'pre': dict(svars), 'ends': [], 'else': False})
            elif w in ('elseif', 'else') and stack:
                stack[-1]['ends'].append(svars)
                stack[-1]['else'] |= w == 'else'
                svars = dict(stack[-1]['pre'])
            elif w == 'endif' and stack:
                fr = stack.pop()
                ends = fr['ends'] + [svars] + ([] if fr['else'] else [fr['pre']])
                svars = {}
                for e in ends:
                    for k, v in e.items():
                        svars[k] = svars.get(k, []) + [x for x in v if x not in svars.get(k, [])]
                for k in svars:
                    if any(k not in e for e in ends):
                        svars[k] = svars[k] + ['"\x00"']
            m = re.match(r'\s*Let\s+(s\w+)\s*(:=|\+=)\s*(.+)$', l, re.I)
            if m:
                k, rhs = m.group(1).lower(), m.group(3).strip()
                if re.match(r'\s*(Sv_|Call|GetUIString|AuxVar|PlayerRef|Ar_|\$)', rhs, re.I):
                    svars[k] = ['"\x00"']
                elif m.group(2) == ':=':
                    svars[k] = [rhs]
                else:
                    svars[k] = ['(%s) + %s' % (x, rhs) for x in svars.get(k, ['"\x00"'])]
            for m in CMD.finditer(l):
                a = arg_of(l, m.end())
                if a:
                    uses.append((fn, n, m.group(1), patterns(a, svars)))
    return uses


# the tiles dt_test.cpp makes by hand (the rest it loads from look_*.xml): their own traits as the scripts declare them
ROOTS = ('', 'P', 'P/D', 'P/O', 'P/G', 'P/D/Nt', 'P/D/Cg', 'P/D/Rd', 'P/O/Rc', 'P/O/Rp')


def dump_roots(pl, path):
    with open(path, 'w') as f:
        f.write('# trait_check.py: the traits the scripts declare on the tiles dt_test.cpp makes itself\n')
        for r in ROOTS:
            el = pl.ui.tile('HUDMainMenu/HSF_Root/OVUM' + ('/' + r if r else ''))
            if el is None:
                raise SystemExit('trait_check: %s was not built' % r)
            for c in el:
                if c.tag.startswith('_'):
                    try:
                        v = float((c.text or '0').strip())
                    except ValueError:
                        v = 0.0
                    f.write('%s %s %g\n' % (r or '.', c.tag, v))


# the engine queries gekplay does not know, as constants (only these lines change; the SetUIFloat / DispatchEventAlt
# lines run as written)
PLAY_PATCH = {
    'DtShow.gek': [(r'PlayerRef\.GetAV Karma', '0 - 1000'), (r'IsPluginInstalled "JohnnyGuitarNVSE"', '0')],
    'DtCtl.gek': [(r'IsKeyPressed 26[45] 2', '0'), (r'IsKeyPressed 256 2', '1')],
}


def play_channels(pl, bad):
    """0.59.1: DtShow / DtHit / DtClick / DtCtl as written, OVUM.dll's OVUM:Data as a stand-in that reads the
    channels from the tree - what it sees is what the DLL would see"""
    import gekplay
    tmp = os.path.join(HERE, 'out', 'play')          # out/ is git-ignored; written again each run
    os.makedirs(os.path.join(tmp, 'OVUM'), exist_ok=True)
    for fn, subs in PLAY_PATCH.items():
        t = open(os.path.join(UDF, fn), encoding='cp1252').read()
        for a, b in subs:
            t, n = re.subn(a, b, t)
            if not n:
                bad.append('play: %s no longer has %s - update PLAY_PATCH' % (fn, a))
        open(os.path.join(tmp, 'OVUM', fn), 'w', encoding='cp1252').write(t)
    # Snd.gek plays a sound: its declarations and an empty body
    t = open(os.path.join(UDF, 'Snd.gek'), encoding='cp1252').read().splitlines()
    head = [l for l in t[:next(i for i, l in enumerate(t) if l.startswith('Begin'))] if l.strip()]
    beg = next(l for l in t if l.startswith('Begin'))
    open(os.path.join(tmp, 'OVUM', 'Snd.gek'), 'w').write('\n'.join(head + [beg, 'End', '']))
    pl.dirs = [tmp] + list(pl.dirs)
    pl.scripts = {}
    ov = pl.ui.tile('HUDMainMenu/HSF_Root/OVUM')

    def tv(nm):
        for c in ov:
            if c.tag == nm:
                return float(c.text)
        return None

    def put(nm, v):
        for c in ov:
            if c.tag == nm:
                c.text = '%g' % v
    seen = []

    def dll(p):
        ch = {k: tv(k) for k in ('_dop', '_dview', '_dmx', '_dmy', '_dcode', '_dwh', '_dbt')}
        seen.append(ch)
        if ch['_dop'] == 1:
            put('_dhc', 42)
        elif ch['_dop'] in (2, 3):
            put('_dsn', 0)
    pl.events['OVUM:Data'] = dll
    lost0 = len(pl.lost)

    def run(name, args, want, back=None):
        del seen[:]
        try:
            r = pl.run('OVUM\\%s.gek' % name, args)
        except gekplay.GekError as e:
            bad.append('play %s%r: did not run: %s' % (name, args, e))
            return
        if not seen:
            bad.append('play %s%r: OVUM:Data was not sent' % (name, args))
            return
        for k, v in want.items():
            if seen[-1][k] != v:
                bad.append('play %s%r: OVUM.dll would read %s = %s, the script wrote %s' % (name, args, k, seen[-1][k], v))
        if back is not None and r != back:
            bad.append('play %s%r: the answer did not come back (%r)' % (name, args, r))
        print('  play %s%r: OVUM.dll reads %s' % (name, args, ' '.join('%s=%s' % (k, 'missing' if seen[-1][k] is None else '%g' % seen[-1][k]) for k in want)))
    for v in range(5):
        run('DtShow', (v,), {'_dop': 4, '_dview': v})
    run('DtHit', (300.0, 400.0), {'_dop': 1, '_dmx': 300, '_dmy': 400}, back=42)
    run('DtClick', (1005,), {'_dop': 2, '_dcode': 1005})
    run('DtClick', (31,), {'_dop': 4, '_dview': 1})
    run('DtCtl', (310.0, 410.0), {'_dop': 3, '_dmx': 310, '_dmy': 410, '_dwh': 0, '_dbt': 1})
    for where, path in pl.lost[lost0:]:
        bad.append('play: %s: SetUI* on %s - not declared, the game drops the write' % (where, path))


def main():
    pl = build_tree()
    have, names = declared(pl)
    dump_roots(pl, os.path.join(HERE, 'look_roots.txt'))
    bad, seen, rx_cache = [], set(), {}

    def found(low):
        if '\x00' not in low:
            return low in have
        rx = rx_cache.get(low)
        if rx is None:
            rx = rx_cache[low] = re.compile('^' + '.*?'.join(re.escape(x) for x in low.split('\x00')) + '$')
        return any(rx.match(h) for h in have)

    for fn, n, cmd, pats in script_uses():
        # the paths this line can name under the O.V.U.M. root that end in an underscore trait: one of them must
        # exist (a var set in several branches gives several - the scripts pick the right one at run time)
        mine = [p.lower() for p in pats if p.lower().startswith(ROOT + '/')
                and p.lower().rpartition('/')[2].startswith('_')]
        if not mine or (fn, n, cmd) in seen:
            continue
        seen.add((fn, n, cmd))
        if not any(found(p) for p in mine):
            bad.append('%s:%d %s %s' % (fn, n, cmd, ' | '.join(p.replace('\x00', '<?>') for p in pats[:3])))
    # the DLL
    reads, writes = {}, set()
    for fn in sorted(os.listdir(DLL)):
        if not fn.endswith(('.h', '.cpp')):
            continue
        t = open(os.path.join(DLL, fn), encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'\bGet[FS]\([^;]*?"(_\w+)"', t):
            reads.setdefault(m.group(1).lower(), fn)
        for m in re.finditer(r'\b(?:Set[FS]|SetNum|SetStr)\([^;]*?"(_\w+)"', t):
            writes.add(m.group(1).lower())
    script_set = set()
    for fn, n, cmd, pats in script_uses():
        if cmd.lower().startswith('set'):
            script_set |= {p.lower().rpartition('/')[2] for p in pats}
    knobs = []
    for nm, fn in sorted(reads.items()):
        if nm in writes or nm in names or any(x.startswith(nm) and x[len(nm):].isdigit() for x in names):
            continue      # NameN("_xv", i): the base with a number
        # a script name with a run-time part (_xv + $i) stands for the DLL's NameN base (_xv)
        if any(x.split('\x00')[0] == nm for x in script_set if x.startswith('_')):
            bad.append('%s: the DLL reads %s, a script sets it, no tile declares it' % (fn, nm))
        else:
            knobs.append(nm)
    if knobs:
        print('  (DLL reads nobody sets - its fallback is used: %s)' % ' '.join(knobs))
    play_channels(pl, bad)
    print('trait_check: %d tiles traits in the tree, %d script uses checked, %d DLL reads' % (
        len(have), len(seen), len(reads)))
    for b in bad:
        print('  MISSING ' + b)
    print('OK - every trait O.V.U.M. talks through exists' if not bad else '%d missing' % len(bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
