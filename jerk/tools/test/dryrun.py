#!/usr/bin/env python3
"""Runs the J.E.R.K. scripts outside the game: a small reader for the part of the script language they use, and a stand-in
player (weapon, animations, view, menus, saves). It checks the flow of the states, not the engine: whether a command does in
the game what it does here is only known after a test in the game.

  python3 dryrun.py            all scenes, one line each, then all of them again with the other shader situations
  python3 dryrun.py NAME       only the scenes with NAME in their name, VegasShaders
  python3 dryrun.py NAME 'no shaders'   the same in another shader situation"""
import json, os, random, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..')); import sounds; MOD = os.path.join(HERE, '..', '..'); UDF = os.path.join(MOD, 'NVSE', 'user_defined_functions')
TOK = re.compile(r'\s*("(?:[^"]*)"|\d+\.?\d*|:=|\+=|-=|&&|\|\||==|!=|<=|>=|[-+*/<>!().,:\[\]]|\$|\w+)')
# command -> how many arguments it may take
CMD = {k.lower(): (k, n) for k, n in dict(
    AuxVarGetFlt=2, AuxVarSetFlt=3, AuxVarGetRef=2, AuxVarSetRef=3, AuxVarSetFromArr=2, AuxVarErase=1, AuxVarSize=1, CompileScript=1, IsFormValid=1,
    GetTimePlayed=1, GetGlobalTimeMultiplier=0, IsKeyPressed=1, IsControlPressed=1, GetPCUsingIronSights=0, TogglePipBoyLight=1, PlaySound=1, Rand=2,
    GetINIString=2, Sv_Length=1, ToNumber=1, Sv_Destruct=9, Sv_Construct=9, SetFunctionValue=1, PrintC=1, NVRGetSetting=2, NVRSetSetting=3,
    WriteStringToFile=9, IsComponentLoaded=1, InjectUIComponent=2, SetUIFloat=2, SetUIString=2, SetGameMainLoopCallback=4, FileExists=1,
    TempCloneForm=2, SetIdleAnimPath=2, Ar_List=20, Ar_Cat=2, Floor=1, Ceil=1, Abs=1, MenuMode=1, IsPC1stPerson=0, GetEquippedObject=1, IsPowerArmor=1,
    GetSitting=0, IsPlayerSwimming=0, GetDead=0, GetIsRagdolled=0, IsInKillCam=0, GetPipBoyMode=0, ModelHasBlock=2, InsertNode=3, AttachModel=3,
    RefreshAnimData=0, ForcePlayIdle=2, ForceStopIdle=1, IsIdlePlaying=0, IsIdlePlayingEx=1, IsWeaponOut=0, SetWeaponOut=1, GetAnimAction=0,
    SetNifBlockRotation=6, SetNifBlockFlag=4, SetMaterialPropertyValue=3, GetPluginVersion=1, SetSoundSourceFile=2, SetSoundTraitNumeric=3, StopSound=1,
    ReadStringFromFile=3, SetINIString=3, Sv_Find=2, Sv_GetChar=2, AuxVarSetStr=3, MessageEx=1).items()}
OPS = [('||',), ('&&',), ('==', '!=', '<', '>', '<=', '>='), ('+', '-'), ('*', '/')]
FORMS = {'uiitemgenericup', 'loosetalklhcasualh060', 'ar_null'}


FILES = {os.path.relpath(os.path.join(d, f), MOD).replace('/', '\\').lower() for d, _, fs in os.walk(os.path.join(MOD, 'meshes')) for f in fs}


# the shader situations: plugin version (-1 = not there), its commands, its settings; what is not in the list reads as 0
MAIN = {'Shaders.Flashlight.Main Distance': 1000, 'Shaders.Flashlight.Main Dimmer': 4.0}
ON, OFF = {'Shaders.Flashlight.Status Enabled': 1}, {'Shaders.Flashlight.Status Enabled': 0}
SHADERS = {'VegasShaders': (441, True, {**MAIN, **ON, 'Shaders.Flashlight.Interiors Distance': -1, 'Shaders.Flashlight.Interiors Dimmer': -1}), 'NVR, flashlight on': (441, True, {**MAIN, **ON}),
           'NVR, flashlight off': (441, True, {**MAIN, **OFF}), 'no such settings': (3, True, {}), 'plugin without commands': (3, False, {}), 'no shaders': (-1, False, {})}
WEAKER = ('VegasShaders', 'NVR, flashlight on')
SHADER = 'VegasShaders'


assert all(os.path.exists(os.path.join(MOD, 'sound', *f.split('\\'))) for q in sounds.GROUPS for f, _ in q[2]) and len(os.listdir(os.path.join(MOD, 'sound', 'fx', 'jerk'))) == sounds.FIRST[-1]
KIND = {f.lower(): q[0] for q in sounds.GROUPS for f, _ in q[2]}          # the sound files -> their group


SHIPPED = open(os.path.join(MOD, 'config', 'JERK', 'JERK.ini')).read()
PAGE = json.load(open(os.path.join(MOD, 'MCM', 'JERK.json')))['submenus']['0']['options']


def profile(text):
    """an ini as Windows reads it: the first of two equal names counts"""
    out, sec = {}, ''
    for q in text.replace('\r', '').split('\n'):
        q = q.strip()
        if q[:1] == '[': sec = q[1:q.index(']')]
        elif q[:1] != ';' and '=' in q: k, v = q.split('=', 1); out.setdefault(('%s:%s' % (sec, k.strip())).lower(), v.strip())
    return out


VERSION = '1.0.0'
LOGGED = SHIPPED.replace('\nDebug=0', '\nDebug=1')


LENS = {d: {k: v['length'] * 1000 for k, v in json.load(open(os.path.join(HERE, '..', d.lower() + '_times.json'))).items()} for d in ('Kinetic', 'Squeeze')}


class Ret(Exception): pass


class Script:
    def __init__(self, path):
        self.types, self.params, self.code = {}, [], []; body = False
        for n, raw in enumerate(open(path).read().split('\n'), 1):
            q = re.sub(r'"[^"]*"', lambda m: m.group().replace(';', '\1'), raw).split(';')[0].strip()
            if not q: continue
            m = re.match(r'(Int|Float|Ref|String_Var|Array_Var)\s+(\w+)$', q, re.I)
            if m: self.types[m.group(2).lower()] = m.group(1).lower(); continue
            m = re.match(r'Begin Function \{(.*)\}', q)
            if m: self.params = [x.strip().lower() for x in m.group(1).split(',') if x.strip()]; body = True; continue
            if q == 'End': break
            if body: self.code.append((n, TOK.findall(q)))
        self.nvr = any(x.lower().startswith('nvr') for _, t in self.code for x in t)
        self.words = {x for _, t in self.code for x in t}
        self.path = path; self.tree, k = self.block(0, ())
        assert k == len(self.code), path

    def block(self, k, stop):
        out = []
        while k < len(self.code):
            n, t = self.code[k]; w = t[0].lower()
            if w in stop: return out, k
            if w == 'if':
                arms = []; cond = t[1:]
                while True:
                    b, k = self.block(k + 1, ('elseif', 'else', 'endif')); arms.append((n, cond, b)); n, t = self.code[k]
                    if t[0].lower() == 'endif': break
                    cond = t[1:] if t[0].lower() == 'elseif' else None
                out.append(('if', arms))
            elif w == 'while': b, k = self.block(k + 1, ('loop',)); out.append(('while', n, t[1:], b))
            else: out.append(('do', n, t))
            k += 1
        return out, k


class Run:
    def __init__(self, g, s, args):
        self.g, self.s, self.v = g, s, {k: ('' if t == 'string_var' else 0) for k, t in s.types.items()}; self.res = None
        assert len(args) == len(s.params), (s.path, args)
        for p, a in zip(s.params, args): self.set(p, a)
        try: self.go(s.tree)
        except Ret: pass

    def set(self, k, x): assert k in self.s.types, (self.s.path, self.n, k); self.v[k] = int(x) if self.s.types[k] == 'int' else x

    def go(self, tree):
        for q in tree:
            if q[0] == 'if':
                for n, cond, b in q[1]:
                    self.n = n
                    if cond is None or self.full(cond): self.go(b); break
            elif q[0] == 'while':
                for i in range(1000):
                    self.n = q[1]
                    if not self.full(q[2]): break
                    self.go(q[3])
                else: raise Exception('endless loop %s:%d' % (self.s.path, q[1]))
            else: self.n = q[1]; self.do(q[2])

    def do(self, t):
        w = t[0].lower()
        if w == 'let':
            x = self.full(t[3:]); k = t[1].lower()
            self.set(k, x if t[2] == ':=' else self.v[k] + x if t[2] == '+=' else self.v[k] - x)
        elif w == 'return': raise Ret
        else: self.full(t)

    def full(self, t):
        self.t = [x for x in t if x.lower() != 'eval']; self.i = 0
        try: x = self.ex(0)
        except Ret: raise
        except Exception as e: raise Exception('%s:%d %s: %r' % (os.path.basename(self.s.path), self.n, ' '.join(t), e)) from e
        assert self.i == len(self.t), ('left over', os.path.basename(self.s.path), self.n, self.t[self.i:]); return x

    def peek(self): return self.t[self.i] if self.i < len(self.t) else None

    def ex(self, lv):
        if lv == len(OPS): return self.prim()
        a = self.ex(lv + 1)
        while self.peek() in OPS[lv]:
            o = self.t[self.i]; self.i += 1; b = self.ex(lv + 1)
            if o in ('==', '!=') and isinstance(a, str) and isinstance(b, str): a, b = a.lower(), b.lower()
            a = {'||': lambda: int(bool(a) or bool(b)), '&&': lambda: int(bool(a) and bool(b)), '==': lambda: int(a == b), '!=': lambda: int(a != b), '<': lambda: int(a < b), '>': lambda: int(a > b),
                 '<=': lambda: int(a <= b), '>=': lambda: int(a >= b), '+': lambda: str(a) + str(b) if isinstance(a, str) or isinstance(b, str) else a + b, '-': lambda: a - b, '*': lambda: a * b, '/': lambda: a / b}[o]()
        return a

    def args(self, n):
        out = []
        while len(out) < n:
            if self.peek() == ',': self.i += 1
            p = self.peek()
            if p is None or not (p[0] in '"(!$' or p[0].isalnum()): break
            save = self.t, self.i; out.append(self.prim())
        return out

    def prim(self):
        p = self.t[self.i]; self.i += 1; w = p.lower()
        if p == '(': x = self.ex(0); assert self.t[self.i] == ')'; self.i += 1; return x
        if p == '!': return int(not self.prim())
        if p == '$': return str(self.prim())
        if p[0] == '"': return p[1:-1]
        if p[0].isdigit(): return float(p) if '.' in p else int(p)
        if w == 'playerref':
            if self.peek() != '.': return 'player'
            self.i += 1; p = self.t[self.i]; self.i += 1; w = p.lower()
        if w == 'call':
            s = self.prim(); a = self.args(10); t, i = self.t, self.i; r = Run(self.g, s, a); self.t, self.i = t, i
            return r.res if r.res is not None else 0
        if w in self.v:
            if self.peek() != '[': return self.v[w]
            q = self.v[w]; self.i += 1; a = self.ex(0); assert self.t[self.i] == ':'; self.i += 1                       # a slice, both ends count
            if self.peek() == '-': assert self.t[self.i + 1] == '1'; self.i += 2; b = len(q) - 1
            else: b = self.ex(0)
            assert self.t[self.i] == ']' and 0 <= a < len(q) and a <= b < len(q), (a, b, len(q)); self.i += 1; return q[a:b + 1]
        if w in FORMS: return w
        name, n = CMD[w]; a = self.args(n)
        if name == 'SetFunctionValue': assert self.res is None; self.res = a[0]; return 0
        return self.g.cmd(name, a)


class Game:
    """the stand-in: time in ms; the weapon needs `holster` ms to go away and `equip` ms to come out"""

    def __init__(self, ini=(), weapon=True, charge=50.0, holster=600, equip=500, shader=None, without=()):
        self.text = None                      # the ini as a file, where a scene changes it (else `ini`, the values that are not the scripts' own)
        if isinstance(ini, str): self.text, ini = ini, ()
        self.without = without                # commands of a plugin that is not installed
        self.corner = []; self.version, self.commands, q = SHADERS[shader or SHADER]; self.nvr = dict(q); self.writes, self.failed, self.console = [], [], []
        self.ini = {'Debug:Debug': '1', **dict(ini)}; self.cache, self.temp, self.saved, self.calls = {}, {}, {}, []
        self.t = 0.0; self.out = self.want = weapon; self.move = None; self.hol, self.equ = holster, equip; self.refuse = False
        self.gun = 'gun'; self.first = 1; self.menu = 0; self.sit = self.swim = self.dead = self.rag = self.pip = 0; self.act = -1; self.armor = 0
        self.key = self.attack = self.aim = 0; self.idle = None; self.idle0 = 0; self.path = {}; self.forms = 0; self.noplay = False; self.noattach = False
        self.has = set(); self.hums = {}; self.light = 0; self.log, self.sounds, self.shows = [], [], []; self.cb = {}; self.needle = []; self.turns = []; self.rot = {}; self.lamp = 1; self.dial = None; self.states = []; self.snd = {}
        if charge is not None: self.saved.update({'_JERKCharge': [charge], '_JERKDied': [0], '_JERKOff': [0]})
        self.boot()

    def heard(self, *kinds, after=-1):
        return [s for s in self.sounds if s[0] > after and (not kinds or s[1] in kinds)]

    def script(self, p):
        """0 for a file with a command that does not exist: the game compiles a file as a whole or not at all"""
        if p not in self.cache: self.cache[p] = Script(os.path.join(UDF, p.replace('\\', '/')))
        if self.cache[p].nvr and not self.commands: self.failed.append(p); return 0
        if any(x in self.cache[p].words for x in self.without): self.failed.append(p); return 0
        return self.cache[p]

    def boot(self): self.cb = {}; Run(self, self.script('JERK\\Boot.gek'), [])

    def store(self, n): return self.temp if n[0] == '*' else self.saved

    def get(self, n): return self.store(n).get(n, [0])[0]

    def action(self): return self.move[0] if self.move else self.act

    def cmd(self, c, a):
        if c in ('AuxVarGetFlt', 'AuxVarGetRef'):
            q = self.store(a[0]).get(a[0], []); i = int(a[1]) if len(a) > 1 else 0; return q[i] if i < len(q) else 0
        if c in ('AuxVarSetFlt', 'AuxVarSetRef'):
            assert c == 'AuxVarSetRef' or not isinstance(a[1], str), a
            q = self.store(a[0]).setdefault(a[0], []); i = int(a[2]) if len(a) > 2 else 0
            if i < 0 or i >= len(q): q.append(a[1])
            else: q[i] = a[1]
            if a[0] == '*JERKAn' and (not self.states or self.states[-1] != a[1]): self.states.append(int(a[1]))
            return 0
        if c == 'AuxVarSetFromArr': self.store(a[0])[a[0]] = list(a[1]); return len(a[1])
        if c == 'AuxVarErase': self.store(a[0]).pop(a[0], None); return 0
        if c == 'AuxVarSize': return len(self.store(a[0]).get(a[0], []))
        if c == 'CompileScript': return self.script(a[0])
        if c == 'IsFormValid': return int(bool(a[0]))
        if c == 'GetTimePlayed': return self.t
        if c == 'GetGlobalTimeMultiplier': return 1.0
        if c == 'IsKeyPressed': self.asked = a[0]; return self.key
        if c == 'IsControlPressed': return {4: self.attack, 6: self.aim}[a[0]]
        if c == 'TogglePipBoyLight':
            if a: self.light = a[0]; self.tog = getattr(self, 'tog', 0) + 1
            return self.light
        if c == 'StopSound': assert a[0] in self.snd; self.hums.pop(a[0], None); return 0
        if c == 'PlaySound':
            q = self.snd[a[0]]
            if KIND[q[0]] in sounds.SWELL: self.hums[a[0]] = self.t + 1000 * len(sounds.load(q[0])) / sounds.RATE / (1 + q[2] * (0.01 if q[2] > 0 else 0.005))
            self.sounds.append((self.t, KIND[q[0]], q[0], q[1], q[2])); return 0
        if c == 'SetSoundSourceFile': assert a[1].lower() in KIND, a; self.snd[a[0]] = [a[1].lower(), 0, 0]; return 0
        if c == 'SetSoundTraitNumeric': assert a[1] in (2, 3) and (a[1] == 2 or a[2] >= 0); self.snd[a[0]][{3: 1, 2: 2}[a[1]]] = int(a[2]); return 0
        if c == 'Rand': return random.uniform(a[0], a[1])
        if c == 'GetINIString': assert a[1] == 'JERK/JERK'; return self.ini.get(a[0], '') if self.text is None else profile(self.text).get(a[0].lower(), '')
        if c == 'ReadStringFromFile': assert a == ['Data/Config/JERK/JERK.ini']; return self.text or ''
        if c == 'SetINIString':
            assert a[2] == 'JERK/JERK'; self.fallback = getattr(self, 'fallback', 0) + 1; k, v = a[0].split(':'); self.text = '[%s]\n%s=%s\n' % (k, v, a[1]) + (self.text or ''); return 0
        if c == 'Sv_Find': return a[1].lower().find(a[0].lower())
        if c == 'Sv_GetChar': return ord(a[0][int(a[1])])
        if c == 'AuxVarSetStr': assert isinstance(a[1], str) and a[1] and a[2] == 0, a; self.store(a[0])[a[0]] = [a[1]]; return 0
        if c == 'MessageEx': self.corner.append((self.t, a[0])); assert not self.menu; return 0
        if c == 'ToNumber': return float(a[0])
        if c == 'Sv_Length': return len(a[0])
        if c == 'GetPluginVersion': return self.version if a[0].lower() == 'newvegasreloaded' else -1
        if c == 'NVRGetSetting': return self.nvr.get('%s %s' % (a[0], a[1]), 0)
        if c == 'NVRSetSetting': k = '%s %s' % (a[0], a[1]); assert k in MAIN, k; self.nvr[k] = a[2]; self.writes.append((self.t, k.split()[1], a[2])); return 0
        if c == 'PrintC': self.console.append(a[0]); return 0
        if c == 'WriteStringToFile' and a[0].endswith('.ini'): assert a[:3] == ['Data/Config/JERK/JERK.ini', 0, '%z']; self.text = a[3]; return 0
        if c == 'WriteStringToFile': assert a[0] == 'Data/Config/JERK/JERK.log'; self.log.append((round(self.t), re.sub(r'%[.\d]*[a-z]', '%s', a[2].replace('%%', '')) % tuple(a[3:]))); return 0
        if c == 'SetUIFloat':
            if a[0].endswith('/visible') and a[1] == 1: self.shows.append(self.t)
            return 0
        if c == 'Sv_Construct': q = a[0].replace('%r', '\n'); return q % tuple(a[1:]) if len(a) > 1 else q
        if c == 'SetGameMainLoopCallback': self.cb[a[3]] = a[0]; return 0
        if c == 'FileExists': return int(a[0].lower() in FILES)
        if c == 'TempCloneForm': self.forms += 1; return ('snd%d' if a[0] == 'uiitemgenericup' else 'idle%d') % self.forms
        if c == 'SetIdleAnimPath': assert 'meshes\\' + a[1].lower() in FILES, a; self.path[a[0]] = a[1].split('\\')[-1][:-3]; self.dev = a[1].split('\\')[-2]; self.lens = LENS[self.dev]; return 0
        if c == 'Ar_List': return list(a)
        if c == 'Ar_Cat': a[0].extend(a[1]); return 0
        if c == 'Ceil': return -int(-a[0] // 1)
        if c == 'Floor': return int(a[0] // 1)
        if c == 'Abs': return abs(a[0])
        if c == 'MenuMode': return int(self.menu == a[0])
        if c == 'IsPC1stPerson': return self.first
        if c == 'GetEquippedObject': return self.gun if a[0] == 5 else 'armor'
        if c == 'IsPowerArmor': return self.armor
        if c in ('GetSitting', 'IsPlayerSwimming', 'GetDead', 'GetIsRagdolled', 'GetPipBoyMode'): return dict(GetSitting=self.sit, IsPlayerSwimming=self.swim, GetDead=self.dead, GetIsRagdolled=self.rag, GetPipBoyMode=self.pip)[c]
        if c == 'ModelHasBlock': return int(a[1].startswith('##JERKNeedle') and 'gen' in self.has or a[1].startswith('##JERKPlug') and 'bat' in self.has or a[1] in self.has)
        if c == 'InsertNode': self.has.add(a[2].split('|')[1]); return 1
        if c == 'AttachModel':
            k = 'bat' if 'battery' in a[2] else 'gen'; assert ('R|' if k == 'gen' else 'L|') in a[2]
            if a[1] == 3 and not self.noattach: self.has.add(k); self.hung = getattr(self, 'hung', set()) | {a[2]}
            if a[1] == 2 and a[2] in getattr(self, 'hung', set()): self.has.discard(k); self.hung.discard(a[2])
            return 1
        if c == 'ForcePlayIdle':
            if not self.noplay: self.idle, self.idle0 = a[0], self.t; self.calls.append((self.t, self.path[a[0]]))
            return 1
        if c == 'ForceStopIdle': self.idle = None; return 1
        if c == 'IsIdlePlayingEx': return int(self.idle == a[0])
        if c == 'IsIdlePlaying': return int(self.idle is not None)
        if c == 'IsWeaponOut': return int(self.out)
        if c == 'SetWeaponOut': self.want = bool(a[0]); return 0
        if c == 'GetAnimAction': return self.action()
        if c == 'SetNifBlockRotation': assert (a[1], a[2 if a[2] == 0 else 3]) == (0, 0); (self.needle.append((self.t, a[3] or a[2])) if 'Needle' in a[0] else self.turns.append((self.t, a[0][6:-5], a[2]))); self.rot[a[0]] = a[2]; assert 'gen' in self.has or not self.calls; return 0
        if c == 'SetNifBlockFlag': self.lamp = a[2]; return 0
        if c == 'SetMaterialPropertyValue': assert a[2] >= 0; self.dial = a[2]; return 0
        if c in ('GetPCUsingIronSights', 'IsInKillCam', 'RefreshAnimData', 'Sv_Destruct', 'IsComponentLoaded', 'InjectUIComponent', 'SetUIString'): return 0
        raise Exception('no ' + c)

    def look(self, v):
        """a value of the page as MCM Extender's GetValue.gek / GetString.gek read it"""
        if not isinstance(v, dict): return v
        assert v['form'] == 'PlayerREF' and v['auxVar'][0] == '*'; return self.temp[v['auxVar']][v['key']]

    def page(self):
        """the lines of the page, as MenuReset.gek fills them: what is written there and its colour"""
        out = []
        for k in sorted(PAGE, key=int):
            o = PAGE[k]; t = self.look(o['title']); x = ''
            if 'vars' in o:
                x = self.look(o['vars'][0])
                x = {1: lambda: o['strings'][int(x)], 2: lambda: '%g' % x, 2.5: lambda: '%.*f' % (o['scale']['valueDecimal'], x), 3: lambda: 'key %g' % x, 5: lambda: '[x]' if x else '[ ]', 6: lambda: o['textOn'] if x else o['textOff']}[o['type']]()
            out.append((t, x + o.get('suffix', ''), self.look(o.get('decimalcolor'))))
        return out

    def pick(self, k, x):
        """a new value on the page: SetValue.gek puts it into the variable, then the call"""
        assert self.menu == 1013; o = PAGE[str(k)]; q = o['vars'][0]; self.temp[q['auxVar']][q['key']] = x
        Run(self, self.script(o['call']['value'].replace('/', '\\')), [x, 0, 0, int(k), 0])

    def defaults(self):
        for k in sorted(PAGE):
            if 'vars' in PAGE[k]: self.pick(k, PAGE[k]['vars'][0]['default'])

    def humming(self): return [k for k, e in self.hums.items() if e > self.t]

    def frame(self, dt=16.7):
        self.t += dt; was = self.get('*JERKAn')
        if self.menu: Run(self, self.cb[2], []); assert not self.humming(), 'hum in a menu'; return
        if self.idle and self.idle.startswith('idle') and self.t - self.idle0 > self.lens[self.path[self.idle]] + 40: self.idle = None
        if self.move:
            if self.t >= self.move[1]: self.out = self.move[0] == 0; self.move = None
        elif self.want != self.out and not self.sit and not self.swim and not (self.refuse and not self.want): self.move = (int(not self.want), self.t + (self.equ if self.want else self.hol))
        Run(self, self.cb[1], [])
        s = self.get('*JERKAn'); assert s in range(8)
        assert not (s in (0, 7) and {'gen', 'bat'} & self.has), 'a model is left in the hand'
        assert not (was in (2, 3, 4, 5, 6) and s in (0, 7) and self.humming()), 'the hum goes on without the device'
        if 3 <= s <= 6: assert not self.out or self.get('*JERKAn') == 7, 'weapon and device together'

    def run(self, ms):
        end = self.t + ms
        while self.t < end: self.frame(random.uniform(8, 24))

    def reload(self, keep):
        """a load in the same game session: saved variables from the save, the temporary ones live on, the model is new"""
        self.saved = {k: list(v) for k, v in keep[0].items()}; self.out = self.want = keep[1]; self.move = None; self.idle = None; self.menu = 0; self.key = 0; self.boot(); assert not self.humming(), 'hum after a load'

    def save(self): return {k: list(v) for k, v in self.saved.items()}, self.out

    def clean(self, weapon):
        assert self.get('*JERKAn') == 0 and not {'gen', 'bat'} & self.has and self.idle is None and self.out == weapon and self.want == weapon and self.saved.get('_JERKWpn', [0])[0] == 0, \
            (self.get('*JERKAn'), self.has, self.idle, self.out, self.want, self.log)


def scenes():
    def hold():
        g = Game(charge=10.0, ini={'Debug:Readout': '1'}); g.run(200); g.key = 1; g.run(600 + 1220 + 5500 + 60); c = g.get('_JERKCharge'); assert 40 < c < 47, c
        assert not g.shows and {s[1] for s in g.sounds} == {'k_draw', 'heavy', 'light', 'hum', 'hum_low'} - (set() if g.heard('hum_low') else {'hum_low'}); n = len(g.heard('heavy', 'light')) - 1; g.key = 0; g.run(3000); g.clean(True)
        assert g.states == [0, 1, 2, 3, 4, 5, 6, 7, 0], g.states; a = [x[1] for x in g.needle]; return '10 -> %.1f%% in 5.5 s, needle %.1f..%.1f deg, %d strokes' % (g.get('_JERKCharge'), min(a), max(a), n)
    def long():
        g = Game(charge=0.0); g.saved['_JERKDied'] = [1]; g.key = 1; g.run(40000); assert g.light == 1; s = [c[1] for c in g.calls]; assert len(s) >= 3 and all(x != y for x, y in zip(s, s[1:])); g.key = 0; g.run(3000); g.clean(True); return ' '.join(s) + ', %.0f%%, the light came back' % g.get('_JERKCharge')
    def tap():
        g = Game(); g.key = 1; g.run(60); g.key = 0; g.run(5000); g.clean(True); assert [c[1] for c in g.calls] == ['Draw', 'Look', 'Stow'] and not g.heard('heavy', 'press') and g.get('_JERKCharge') == 50.0; return 'draw, a moment, look, stow, weapon back, charge unchanged'
    def beat():
        o = []
        for d in ('Kinetic', 'Squeeze'):
            for ms, want in ((200, 'Look'), (700, 'Look'), (860, 'Look'), (1000, 'Inspect')):
                g = Game(ini={'Model:Device': d}); g.key = 1
                while not g.calls: g.frame()
                g.run(ms); g.key = 0; g.run(5000); g.clean(True); q = [c[1] for c in g.calls]; assert q == ['Draw', want, 'Stow'] and not g.heard('heavy', 'press') and g.get('_JERKCharge') == 50.0, (d, ms, q)
                o.append('%d %s %.0f' % (ms, want, g.calls[1][0] - g.calls[0][0]))
        g = Game(); g.key = 1
        while not g.calls: g.frame()
        g.run(700); g.key = 0; g.run(300); assert g.get('*JERKAn') == 5; g.key = 1; g.run(300); assert g.get('*JERKAn') == 4; g.key = 0; g.run(5000); g.clean(True)
        return 'let go (ms after the draw starts), clip, its start: ' + ', '.join(o) + '; held again: shakes'
    def holstered():
        g = Game(weapon=False); g.key = 1; g.run(3000); g.key = 0; g.run(4000); g.clean(False); assert 1 not in g.states; return 'stays holstered'
    def again():
        g = Game(); g.key = 1; g.run(3000); g.key = 0; g.run(500); g.key = 1; g.run(1500); assert g.get('*JERKAn') == 4; g.key = 0; g.run(2000); assert g.get('*JERKAn') == 6; g.key = 1; g.run(1800); assert g.get('*JERKAn') == 4; g.key = 0; g.run(4000); g.clean(True); assert g.states.count(1) == 1; return 'back to the shake from inspect and from stow, weapon put away once'
    def stop(what, when, want=True):
        def f():
            g = Game(weapon=want); g.key = 1; g.run(when); what(g); g.frame(); n = len(g.has & {'gen', 'bat'}); assert n == 0; g.run(700); g.attack = g.aim = 0; g.run(300); undo(g); g.run(3500); assert g.get('*JERKAn') == 0, g.states
            g.key = 0; g.run(3000); g.clean(want); return 'models gone in the same frame; ' + (g.log[-2][1] if want else g.log[-1][1])
        return f
    def undo(g): g.first = 1; g.menu = 0; g.sit = g.swim = g.rag = g.pip = 0; g.act = -1
    def at(k, v): return lambda g: setattr(g, k, v)
    def look(what):
        """while the meter is held to be read"""
        def f():
            for d in ('Kinetic', 'Squeeze'):
                for hold, ms in ((3000, 700), (3000, 1500), (60, 0)):
                    g = Game(ini={'Model:Device': d}); g.key = 1; g.run(hold); g.key = 0
                    if ms: g.run(ms)
                    else:
                        while not (g.calls and g.calls[-1][1] == 'Look'): g.frame()
                        g.run(900)
                    assert g.get('*JERKAn') == 5, (d, hold, ms, g.states); what(g); g.frame(); assert not g.has & {'gen', 'bat'} and g.get('*JERKAn') in (0, 7); g.run(700); g.attack = g.aim = 0; g.run(300); undo(g); g.run(3500); g.clean(True)
            return 'both devices, early and late in it, after a shake and a tap: models gone in the same frame, weapon back'
        return f
    def readable():
        o = []
        for d in ('Kinetic', 'Squeeze'):
            for hold in (3000, 60):
                g = Game(ini={'Model:Device': d}); g.key = 1; g.run(hold); g.key = 0
                while not any(c[1] == 'Stow' for c in g.calls): g.frame()
                a = g.calls[-1][0] - g.calls[-2][0]; t = [x for x in g.needle if x[0] > g.calls[-2][0] + 500]; still = max(x[1] for x in t) - min(x[1] for x in t); assert a > 1600 and still < 0.6, (d, hold, a, still); g.run(3000); g.clean(True); o.append('%s %s %.0f ms' % (d, g.calls[-2][1], a))
                g = Game(ini={'Model:Device': d}); g.key = 1; g.run(hold); g.key = 0
                while g.get('*JERKAn') != 5: g.frame()
                g.run(1200); c = g.get('_JERKCharge'); g.key = 1; g.run(60); assert g.get('*JERKAn') == 4; g.run(2500); assert g.get('_JERKCharge') > c + 8; g.key = 0; g.run(5000); g.clean(True)
        return ', '.join(o) + ', the needle still from 0.5 s on; the key again in it: shakes at once'
    def refuse():
        g = Game(); g.refuse = True; g.key = 1; g.run(4000); assert g.get('*JERKAn') == 0 and not g.calls and not g.sounds and len(g.shows) == 1; g.key = 0; g.run(1000); g.clean(True); return 'nothing drawn, the charge shown once'
    def third():
        g = Game(charge=10.0); g.first = 0; g.key = 1; g.run(5600); assert not g.calls and g.out and 40 < g.get('_JERKCharge') < 46 and g.shows; g.key = 0; g.run(500); g.clean(True); return 'charges as before, %.0f%%, number shown' % g.get('_JERKCharge')
    def busy():
        g = Game(); g.act = 9; g.key = 1; g.run(1500); assert g.states == [0]; g.act = -1; g.run(2500); assert g.get('*JERKAn') == 4; g.key = 0; g.run(4000); g.clean(True); return 'waits for the end of a reload'
    def dead():
        g = Game(); g.key = 1; g.run(3000); g.dead = 1; g.key = 0; g.run(500); assert g.get('*JERKAn') == 0 and not g.has & {'gen', 'bat'}; return 'all away'
    def load():
        g = Game(); g.key = 1; g.run(3000); s = g.save(); assert not s[1]; g.reload(s); g.run(3000); g.clean(True)
        g.key = 1; g.run(3000); g.reload(({k: v for k, v in s[0].items() if k != '_JERKWpn'}, True)); g.run(1000); g.clean(True); g.key = 1; g.run(3000); assert g.get('*JERKAn') == 4; g.key = 0; g.run(4000); g.clean(True); return 'weapon out again after loading that save; an older save stays as it was'
    def newgame():
        g = Game(); g.key = 1; g.run(3000); s = g.save(); h = Game(weapon=False); h.reload(s); h.run(3000); h.clean(True); return 'weapon out again also after a restart of the game'
    def noplay():
        g = Game(); g.noplay = True; g.key = 1; g.run(9000); assert g.get('_JERKCharge') > 60 and not g.has & {'gen', 'bat'}; g.key = 0; g.run(3000); g.clean(True); return g.log[-2][1] + '; charges without it'
    def noattach():
        g = Game(); g.noattach = True; g.key = 1; g.run(9000); assert g.get('_JERKCharge') > 60; g.key = 0; g.run(3000); g.clean(True); return 'charges without it'
    def pause():
        g = Game(); g.key = 1; g.run(3000); g.menu = 1013; g.run(4000); assert g.get('*JERKAn') == 4; g.idle0 += 4000; g.menu = 0; g.run(1000); assert g.get('*JERKAn') == 4; g.key = 0; g.run(4000); g.clean(True); return 'stands still and goes on'
    def squeeze():
        g = Game(ini={'Model:Device': 'Squeeze'}, charge=10.0); assert g.dev == 'Squeeze'; g.key = 1; g.run(600 + 1220 + 5500); assert g.get('*JERKAn') == 4; c = g.get('_JERKCharge'); assert 38 < c < 47, c
        g.key = 0; g.run(4000); g.clean(True); a = [x[1] for x in g.needle]; assert max(a) > 20 and min(a) > 0, a; return '10 -> %.1f%% in 5.5 s, %d squeezes, needle %.1f..%.1f deg about y' % (c, len(g.heard('press')), max(a), min(a))
    def gears():
        """the Squeeze's wheels, frame by frame through every way the clips can follow each other: only forwards, after the last press no further than they run
        on by themselves, then still until the device is gone. And the pinion in the clips: it turns with the lever, also inside the engine's blends"""
        import kf, numpy as np
        d = os.path.join(MOD, 'meshes', 'characters', '_male', 'idleanims', 'JERK', 'Squeeze'); raw = {f[:-3]: open(os.path.join(d, f), 'rb').read() for f in os.listdir(d)}
        assert len(raw) == 7 and not [k for k, b in raw.items() if b'##JERKGear' in b or b'##JERKRotor' in b], 'a wheel is in a clip'
        seq = {k: kf.Sequence(b) for k, b in raw.items()}; blend = {k: int(next(x for _, x in q.text_keys if x.startswith('BlendIn'))[8:]) / 30 for k, q in seq.items()}
        def two(k, t):
            P = seq[k].pose(min(t, seq[k].stop)); return [next(v for n, v in P.items() if n.lower() == w)[1] for w in ('##jerkpinion_jerk', '##jerklever_jerk')]
        rest = two('Look', 0.0)[1]; deg = lambda q: (np.degrees(2 * np.arctan2(q[2], q[0])) + 180) % 360 - 180; n = 0; far = 0.0
        ways = [(a, t, b, 0.0) for a in ('Shake1', 'Shake2', 'Shake3') for t in np.arange(0, seq[a].stop, 1 / 30) for b in ('Inspect',)] + [('Draw', t, 'Look', 0.0) for t in np.arange(0.58, 0.91, 1 / 30)] + \
               [('Draw', seq['Draw'].stop, b, 0.0) for b in ('Shake1', 'Shake2', 'Shake3', 'Inspect')] + [(a, seq[a].stop, b, 0.0) for a in ('Shake1', 'Shake2', 'Shake3') for b in ('Shake1', 'Shake2', 'Shake3', 'Inspect') if a != b] + \
               [(a, t, b, 0.0) for a in ('Inspect', 'Look') for t in np.arange(0, seq[a].stop, 0.1) for b in ('Shake1', 'Shake2', 'Shake3')] + [(a, seq[a].stop, 'Stow', 0.0) for a in ('Inspect', 'Look')] + [('Stow', seq['Stow'].stop, 'Draw', 0.0)]
        for a, t, b, _ in ways:
            for runs in (0, 1):                                         # the clip that is left stands still in the blend, or goes on
                for i in range(int(blend[b] * 60) + 1):
                    f = i / 60 / blend[b]; p, q = two(a, t + runs * i / 60), two(b, i / 60); x = [kf._slerp(u, v, min(f, 1.0)) for u, v in zip(p, q)]
                    lever = np.degrees(2 * np.arccos(min(1.0, abs(float(x[1] @ rest))))); off = abs(-deg(x[0]) - lever * 5.275 / 0.286); far = max(far, off); assert off < 20, ('the pinion rolls', a, t, b, i, off); n += 1
        # the real scripts
        most, last, m = 0.0, 0.0, 0
        def go(dt, hold, then=None, tap=False):
            nonlocal most, last, m
            g = Game(ini={'Model:Device': 'Squeeze'}, charge=20.0); g.key = 1; m += 1
            while not g.calls: g.frame(dt)
            g.turns.clear(); end = g.t + hold
            while g.t < end: g.frame(dt)
            g.key = 0; t0 = g.t
            if then: then(g, dt); t0 = g.t
            while g.get('*JERKAn') in (1, 2, 3, 4): g.frame(dt); t0 = g.t       # the draw goes on to its end, with its small press
            while g.get('*JERKAn') not in (0, 7): g.frame(dt)
            t1 = g.t; g.run(3000); g.clean(True)
            for w, way in (('GearA', 1), ('GearB', -1), ('Rotor', 1)):
                q = [(0.0, 0.0)] + [(t, a) for t, k, a in g.turns if k == w]; st = [(b[0], ((b[1] - a[1]) * way + 180) % 360 - 180) for a, b in zip(q, q[1:])]
                assert all(x > 0 for _, x in st), (w, 'backwards', dt, hold); z = [(t, x) for t, x in st if t > t0 + dt]
                assert all(y <= x + 1e-6 for (_, x), (_, y) in zip(z, z[1:])), (w, 'speeds up by itself', dt, hold)
                if z: last = max(last, z[-1][0] - t0); assert z[-1][0] < t0 + 1100 and z[-1][0] < t1 - 600, (w, 'still turns', z[-1], t0, t1)
                if w == 'GearA' and st: most = max(most, sum(x for _, x in z))
                if w == 'Rotor' and st and dt < 17: assert max(x for _, x in st) < 36
        def again(g, dt):
            for ms in (500, 900): 
                for key in (1, 0):
                    g.key = key; e = g.t + ms
                    while g.t < e: g.frame(dt)
        def stowing(g, dt):
            while g.get('*JERKAn') != 6: g.frame(dt)
            g.key = 1; e = g.t + 3000
            while g.t < e: g.frame(dt)
            g.key = 0
        for dt in (6.9, 16.67, 33.3):
            for hold in list(range(60, 1300, 140)) + list(range(1300, 3400, 37)) + [19500, 21000]: go(dt, hold)
            go(dt, 2500, again); go(dt, 2500, stowing)
        return 'pinion with the lever in %d frames of %d blends, %.0f deg off at most; %d rounds: forwards only, after letting go A turns %.0f deg at most and stands after %.2f s' % (n, 2 * len(ways), far, m, most, last / 1000)
    def fallback():
        gone = {f for f in FILES if 'idleanims\\jerk\\squeeze' in f}; assert len(gone) == 7
        FILES.difference_update(gone)
        try: g = Game(ini={'Model:Device': 'Squeeze'}); assert g.dev == 'Kinetic' and sum('Squeeze' in x[1] for x in g.log) == 1; g.key = 1; g.run(3000); assert g.get('*JERKAn') == 4
        finally: FILES.update(gone)
        h = Game(ini={'Model:Device': 'None'}); h.key = 1; h.run(3000); assert not h.calls and h.heard('heavy') and {x[1] for x in h.sounds} == {'heavy', 'hum'}; return 'Squeeze without files: one log line, Kinetic; None: no hands'
    def switch():
        g = Game(); g.key = 1; g.run(3000); assert g.has >= {'gen', 'bat'}; s = g.save(); g.ini = {'Model:Device': 'Squeeze'}; g.reload(s); g.run(3000); g.clean(True); g.key = 1; g.run(3000); assert g.dev == 'Squeeze' and any('squeeze' in x for x in g.hung); return 'the ini changed between two loads: the old model is gone'
    def lamp():
        o = []
        for c in (50, 15, 3, 0):
            g = Game(charge=float(c), ini={'Battery:PumpAdd': '0.1'}, weapon=False); g.saved['_JERKCharge'] = [float(c)]; g.key = 1; g.run(900); q = []
            if c == 0: g.key = 0; g.run(100)
            for i in range(120):
                g.frame(); q.append(g.lamp)
                if g.get('*JERKAn') not in (2, 3, 4, 5, 6): q.pop(); break
            o.append('%d%%: %d changes, dial %.2f' % (c, sum(a != b for a, b in zip(q, q[1:])), g.dial / 0.15))
        return '; '.join(o)
    def shaders():
        o = []
        for k, (ver, com, q) in SHADERS.items():
            for mode in ('1', '2'):
                g = Game(shader=k, charge=40.0, ini={'Flicker:Mode': mode}); w = k in WEAKER; g.light = 1; g.run(1000); low = None
                assert g.get('*JERKShd') == (2 if w else 0 if not com else 1), k
                assert [x[1] for x in g.log[:3]] == ['J.E.R.K. ' + VERSION, 'J.E.R.K.: On', 'loaded, charge 40.0'] and g.log[3][1].startswith('light: ') and ('- it gets weaker' in g.log[3][1]) == w and not any('note:' in x[1] for x in g.log), g.log[:4]
                while g.get('_JERKCharge') > 0 and g.t < 400000: g.run(100)
                g.run(300); empty = g.t; low = g.nvr.get('Shaders.Flashlight.Main Dimmer', 0); tog = g.tog
                assert g.light == 0 and g.get('_JERKDied') == 1 and 180000 < empty < 215000, (k, empty)
                assert tog > 20 if (mode == '1' or not w) else tog <= 2, (k, mode, tog)
                assert g.nvr == q and bool(g.writes) == w, (k, g.nvr)      # out: the own values are back; without a flashlight nothing was ever written
                least = min([x[2] for x in g.writes if x[1] == 'Dimmer'] or [0]); assert not w or least < 0.25 * 4
                g.key = 1; g.run(12000); assert g.light == 1 and g.get('_JERKCharge') > 40; g.key = 0; g.run(4000); g.clean(True)
                a = g.get('_JERKCharge'); s = g.save(); n = len(g.writes); g.saved['_JERKCharge'] = [20.0]; g.run(500); assert (len(g.writes) > n) == w; g.reload(s); assert g.nvr == q and abs(g.get('_JERKCharge') - a) < 1e-6
                assert len(g.failed) == (0 if com or ver < 0 else 4) and len([x for x in g.console if x != '[J.E.R.K.] ' + VERSION]) == (0 if com or ver < 0 else 2), (k, g.failed, g.console)
                if mode == '1': o.append('%s: empty after %.0f s, %d switches, %d settings written, least Dimmer %.2f of 4' % (k, empty / 1000, tog, n, least))
        g = Game(shader='VegasShaders', charge=20.0); g.light = 1; g.run(500); assert g.get('*JERKAct') == 1; s = g.save(); g.nvr['Shaders.Flashlight.Status Enabled'] = 0; g.reload(s); assert g.get('*JERKShd') == 1 and g.nvr['Shaders.Flashlight.Main Dimmer'] == 4.0
        n = len(g.writes); g.run(3000); assert len(g.writes) == n; g.nvr['Shaders.Flashlight.Status Enabled'] = 1; s = g.save(); g.run(500); assert len(g.writes) == n; g.reload(s); g.run(500); assert len(g.writes) > n
        assert {f for f in os.listdir(os.path.join(UDF, 'JERK')) if Script(os.path.join(UDF, 'JERK', f)).nvr} == {'Apply.gek', 'Nvr.gek'}
        return '; '.join(o) + '; switched off or on in the game: from the next load on'
    def timing():
        """every hit on the frame of its place in the clip, over whole rounds"""
        o = []
        for d in ('Kinetic', 'Squeeze'):
            g = Game(ini={'Model:Device': d}, charge=0.0); g.key = 1; g.run(60000); g.key = 0; g.run(4000); g.clean(True); tm = json.load(open(os.path.join(HERE, '..', d.lower() + '_times.json'))); worst = 0; n = 0; left = g.sounds[:]
            for (t0, c), t1 in zip(g.calls, [x[0] for x in g.calls[1:]] + [1e9]):
                for t, kind in tm[c]['cues']:
                    near = t1 - t0 < tm[c]['length'] * 1000 - 60 and t0 + t * 1000 > t1 - 60       # the key was let go about then: it may be heard or not
                    if near and t0 + t * 1000 > t1 + 20: continue
                    q = [s for s in left if s[1] == kind and abs(s[0] - t0 - t * 1000) < 60]
                    if near and not q: continue
                    assert q, (d, c, t, kind); s = min(q, key=lambda s: abs(s[0] - t0 - t * 1000)); left.remove(s); worst = max(worst, abs(s[0] - t0 - t * 1000)); n += 1
            assert all(s[1] == 'full' for s in left) and len(g.heard('full')) == 1 and worst < 25, (d, worst, len(g.heard('full')), left[:4])
            for kind in ('heavy', 'light', 'press', 'release'):
                q = [s[2] for s in g.heard(kind)]
                if q: assert all(a != b for a, b in zip(q, q[1:])) and len(set(q)) == len(sounds.GROUPS[sounds.G[kind]][2]), (kind, set(q))
            p = [s[4] for s in g.sounds if s[1] in ('heavy', 'light', 'press', 'release')]; assert min(p) >= -6 and max(p) <= 4 and min(p) < 0 < max(p); assert not any(s[4] for s in g.sounds if s[1] in ('k_draw', 's_draw', 'turn', 'full'))
            o.append('%s: %d sounds, at most %.0f ms off, %s' % (d, n, worst, ', '.join('%d %s' % (len(g.heard(k)), k) for k in ('heavy', 'light', 'press', 'release') if g.heard(k))))
        return '; '.join(o)
    def electric():
        g = Game(charge=30.0, ini={'Battery:FullMinutes': '1'}); g.light = 1
        while g.get('_JERKCharge') > 0: g.frame()
        a = [s[1] for s in g.sounds]; assert a.count('low') == 1 and a.count('dead') == 1 and a[-1] == 'dead' and set(a) == {'low', 'flicker', 'dead'}, a; n = a.count('flicker'); q = [s[2] for s in g.heard('flicker')]; assert all(x != y for x, y in zip(q, q[1:])); t = g.t
        g.run(5000); assert len(g.sounds) == len(a); g.light = 1; g.run(300); assert len(g.heard('dead')) == 2; g.key = 1; g.run(30000); assert len(g.heard('back')) == 1 and len(g.heard('full')) == 1 and g.get('_JERKCharge') > 95; return 'low once, %d flickers, dead, dead again when switched on empty, back, full once' % n
    def full():
        g = Game(charge=100.0); g.light = 1; g.key = 1; g.run(20000); assert not g.heard('full'); g.saved['_JERKCharge'] = [85.0]; g.run(20000); assert len(g.heard('full')) == 1 and g.get('_JERKCharge') > 99; return 'not when it was full, once from 85 on with the light on'
    def switches():
        kinds = lambda g: {sounds.GROUPS[sounds.G[s[1]]][1] for s in g.sounds}
        def go(**ini):
            g = Game(charge=4.0, ini={'Battery:FullMinutes': '1', **{'Sound:' + k: v for k, v in ini.items()}}); g.light = 1; g.run(4000); g.key = 1; g.run(30000); g.key = 0; g.run(4000); g.clean(True); return g
        assert kinds(go()) == {0, 1, 2, 3}; assert kinds(go(Pump='0')) == {1, 2, 3}; assert kinds(go(Handling='0')) == {0, 2, 3}; assert kinds(go(Electric='0')) == {0, 1, 3}; assert kinds(go(Hum='0')) == kinds(go(HumVolume='0')) == {0, 1, 2}; assert not go(Volume='0').sounds
        a, b = go(), go(Volume='50'); base = {f.lower(): q for x in sounds.GROUPS for f, q in x[2]}; assert all(s[3] == base[s[2]] for s in a.sounds) and all(s[3] == base[s[2]] + 6 for s in b.sounds); assert len(a.snd) == len(b.snd) == sounds.FIRST[-1]
        c = go(HumVolume='50', Volume='50'); assert all(s[3] == base[s[2]] + (12 if s[1] in sounds.SWELL else 6) for s in c.sounds)
        g = Game(ini={'Sound:Pump': '0', 'Sound:Hum': '0'}); g.first = 0; g.key = 1; g.run(3000); assert not g.sounds; return 'each group alone off, volume 0 silent, volume 50 = 6 dB less'
    def quiet():
        """nothing after a load or while nothing happens, no second set of forms"""
        g = Game(charge=10.0); g.light = 1; g.run(1900); assert not g.sounds; g.run(8000); assert g.heard('flicker') and not g.heard('low'); n = len(g.snd)
        for ms in (2000, 2900, 3700, 6000):
            h = Game(charge=60.0); h.key = 1; h.run(ms); s = h.save(); k = len(h.sounds); h.reload(s); h.run(20000); assert len(h.sounds) == k and len(h.snd) == n, h.sounds[k:]
        h = Game(charge=60.0); h.run(30000); assert not h.sounds; h.light = 1; h.run(20000); assert not h.sounds
        h = Game(); h.key = 1; h.run(3000); k = len(h.sounds); h.menu = 1013; h.run(5000); assert len(h.sounds) == k; return 'silent after loads in the draw, the shake and with a weak light, idle, and in a menu'
    def cut():
        """an interrupt at any moment: nothing new is heard after it"""
        n = 0
        for d in ('Kinetic', 'Squeeze'):
            for i in range(60):
                g = Game(ini={'Model:Device': d}); g.key = 1; g.run(700 + i * 73); g.key = int(i % 3 > 0); g.run(i * 11); g.attack = 1; g.frame(); k = len(g.sounds); g.run(300); g.attack = 0; g.run(4000); assert len(g.sounds) == k, (d, i, g.sounds[k:]); n += 1
        return '%d interrupts, 0.7 to 5.7 s after the key' % n
    def hitch():
        g = Game(); g.key = 1; g.run(3500); k = len(g.sounds); g.t += 900; g.frame(16.7); g.t = g.t; assert len(g.sounds) - k <= 5; return 'a stop of 0.9 s: %d sounds, no volley' % (len(g.sounds) - k)
    def hum():
        """the hum of the generator: under every stroke, no long gap, higher with the charge, gone within a second of letting go and at once
        when anything stops the hands (frame() looks at that in every scene), and never more than three of them at a time"""
        o = []
        for d, names in (('Kinetic', ('hum', 'hum_low')), ('Squeeze', ('s_hum',))):
            g = Game(ini={'Model:Device': d}, charge=5.0); g.key = 1; g.run(3000); most = gap = quiet = 0
            for _ in range(1500):
                g.frame(); n = len(g.humming()); most = max(most, n); quiet = 0 if n else quiet + 16.7; gap = max(gap, quiet)
            q = [s for s in g.sounds if s[1] in names]; assert len(q) == len(g.heard('heavy', 'light', 'press')) - (d == 'Kinetic') or abs(len(q) - len(g.heard('heavy', 'light', 'press'))) <= 1, len(q)
            lo, hi = [np.mean([s[4] for s in v]) for v in (q[:6], q[-6:])]; assert hi > lo + 6 and max(s[4] for s in q) <= 14 and gap < 120 and most <= 4, (lo, hi, gap, most)
            g.key = 0; t = g.t
            while g.humming(): g.frame()
            assert g.t - t < 1100; off = g.t - t; g.run(4000); g.clean(True); o.append('%s: %d swells, at most %d at a time, longest gap %.0f ms, pitch %+.0f to %+.0f percent, silent %.1f s after letting go' % (d, len(q), most, gap, lo, hi, off / 1000))
        k = 0
        for i in range(24):                                              # menus, loads, death, any moment
            for how in ('menu', 'pause', 'load', 'dead', 'loading'):
                g = Game(ini={'Model:Device': ('Kinetic', 'Squeeze')[i % 2]}); g.key = 1; g.run(2200 + i * 97); assert g.humming()
                if how == 'load': g.reload(g.save())
                else: setattr(g, *dict(menu=('menu', 1009), pause=('menu', 1013), loading=('menu', 1007), dead=('dead', 1))[how]); g.key = 0; g.frame()
                assert not g.humming(), how; k += 1
        g = Game(); g.first = 0; g.key = 1; g.run(3000); assert g.humming(); g.menu = 1013; g.frame(); return '; '.join(o) + '; %d stops, silent in the same frame' % k
    def off():
        """J.E.R.K.: Off at any moment of a charge, with a weak light and in a blink: the plain game's flashlight, the charge kept; On goes on from there"""
        o = 0; w = SHADER in WEAKER
        for d in ('Kinetic', 'Squeeze', 'None'):
            for gun in (True, False):
                for ms in list(range(100, 5000, 330)) + [60000]:
                    g = Game(LOGGED.replace('Device=Kinetic', 'Device=' + d), weapon=gun, charge=20.0); own = dict(SHADERS[SHADER][2]); g.light = 1; g.run(600); assert (g.nvr != own) == w; g.key = 1; g.run(min(ms, 9000))
                    if ms == 60000: g.key = 0; g.run(1000)
                    g.menu = 1013; g.frame(); assert g.page()[:2] == [('Light: On', '', 4652890), ('J.E.R.K.: On', '[x]', 4652890)], g.page()[:2]
                    g.pick(2, 0); assert g.page()[1] == ('J.E.R.K.: Off', '[ ]', 16727085); c = g.get('_JERKCharge'); k = len(g.sounds); g.idle0 += 1000; g.menu = 0; g.frame()
                    assert g.corner == [(g.t, 'J.E.R.K.: Off')] and not g.has & {'gen', 'bat'} and g.nvr == own and not g.humming() and g.idle is None, (d, ms)
                    n = len(g.writes); g.run(4000); g.clean(gun); assert g.light == 1 and len(g.sounds) == k; tog = g.tog if hasattr(g, 'tog') else 0
                    shows = len(g.shows); g.run(30000); assert g.get('_JERKCharge') == c and g.nvr == own and g.light == 1 and len(g.sounds) == k and len(g.writes) == n and len(g.shows) == shows and (g.tog if hasattr(g, 'tog') else 0) == tog and len(g.corner) == 1 and g.states[-1] == 0
                    s = g.save(); g.key = 0; g.reload(s); assert [x[1] for x in g.log if x[1].startswith('J.E.R.K.')][-1] == 'J.E.R.K.: Off' and len(g.corner) == 1; g.run(3000); assert g.get('_JERKCharge') == c and g.nvr == own; g.light = 1
                    g.menu = 1013; g.frame(); g.pick(2, 1); g.menu = 0; g.frame(); assert [x[1] for x in g.corner] == ['J.E.R.K.: Off', 'J.E.R.K.: On'] and abs(g.get('_JERKCharge') - c) < 0.01; g.run(5000); assert g.get('_JERKCharge') < c
                    g.key = 1; g.run(6000); assert g.get('_JERKCharge') > c + 5 or c > 90; g.key = 0; g.run(4000); g.clean(gun); assert profile(g.text)['main:enabled'] == '1'; o += 1
        g = Game(SHIPPED, charge=20.0); g.menu = 1013; g.frame(); assert g.page()[0] == ('Light: Off', '', 16727085); g.pick(2, 0); g.pick(2, 1); g.menu = 0; g.run(500); assert not g.corner
        g = Game(SHIPPED, charge=5.0); g.light = 1
        while not g.get('_JERKOff'): g.frame()
        g.menu = 1013; g.frame(); assert g.light == 0 and g.page()[0][0] == 'Light: On'; g.pick(2, 0); g.menu = 0; g.run(300); assert g.light == 1 and not g.get('_JERKOff')
        g = Game(SHIPPED, charge=0.0); g.saved['_JERKDied'] = [1]; g.menu = 1013; g.frame(); g.pick(2, 0); g.menu = 0; g.run(500); g.light = 1; g.run(5000); assert g.light == 1; g.menu = 1013; g.frame(); g.pick(2, 1); g.menu = 0; g.run(500); assert g.light == 0
        h = Game(LOGGED.replace('Enabled=1', 'Enabled=0'), charge=10.0); assert h.log[1][1] == 'J.E.R.K.: Off'; h.light = 1; h.key = 1; h.run(20000); h.clean(True); assert not h.calls and not h.sounds and not h.corner and not h.writes and h.get('_JERKCharge') == 10.0 and h.light == 1
        return '%d times off and on: weapon, models, hum, shader values and light right in the first frame or after the draw; a blink ends lit; an empty battery does not matter; off from the ini too' % o
    def page():
        """every setting on the page: works at once, the ini has it, and nothing else in the ini moved"""
        a = SHIPPED.split('\n'); g = Game(SHIPPED); g.menu = 1013; g.frame(); first = g.page()
        assert [x[:2] for x in first] == [('Light: Off', ''), ('J.E.R.K.: On', '[x]'), ('Charging', ''), ('Device', 'Kinetic'), ('Charge key', 'key 22'), ('Light on a full charge', '8 min'), ('Time to fill it', '15.7 s'), ('Low warning at', '20%'),
                                          ('Sound', ''), ('Volume', '100%'), ('Charging', 'On'), ('Handling', 'On'), ('Electric', 'On'), ('Hum', 'On'), ('Hum volume', '100%')], first
        assert all(abs(g.look(o['vars'][0]) - o['vars'][0]['default']) < 1e-9 for o in PAGE.values() if 'vars' in o)
        want = {2: (0, 'Enabled=0', 'J.E.R.K.: Off'), 4: (1, 'Device=Squeeze', 'Squeeze'), 5: (45, 'ChargeKey=45', 'key 45'), 6: (30, 'FullMinutes=30', '30 min'), 7: (60, 'PumpAdd=0.917', '60.0 s'), 8: (5, 'LowAt=5', '5%'), 10: (50, 'Volume=50', '50%'),
                11: (0, 'Pump=0', 'Off'), 12: (0, 'Handling=0', 'Off'), 13: (0, 'Electric=0', 'Off'), 14: (0, 'Hum=0', 'Off'), 15: (35, 'HumVolume=35', '35%')}
        assert set(want) == {int(k) for k, o in PAGE.items() if 'vars' in o}
        for k, (x, line, seen) in want.items():
            g = Game(SHIPPED); g.menu = 1013; g.frame(); g.pick(k, x); b = g.text.split('\n'); q = [(i, y) for i, (z, y) in enumerate(zip(a, b)) if z != y]
            assert len(a) == len(b) and len(q) == 1 and q[0][1] == line and a[q[0][0]].split('=')[0] == line.split('=')[0], (k, q); p = g.page()[k - 1]; assert seen in p[:2], (k, p)
            assert g.text == h_text(g, k), k                                                        # a load brings the same page
            g.pick(k, PAGE[str(k)]['vars'][0]['default']); assert g.text == SHIPPED and [x[:2] for x in g.page()] == [x[:2] for x in first], (k, g.text)
        g = Game(SHIPPED); g.menu = 1013; g.frame()
        for k, (x, line, seen) in want.items(): g.pick(k, x)
        assert all('\n%s\n' % v[1] in g.text for v in want.values()) and len(g.text.split('\n')) == len(a); g.defaults(); assert g.text == SHIPPED
        for x in list(range(2, 121)) + [15.7, 2.5, 33.5]: g.pick(7, x); assert abs(g.look(PAGE['7']['vars'][0]) - x) < 0.051, (x, g.page()[6], [q for q in g.text.split('\n') if q.startswith('PumpAdd')])
        g.pick(5, 265); assert g.look(PAGE['5']['vars'][0]) == 22; g.pick(5, 257); assert g.look(PAGE['5']['vars'][0]) == 257; g.pick(5, 0); g.menu = 0; g.key = 1; g.run(3000); assert not g.calls and g.get('*JERKAn') == 0; assert not getattr(g, 'fallback', 0)
        return '12 settings: one line of the ini changes, comments and all others stay, back to the default = the shipped file byte for byte'
    def h_text(g, k):
        s = g.save(); p = [x[:2] for x in g.page()][1:]; h = Game(g.text); h.reload(s); h.menu = 1013; h.frame(); assert [x[:2] for x in h.page()][1:] == p, k; return h.text
    def oldini():
        """an ini from an older version, Windows line breaks, no file, no line break at the end"""
        q = '; mine\n\n[Model]\nDevice=Kinetic\n\n[Sound]\n; my note = 5\nPump=1'; g = Game(q); g.menu = 1013; g.frame()
        g.pick(2, 0); g.pick(10, 40); g.pick(4, 1); g.pick(11, 0); assert g.text == '; mine\n\n[Model]\nDevice=Squeeze\n\n[Sound]\nVolume=40\n; my note = 5\nPump=0\n[Main]\nEnabled=0\n', g.text
        w = SHIPPED.replace('\n', '\r\n'); g = Game(w); g.menu = 1013; g.frame(); g.pick(8, 35); g.pick(15, 5); assert g.text == w.replace('LowAt=20', 'LowAt=35').replace('HumVolume=100', 'HumVolume=5')
        g = Game(''); g.menu = 1013; g.frame(); g.pick(14, 0); assert g.fallback == 1 and profile(g.text) == {'sound:hum': '0'} and g.get('*JERKSm') == 0
        g = Game(SHIPPED + '; x\n' * 4000); g.menu = 1013; g.frame(); g.pick(14, 0); assert g.fallback == 1 and g.get('*JERKSm') == 0; return 'missing sections and lines are added, Windows line breaks kept'
    def release():
        """the first start as shipped, without an ini, with the ini of every earlier version, and without kNVSE"""
        q = profile(SHIPPED); assert (q['main:enabled'], q['model:device'], q['controls:chargekey'], q['sound:volume'], q['debug:debug']) == ('1', 'Kinetic', '22', '100', '0'), q
        for f, t in ((os.path.join('NVSE', 'plugins', 'scripts', 'ln_JERK.txt'), '; J.E.R.K. ' + VERSION), ('JERK_README.txt', 'J.E.R.K. ' + VERSION)): assert open(os.path.join(MOD, f)).read().startswith(t), f
        assert json.load(open(os.path.join(MOD, 'MCM', 'JERK.json')))['submenus']['0']['pageTitle'] == 'J.E.R.K. ' + VERSION
        def start(ini, light=1, **kw):
            """a save that never saw the mod, light on, then a charge, the stow, a load and the switch off"""
            g = Game(ini, charge=None, **kw); assert g.console.count('[J.E.R.K.] ' + VERSION) == 1 and (len(g.console) > 1) == bool(g.failed), g.console
            assert g.get('_JERKCharge') == 100.0; g.light = light; g.saved['_JERKCharge'] = [15.0]; g.run(1000); g.key = 1; g.run(5000); assert g.get('_JERKCharge') > 25; g.key = 0; g.run(6000); g.clean(True)
            s = g.save(); g.reload(s); g.run(1000); assert set(g.saved) <= {'_JERKCharge', '_JERKDied', '_JERKOff', '_JERKWpn'}, g.saved; return g
        a = start(SHIPPED); assert a.dev == 'Kinetic' and not a.log and a.calls and a.sounds
        b = start(''); assert b.dev == 'Kinetic' and not b.log and b.calls and b.sounds and b.text == ''
        for g in (a, b): g.menu = 1013; g.frame()
        assert a.page() == b.page(), 'the values in the scripts are not the ones in the ini'
        a.menu = b.menu = 0; keys = [k for k in a.temp if k[:5] == '*JERK' and k not in ('*JERKSr', '*JERKId')]; x, y = Game(SHIPPED), Game(''); assert all(x.temp[k] == y.temp[k] for k in keys if k in x.temp and k in y.temp), [k for k in keys if x.temp.get(k) != y.temp.get(k)]
        n = 0; run = lambda *c: subprocess.run(['git', '-C', MOD, *c], capture_output=True, text=True).stdout
        for h in run('log', '--format=%h', '--', 'config/JERK/JERK.ini').split():
            for t in (run('show', h + ':./config/JERK/JERK.ini'), run('show', h + ':./config/JERK/JERK.ini').replace('\n', '\r\n')):
                g = start(t); n += 1; g.menu = 1013; g.frame(); g.pick(4, 1); g.pick(2, 0); g.pick(2, 1); g.menu = 0; g.run(500); g.key = 1; g.run(3000); assert g.dev == 'Squeeze' and g.get('*JERKAn') == 4 and profile(g.text)['main:enabled'] == '1'; g.key = 0; g.run(4000); g.clean(True)
        assert n
        g = start(SHIPPED, without=('ForcePlayIdle', 'ForceStopIdle')); assert not g.calls and g.sounds and g.shows and any('kNVSE' in x for x in g.console)
        return 'defaults = no ini at all; %d older inis; no log; without kNVSE it charges with empty hands and says so' % n
    def works():
        """each setting in the game after the change, without a load"""
        def go(k, x, ini=SHIPPED, **kw):
            g = Game(ini, **kw); g.menu = 1013; g.frame(); g.pick(k, x); g.menu = 0; g.frame(); return g
        g = go(5, 45); g.key = 1; g.run(3000); assert g.asked == 45 and g.calls
        o = []
        for x in (2, 30): g = go(6, x, charge=100.0); g.light = 1; g.run(60000); d = 100 - g.get('_JERKCharge'); assert abs(d - 100 / x) < 1, (x, d); o.append('%d min: -%.1f%% a minute' % (x, d))
        for x in (6, 40):
            for dev in ('Kinetic', 'Squeeze', 'None'):
                g = go(7, x, SHIPPED.replace('Device=Kinetic', 'Device=' + dev), charge=0.0, weapon=False); g.key = 1; t = g.t
                while g.get('_JERKCharge') < 99.9: g.frame()
                t = (g.t - t) / 1000; assert x - 1 < t < x + 4, (dev, x, t); o.append('%s %d s: %.1f' % (dev, x, t))
        for x in (50, 0): g = go(8, x, charge=52.0); g.light = 1; g.run(5000 if x == 0 else 30000); assert len(g.heard('low')) == (x == 50), x
        kinds = lambda g: {sounds.GROUPS[sounds.G[s[1]]][1] for s in g.sounds}; base = {f.lower(): q for x in sounds.GROUPS for f, q in x[2]}
        for k, gone in ((11, 0), (12, 1), (13, 2), (14, 3), (10, None)):
            g = go(k, 0, SHIPPED.replace('FullMinutes=8', 'FullMinutes=1'), charge=4.0); g.light = 1; g.run(4000); g.key = 1; g.run(30000); g.key = 0; g.run(4000); g.clean(True); assert kinds(g) == (set() if gone is None else {0, 1, 2, 3} - {gone}), (k, kinds(g))
        g = go(10, 50); g.key = 1; g.run(5000); assert g.sounds and all(s[3] == base[s[2]] + 6 for s in g.sounds); g = go(15, 50); g.key = 1; g.run(5000); assert all(s[3] == base[s[2]] + 6 * (s[1] in sounds.SWELL) for s in g.sounds)
        n = 0
        for a, b in ((0, 1), (1, 0), (0, 2), (2, 1), (1, 2)):                                        # the device, while the old one is in the hands
            for ms in (300, 700, 900, 1500, 3000):
                for held in (0, 1):
                    names = ('Kinetic', 'Squeeze', 'None'); g = Game(SHIPPED.replace('Device=Kinetic', 'Device=' + names[a])); g.key = 1; g.run(ms); g.menu = 1013; g.frame(); g.pick(4, b); g.idle0 += 17; g.menu = 0; g.key = held; g.frame(); assert not g.has & {'gen', 'bat'}, (a, b, ms)
                    g.run(4000); g.key = 0; g.run(4000); g.clean(True); assert g.get('*JERKNd') == 0 and g.get('*JERKMd') == (b < 2); k = len(g.calls); g.key = 1; g.run(4000); assert g.get('*JERKAn') == (4 if b < 2 else 0) and (len(g.calls) > k) == (b < 2) and (b == 2 or g.dev == names[b]); g.key = 0; g.run(4000); g.clean(True); n += 1
        return '; '.join(o) + '; key, low warning, volumes and each kind of sound; %d changes of the device with the old one in the hands' % n
    S = dict(release=release, gears=gears, off=off, page=page, oldini=oldini, works=works, hum=hum, timing=timing, electric=electric, full=full, switches=switches, quiet=quiet, cut=cut, hitch=hitch, shaders=shaders, readable=readable, hold=hold, long=long, tap=tap, beat=beat, holstered=holstered, again=again, refuse=refuse, third=third, busy=busy, dead=dead, load=load, newgame=newgame, noplay=noplay, noattach=noattach, pause=pause, squeeze=squeeze, fallback=fallback, switch=switch, lamp=lamp)
    for nm, w in (('attack', at('attack', 1)), ('aim', at('aim', 1)), ('view', at('first', 0)), ('sit', at('sit', 3)), ('swim', at('swim', 1)), ('knocked', at('rag', 1)), ('stagger', at('act', 10)), ('pipboy', at('pip', 1)),
                  ('hotkey', at('gun', 'other')), ('dialogue', at('menu', 1009)), ('vats', at('menu', 1056))):
        for t, k in ((3000, 'shake'), (300, 'holster'), (900, 'draw'), (1330, 'beat'), (1720, 'wind-up')):
            if (nm, k) == ('stagger', 'holster'): continue
            S['%s in %s' % (nm, k)] = stop(w, t)
        S[nm + ' in the look'] = look(w)
        S[nm + ', was holstered'] = stop(w, 3000, False)
    return S


if __name__ == '__main__':
    bad = 0; only = sys.argv[1] if len(sys.argv) > 1 else ''
    for SHADER in [sys.argv[2]] if len(sys.argv) > 2 else list(SHADERS)[:1 if only else None]:
        n = b = 0
        for k, f in scenes().items():
            if only not in k or (k in ('shaders', 'gears') and SHADER != 'VegasShaders'): continue
            random.seed(4); n += 1
            try:
                o = f()
                if SHADER == 'VegasShaders': print('ok    %-24s %s' % (k, o))
            except Exception as e:
                b += 1; print('FAIL  %-24s %s: %s %s' % (k, SHADER, type(e).__name__, e))
                if only: raise
        bad += b; print('%s: %d scenes, %d failed' % (SHADER, n, b))
    sys.exit(bad > 0)
