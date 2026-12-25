"""Mistakes only the game showed (2026-12-25), and the scripts they were in.
    python tools/hudsim/test_gek.py [repo]
A % in a name: xNVSE's "%n" writes it twice, and a string beside a number goes through printf, which reads its % as a format.
Return inside a loop: xNVSE has one stack of running loops for all scripts and Return takes none off it, so the Loop of the
script that called goes on with the loop left there. An array element as the argument of a plain command: "Could not parse
this line". The simulator now treats both as the game does."""
import os, sys
R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gek, sim

bad = 0


def check(name, ok, info=''):
    global bad
    bad += not ok
    print('%s  %s%s' % ('ok  ' if ok else 'FAIL', name, '   ' + str(info) if info else ''))


class Q:
    """a quest"""
    def __init__(self, fid, name):
        self.fid, self.name, self.edid = fid, name, 'Q%06X' % fid

    def __str__(self):
        return self.name


class World(sim.Sim):
    quests = ()
    getquests = lambda self: gek.Arr('array', list(self.quests))
    getformidstring = lambda self, f: '%08X' % f.fid


g = World([R + '/core', R + '/bank', R + '/sack'], skin='Vanilla')
g.cmds.update(getquests=(0, 0), getformidstring=(1, 1))


def make(name, text):
    f = gek.Compiler(name, text, g.cmds).compile()
    g.fn[name.replace('\\', '/').lower()] = f
    return f


# ---- the two mistakes
make('T\\Find.gek', 'Int iN\nInt iI\nBegin Function { iN }\nLet iI := 0\nWhile iI < 9\nIf iI == iN\nSetFunctionValue 1\nReturn\nEndIf\nLet iI += 1\nLoop\nSetFunctionValue 0\nEnd')
f = make('T\\Caller.gek', 'Int iI\nInt iR\nBegin Function { }\nLet iI := 0\nWhile iI < 3\nLet iR += Call (CompileScript "T\\Find.gek") 4\nLet iI += 1\nLoop\nSetFunctionValue iR\nEnd')
try:
    e = 'nothing, it gave %s' % g.call(f, [])
except gek.GekError as x:
    e = str(x)
check('a loop left with Return breaks the loop of the script that called', 'was left with a Return' in e, e)
g.running.clear()
check('... and does no harm where no loop runs', g.call(g.fn['t/find.gek'], [4]) == 1)
g.running.clear()
try:
    make('T\\El.gek', 'Array_Var aQ\nString_Var sS\nBegin Function { aQ }\nLet sS := (GetFormIDString aQ[0])\nEnd')
    e = 'nothing'
except gek.GekError as x:
    e = str(x)
check('an array element as the argument of a plain command does not compile', 'Could not parse this line' in e, e)
check('... but of xNVSE\'s own', make('T\\Ok.gek', 'Array_Var aQ\nInt iN\nBegin Function { aQ }\nLet iN := ToNumber aQ[0]\nSetFunctionValue iN\nEnd') is not None)

# ---- a % in a text (GameAPI.cpp, ExtractFormattedString; both seen in the game)
B = Q(1, '50% Buffout')
for f, a, want in (('%n', [B], '50%% Buffout'), ('%n x%g', [B, 3], '50% Buffout x3'), ('%z', ['50% Buffout'], '50% Buffout'), ('%z x%g', ['50%% Buffout', 3], '50% Buffout x3'),
                   ('%.0f %%', [15], '15 %'), ('%z x%g', ['50% Buffout', 3], None), ('%z x%g', ['100%', 3], None), ('%z%g', ['100%', 3], None), ('%z %%', ['5%d'], None), ('50% Buffout', [], None)):
    try:
        got = gek.fmt(f, a)
    except gek.GekError as x:
        got = None
    check('format %r with %s = %s' % (f, [str(getattr(x, 'name', x)) for x in a], want or 'a fault'), got == want, '' if got == want else 'gave %r' % got)
f = make('T\\Str.gek', 'String_Var sS\nBegin Function { sS }\nSetUIString "HUDMainMenu/HSF_Root/T/string" (sS)\nEnd')
g.inject(g.comp('HUDMainMenu/HSF_Root'), '<text name="T"><string>.</string></text>')
for s in ('50% Buffout', '50%% Buffout', '15 %'):
    g.call(f, [s])
    check('SetUIString writes %r as it is' % s, g.getuistring('HUDMainMenu/HSF_Root/T/string') == s, repr(g.getuistring('HUDMainMenu/HSF_Root/T/string')))

# ---- the lint finds both kinds of line before the game does
sys.path.insert(0, R + '/tools/lint')
import gek_lint, tempfile
HEAD = 'Ref rHSFB\nString_Var sHSFN\nString_Var sHSFT\nInt iHSFN\nBegin Function {}\n'
for what, body, want in (
        ('a name alone', 'Let sHSFT := Sv_Construct "%n" rHSFB', 1), ('a name in a text', 'Let sHSFT := Sv_Construct " Uses %n, %z." rHSFB sHSFN', 1),
        ('a name beside a number', 'Let sHSFT := Sv_Construct "%n x%g" rHSFB iHSFN', 0), ('a name alone in the log', 'WriteStringToFile "a.log" 1 "taken: %n" rHSFB', 0),
        ('GetName', 'Let sHSFT := GetName rHSFB', 0), ('GetName, then beside a number', 'Let sHSFT := GetName rHSFB\nWriteStringToFile "a.log" 1 "%g %z" iHSFN sHSFT', 1),
        ('GetName, then alone', 'Let sHSFT := GetName rHSFB\nWriteStringToFile "a.log" 1 "in [%z]" sHSFT', 0), ('GetName in capitals beside a number', 'Let sHSFN := GetName rHSFB\nLet sHSFT := Call (CompileScript "SACK\\Upper.gek") sHSFN\nLet sHSFT := Sv_Construct "%z (%g)" sHSFT iHSFN', 1),
        ('the text of a tile beside a number', 'Let sHSFT := GetUIString "HUDMainMenu/A/T/string"\nLet sHSFN := Sv_Construct "%z %.0f" sHSFT iHSFN', 1),
        ('a name channel beside a number', 'Let sHSFT := GetUIString "HUDMainMenu/_HSF+TgtName"\nLet sHSFN := Sv_Construct "%g %z" iHSFN (sHSFT)', 1),
        ('a place with a blank as its default', 'Let sHSFT := PlayerRef.GetLocationName\nIf Eval (Sv_Length sHSFT) < 1\nLet sHSFT := " "\nEndIf\nLet sHSFN := Sv_Construct "%g [%z]" iHSFN sHSFT', 1),
        ('another string of a tile', 'Let sHSFT := GetUIString "HUDMainMenu/A/_key"\nLet sHSFN := Sv_Construct "%z %g" sHSFT iHSFN', 0),
        ('a number of our own', 'Let sHSFT := GetName rHSFB\nLet sHSFT := Sv_Construct "%.0f" iHSFN\nLet sHSFN := Sv_Construct "%z %g" sHSFT iHSFN', 0)):
    p = tempfile.NamedTemporaryFile('w', suffix='.gek', delete=False)
    p.write(HEAD + body + '\nEnd\n')
    p.close()
    got = gek_lint.lint(p.name)
    os.remove(p.name)
    check('lint: %s: %s' % (what, 'found' if want else 'fine'), len(got) == want, got or '')

# ---- IsNum, Upper
f = g.compilescript('FORESKIN\\IsNum.gek')
for s, want in (('12', 1), ('12.50', 1), ('007', 1), ('+5', 1), ('-.5', 1), ('-12', 1), ('', 0), ('-', 0), ('.', 0), ('EnemyScreenX', 0), ('12a', 0), ('a12', 0), ('5-3', 0),
                ('1234567890123', 0), ('TgtPromptX + 1', 0)):
    got = g.call(f, [s])
    check('IsNum %r' % s, got == want and not g.running, '' if got == want else 'gave %s' % got)
    g.running.clear()
for m in ('FORESKIN', 'BANK', 'SACK'):
    f = g.compilescript(m + '\\Upper.gek')
    for s, want in (('Laser Rifle', 'LASER RIFLE'), ('', ''), ('9mm', '9MM'), ('雷射 rifle', '雷射 rifle')):
        got = g.call(f, [s])
        check('%s Upper %r' % (m, s), got == want and not g.running, '' if got == want else 'gave %r' % got)
        g.running.clear()

# ---- new quests: two cards a look, the third at the next one, none twice
cards = []
make('FORESKIN\\NotifyPush.gek', 'String_Var a\nString_Var b\nString_Var c\nInt d\nInt e\nString_Var f\nFloat h\nInt i\nBegin Function { a, b, c, d, e, f, h, i }\nPrintC "%z|%z" a f\nEnd')
g.setuifloat('HUDMainMenu/_HSF+SysNtfQst', 1)
f = g.compilescript('FORESKIN\\NotifyQNew.gek')
check('NotifyQNew compiles', f is not None, g.errors)
if f:
    a, b, c, d = [Q(0x100 + i, n) for i, n in enumerate(('Old one', 'First', 'Second', 'Third'))]
    for quests, want in (([a], []), ([a, b, c, d], ['First|qadd00000101', 'Second|qadd00000102']), ([a, b, c, d], ['Third|qadd00000103']), ([a, b, c, d], [])):
        g.quests, n = quests, len(g.console)
        g.call(f, [])
        check('new quests: %d in the log, cards %s' % (len(quests), [x.split('|')[0] for x in want]), g.console[n:] == want, '' if g.console[n:] == want else g.console[n:])
print('%d not right' % bad if bad else 'all right', g.errors)
sys.exit(1 if bad or g.errors else 0)
