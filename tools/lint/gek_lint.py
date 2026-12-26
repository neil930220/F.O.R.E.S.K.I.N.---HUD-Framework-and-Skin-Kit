#!/usr/bin/env python3
"""Quick checks for FORESKIN .gek scripts (no game needed). Not a compiler: it only finds the slips that cost a
game start - an undeclared or twice declared variable, If / While / ForEach blocks that do not close, a line of 500
characters or more, a ; inside a string, brackets that do not match on a line, an empty "" passed to a command,
an InjectUIComponent whose XML string does not end with a space (tools/inject_pad.py), a game text in a format that does not
suit a % in it, a loop whose end xNVSE loses (compiled.py).
    python3 tools/lint/gek_lint.py core/NVSE/user_defined_functions/FORESKIN/DxFloat.gek ...
    python3 tools/lint/gek_lint.py            (every .gek of the repository's mods, from any folder)"""
import glob, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from inject_pad import pad_line
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compiled import lost

DECL = re.compile(r'^\s*(Float|Int|Short|Long|Ref|String_Var|Array_Var)\s+(\w+)\s*$', re.I)
VAR = re.compile(r'\b[fisar]HSF\w*\b')


def strip_comment(line):
    """The code part of a line, and a note when its strings are wrong (the game starts a comment at a ; even
    inside a string)."""
    out, q, note = [], False, ''
    for ch in line:
        if ch == '"':
            q = not q
        if ch == ';':
            if not q:
                break
            note = 'a ; inside a string starts a comment'
        out.append(ch)
    if q and not note:
        note = 'a string does not close on this line'
    return ''.join(out), note


SIZE_LIMIT = 21000
# a loop near the place where xNVSE's buffer grows (compiled.py says why) that the game has compiled well: script -> its size here. Another
# size = another place: look again (compiled.py --cache after a start of the game)
EDGE_OK = {'SACK/Fill.gek': 20372}          # loop at 15874..16278, 106 bytes before the edge (2026-12-26)

def sv_args(rest):
    """the arguments behind an Sv_ command, as written (up to an operator or the closing bracket)"""
    out, i = [], 0
    while i < len(rest):
        c = rest[i]
        if c in ' \t':
            i += 1
        elif c == '"':
            j = rest.find('"', i + 1)
            j = len(rest) if j < 0 else j
            out.append(rest[i:j + 1])
            i = j + 1
        elif c == '(':
            j, depth, quoted = i, 0, False
            while j < len(rest):
                if rest[j] == '"':
                    quoted = not quoted
                elif not quoted and rest[j] in '()':
                    depth += 1 if rest[j] == '(' else -1
                    if not depth:
                        break
                j += 1
            out.append(rest[i:j + 1])
            i = j + 1
        elif re.match(r'[\w$.]', c):
            m = re.match(r'[\w$.]+(\[[^\]]*\])?', rest[i:])
            out.append(m.group(0))
            i += m.end()
        else:
            break
    return out


# commands of xNVSE that take a string variable by its number (kParamType_Integer, parsed by the game's own parser): place of it
SV_HAY = {'sv_find': 1, 'sv_count': 1, 'sv_replace': 1, 'sv_insert': 1, 'sv_compare': 1, 'sv_length': 0, 'sv_erase': 0,
          'sv_getchar': 0, 'sv_tonumeric': 0, 'sv_substring': 0}


# `Command arg arg aList[i]`: a command, its arguments, an array element among them
ELEMENT = re.compile(r'(?<![\w.$])(?:\w+\.)?([A-Za-z_]\w*)(?:\s+(?:""|[\w.]+|\$\w+|\([^()]*\)))*?\s+([A-Za-z_]\w*)\[')
KEYWORDS = {'let', 'set', 'to', 'if', 'elseif', 'eval', 'while', 'foreach', 'return', 'testexpr'}
TAKES_ELEMENT = {'call', 'typeof', 'tonumber', 'tostring', 'setfunctionvalue'}


# a format of xNVSE. Texts are put in first (their letters: TEXTS); only when there is a number or a %% as well does the whole go through
# printf, which reads the % of such a text as a format. A name by %n (or %c) with a % in it can take the game down: xNVSE doubles the % in
# place, loses the end of the text on the way and goes on in what the stack held before (ConvertLiteralPercents, seen 2026-12-25)
TEXTS = 'nzikqr'
SPEC = re.compile(r'%[-+ #0]*[\d.]*([A-Za-z%])')
# where a text of the game comes from: names, places, what a tile or a channel with a name shows
GAMETEXT = re.compile(r'\bGet(Name|LocationName)\b|\bGetUIString\b.*(/string"|Name(Up|2)?")', re.I)


def formats(code, game):
    """what is wrong with the formats of a line. game: the string variables that hold a text of the game"""
    for m in re.finditer(r'"([^"]*%[^"]*)"', code):
        if code[:m.start()].count('"') % 2:
            continue
        specs = [x.lower() for x in SPEC.findall(m.group(1))]
        printf = any(x not in TEXTS for x in specs)
        if 'n' in specs or 'c' in specs:
            yield 'a % in the name can take the game down ("%n" / "%c" lose the end of the text) - GetName, joined with +'
        args = sv_args(code[m.end():]) if printf else []
        for x, a in zip([x for x in specs if x not in '%qr'], args):
            if x == 'z' and (a.strip('() ').lower() in game or GAMETEXT.search(a)):
                yield 'a % in ' + a + ' is read as a format (a text of the game by %z beside a number) - join them with +'


def lint(path):
    probs, decl, stack, game = [], {}, [], set()
    lines = open(path, encoding='latin-1', newline='').read().split('\n')
    # 0.12 / 0.13: Build.gek (26 KB) and Tick.gek (22.7 KB) hung the game, a loop jumped back and never ended; 1.4.3: Compass.gek (22 KB) stopped
    # before its marks were registered. Not the size as such: a loop that is open where the compiled script passes 16 KB loses its end
    # (compiled.py). The limit stays, it keeps scripts from getting far past that place
    size = sum(len(l.strip()) + 1 for l in lines if l.strip() and not l.strip().startswith(';'))
    if size > SIZE_LIMIT:
        probs.append((1, 'script is %d bytes without comments and indents (limit %d)' % (size, SIZE_LIMIT)))
    if size > 15000 and EDGE_OK.get('/'.join(os.path.abspath(path).split(os.sep)[-2:])) != size:
        for a, b, s, e, x in lost('\n'.join(lines)):
            probs.append((a, 'this loop (to line %d) is compiled to about bytes %d..%d: xNVSE loses the end of a loop that is open at %d, the script then runs '
                             'again from its first line - move code out of the script' % (b, s, e, x)))
    for n, raw in enumerate(lines, 1):
        raw = raw.rstrip('\r')
        if len(raw) >= 500:
            probs.append((n, 'line has %d characters (limit 500)' % len(raw)))
        code, note = strip_comment(raw)
        if note:
            probs.append((n, note))
        m = DECL.match(code)
        if m:
            name = m.group(2).lower()
            if name in decl:
                probs.append((n, 'variable %s declared twice (first in line %d)' % (m.group(2), decl[name])))
            decl[name] = n
            continue
        bare = re.sub(r'"[^"]*"', '""', code)
        if bare.count('(') != bare.count(')'):
            probs.append((n, 'brackets do not match'))
        if bare.count('[') != bare.count(']'):
            probs.append((n, 'square brackets do not match'))
        w = bare.strip().split()
        k = w[0].lower() if w else ''
        # 2026-12-12 (DxNotify / NotifyQuest): an empty "" as a command's argument fails to precompile
        # (PlayerRef.AuxVarSetStr "*X" ""); a UDF Call takes one, Let / Set / If compare or assign one
        if k not in ('let', 'set', 'if', 'elseif', 'while', 'call', 'return') and ':=' not in code \
                and re.search(r'(^|\s)""(\s|$)', code.strip()):
            probs.append((n, 'an empty "" as a command argument does not precompile - pass an empty string var'))
        # 2026-12-19: the engine's LoadCompressedXML writes its terminator one byte past a compact XML string's
        # block (heap corruption, live skin switch crashes) - the XML string must end with a space
        if k == 'injectuicomponent':
            try:
                if pad_line(raw) is not None:
                    probs.append((n, 'InjectUIComponent XML string must end with a space ("%z ") - tools/inject_pad.py'))
            except ValueError as e:
                probs.append((n, 'InjectUIComponent arguments not understood (%s)' % e))
        # 2026-12-24 (Expr.gek, Need.gek, first run in the game): the text to look IN must be a string variable or stand in
        # brackets. Sv_Find (sA) "|a|b|" is "Could not parse this line"; "0123456789" there compiles as a number and
        # finds nothing; aList[0] needs brackets too
        for m in re.finditer(r'\b(%s)\b(?=\s)' % '|'.join(SV_HAY), code, re.I):
            if code[:m.start()].count('"') % 2:
                continue
            args = sv_args(code[m.end():])
            at = SV_HAY[m.group(1).lower()]
            if len(args) > at and (args[at][0] == '"' or args[at].endswith(']') or args[at].startswith('("')
                                   and args[at].endswith('")') and args[at].count('"') == 2):
                probs.append((n, '%s: the text it works on must be a string variable, not %s' % (m.group(1), args[at][:40])))
        # 2026-12-23: Ar_List takes 20 values, the rest is dropped without a word (S.A.C.K.'s 23 keys, its part list)
        m = re.search(r'\bAr_List\s+(.*)', bare, re.I)
        if m:
            args = m.group(1)
            while re.search(r'\([^()]*\)', args):
                args = re.sub(r'\([^()]*\)', 'x', args)
            if args.count(',') + 1 > 20:
                probs.append((n, 'Ar_List with %d values (the game keeps 20) - Ar_Append or Sv_Split' % (args.count(',') + 1)))
        # Sv_Destruct takes 9 names; Call 10 values after the script ("More args provided than expected")
        if k == 'sv_destruct' and bare.count(',') + 1 > 9:
            probs.append((n, 'Sv_Destruct with %d names (9 at most)' % (bare.count(',') + 1)))
        m = re.search(r'\bCall\s+(.*)', re.sub(r'"[^"]*"', 'x', code), re.I)
        if m:
            args = m.group(1)
            while re.search(r'\([^()]*\)', args):
                args = re.sub(r'\([^()]*\)', 'x', args)
            args = re.sub(r'\[[^][]*\]', '', args.split(')')[0])
            if ' ' in args and not re.search(r'[-+*/<>=&|]', args) and len(args.split()) - 1 > 10:
                probs.append((n, 'Call with %d values after the script (10 at most)' % (len(args.split()) - 1)))
        # a bare string variable is taken as the word itself: SetUIString "path" sVar writes "sVar"
        m = re.match(r'\s*(SetUIString|InjectUIComponent)\s+("[^"]*"|\(.*?\)|\w+)\s+(s\w+)\s*$', code, re.I)
        if m:
            probs.append((n, '%s %s needs brackets: (%s)' % (m.group(1), m.group(3), m.group(3))))
        if k == 'begin' and '{' in bare:
            # xNVSE: a function's parameters must be declared above its Begin line
            for prm in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', bare.split('{', 1)[1].split('}')[0]):
                if prm.lower() not in decl:
                    probs.append((n, 'parameter %s is not declared above Begin' % prm))
        # 2026-12-25 (IsNum.gek, first run in the game): xNVSE has one stack of running loops for all scripts, and Return
        # takes none off it. The Loop of the script that called goes on with the loop left there: the skin loader stopped
        # at the first widget placed by a formula (EFT 13 of 333 widgets)
        if k == 'return' and any(s[0] in ('while', 'foreach') for s in stack):
            probs.append((n, 'Return inside a loop breaks the loop of the script that called - Break and a flag, or end the loop'))
        # 2026-12-25 (NotifyQNew.gek, first run in the game): `GetFormIDString aQ[i]` is "Could not parse this line". Only
        # xNVSE's own commands and Call read an element as an argument
        for m in ELEMENT.finditer(bare):
            w1 = m.group(1).lower()
            if w1 not in KEYWORDS and w1 not in decl and w1 not in TAKES_ELEMENT and not w1.startswith('ar_'):
                probs.append((n, '%s takes no array element (%s[...]) as its argument - put it into a variable first' % (m.group(1), m.group(2))))
        # 2026-12-25 (S.A.C.K. in the game: "50%% Buffout"): see formats
        probs += [(n, x) for x in formats(code, game)]
        m = re.match(r'\s*Let\s+(s\w+)\s*(:=|\+=)(.*)', code, re.I)
        if m:
            v, e = m.group(1).lower(), re.sub(r'"[^"]*"', '""', m.group(3))
            if GAMETEXT.search(m.group(3)) or any(x.lower() in game for x in re.findall(r'\bs\w+', e)):
                game.add(v)
            elif m.group(2) == ':=' and not re.fullmatch(r'\s*""\s*', e):       # (a constant is the default of one branch only)
                game.discard(v)
        m = re.match(r'\s*Set\s+(s\w+)\s+to\s+(.*)', code, re.I)                 # its number set by hand: a text of who knows what script
        if m:
            (game.discard if m.group(2).strip() == '0' else game.add)(m.group(1).lower())
        if k in ('if', 'while', 'foreach', 'begin'):
            stack.append((k, n))
        elif k in ('elseif', 'else'):
            if not stack or stack[-1][0] != 'if':
                probs.append((n, '%s without an If' % w[0]))
        elif k in ('endif', 'loop', 'end'):
            want = {'endif': ('if',), 'loop': ('while', 'foreach'), 'end': ('begin',)}[k]
            if not stack or stack[-1][0] not in want:
                probs.append((n, '%s closes nothing (open: %s)' % (w[0], stack[-1] if stack else 'none')))
            else:
                stack.pop()
    for k, n in stack:
        probs.append((n, '%s is never closed' % k))
    # every HSF variable that is used (also by name in a string, e.g. JGLegacyWorldToScreen "fHSFC") is declared
    for n, raw in enumerate(lines, 1):
        code, _ = strip_comment(raw)
        if DECL.match(code):
            continue
        for v in VAR.findall(code):
            if v.lower() not in decl:
                probs.append((n, 'variable %s is not declared' % v))
    return probs


def main():
    files = sys.argv[1:]
    if not files:
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
        files = [os.path.relpath(f) for f in sorted(glob.glob(os.path.join(root, '*', 'NVSE', '**', '*.gek'), recursive=True))]
    bad = 0
    for f in files:
        for n, what in lint(f):
            bad += 1
            print('%s:%d: %s' % (f, n, what))
    print('%d file(s) checked, %d problem(s)' % (len(files), bad))
    return 1 if bad or not files else 0


if __name__ == '__main__':
    sys.exit(main())
