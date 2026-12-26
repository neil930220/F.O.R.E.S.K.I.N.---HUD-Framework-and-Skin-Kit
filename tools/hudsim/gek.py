"""Runs FORESKIN's own .gek scripts (NVSE user functions) outside the game.

Every script is turned into a Python function once and called like the game calls it: `Call fn a b c`. Only the part of
the language the framework uses is here (see CLAUDE.md, "Script rules"); an unknown command or a construct the real
compiler refuses is an error, not a guess. The commands themselves live in sim.py (class Host)."""
import math
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lint'))
from compiled import lost


class GekError(Exception):
    pass


class FromTop(Exception):
    """a loop without an end is over: the script goes on at its first line"""


# ------------------------------------------------------------------------------------------------ values
class Arr:
    """array / map / stringmap. NVSE hands arrays around by reference, so does Python"""
    __slots__ = ('kind', 'd')

    def __init__(self, kind='array', data=None):
        self.kind = kind
        if kind == 'array':
            self.d = list(data or [])
        elif kind == 'stringmap':
            self.d = {}
            for k, v in (data or {}).items():
                self.d[k.lower()] = (k, v)
        else:
            self.d = dict(data or {})

    def get(self, k):
        if self.kind == 'array':
            i = int(num(k))
            if i < 0:
                i += len(self.d)
            if not 0 <= i < len(self.d):
                raise GekError('array index %s out of range (%d)' % (k, len(self.d)))
            return self.d[i]
        if self.kind == 'stringmap':
            return self.d[str(k).lower()][1]
        return self.d[num(k)]

    def put(self, k, v):
        if self.kind == 'array':
            i = int(num(k))
            if i == len(self.d):
                self.d.append(v)
            elif 0 <= i < len(self.d):
                self.d[i] = v
            else:
                raise GekError('array write at %s (size %d)' % (k, len(self.d)))
        elif self.kind == 'stringmap':
            self.d[str(k).lower()] = (str(k), v)
        else:
            self.d[num(k)] = v

    def items(self):
        if self.kind == 'array':
            return list(enumerate(self.d))
        if self.kind == 'stringmap':
            return [v for _, v in sorted(self.d.items())]
        return sorted(self.d.items())

    def __len__(self):
        return len(self.d)


def num(v):
    if isinstance(v, (int, float)):
        return v
    if v is None:
        return 0
    if isinstance(v, str):
        raise GekError('a number is needed, got the string %r' % v[:60])
    return 0


def g(v):
    """a number as %g writes it"""
    if isinstance(v, str):
        return v
    v = num(v)
    return '%g' % v


def cint(v):
    return math.floor(num(v))


PLAYER = ('playerref', 'player')


def eq(a, b):
    if a in PLAYER and not isinstance(b, (str, int, float)) or b in PLAYER and not isinstance(a, (str, int, float)):
        return 1 if a == b else 0                      # two things of the game
    if isinstance(a, str) or isinstance(b, str):
        if not (isinstance(a, str) and isinstance(b, str)):
            raise GekError('compares a string with a number: %r == %r' % (a, b))
        return 1 if a.lower() == b.lower() else 0
    if a is None or b is None or isinstance(a, (Arr,)) or isinstance(b, (Arr,)):
        return 1 if a is b else 0
    return 1 if a == b else 0


def add(a, b):
    if isinstance(a, str) or isinstance(b, str):
        if not (isinstance(a, str) and isinstance(b, str)):
            raise GekError('adds a string and a number (needs $): %r + %r' % (a, b))
        return a + b
    return num(a) + num(b)


def div(a, b):
    b = num(b)
    if b == 0:
        raise GekError('division by zero')
    return num(a) / b


def truth(v):
    if isinstance(v, str):
        return bool(v)
    return bool(v)


def index(a, k):
    if isinstance(a, Arr):
        return a.get(k)
    if isinstance(a, str):
        i = int(num(k))
        if i < 0:
            i += len(a)
        return a[i] if 0 <= i < len(a) else ''
    raise GekError('[ ] on %r' % (a,))


def cut(a, lo, hi):
    """s[lo:hi]: both ends belong to it, -1 is the last letter"""
    if not isinstance(a, str):
        raise GekError('slice of something that is no string')
    lo, hi = int(num(lo)), int(num(hi))
    if lo < 0:
        lo += len(a)
    if hi < 0:
        hi += len(a)
    return a[lo:hi + 1] if hi >= lo else ''


FMT = re.compile(r'%(%|q|r|z|n|i|k|c|B|([-+0 #]*\d*(?:\.\d+)?)([gfexd]))', re.I)
KEYS = {k: n for r, a in ((2, '1234567890'), (16, 'QWERTYUIOP'), (30, 'ASDFGHJKL'), (44, 'ZXCVBNM')) for k, n in enumerate(a, r)}


def fmt(f, args):
    """what xNVSE makes of a format (GameAPI.cpp, ExtractFormattedString). First the texts are put in, a string (%z) as it is. Then, only
    when the format has a number or a %% of its own, the whole goes through printf: every %% becomes one %, and a single % that came in
    with a string is read as a format of its own: "50% Buffout" in "%z x%g" is a fault.
    A name (%n) gets its % signs doubled in place first (ConvertLiteralPercents), and that is a fault with any % in it: the text is moved
    on without the 0 at its end, so the search for the next % runs on into what the stack held before. A % there makes the next move
    -28 bytes long, and the main thread writes over its own stack until it dies (seen in the game's memory, 2026-12-25)"""
    args = list(args)
    out = []
    nums = {}                                   # where a number of the format stands -> how it is written, its letters in the format
    size = pos = again = 0
    for m in list(FMT.finditer(f)) + [None]:
        t = f[pos:m.start() if m else len(f)]
        if '%' in t:
            raise GekError('format %r' % f[:80])
        out.append(t)
        size += len(t)
        if not m:
            break
        pos = m.end()
        c = m.group(1).lower()
        if c == '%':
            t, again = '%%', 1
        elif c == 'q':
            t = '"'
        elif c == 'r':
            t = '\n'
        elif c == 'z':
            t = args.pop(0)
            if not isinstance(t, str):
                raise GekError('%%z got %r in %r' % (t, f[:80]))
        elif c == 'n':
            t = str(args.pop(0)) or '<no name>'
            if '%' in t:
                raise GekError('a name with a %% by "%%n" can take the game down: %r in %r' % (t, f[:80]))
        elif c == 'i':
            v = args.pop(0)
            t = '%08X' % v.fid if hasattr(v, 'fid') else str(v)
        elif c == 'k':
            v = int(num(args.pop(0)))
            t = KEYS.get(v, 'key %d' % v)
        elif m.group(3):
            v = num(args.pop(0))
            t, again = m.group(0), 1
            nums[size] = ('%' + m.group(2) + m.group(3)) % (int(v) if m.group(3) in 'xd' else v), len(t)
        else:
            raise GekError('format %r' % m.group(0))
        out.append(t)
        size += len(t)
    if args:
        raise GekError('%d arguments too many for %r' % (len(args), f[:80]))
    s = ''.join(out)
    if not again:
        return s
    out, i = [], 0
    while True:
        j = s.find('%', i)
        out.append(s[i:] if j < 0 else s[i:j])
        if j < 0:
            return ''.join(out)
        if j in nums:
            t, n = nums[j]
        elif s[j:j + 2] == '%%' and j + 1 not in nums:
            t, n = '%', 2
        else:
            raise GekError('the %% of a text is read as a format: %r in %r (%r)' % (s[j:j + 6], s[max(j - 30, 0):j + 20], f[:80]))
        out.append(t)
        i = j + n


# ------------------------------------------------------------------------------------------------ language
TOK = re.compile(r'''\s*(?:
    (?P<str>"[^"]*")|
    (?P<num>0x[0-9a-f]+|\d+\.?\d*|\.\d+)|
    (?P<id>[a-z_]\w*(?:\.[a-z_]\w*)?)|
    (?P<op>:=|\+=|-=|\*=|/=|==|!=|<=|>=|<-|&&|\|\||::|[-+*/%^!()\[\],:<>=$\#&|{}])
)''', re.X | re.I)

TYPES = {'int': 'i', 'short': 'i', 'long': 'i', 'float': 'f', 'ref': 'r', 'reference': 'r', 'string_var': 's', 'array_var': 'a'}
# commands that take a format string and any number of values, or a list
VARARGS = {'sv_construct', 'injectuicomponent', 'printc', 'writestringtofile', 'messageex', 'setuistring', 'ar_list', 'debugprint'}
# commands with a bare word among their arguments, and where it stands
WORDS = {'m_getpos': 0, 'm_getav': 0, 'm_getbaseav': 0, 'm_getitemcount': 0, 'm_getrefsincell': 6}


def strip(line):
    q = False
    for i, ch in enumerate(line):
        if ch == '"':
            q = not q
        elif ch == ';' and not q:
            return line[:i]
    if q:
        raise GekError('open string')
    return line


def tokens(line):
    pos, out = 0, []
    line = line.rstrip()
    while pos < len(line):
        m = TOK.match(line, pos)
        if not m or m.end() == pos:
            raise GekError('cannot read %r' % line[pos:pos + 30])
        pos = m.end()
        for k in ('str', 'num', 'id', 'op'):
            if m.group(k) is not None:
                out.append((k, m.group(k)))
    return out


BIN = [({'||': 'or'}, ), ({'&&': 'and'}, ), ({'==': 'eq', '!=': 'ne'}, ), ({'<': '<', '>': '>', '<=': '<=', '>=': '>='}, ),
       ({'+': '+', '-': '-'}, ), ({'*': '*', '/': '/', '%': '%'}, )]


def takes_element(command):
    """does the command read `f aList[i]`? xNVSE's own (it parses their arguments), not one with the game's plain parser
    (NotifyQNew.gek, `GetFormIDString aQ[i]`, first run in the game 2026-12-25)"""
    return command.startswith('ar_') or command in ('typeof', 'tonumber', 'tostring')


class Compiler:
    def __init__(self, name, text, commands):
        self.name = name
        self.cmd = commands                  # lower name -> (least, most arguments)
        self.vars = {}
        self.params = []
        self.src = text

    # ---- expressions: every parser returns Python source
    def peek(self, k=0):
        return self.t[self.p + k] if self.p + k < len(self.t) else (None, None)

    def next(self):
        self.p += 1
        return self.t[self.p - 1]

    def want(self, op):
        k, v = self.next() if self.p < len(self.t) else (None, None)
        if v != op:
            raise GekError('%r expected, got %r' % (op, v))

    def expr(self, level=0):
        if level == len(BIN):
            return self.unary()
        ops = BIN[level][0]
        a = self.expr(level + 1)
        while self.peek()[0] == 'op' and self.peek()[1] in ops:
            o = self.next()[1]
            b = self.expr(level + 1)
            if o == '||':
                a = '(1 if truth(%s) or truth(%s) else 0)' % (a, b)
            elif o == '&&':
                a = '(1 if truth(%s) and truth(%s) else 0)' % (a, b)
            elif o == '==':
                a = 'eq(%s, %s)' % (a, b)
            elif o == '!=':
                a = '(1 - eq(%s, %s))' % (a, b)
            elif o == '+':
                a = 'add(%s, %s)' % (a, b)
            elif o == '/':
                a = 'div(%s, %s)' % (a, b)
            elif o in '-*%':
                a = '(num(%s) %s num(%s))' % (a, o, b)
            else:
                a = '(1 if num(%s) %s num(%s) else 0)' % (a, o, b)
        return a

    def unary(self):
        k, v = self.peek()
        if k == 'op' and v in '-!$':
            self.next()
            a = self.unary()
            return {'-': '(-num(%s))', '!': '(0 if truth(%s) else 1)', '$': 'g(%s)'}[v] % a
        return self.primary()

    def primary(self):
        k, v = self.next()
        if k == 'str':
            a = repr(v[1:-1])
        elif k == 'num':
            a = repr(int(v, 16) if v.lower().startswith('0x') else (float(v) if '.' in v else int(v)))
        elif k == 'op' and v == '(':
            a = '(' + self.expr() + ')'
            self.want(')')
        elif k == 'id':
            a = self.name_(v)
        else:
            raise GekError('value expected, got %r' % (v,))
        while self.peek() == ('op', '['):
            self.next()
            i = self.expr()
            if self.peek() == ('op', ':'):
                self.next()
                j = self.expr()
                a = 'cut(%s, %s, %s)' % (a, i, j)
            else:
                a = 'index(%s, %s)' % (a, i)
            self.want(']')
        return a

    def starts(self):
        k, v = self.peek()
        return k in ('str', 'num', 'id') or (k == 'op' and v in '($')

    def name_(self, v):
        l = v.lower()
        if l in self.vars:
            return 'v_' + l
        if l == 'eval':
            return self.expr()
        if l == 'testexpr':
            return 'H.testexpr(lambda: %s)' % self.expr()
        if l == 'call':
            f = self.primary()
            args = []
            while self.starts():
                args.append(self.arg())
            if len(args) > 10:
                raise GekError('a Call takes 10 arguments at most')
            return 'H.call(%s, [%s])' % (f, ', '.join(args))
        if '.' in l:
            who, l2 = l.split('.', 1)
            c = 'm_' + l2
            if c not in self.cmd:
                raise GekError('unknown command %s' % v)
            return self.command(c, 'who=%s' % ('v_' + who if who in self.vars else repr(who)))
        if l in self.cmd:
            return self.command(l)
        if l in PLAYER:
            return repr(l)
        raise GekError('unknown name %s' % v)

    def arg(self):
        """one argument of a command: a value, not an expression (`f a - 1` is f(a) - 1)"""
        if self.peek() == ('op', '$'):
            self.next()
            return 'g(%s)' % self.primary()
        return self.primary()

    def command(self, l, extra=''):
        lo, hi = self.cmd[l]
        args = []
        if self.peek() == ('op', ',') and l == 'ar_list':
            self.next()
        if l == 'm_getworldmapposmults':             # two variables in brackets that it writes to
            out = []
            for _ in range(2):
                self.want('(')
                n = self.next()[1].lower()
                if self.vars.get(n) != 'f':
                    raise GekError('%s must be a float variable' % n)
                self.want(')')
                out.append('v_' + n)
            return '%s, %s = H.%s(%s, %s, %s)' % (out[0], out[1], l, out[0], out[1], extra)
        while len(args) < hi and self.starts():
            if l in WORDS and len(args) == WORDS[l] and self.peek()[0] == 'id':
                args.append(repr(self.next()[1].lower()))          # an axis, an actor value, a form of the game by its name
            elif l == 'ar_list':
                args.append(self.expr())
            else:
                k, v = self.peek()
                if k == 'id' and args and v.lower() in ('to',):
                    break
                if k == 'id' and self.peek(1) == ('op', '[') and not takes_element(l):
                    raise GekError('%s: %s[...] as its argument is "Could not parse this line" in the game - put the '
                                   'element into a variable first' % (l, v))
                a = self.arg()
                args.append(a)
            if self.peek() == ('op', ','):
                self.next()
        if len(args) < lo:
            raise GekError('%s needs %d arguments, got %d' % (l, lo, len(args)))
        if extra:
            args.append(extra)
        return 'H.%s(%s)' % (l, ', '.join(args))

    # ---- statements
    def assign(self, op):
        """target op value; the target was read up to here"""
        k, v = self.next()
        l = v.lower()
        if l not in self.vars:
            raise GekError('%s is not declared' % v)
        idx = []
        while self.peek() == ('op', '['):
            self.next()
            idx.append(self.expr())
            self.want(']')
        o = self.next()[1]
        val = self.expr()
        if self.p != len(self.t):
            raise GekError('left over: %r' % (self.t[self.p:],))
        cur = 'v_' + l
        for i in idx:
            cur = 'index(%s, %s)' % (cur, i)
        if o == '+=':
            val = 'add(%s, %s)' % (cur, val)
        elif o in ('-=', '*='):
            val = '(num(%s) %s num(%s))' % (cur, o[0], val)
        elif o == '/=':
            val = 'div(%s, %s)' % (cur, val)
        elif o not in (':=', '='):
            raise GekError('assignment expected, got %r' % o)
        if idx:
            base = 'v_' + l
            for i in idx[:-1]:
                base = 'index(%s, %s)' % (base, i)
            return '%s.put(%s, %s)' % (base, idx[-1], val)
        ty = self.vars[l]
        val = {'i': 'cint(%s)', 'f': 'num(%s)', 's': 'text(%s)'}.get(ty, '%s') % val
        return 'v_%s = %s' % (l, val)

    def compile(self):
        out, ind = [], 1
        started = False
        stack, loops = [], []
        lines = self.src.replace('\r', '').split('\n')
        # loops that are open where the compiled script outgrows xNVSE's buffer lose their end (tools/lint/compiled.py)
        self.lost = [x[0] for x in lost(self.src, 0)]
        body = []
        for n, raw in enumerate(lines, 1):
            try:
                if len(raw) > 512:
                    raise GekError('line of %d letters (512 at most)' % len(raw))
                line = strip(raw).strip()
                if not line:
                    continue
                self.t, self.p = tokens(line), 0
                k, v = self.t[0]
                l = v.lower()
                if k == 'id' and l in TYPES and len(self.t) > 1:
                    for tk, tv in self.t[1:]:
                        if tk == 'id':
                            self.vars[tv.lower()] = TYPES[l]
                    continue
                if l == 'begin':
                    self.params = [tv.lower() for tk, tv in self.t[2:] if tk == 'id']
                    for q in self.params:
                        if q not in self.vars:
                            raise GekError('parameter %s is not declared above Begin' % q)
                    started = True
                    continue
                if not started:
                    raise GekError('code before Begin')
                if l == 'end' and len(self.t) == 1:
                    break
                body.append((n, ind, self.statement(l, stack)))
                # xNVSE has one stack of running loops for all scripts (Loops.cpp): While / ForEach put theirs on it, Loop and
                # Break go by the one on top, Return takes none off. So a script that leaves a loop with Return leaves
                # it to the script that called, whose Loop then goes on with a loop that is not its own
                if l in ('while', 'foreach'):
                    loops.append('L%d' % n)
                    body[-1] = (n, ind, '%s = H.loop_in(%r, %d)\n%s' % (loops[-1], self.name, n, body[-1][2]))
                elif l in ('break', 'continue') and loops:
                    body[-1] = (n, ind, 'H.loop_at(%s)\n%s' % (loops[-1], l))
                if l in ('if', 'while', 'foreach'):
                    ind += 1
                elif l in ('endif', 'loop'):
                    body.pop()
                    if l == 'loop':
                        body.append((n, ind, 'H.loop_at(%s)' % loops[-1]))
                        body.append((n, ind - 1, 'H.loop_out(%s)' % loops[-1]))
                        if int(loops.pop()[1:]) in self.lost:
                            body.append((n, ind - 1, 'raise FromTop()'))
                    ind -= 1
                elif l in ('else', 'elseif'):
                    n_, _, code = body.pop()
                    body.append((n_, ind - 1, code))
            except GekError as e:
                raise GekError('%s line %d: %s' % (self.name, n, e)) from None
        if stack:
            raise GekError('%s: %r not closed' % (self.name, stack[-1]))
        init = {'i': '0', 'f': '0', 's': "''", 'a': 'None', 'r': 'None'}
        src = ['def fn(H, args):']
        src.append('    H.argcheck(%r, args, %d)' % (self.name, len(self.params)))
        for q, ty in self.vars.items():
            if q not in self.params:
                src.append('    v_%s = %s' % (q, init[ty]))
        for i, q in enumerate(self.params):
            conv = {'i': 'cint(args[%d])', 'f': 'num(args[%d])', 's': 'text(args[%d])'}.get(self.vars[q], 'args[%d]') % i
            src.append('    v_%s = %s' % (q, conv))
        src.append('    ret = None')
        self.map = {}
        if self.lost:
            src += ['    for top in range(1000):', '     try:']
            body = [(n, i + 1, code) for n, i, code in body] + [(0, 2, 'return ret')]
        for n, i, code in body:
            for part in code.split('\n'):
                src.append('    ' * i + part)
                self.map[len(src)] = n
        # blocks without a statement get a pass
        fixed = []
        self.map2 = {}
        for j, s in enumerate(src):
            fixed.append(s)
            self.map2[len(fixed)] = self.map.get(j + 1)
            if s.rstrip().endswith(':'):
                a = len(s) - len(s.lstrip())
                nx = src[j + 1] if j + 1 < len(src) else ''
                if len(nx) - len(nx.lstrip()) <= a or not nx.strip():
                    fixed.append(' ' * (a + 4) + 'pass')
                    self.map2[len(fixed)] = self.map.get(j + 1)
        if self.lost:
            fixed += ['     except FromTop:', '      pass', "    raise GekError('%s never ends: a loop without an end' % fn.gek.name)"]
        fixed.append('    return ret')
        env = dict(FromTop=FromTop, cint=cint, num=num, eq=eq, add=add, div=div, truth=truth, index=index, cut=cut, g=g, GekError=GekError, text=text, each=each)
        self.py = '\n'.join(fixed)
        exec(compile(self.py, '<%s>' % self.name, 'exec'), env)
        fn = env['fn']
        fn.gek = self
        return fn

    def statement(self, l, stack):
        k, v = self.t[0]
        if l in ('let', 'set'):
            self.p = 1
            if l == 'set':
                # set x to y
                name = self.next()[1].lower()
                if self.next()[1].lower() != 'to':
                    raise GekError('set x to y')
                e = self.expr()
                self.done()
                return 'v_%s = %s' % (name, {'i': 'cint(%s)', 'f': 'num(%s)'}.get(self.vars[name], '%s') % e)
            return self.assign(None)
        if k == 'id' and l in self.vars and self.peek(1)[0] == 'op' and (self.peek(1)[1] in ('=', ':=', '+=', '-=', '*=', '/=', '[')):
            return self.assign(None)
        self.p = 1
        if l in ('if', 'elseif', 'while'):
            e = self.expr()
            self.done()
            if l == 'elseif':
                if not stack or stack[-1] != 'if':
                    raise GekError('ElseIf without If')
                return 'elif truth(%s):' % e
            stack.append(l)
            return '%s truth(%s):' % (l, e)
        if l == 'else':
            self.done()
            if not stack or stack[-1] != 'if':
                raise GekError('Else without If')
            return 'else:'
        if l == 'foreach':
            name = self.next()[1].lower()
            self.want('<-')
            e = self.expr()
            self.done()
            stack.append(l)
            return 'for v_%s in each(%s):' % (name, e)
        if l in ('endif', 'loop'):
            self.done()
            if not stack or (stack[-1] == 'if') != (l == 'endif'):
                raise GekError('%s without its start' % l)
            stack.pop()
            return 'pass'
        if l == 'break':
            return 'break'
        if l == 'continue':
            return 'continue'
        if l == 'return':
            self.done()
            return 'return ret'
        if l == 'setfunctionvalue':
            e = self.expr()
            self.done()
            return 'ret = %s' % e
        if l == 'sv_destruct':
            names = [tv for tk, tv in self.t[1:] if tk == 'id']
            if len(names) > 9:
                raise GekError('Sv_Destruct takes 9 names at most')
            return 'pass'
        self.p = 0
        e = self.expr()
        self.done()
        return e

    def done(self):
        if self.p != len(self.t):
            raise GekError('left over: %s' % ' '.join(str(x[1]) for x in self.t[self.p:]))


def text(v):
    if v is None:
        return ''
    if not isinstance(v, str):
        raise GekError('a string is needed, got %r' % (v,))
    return v


def each(a):
    if a is None:
        return []
    if not isinstance(a, Arr):
        raise GekError('ForEach over %r' % (a,))
    return [Arr('stringmap', {'key': k, 'value': v}) for k, v in a.items()]
