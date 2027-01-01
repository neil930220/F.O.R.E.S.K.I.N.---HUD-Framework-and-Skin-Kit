#!/usr/bin/env python3
"""gekplay: run the small part of NVSE script that O.V.U.M.'s build scripts use, without the game.

It executes Build.gek / OvBuild.gek / OvLook*.gek (and the UDFs they Call) and keeps the tiles their
InjectUIComponent calls create as one XML tree, so that
  - check.py can prove the generated scripts build exactly the tiles of the look file,
  - preview.py can draw the whole O.V.U.M. panel (its frame comes from Build.gek, the page from the look),
  - a change of OvBuild.gek can be compared with the version before it (same tiles, same traits).

Supported: Begin Function { params } ... End, Float / Int / String_Var / Ref / Array_Var / Short / Long locals,
Let x := / += / -=, If / ElseIf / Else / EndIf, While / Loop / Break / Continue, Return, Call, SetFunctionValue,
expressions (|| && == != < > <= >= + - * / %, unary - $, (), a[i], s[a:b] inclusive), Eval, Sv_Construct (%g %f %d %z %s %q %r %%),
Sv_Length, Floor, Ar_List, Ar_Null, Ar_Size, CompileScript, IsFormValid, IsComponentLoaded, GetUIFloat,
GetUIString, SetUIFloat, SetUIString, InjectUIComponent, GetINIFloat, GetINIString (from the repo's / hand-off's
addon.ini), FileExists (a set you pass), GetTimePlayed (0), GetNumericIniSetting (GAME_INI, the screen's size),
WriteStringToFile (collected in .log).
FORESKIN\\LibPalXml.gek is built in (the addon.ini [Palette] value, else the default - skins are not read).
Anything else stops with an error naming the file and line, so a script that uses more is never silently wrong.
"""
import configparser, math, os, re
import xml.etree.ElementTree as ET

TILE_TAGS = ('rect', 'image', 'text', 'menu', 'nif', 'radial', 'template')


class GekError(Exception):
    pass


class _Ret(Exception):
    pass


class _Brk(Exception):
    pass


class _Cont(Exception):
    pass


# ---------------------------------------------------------------- tokens / expressions
TOK = re.compile(r'\s*(?:(?P<str>"[^"]*")|(?P<num>\d+\.\d*|\.\d+|\d+)|(?P<id>[A-Za-z_][A-Za-z0-9_.\\]*)|'
                 r'(?P<op>:=|\+=|-=|\*=|/=|\|\||&&|==|!=|<=|>=|[-+*/%<>()\[\],${}=!:]))')


def tokenize(s, where):
    out, i = [], 0
    s = s.rstrip()
    while i < len(s):
        m = TOK.match(s, i)
        if not m or m.end() == i:
            if s[i:].strip() == '':
                break
            raise GekError('%s: cannot read %r' % (where, s[i:i + 20]))
        i = m.end()
        for k in ('str', 'num', 'id', 'op'):
            if m.group(k) is not None:
                out.append((k, m.group(k)))
                break
    return out


def strip_comment(line):
    q = False
    for i, c in enumerate(line):
        if c == '"':
            q = not q
        elif c == ';' and not q:
            return line[:i]
    return line


FIXED = {'GetINIFloat': 2, 'GetINIString': 2, 'FileExists': 1, 'IsComponentLoaded': 1, 'GetUIFloat': 1,
         'GetUIString': 1, 'Sv_Length': 1, 'Floor': 1, 'Ceil': 1, 'GetTimePlayed': 1, 'CompileScript': 1,
         'IsFormValid': 1, 'Ar_Null': 0, 'Ar_Size': 1, 'ToNumber': 1, 'Abs': 1,
         'PlayerRef.AuxVarGetFlt': 2, 'GetNumericIniSetting': 1,
         'GameHour': 0, 'GameDay': 0, 'GameMonth': 0, 'GameYear': 0}
# the game's calendar globals (0.54, MpHead.gek): set Player.clock to try other dates
CLOCK = {'GameHour': 14.54, 'GameDay': 19.0, 'GameMonth': 9.0, 'GameYear': 2281.0}
# the screen the pages are checked and drawn for (GetNumericIniSetting)
GAME_INI = {'isize w:display': 2560.0, 'isize h:display': 1440.0}
VARIADIC = ('Sv_Construct', 'Call')


class Parser:
    def __init__(self, toks, where):
        self.t, self.i, self.where = toks, 0, where

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else (None, None)

    def take(self, val=None):
        tok = self.peek()
        if tok[0] is None or (val is not None and tok[1] != val):
            raise GekError('%s: expected %r, got %r' % (self.where, val, tok[1]))
        self.i += 1
        return tok

    def done(self):
        return self.i >= len(self.t)

    # precedence climbing
    BIN = [('||',), ('&&',), ('==', '!=', '<', '>', '<=', '>='), ('+', '-'), ('*', '/', '%')]

    def expr(self, lvl=0):
        if lvl == len(self.BIN):
            return self.unary()
        node = self.expr(lvl + 1)
        while self.peek()[0] == 'op' and self.peek()[1] in self.BIN[lvl]:
            op = self.take()[1]
            node = ('bin', op, node, self.expr(lvl + 1))
        return node

    def unary(self):
        k, v = self.peek()
        if k == 'op' and v == '-':
            self.take()
            return ('neg', self.unary())
        if k == 'op' and v == '$':
            self.take()
            return ('str$', self.unary())
        if k == 'op' and v == '!':
            self.take()
            return ('not', self.unary())
        return self.postfix()

    def postfix(self):
        node = self.primary()
        while self.peek() == ('op', '['):
            self.take()
            idx = self.expr()
            if self.peek() == ('op', ':'):
                self.take()
                end = self.expr()
                self.take(']')
                node = ('slice', node, idx, end)
                continue
            self.take(']')
            node = ('idx', node, idx)
        return node

    def can_start(self):
        k, v = self.peek()
        return k in ('str', 'num', 'id') or (k == 'op' and v in ('(', '$'))

    def primary(self):
        k, v = self.peek()
        if k == 'num':
            self.take()
            return ('lit', float(v))
        if k == 'str':
            self.take()
            return ('lit', v[1:-1])
        if k == 'op' and v == '(':
            self.take()
            e = self.expr()
            self.take(')')
            return e
        if k == 'id':
            self.take()
            if v == 'Eval':
                return self.expr()
            if v in FIXED:
                return ('cmd', v, [self.unary() for _ in range(FIXED[v])])
            if v in VARIADIC:
                args = []
                while self.can_start():
                    args.append(self.unary())
                return ('cmd', v, args)
            if v == 'Ar_List':
                args = [self.expr()]
                while self.peek() == ('op', ','):
                    self.take()
                    args.append(self.expr())
                return ('cmd', v, args)
            return ('var', v)
        raise GekError('%s: unexpected %r' % (self.where, v))


# ---------------------------------------------------------------- formatting
FMT = re.compile(r'%([-+ 0#]*)(\d*)(?:\.(\d+))?([a-zA-Z%])')


def nvse_format(fmt, args, where):
    args = list(args)
    def rep(m):
        flags, width, prec, conv = m.groups()
        if conv == '%':
            return '%'
        if conv == 'q':
            return '"'
        if conv == 'r':
            return '\n'
        if not args:
            raise GekError('%s: format %r has more %% codes than arguments' % (where, fmt))
        a = args.pop(0)
        if conv in ('z', 's'):
            return str(a)
        if conv in ('g', 'f', 'e', 'd', 'i', 'x', 'X'):
            a = float(a) if not isinstance(a, str) else float(a or 0)
            spec = '%' + flags + width + ('.' + prec if prec is not None else '') + (conv if conv != 'i' else 'd')
            if conv in ('d', 'x', 'X'):
                return spec % int(a)
            return spec % a
        raise GekError('%s: format code %%%s not supported' % (where, conv))
    out = FMT.sub(rep, fmt)
    if args:
        raise GekError('%s: %d argument(s) left over after format %r' % (where, len(args), fmt[:60]))
    return out


def gnum(v):
    """a number the way %g / $ print it"""
    return '%g' % float(v)


# ---------------------------------------------------------------- the tile tree
class UI:
    def __init__(self):
        self.root = ET.Element('root')
        hud = ET.SubElement(self.root, 'menu', name='HUDMainMenu')
        ET.SubElement(hud, 'rect', name='HSF_Root')

    def tile(self, path):
        cur = self.root
        for part in [p for p in path.split('/') if p]:
            nxt = None
            for c in cur:
                if c.tag in TILE_TAGS and (c.get('name') or '').lower() == part.lower():
                    nxt = c
                    break
            if nxt is None:
                return None
            cur = nxt
        return cur

    def trait_el(self, path, create=False):
        tp, _, tr = path.rpartition('/')
        t = self.tile(tp)
        if t is None:
            return None, None
        for c in t:
            if c.tag not in TILE_TAGS and c.tag.lower() == tr.lower():
                return t, c
        if create:
            return t, ET.SubElement(t, tr)
        return t, None

    def inject(self, path, xml, where):
        t = self.tile(path)
        if t is None:
            raise GekError('%s: InjectUIComponent into %s - no such tile' % (where, path))
        try:
            wrap = ET.fromstring('<w>' + xml + '</w>')
        except ET.ParseError as e:
            raise GekError('%s: the injected XML does not parse (%s): %s' % (where, e, xml[:200]))
        for c in wrap:
            t.append(c)
        return len(wrap)


# ---------------------------------------------------------------- the interpreter
class Script:
    def __init__(self, path, text):
        self.path, self.params, self.types, self.body = path, [], {}, None
        lines = [(n + 1, strip_comment(l).strip()) for n, l in enumerate(text.splitlines())]
        lines = [(n, l) for n, l in lines if l]
        i = 0
        while i < len(lines) and not lines[i][1].startswith('Begin'):
            n, l = lines[i]
            m = re.match(r'(Float|Int|Short|Long|String_Var|Ref|Array_Var)\s+(\w+)$', l, re.I)
            if not m:
                raise GekError('%s:%d: before Begin: %r' % (path, n, l))
            self.types[m.group(2).lower()] = m.group(1).lower()
            i += 1
        if i == len(lines):
            raise GekError('%s: no Begin Function' % path)
        n, l = lines[i]
        m = re.match(r'Begin\s+Function\s*\{(.*)\}\s*$', l, re.I)
        if not m:
            raise GekError('%s:%d: %r' % (path, n, l))
        self.params = [p.strip().lower() for p in m.group(1).split(',') if p.strip()]
        for p in self.params:
            if p not in self.types:
                raise GekError('%s: parameter %s is not declared above Begin Function' % (path, p))
        body, pos = self.block(lines, i + 1, ('end',))
        self.body = body

    def block(self, lines, i, stops):
        out = []
        while i < len(lines):
            n, l = lines[i]
            where = '%s:%d' % (self.path, n)
            first = l.split()[0].lower()
            if first in stops:
                return out, i
            m = re.match(r'(Float|Int|Short|Long|String_Var|Ref|Array_Var)\s+(\w+)$', l, re.I)
            if m:
                self.types[m.group(2).lower()] = m.group(1).lower()
                i += 1
                continue
            toks = tokenize(l, where)
            if first == 'if':
                arms = []
                cond = Parser(toks[1:], where)
                c = cond.expr()
                body, i = self.block(lines, i + 1, ('elseif', 'else', 'endif'))
                arms.append((c, body))
                while True:
                    n2, l2 = lines[i]
                    w2 = '%s:%d' % (self.path, n2)
                    k = l2.split()[0].lower()
                    if k == 'elseif':
                        c = Parser(tokenize(l2, w2)[1:], w2).expr()
                        body, i = self.block(lines, i + 1, ('elseif', 'else', 'endif'))
                        arms.append((c, body))
                    elif k == 'else':
                        body, i = self.block(lines, i + 1, ('endif',))
                        arms.append((None, body))
                    else:
                        break
                out.append(('if', where, arms))
                i += 1
                continue
            if first == 'while':
                c = Parser(toks[1:], where).expr()
                body, i = self.block(lines, i + 1, ('loop',))
                out.append(('while', where, c, body))
                i += 1
                continue
            out.append(self.stmt(toks, where))
            i += 1
        raise GekError('%s: block not closed (%s)' % (self.path, '/'.join(stops)))

    def stmt(self, toks, where):
        k, v = toks[0]
        lv = v.lower()
        if lv == 'let':
            name = toks[1][1].lower()
            op = toks[2][1]
            p = Parser(toks[3:], where)
            e = p.expr()
            if not p.done():
                raise GekError('%s: extra text after the expression: %r' % (where, p.peek()[1]))
            return ('let', where, name, op, e)
        if lv in ('return', 'break', 'continue'):
            return (lv, where)
        if lv in ('sv_destruct',):
            return ('nop', where)
        p = Parser(toks[1:], where)
        args = []
        while not p.done():
            if p.peek() == ('op', ','):
                p.take()
                continue
            args.append(p.unary())
        return ('cmd', where, v, args)


class Player:
    def __init__(self, dirs, ini_dirs, exists=(), ui=None):
        self.dirs, self.ini_dirs, self.exists = dirs, ini_dirs, set(e.lower().replace('/', '\\') for e in exists)
        self.ui = ui or UI()
        self.log, self.scripts, self.calls, self.injects = [], {}, [], []
        self.ini_cache, self.aux, self.files = {}, {}, {}
        self.events = {}        # DispatchEventAlt name -> function(player): stands in for OVUM.dll's handlers
        self.lost = []          # 0.59.1: (where, path) of SetUIFloat / SetUIString on a trait the XML did not declare

    # files
    def find(self, rel, dirs):
        rel = rel.replace('\\', '/')
        for d in dirs:
            cur = d
            for part in rel.split('/'):
                try:
                    names = {n.lower(): n for n in os.listdir(cur)}
                except OSError:
                    names = {}
                n = names.get(part.lower())
                if n is None:
                    cur = None
                    break
                cur = os.path.join(cur, n)
            if cur and os.path.isfile(cur):
                return cur
        return None

    def script(self, name):
        key = name.lower()
        if key not in self.scripts:
            if key == 'foreskin\\libpalxml.gek':
                self.scripts[key] = 'LIBPAL'
            else:
                p = self.find(name, self.dirs)
                self.scripts[key] = Script(p, open(p, encoding='cp1252').read()) if p else None
        return self.scripts[key]

    def ini(self, file):
        if file not in self.ini_cache:
            p = self.find(file + '.ini', self.ini_dirs)
            cp = configparser.ConfigParser(strict=False, interpolation=None, comment_prefixes=(';', '#'),
                                           inline_comment_prefixes=(';',))
            cp.optionxform = str.lower
            if p:
                cp.read_string(open(p, encoding='cp1252', errors='replace').read())
            self.ini_cache[file] = cp
        return self.ini_cache[file]

    def ini_get(self, key, file):
        sec, _, k = key.partition(':')
        cp = self.ini(file)
        for s in cp.sections():
            if s.lower() == sec.lower() and cp.has_option(s, k.lower()):
                return cp.get(s, k.lower()).strip()
        return None

    # run
    def run(self, name, args=()):
        s = self.script(name)
        if s is None:
            raise GekError('script not found: %s' % name)
        self.calls.append(name)
        if getattr(self, 'depth', 0) >= 24:                 # xNVSE: 30, and the page is built some calls deep already
            raise GekError('%s: called %d deep (xNVSE stops at 30)' % (name, self.depth))
        if s == 'LIBPAL':
            return self.libpal(*args)
        env = {}
        for v, t in s.types.items():
            env[v] = '' if t == 'string_var' else (None if t in ('ref', 'array_var') else 0.0)
        if len(args) > len(s.params):
            raise GekError('%s: called with %d arguments, takes %d' % (s.path, len(args), len(s.params)))
        if len(args) > 10:
            raise GekError('%s: more than 10 arguments' % s.path)
        for p, a in zip(s.params, args):
            env[p] = a if s.types[p] == 'string_var' else (a if s.types[p] in ('ref', 'array_var') else float(a))
        frame = {'env': env, 'types': s.types, 'ret': None, 'path': s.path}
        self.depth = getattr(self, 'depth', 0) + 1
        try:
            self.exec_block(s.body, frame)
        except _Ret:
            pass
        finally:
            self.depth -= 1
        return frame['ret']

    def libpal(self, name, file, default):
        v = self.ini_get('Palette:' + name, file) or ''
        p = [x for x in re.split(r'[, ]+', v) if x]
        d = [x for x in re.split(r'[, ]+', default) if x]
        if len(p) < 3:
            p = d
        a = p[3] if len(p) > 3 else (d[3] if len(d) > 3 else '255')
        return '<red>%s</red><green>%s</green><blue>%s</blue><alpha>%s</alpha>' % (
            gnum(float(p[0])), gnum(float(p[1])), gnum(float(p[2])), gnum(float(a)))

    def exec_block(self, body, fr):
        for st in body:
            kind = st[0]
            if kind == 'let':
                _, where, name, op, e = st
                if name not in fr['types']:
                    raise GekError('%s: variable %s is not declared' % (where, name))
                val = self.eval(e, fr, where)
                t = fr['types'][name]
                if op == ':=':
                    pass
                elif op == '+=':
                    cur = fr['env'][name]
                    val = (cur + val) if t == 'string_var' else float(cur) + float(val)
                elif op == '-=':
                    val = float(fr['env'][name]) - float(val)
                else:
                    raise GekError('%s: %s not supported' % (where, op))
                if t in ('int', 'short', 'long') and not isinstance(val, str):
                    val = float(int(val))
                elif t == 'float' and not isinstance(val, str) and val is not None:
                    val = float(val)
                if t == 'string_var' and not isinstance(val, str):
                    raise GekError('%s: a number put into the string_var %s' % (where, name))
                fr['env'][name] = val
            elif kind == 'if':
                for c, body in st[2]:
                    if c is None or self.truth(self.eval(c, fr, st[1])):
                        self.exec_block(body, fr)
                        break
            elif kind == 'while':
                n = 0
                while self.truth(self.eval(st[2], fr, st[1])):
                    n += 1
                    if n > 100000:
                        raise GekError('%s: While ran 100000 times' % st[1])
                    try:
                        self.exec_block(st[3], fr)
                    except _Brk:
                        break
                    except _Cont:
                        continue
            elif kind == 'return':
                raise _Ret()
            elif kind == 'break':
                raise _Brk()
            elif kind == 'continue':
                raise _Cont()
            elif kind == 'nop':
                pass
            elif kind == 'cmd':
                self.command(st[2], st[3], fr, st[1])

    @staticmethod
    def truth(v):
        if isinstance(v, str):
            return v != ''
        return bool(v)

    def command(self, name, args, fr, where):
        n = name.lower()
        ev = lambda a: self.eval(a, fr, where)
        if n == 'call':
            self.eval(('cmd', 'Call', args), fr, where)
        elif n == 'injectuicomponent':
            vals = [ev(a) for a in args]
            xml = nvse_format(vals[1], vals[2:], where)
            if len(xml.encode('cp1252', 'replace')) >= 16384:
                raise GekError('%s: inject string of %d bytes (xNVSE 16 KB format buffer)' % (where, len(xml)))
            self.injects.append((where, vals[0], xml))
            self.ui.inject(vals[0], xml, where)
        elif n == 'setuifloat':
            p, v = ev(args[0]), ev(args[1])
            # 0.59.1: as xNVSE - a trait the XML did not declare is NOT made (NOTES 2026-12-01); the write is lost
            # (recorded: check.py fails on it). Only the tile's own built-in traits (x, y, string, ...) are written.
            t, el = self.ui.trait_el(p, create=not p.rpartition('/')[2].startswith('_'))
            if el is None:
                self.lost.append((where, p))
            if el is not None:
                for c in list(el):
                    el.remove(c)
                el.text = gnum(v)
        elif n == 'setuistring':
            p, v = ev(args[0]), ev(args[1])
            # 0.59.1: as xNVSE - a trait the XML did not declare is NOT made (NOTES 2026-12-01); the write is lost
            # (recorded: check.py fails on it). Only the tile's own built-in traits (x, y, string, ...) are written.
            t, el = self.ui.trait_el(p, create=not p.rpartition('/')[2].startswith('_'))
            if el is None:
                self.lost.append((where, p))
            if el is not None:
                for c in list(el):
                    el.remove(c)
                el.text = str(v)
        elif n == 'writestringtofile':
            vals = [ev(a) for a in args]
            text = nvse_format(vals[2], vals[3:], where)
            self.log.append(text)
            key = str(vals[0]).replace('\\', '/').lower()
            self.files[key] = (self.files.get(key, '') if vals[1] else '') + text
        elif n == 'ar_append':
            a = ev(args[0])
            if isinstance(a, list):
                a.append(ev(args[1]))
        elif n == 'setfunctionvalue':
            fr['ret'] = ev(args[0])
        elif n == 'dispatcheventalt':
            name = ev(args[0])
            if name in self.events:
                self.events[name](self)
        else:
            raise GekError('%s: command %s is not known to gekplay' % (where, name))

    def eval(self, e, fr, where):
        k = e[0]
        if k == 'lit':
            return e[1]
        if k == 'var':
            name = e[1].lower()
            if name not in fr['env']:
                raise GekError('%s: %s is not a declared variable (or an unknown command)' % (where, e[1]))
            return fr['env'][name]
        if k == 'neg':
            return -float(self.eval(e[1], fr, where))
        if k == 'not':
            return 0.0 if self.truth(self.eval(e[1], fr, where)) else 1.0
        if k == 'str$':
            v = self.eval(e[1], fr, where)
            return v if isinstance(v, str) else gnum(v)
        if k == 'idx':
            a = self.eval(e[1], fr, where)
            i = int(self.eval(e[2], fr, where))
            if not isinstance(a, list) or not 0 <= i < len(a):
                raise GekError('%s: array index %d out of range' % (where, i))
            return a[i]
        if k == 'slice':
            v = self.eval(e[1], fr, where)
            a, b = int(self.eval(e[2], fr, where)), int(self.eval(e[3], fr, where))
            if not isinstance(v, str):
                raise GekError('%s: slice of a number' % where)
            return v[a:b + 1]          # NVSE string slices include the end
        if k == 'bin':
            op = e[1]
            a = self.eval(e[2], fr, where)
            if op == '||':
                return 1.0 if self.truth(a) or self.truth(self.eval(e[3], fr, where)) else 0.0
            if op == '&&':
                return 1.0 if self.truth(a) and self.truth(self.eval(e[3], fr, where)) else 0.0
            b = self.eval(e[3], fr, where)
            if isinstance(a, str) or isinstance(b, str):
                if not (isinstance(a, str) and isinstance(b, str)):
                    raise GekError('%s: %s between a string and a number' % (where, op))
                if op == '+':
                    return a + b
                if op in ('==', '!='):
                    eq = a.lower() == b.lower()
                    return 1.0 if eq == (op == '==') else 0.0
                raise GekError('%s: %s on strings' % (where, op))
            a, b = float(a), float(b)
            if op == '+': return a + b
            if op == '-': return a - b
            if op == '*': return a * b
            if op == '/': return a / b if b else 0.0
            if op == '%': return float(int(a) % int(b)) if int(b) else 0.0
            return 1.0 if {'==': a == b, '!=': a != b, '<': a < b, '>': a > b, '<=': a <= b, '>=': a >= b}[op] else 0.0
        if k == 'cmd':
            name, args = e[1], e[2]
            ev = lambda a: self.eval(a, fr, where)
            if name == 'Sv_Construct':
                vals = [ev(a) for a in args]
                return nvse_format(vals[0], vals[1:], where)
            if name == 'Call':
                vals = [ev(a) for a in args]
                if not isinstance(vals[0], str) or not vals[0].startswith('script:'):
                    raise GekError('%s: Call of something that is not a compiled script' % where)
                return self.run(vals[0][7:], vals[1:])
            if name == 'CompileScript':
                nm = ev(args[0])
                return 'script:' + nm if self.script(nm) is not None else None
            if name == 'IsFormValid':
                return 1.0 if ev(args[0]) else 0.0
            if name == 'Ar_List':
                return [ev(a) for a in args]
            if name == 'PlayerRef.AuxVarGetFlt':
                return float(self.aux.get((ev(args[0]).lower(), int(ev(args[1]))), 0.0))
            if name == 'Ar_Null':
                return None
            if name == 'Ar_Size':
                a = ev(args[0])
                return float(len(a)) if isinstance(a, list) else -1.0
            if name == 'Sv_Length':
                return float(len(ev(args[0])))
            if name == 'Floor':
                return float(math.floor(float(ev(args[0]))))
            if name == 'Ceil':
                return float(math.ceil(float(ev(args[0]))))
            if name == 'Abs':
                return abs(float(ev(args[0])))
            if name == 'ToNumber':
                try:
                    return float(ev(args[0]))
                except ValueError:
                    return 0.0
            if name == 'GetTimePlayed':
                return 0.0
            if name in CLOCK:
                return float(getattr(self, 'clock', CLOCK).get(name, CLOCK[name]))
            if name == 'GetNumericIniSetting':
                k = ev(args[0]).lower()
                if k not in GAME_INI:
                    raise GekError('GetNumericIniSetting %r is not known to the simulator (GAME_INI)' % k)
                return GAME_INI[k]
            if name == 'FileExists':
                return 1.0 if ev(args[0]).lower().replace('/', '\\') in self.exists else 0.0
            if name == 'IsComponentLoaded':
                return 1.0 if self.ui.tile(ev(args[0])) is not None else 0.0
            if name in ('GetUIFloat', 'GetUIString'):
                t, el = self.ui.trait_el(ev(args[0]))
                if el is None or len(el):
                    return -999.0 if name == 'GetUIFloat' else ''
                txt = (el.text or '').strip()
                if name == 'GetUIString':
                    return txt
                try:
                    return float(txt)
                except ValueError:
                    return 0.0
            if name == 'GetINIFloat':
                v = self.ini_get(ev(args[0]), ev(args[1]))
                try:
                    return float(v) if v is not None else 0.0
                except ValueError:
                    return 0.0
            if name == 'GetINIString':
                v = self.ini_get(ev(args[0]), ev(args[1]))
                return v if v is not None else ''
        raise GekError('%s: cannot evaluate %r' % (where, e[:2]))


# ---------------------------------------------------------------- tree helpers
def canon(el, indent=0, skip=()):
    """a tile and its children as sorted text lines (traits sorted, children in order), for comparing builds"""
    pad = '  ' * indent
    traits = []
    for c in el:
        if c.tag in TILE_TAGS or c.tag in skip:
            continue
        body = (c.text or '').strip()
        if len(c):
            body = ''.join(ET.tostring(x, encoding='unicode').strip() for x in c)
        else:
            try:
                body = gnum(round(float(body), 2))
            except ValueError:
                pass
        traits.append('%s=%s' % (c.tag, body))
    lines = ['%s%s %s  %s' % (pad, el.tag, el.get('name'), ' '.join(sorted(traits)))]
    for c in el:
        if c.tag in TILE_TAGS:
            lines += canon(c, indent + 1, skip)
    return lines
