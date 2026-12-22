"""The skin in motion, without the game: a small story played to the simulator frame by frame (the skin's own scripts and formulas do the
rest), over the desert of tools/crt/backdrop.py. Not a recording of the game; the map is standin.py's.

    python film.py <repo> <stand-in map folder> <folder with day.png, night.png> <out.mp4>
    python film.py ... <out.png> --sheet 24                one frame in every 24, small, on a sheet"""
import math
import multiprocessing as mp
import os
import subprocess
import sys

import numpy as np
from PIL import Image

import scenes as sc
from pictures import SX, SY, ZOOM, backdrop, view
from scenes import P, T, cards, look, place, quest, stage, weapon

FPS = 30


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def track(keys, t):
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t < t1:
            return a + (b - a) * ease((t - t0) / (t1 - t0))
    return keys[-1][1]


class Scene:
    """events: (second, function). north = compass heading of the middle of the picture"""

    def __init__(self, repo, stand, back):
        self.st = stage(repo, stand)
        self.s = self.st.s
        self.bg = backdrop(os.path.join(back, self.back)) if back else None
        self.t, self.n, self.ages, self.ramps, self.cards = 0.0, 0, {}, [], []
        self.kick = self.shake = 0.0
        self.v = {}
        self.begin()
        self.st.settle()
        self.left = sorted(self.events(), key=lambda e: e[0])

    def set(self, **k):
        self.st.state(**k)

    def age(self, *n):
        for k in n:
            self.ages[k] = self.t

    def ramp(self, name, sec, to):
        self.ramps = [r for r in self.ramps if r[0] != name] + [(name, self.t, sec, self.st.raw[name], to)]

    def card(self, title, sub, cat, glyph, icon=' '):
        self.cards = [(self.t, title, sub, cat, glyph, icon)] + self.cards[:3]

    def shot(self):
        r = self.st.raw
        self.set(AmmoClip=r['AmmoClip'] - 1, AmmoTotal=r['AmmoTotal'] - 1)
        self.age('AmmoRecent')
        self.kick = 1.0

    def reload(self):
        r = self.st.raw
        n = min(r['WpnClipSize'] - r['AmmoClip'], r['AmmoReserve'])
        self.set(AmmoClip=r['AmmoClip'] + n, AmmoReserve=r['AmmoReserve'] - n)

    def hit(self, hp):
        self.set(HPCur=max(self.st.raw['HPCur'] - hp, 0))
        self.age('HPRecent')
        self.shake = hp / 50

    def step(self):
        self.t += 1 / FPS
        self.n += 1
        while self.left and self.left[0][0] <= self.t:
            self.left.pop(0)[1]()
        d = {n: self.t - b for n, b in self.ages.items()}
        for name, t0, sec, a, b in self.ramps:
            v = a + (b - a) * min((self.t - t0) / sec, 1.0)
            d[name] = v if name.endswith(('Ratio', 'Meter')) else round(v)
        self.ramps = [r for r in self.ramps if self.t < r[1] + r[2]]
        d.update(Blink=int(self.s.now / 400) % 2, NtfSpin=int(self.s.now / 90) % 12)
        for i in range(4):
            n = 'Ntf%d' % i
            if i < len(self.cards):
                b, title, sub, cat, gl, icon = self.cards[i]
                d.update({n + 'Title': title, n + 'Sub': sub, n + 'Cat': cat, n + 'Glyph': gl, n + 'Icon': icon, n + 'Age': self.t - b, n + 'Hue': int(gl == 2), n + 'Spin': int(cat == 1)})
        self.look = track(self.heading, self.t)
        d['PlayerHeading'] = (self.north + self.look) % 360
        w = track(self.walk, self.t)
        a = math.radians(d['PlayerHeading'])
        self.s.me.x += w * math.sin(a) / FPS
        self.s.me.y += w * math.cos(a) / FPS
        self.gait = w / 420
        self.kick *= 0.74
        self.shake *= 0.84
        self.more(d)
        self.st.state(**d)
        for i in range(4):
            on = i < len(self.cards) and self.t - self.cards[i][0] < 4.4
            self.s.set(**{'Ntf%dOn' % i: int(on)})
        self.s.tick(1000.0 / FPS)
        if self.n % 3 == 0:
            self.st.refit()

    def more(self, d):
        pass

    def frame(self):
        j = self.shake * 26
        im = view(self.bg, self.look + math.sin(self.t * 71) * j * 0.02, self.gait * 7 * math.sin(self.t * 11.5) - self.kick * 26 + math.sin(self.t * 93) * j)
        return self.st.d.frame(im)


class Day(Scene):
    """into Goodsprings, the ammo box, some caps, three geckos, a quest done"""
    back, length, north = 'day.png', 15.5, 26
    heading = [(0, 0), (1.5, 0), (2.8, 5), (4.2, 4), (5.6, 0), (7.0, -7), (8.5, -7), (10.2, 6), (12, 6), (14, 0), (16, 0)]
    walk = [(0, 0), (0.6, 0), (1.4, 420), (4.0, 420), (4.8, 0), (9.6, 0), (10.4, 420), (13.0, 420), (13.8, 0), (16, 0)]

    def begin(self):
        s = self.s
        s.things, s.mates, s.quest, s.caps = sc.around(), [T('person', 0, 0, name='Boone', hp=.95, fatigue=.96)], 1, 140
        self.st.settle(90)
        weapon(self.st, 'WeapNV357Revolver', 3, 6, 6, 125)
        self.set(HPCur=200, APCur=85, XPRatio=.42, PlayerHeading=self.north, ClkHour=7, ClkMin=9, ClkDate='19 OCT 2281', HcIsActive=1, HcWaterLeft=72, HcFoodLeft=88, HcSleepLeft=94, **place('Goodsprings', 'Mojave Wasteland', 999))
        self.q = quest('Back in the Saddle', 'Follow Sunny Smiles to the campfire south of the water tower and wait there', 'Clear the geckos from the well')
        self.set(**self.q)
        self.set(QstShow=1)

    def events(self):
        S = self.set
        e = [(.4, lambda: self.age('LocAge')), (.5, lambda: self.card('Goodsprings Source', 'Discovered', 5, 5)), (3.2, lambda: S(**look('Open', 'Ammunition Box'))), (4.9, lambda: S(TgtOn=0)),
             (4.9, lambda: self.card('.357 Magnum Round x12', 'Added', 3, 3, P + 'prompt_container.dds')), (4.9, lambda: S(AmmoReserve=137)), (5.0, self.pay),
             (6.2, self.foes), (6.2, lambda: S(StInCombat=1))]
        e += [(7.0 + .42 * i, self.shot) for i in range(5)]
        e += [(7.7, lambda: self.hit(38)), (8.3, self.boone), (8.75, lambda: self.age('EnemyKillAge')), (8.9, self.calm), (9.0, self.gain), (9.7, self.reload), (11.2, lambda: S(XPIsActive=0)),
              (10.4, lambda: self.card('You gained Karma', '', 6, 6)), (10.8, lambda: S(Qst1Done=1)), (11.6, lambda: S(Qst0Done=1)),
              (12.0, lambda: S(NtfBOn=1, NtfBKind=1, NtfBTitle='Quest completed', NtfBName='Back in the Saddle', NtfBNameUp='BACK IN THE SADDLE')), (12.0, lambda: self.age('NtfBAge')), (15.0, lambda: S(NtfBOn=0))]
        return e

    def pay(self):
        self.s.caps += 24

    def foes(self):
        m = self.s.me
        self.foe = [T('person', m.x + 300, m.y + 2300, hostile=1), T('person', m.x - 900, m.y + 1900, hostile=1), T('person', m.x + 1300, m.y + 2900, hostile=1)]
        self.s.things = self.s.things + self.foe

    def boone(self):
        self.s.mates[0].hp = .64

    def calm(self):
        self.s.things = [t for t in self.s.things if t not in self.foe]
        self.set(StInCombat=0)

    def gain(self):
        self.st.stock(XPGain='75')
        self.set(XPIsActive=1)
        self.ramp('XPRatio', 1.2, .67)

    def more(self, d):
        d['APCur'] = round(track([(0, 85), (6.9, 85), (9.0, 38), (13.5, 85), (20, 85)], self.t))
        if 6.2 < self.t < 8.8:
            for t in self.foe:
                t.x += (self.s.me.x - t.x) * .008
                t.y += (self.s.me.y - t.y) * .008


class Night(Scene):
    """creeping past the wrong ones"""
    back, length, north = 'night.png', 10.5, 344
    heading = [(0, 6), (1.2, 6), (2.6, 0), (4.2, -1), (5.0, -8), (11, -8)]
    walk = [(0, 180), (3.0, 180), (3.6, 0), (11, 0)]

    def begin(self):
        s = self.s
        s.me.x, s.me.y = -4200, 5200
        s.things = [T('person', -4900, 7900, hostile=0), T('person', -2700, 8200, hostile=0), T('target', -6000, 11000), T('door', -5200, 4400), T('place', 200, 9800, marker=4)]
        s.mates, s.quest = [T('person', 0, 0, name='ED-E', creature=6, hp=.9, fatigue=.9)], 1
        self.st.settle(90)
        weapon(self.st, 'WeapHuntingRifle', 5, 5, 5, 24, .22, 'AP')
        self.set(HPCur=112, APCur=61, XPRatio=.96, ClkHour=23, ClkMin=8, ClkDate='22 OCT 2281', HcIsActive=1, HcWaterLeft=18, HcFoodLeft=55, HcSleepLeft=38, LimbLArm=.5, LimbHead=.45, ArmorHasCnd=1, ArmorCndRatio=.22,
                 StIsSneaking=1, SneakLevel=0, SneakMeter=0, EnemyHPRatio=1.0, LoadRatio=.5, **place('Vault 22', 'Mojave Wasteland', 999))
        self.set(**quest('There Stands the Grass', 'Find the data on the vault\'s research'))
        self.st.stock(SneakText='HIDDEN', EnemyName='Legion Assassin')

    def events(self):
        S = self.set
        hp = lambda v: (lambda: self.ramp('EnemyHPRatio', .25, v))
        return [(.3, lambda: self.age('LocAge')), (1.7, lambda: self.warn(1, 'DETECTED')), (2.5, lambda: self.warn(2, 'CAUTION')), (3.6, lambda: self.warn(3, 'DANGER')), (3.7, self.angry), (4.1, lambda: S(EnemyIsActive=1)),
                (4.7, self.shot), (4.8, hp(.62)), (5.3, lambda: self.hit(30)), (5.8, self.shot), (5.9, hp(.3)), (6.3, lambda: self.hit(42)), (6.35, lambda: S(LimbLArm=0, StIsSneaking=0)), (6.35, lambda: self.card('Left arm crippled', '', 2, 2)),
                (6.9, self.shot), (7.0, hp(0.0)), (7.05, lambda: self.age('EnemyKillAge')), (7.3, lambda: S(EnemyIsActive=0)), (7.6, self.up)]

    def warn(self, n, word):
        self.set(SneakLevel=n)
        self.ramp('SneakMeter', .5, n)
        self.st.stock(SneakText=word)

    def angry(self):
        for t in self.s.things:
            if t.who == 'person':
                t.hostile = 1
        self.set(StInCombat=1)

    def up(self):
        self.s.things = [t for t in self.s.things if t.who != 'person']
        self.st.stock(XPLevelUp='Welcome to', XPLevel='12', XPGain='150')
        self.set(XPLevelUpActive=1, XPIsActive=1, XPRatio=.08, StInCombat=0)

    def more(self, d):
        d['EnemyScreenX'] = 935 - np.tan(np.radians(self.look)) * SX / 2 / np.tan(np.radians(37.5)) * ZOOM
        d['EnemyScreenY'] = 276


SCENES = [Day, Night]
FADE = 10


def frames(repo, stand, back, pick):
    """(number, picture) for the frames pick(n) wants; every frame is simulated, also those not drawn"""
    n = 0
    for S in SCENES:
        N = int(S.length * FPS)
        if not any(pick(n + i) for i in range(N)):
            n += N
            continue
        s = S(repo, stand, back)
        for i in range(N):
            s.step()
            if pick(n):
                k = min((i + 1) / FADE, (N - i) / FADE, 1.0)
                im = s.frame()
                yield n, im if k >= 1 else (im.astype(np.uint16) * int(k * 256) >> 8).astype(np.uint8)
            n += 1
        bad = s.s.errors + sorted(s.s.missing)
        if bad:
            print(S.__name__, bad, flush=True)


def part(a):
    repo, stand, back, out, lo, hi = a
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (SX, SY), '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p',
                          '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-threads', '1', out], stdin=subprocess.PIPE)
    for _, im in frames(repo, stand, back, lambda n: lo <= n < hi):
        p.stdin.write(im.tobytes())
    p.stdin.close()
    return p.wait()


def main():
    repo, stand, back, out = sys.argv[1:5]
    total = sum(int(S.length * FPS) for S in SCENES)
    if '--sheet' in sys.argv:
        every = int(sys.argv[sys.argv.index('--sheet') + 1])
        ims = [Image.fromarray(im).resize((800, 450), Image.LANCZOS) for _, im in frames(repo, stand, back, lambda n: n % every == every // 2)]
        sh = Image.new('RGB', (804 * 3, 454 * ((len(ims) + 2) // 3)))
        for i, im in enumerate(ims):
            sh.paste(im, (804 * (i % 3), 454 * (i // 3)))
        sh.save(out)
        return
    k = 4
    cut = [total * i // k for i in range(k + 1)]
    names = ['%s.%d.mp4' % (out, i) for i in range(k)]
    with mp.get_context('fork').Pool(k) as pool:
        print(pool.map(part, [(repo, stand, back, names[i], cut[i], cut[i + 1]) for i in range(k)], 1))
    with open(out + '.txt', 'w') as f:
        f.writelines("file '%s'\n" % os.path.abspath(n) for n in names)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', out + '.txt', '-c', 'copy', '-movflags', '+faststart', out], check=True)
    for n in names + [out + '.txt']:
        os.remove(n)
    print(total, 'frames', os.path.getsize(out) // 1000, 'KB')


if __name__ == '__main__':
    main()
