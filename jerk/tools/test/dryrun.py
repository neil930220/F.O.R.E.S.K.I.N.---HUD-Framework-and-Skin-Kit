#!/usr/bin/env python3
"""Runs the J.E.R.K. scripts outside the game: a small reader for the part of the script language they use, and a stand-in
player (weapon, animations, view, menus, saves). It checks the flow of the states, not the engine: whether a command does in
the game what it does here is only known after a test in the game.

  python3 dryrun.py            all scenes, one line each, then all of them again with the other shader situations
  python3 dryrun.py NAME       only the scenes with NAME in their name, VegasShaders"""
import json, os, random, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..')); import sounds; MOD = os.path.join(HERE, '..', '..'); UDF = os.path.join(MOD, 'NVSE', 'user_defined_functions')
TOK = re.compile(r'\s*("(?:[^"]*)"|\d+\.?\d*|:=|\+=|-=|&&|\|\||==|!=|<=|>=|[-+*/<>!().,]|\$|\w+)')
# command -> how many arguments it may take
CMD = {k.lower(): (k, n) for k, n in dict(
    AuxVarGetFlt=2, AuxVarSetFlt=3, AuxVarGetRef=2, AuxVarSetRef=3, AuxVarSetFromArr=2, AuxVarErase=1, AuxVarSize=1, CompileScript=1, IsFormValid=1,
    GetTimePlayed=1, GetGlobalTimeMultiplier=0, IsKeyPressed=1, IsControlPressed=1, GetPCUsingIronSights=0, TogglePipBoyLight=1, PlaySound=1, Rand=2,
    GetINIString=2, Sv_Length=1, ToNumber=1, Sv_Destruct=9, Sv_Construct=2, SetFunctionValue=1, PrintC=1, NVRGetSetting=2, NVRSetSetting=3,
    WriteStringToFile=9, IsComponentLoaded=1, InjectUIComponent=2, SetUIFloat=2, SetUIString=2, SetGameMainLoopCallback=4, FileExists=1,
    TempCloneForm=2, SetIdleAnimPath=2, Ar_List=20, Ar_Cat=2, Floor=1, Ceil=1, Abs=1, MenuMode=1, IsPC1stPerson=0, GetEquippedObject=1, IsPowerArmor=1,
    GetSitting=0, IsPlayerSwimming=0, GetDead=0, GetIsRagdolled=0, IsInKillCam=0, GetPipBoyMode=0, ModelHasBlock=2, InsertNode=3, AttachModel=3,
    RefreshAnimData=0, ForcePlayIdle=2, ForceStopIdle=1, IsIdlePlaying=0, IsIdlePlayingEx=1, IsWeaponOut=0, SetWeaponOut=1, GetAnimAction=0,
    SetNifBlockRotation=6, SetNifBlockFlag=4, SetMaterialPropertyValue=3, GetPluginVersion=1, SetSoundSourceFile=2, SetSoundTraitNumeric=3, StopSound=1).items()}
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
        if w in self.v: return self.v[w]
        if w in FORMS: return w
        name, n = CMD[w]; a = self.args(n)
        if name == 'SetFunctionValue': assert self.res is None; self.res = a[0]; return 0
        return self.g.cmd(name, a)


class Game:
    """the stand-in: time in ms; the weapon needs `holster` ms to go away and `equip` ms to come out"""

    def __init__(self, ini=(), weapon=True, charge=50.0, holster=600, equip=500, shader=None):
        self.version, self.commands, q = SHADERS[shader or SHADER]; self.nvr = dict(q); self.writes, self.failed, self.console = [], [], []
        self.ini = dict(ini); self.cache, self.temp, self.saved, self.calls = {}, {}, {}, []
        self.t = 0.0; self.out = self.want = weapon; self.move = None; self.hol, self.equ = holster, equip; self.refuse = False
        self.gun = 'gun'; self.first = 1; self.menu = 0; self.sit = self.swim = self.dead = self.rag = self.pip = 0; self.act = -1; self.armor = 0
        self.key = self.attack = self.aim = 0; self.idle = None; self.idle0 = 0; self.path = {}; self.forms = 0; self.noplay = False; self.noattach = False
        self.has = set(); self.hums = {}; self.light = 0; self.log, self.sounds, self.shows = [], [], []; self.cb = {}; self.needle = []; self.lamp = 1; self.dial = None; self.states = []; self.snd = {}
        if charge is not None: self.saved.update({'_JERKCharge': [charge], '_JERKDied': [0], '_JERKOff': [0]})
        self.boot()
        self.lens = {k: v['length'] * 1000 for k, v in json.load(open(os.path.join(HERE, '..', self.dev.lower() + '_times.json'))).items()} if self.path else {}

    def heard(self, *kinds, after=-1):
        return [s for s in self.sounds if s[0] > after and (not kinds or s[1] in kinds)]

    def script(self, p):
        """0 for a file with a command that does not exist: the game compiles a file as a whole or not at all"""
        if p not in self.cache: self.cache[p] = Script(os.path.join(UDF, p.replace('\\', '/')))
        if self.cache[p].nvr and not self.commands: self.failed.append(p); return 0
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
        if c == 'IsKeyPressed': return self.key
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
        if c == 'GetINIString': return self.ini.get(a[0], '')
        if c == 'ToNumber': return float(a[0])
        if c == 'Sv_Length': return len(a[0])
        if c == 'GetPluginVersion': return self.version if a[0].lower() == 'newvegasreloaded' else -1
        if c == 'NVRGetSetting': return self.nvr.get('%s %s' % (a[0], a[1]), 0)
        if c == 'NVRSetSetting': k = '%s %s' % (a[0], a[1]); assert k in MAIN, k; self.nvr[k] = a[2]; self.writes.append((self.t, k.split()[1], a[2])); return 0
        if c == 'PrintC': self.console.append(a[0]); return 0
        if c == 'WriteStringToFile': self.log.append((round(self.t), re.sub(r'%[.\d]*[a-z]', '%s', a[2].replace('%%', '')) % tuple(a[3:]))); return 0
        if c == 'SetUIFloat':
            if a[0].endswith('/visible') and a[1] == 1: self.shows.append(self.t)
            return 0
        if c == 'Sv_Construct': return a[0]
        if c == 'SetGameMainLoopCallback': self.cb[a[3]] = a[0]; return 0
        if c == 'FileExists': return int(a[0].lower() in FILES)
        if c == 'TempCloneForm': self.forms += 1; return ('snd%d' if a[0] == 'uiitemgenericup' else 'idle%d') % self.forms
        if c == 'SetIdleAnimPath': assert 'meshes\\' + a[1].lower() in FILES, a; self.path[a[0]] = a[1].split('\\')[-1][:-3]; self.dev = a[1].split('\\')[-2]; return 0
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
        if c == 'SetNifBlockRotation': assert (a[1], a[2 if a[2] == 0 else 3]) == (0, 0); self.needle.append((self.t, a[3] or a[2])); return 0
        if c == 'SetNifBlockFlag': self.lamp = a[2]; return 0
        if c == 'SetMaterialPropertyValue': assert a[2] >= 0; self.dial = a[2]; return 0
        if c in ('GetPCUsingIronSights', 'IsInKillCam', 'RefreshAnimData', 'Sv_Destruct', 'IsComponentLoaded', 'InjectUIComponent', 'SetUIString'): return 0
        raise Exception('no ' + c)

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
                assert len(g.log[1][1]) and g.log[1][1].startswith('light: ') and ('- it gets weaker' in g.log[1][1]) == w and not any('note:' in x[1] for x in g.log), g.log[:4]
                while g.get('_JERKCharge') > 0 and g.t < 400000: g.run(100)
                g.run(300); empty = g.t; low = g.nvr.get('Shaders.Flashlight.Main Dimmer', 0); tog = g.tog
                assert g.light == 0 and g.get('_JERKDied') == 1 and 180000 < empty < 215000, (k, empty)
                assert tog > 20 if (mode == '1' or not w) else tog <= 2, (k, mode, tog)
                assert g.nvr == q and bool(g.writes) == w, (k, g.nvr)      # out: the own values are back; without a flashlight nothing was ever written
                least = min([x[2] for x in g.writes if x[1] == 'Dimmer'] or [0]); assert not w or least < 0.25 * 4
                g.key = 1; g.run(12000); assert g.light == 1 and g.get('_JERKCharge') > 40; g.key = 0; g.run(4000); g.clean(True)
                a = g.get('_JERKCharge'); s = g.save(); n = len(g.writes); g.saved['_JERKCharge'] = [20.0]; g.run(500); assert (len(g.writes) > n) == w; g.reload(s); assert g.nvr == q and abs(g.get('_JERKCharge') - a) < 1e-6
                assert len(g.failed) == (0 if com or ver < 0 else 4) and len(g.console) == (0 if com or ver < 0 else 2), (k, g.failed)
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
    S = dict(hum=hum, timing=timing, electric=electric, full=full, switches=switches, quiet=quiet, cut=cut, hitch=hitch, shaders=shaders, readable=readable, hold=hold, long=long, tap=tap, beat=beat, holstered=holstered, again=again, refuse=refuse, third=third, busy=busy, dead=dead, load=load, newgame=newgame, noplay=noplay, noattach=noattach, pause=pause, squeeze=squeeze, fallback=fallback, switch=switch, lamp=lamp)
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
    for SHADER in list(SHADERS)[:1 if only else None]:
        n = b = 0
        for k, f in scenes().items():
            if only not in k or (k == 'shaders' and SHADER != 'VegasShaders'): continue
            random.seed(4); n += 1
            try:
                o = f()
                if SHADER == 'VegasShaders': print('ok    %-24s %s' % (k, o))
            except Exception as e:
                b += 1; print('FAIL  %-24s %s: %s %s' % (k, SHADER, type(e).__name__, e))
                if only: raise
        bad += b; print('%s: %d scenes, %d failed' % (SHADER, n, b))
    sys.exit(bad > 0)
