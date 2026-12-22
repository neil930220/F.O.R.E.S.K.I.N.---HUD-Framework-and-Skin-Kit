"""The skin in motion, without the game: a small story is played to the simulator frame by frame (the skin's own scripts and formulas do
the rest) and drawn over backdrop.py's desert. Not a recording of the game.

    python film.py <repo> <folder with bd_day.png, bd_night.png> <out.mp4>       about a minute on four cores
    python film.py <repo> <folder> <out.png> --sheet 24                          one frame in every 24, small, on a sheet
    python film.py <repo> <folder> <out dir> --at 5.1 6.2 19                     whole frames at these seconds"""
import math
import multiprocessing as mp
import os
import subprocess
import sys

import numpy as np
from PIL import Image

import preview as pv
from preview import P, SX, SY

FPS = 30
GLOW = {}


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def track(keys, t):
    """(time, value) pairs, eased between"""
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t < t1:
            return a + (b - a) * ease((t - t0) / (t1 - t0))
    return keys[-1][1]


def glow(col, cx, cy, r):
    """light from the muzzle"""
    k = (col, cx, cy, r)
    if k not in GLOW:
        y, x = np.mgrid[0:SY // 8, 0:SX // 8] * 8.0
        a = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / r ** 2)[..., None] * np.array(col, float)
        GLOW[k] = np.asarray(Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((SX, SY), Image.BILINEAR)).astype(np.uint16)
    return GLOW[k]


class Scene:
    base, back, length, heading, todo, flash = None, None, 0, [(0, 0)], [], ((90, 62, 24), 1500, 1200, 620)

    def __init__(self, repo, folder):
        self.st = pv.stage(repo)
        self.s = self.st.s
        state = {k: v for k, v in dict(self.base['state'], **self.begin).items() if not k.startswith('Ntf')}
        pv.play(self.st, dict(self.base, state=state))
        self.bg = pv.backdrop(os.path.join(folder, self.back)) if folder else None
        self.t, self.n = 0.0, 0
        self.ages, self.ramps, self.fx, self.things = {}, [], [], []
        self.pulse = self.kick = self.shake = self.light = 0.0
        self.left = sorted(self.events(), key=lambda e: e[0])

    begin = {}

    def get(self, k):
        return self.st.raw[k]

    def set(self, **k):
        self.st.state(**k)

    def age(self, *n):
        for k in n:
            self.ages[k] = self.t

    def ramp(self, name, sec, to):
        self.ramps = [r for r in self.ramps if r[0] != name] + [(name, self.t, sec, self.get(name), to)]

    # ---- what can happen
    def page(self, title, sub='', cat=0, **k):
        """a page comes out of the printer, the others move down"""
        self.things = [dict(dict(Title=title, Sub=sub, Cat=cat, Icon=' ', Glyph=cat, Hue=0, Spin=0), born=self.t, **k)] + self.things[:3]

    def shot(self, use=1):
        if self.get('AmmoClip') > 0:
            self.set(AmmoClip=self.get('AmmoClip') - use)
            self.age('AmmoRecent')
            self.kick, self.light = 1.0, 1.0

    def reload(self):
        n = min(self.get('WpnClipSize') - self.get('AmmoClip'), self.get('AmmoReserve'))
        self.set(AmmoClip=self.get('AmmoClip') + n, AmmoReserve=self.get('AmmoReserve') - n)
        self.age('AmmoRecent')

    def hit(self, hp, angle):
        a = object()
        self.s.angles[a] = angle
        self.s.event('OnHit', 'playerref', a)
        self.pulse = max(self.pulse, min(max(hp / self.get('HPMax') * 6, 0.25), 1.0))
        self.set(HPCur=max(self.get('HPCur') - hp, 0))
        self.age('HPRecent')
        self.shake = max(self.shake, hp / 60)

    def xp(self, gain, a, b, lv):
        self.st.stock(XPGain='+%d' % gain, XPLevel=str(lv), XPNextLevel=str(lv + 1))
        self.set(XPIsActive=1, XPRatio=a)
        self.ramp('XPRatio', 1.3, b)

    def effect(self, name, sec=None, kind=0):
        self.fx.append((name, kind, None if sec is None else self.t + sec))

    # ---- one frame on
    def step(self):
        dt = 1.0 / FPS
        self.t += dt
        self.n += 1
        while self.left and self.left[0][0] <= self.t:
            self.left.pop(0)[1](self)
        d = {n: self.t - b for n, b in self.ages.items()}
        for name, t0, sec, a, b in self.ramps:
            v = a + (b - a) * min((self.t - t0) / sec, 1.0)
            d[name] = v if name.endswith(('Ratio', 'Rate')) else round(v)
        self.ramps = [r for r in self.ramps if self.t < r[1] + r[2]]
        self.pulse = max(self.pulse - 2 * dt, 0.0)
        d.update(HitPulse=self.pulse, Flicker=int(self.s.now / 60) % 4, Blink=int(self.s.now / 400) % 2)
        for i in range(4):
            for k in ('Title', 'Sub', 'Cat', 'Icon', 'Glyph', 'Hue', 'Spin'):
                d['Ntf%d%s' % (i, k)] = self.things[i][k] if i < len(self.things) else (' ' if k in ('Title', 'Sub', 'Icon') else 0)
            d['Ntf%dAge' % i] = self.t - self.things[i]['born'] if i < len(self.things) else 999
        self.fx = [f for f in self.fx if f[2] is None or f[2] > self.t]
        rows = sorted(self.fx, key=lambda f: (f[1] == 0, f[2] or 1e9))
        d.update(pv.effects(*[(n, ' ' if e is None else '%d:%02d' % divmod(math.ceil(e - self.t), 60), k, None if e is None else e - self.t) for n, k, e in rows]))
        h = track(self.heading, self.t)
        d['PlayerHeading'] = (self.north + h) % 360
        self.look = h
        self.kick *= 0.72
        self.shake *= 0.84
        self.light *= 0.35
        self.more(d)
        self.st.state(**d)
        for i in range(4):
            if i >= len(self.things):
                self.s.set(**{'Ntf%dOn' % i: 0})
        self.s.tick(1000.0 / FPS)
        if self.n % 3 == 0:
            self.st.refit()

    north = 0

    def more(self, d):
        pass

    def bob(self):
        return 0.0

    def eyes(self):
        """what stands behind the HUD"""
        j = self.shake * 26
        im = pv.view(self.bg, self.look + math.sin(self.t * 71) * j * 0.02, self.bob() - self.kick * 9 + math.sin(self.t * 93) * j)
        if self.light > 0.3:
            c, x, y, r = self.flash
            im = (im.astype(np.uint16) + (glow(c, x, y, r) * int(self.light * 256) >> 8)).clip(0, 255).astype(np.uint8)
        return im

    def frame(self):
        return self.st.d.frame(self.eyes())


def at(t, f, *a, **k):
    return t, lambda s: getattr(s, f)(*a, **k)


class Day(Scene):
    """a walk, a magazine, two hits, a kill, a new magazine, bad water, a stimpak, a telegram"""
    base, back, length, north = pv.DAY, 'bd_day.png', 17.6, 26
    begin = dict(HPCur=196, APCur=85, RadValue=90, AmmoClip=20, LocAge=999, FxCount=0)
    heading = [(0, 0), (1.5, 0), (2.6, 7), (3.4, 7), (4.7, 6), (5.1, -9), (6.4, -8), (8.0, -3), (9.6, 4), (12, 5), (13.6, 0), (18, 0)]

    def events(self):
        self.st.markers([(self.north - 24, 0, 0, 4, 140, 0), (self.north + 17, 0, 1, 18, 60, 0), (self.north + 33, 0, 0, 8, 200, 0)])
        self.effect('Bighorner Steak', 48)
        e = [at(0.35, 'page', 'Goodsprings Source', 'Discovered', 5), at(0.35, 'age', 'LocAge'),
             at(1.0, 'page', '5.56mm Round x24', 'Added', 3, Icon=P + 'prompt_container.dds'),
             at(1.7, 'set', TgtOn=0), at(2.9, 'set', StIsAiming=1, StInCombat=1)]
        e += [at(3.2 + 0.115 * i, 'shot') for i in range(15)]
        e += [at(5.0, 'hit', 24, -70), at(6.0, 'hit', 78, 0), at(6.1, 'page', 'Left arm crippled', '', 2, Hue=1), at(6.1, 'set', LimbLArm=0, LimbTorso=.7)]
        e += [at(6.5 + 0.13 * i, 'shot') for i in range(4)]
        e += [at(7.15, 'age', 'EnemyKillAge'), at(7.3, 'xp', 150, .52, .81, 11), at(8.2, 'set', StIsAiming=0), at(8.9, 'reload'), at(9.4, 'set', StInCombat=0), at(10.4, 'set', XPIsActive=0),
              at(9.6, 'ramp', 'RadRate', .5, 38.0), at(9.6, 'ramp', 'RadValue', 2.5, 310), at(9.6, 'age', 'RadRecent'), at(12.1, 'ramp', 'RadRate', .3, 0.0),
              at(12.4, 'effect', 'Stimpak', 6), at(12.4, 'effect', 'Med-X', 240), at(12.4, 'ramp', 'HPCur', 2.6, 188), at(12.4, 'set', LimbLArm=.6),
              at(12.5, 'page', 'Stimpak, Med-X', 'Used', 3, Icon=P + 'prompt_item.dds'),
              at(13.5, 'set', Qst0Done=1), at(13.9, 'set', Qst1Done=1),
              at(14.4, 'set', NtfBOn=1, NtfBKind=1, NtfBTitle='QUEST COMPLETED', NtfBName='Back in the Saddle'), at(14.4, 'age', 'NtfBAge'), at(17.2, 'set', NtfBOn=0)]
        return e

    def more(self, d):
        if self.get('RadRate') > 0:
            self.st.stock(RadRateText='+%d' % round(self.get('RadRate')), RadRateLabel='RADS')
        if self.t > 8:
            d['ClkMin'] = 38
        d['APCur'] = round(track([(0, 85), (3.2, 85), (5.0, 58), (6.4, 40), (8.4, 34), (12, 70), (14, 85)], self.t))

    def bob(self):
        w = 1 - ease((self.t - 2.2) / 0.6) + ease((self.t - 9.6) / 0.6) * (1 - ease((self.t - 13) / 0.8))
        return w * 7 * math.sin(self.t * 11.5) + 22 * (track([(8.2, 0), (8.5, 1), (8.8, 1), (9.1, 0)], self.t) if self.t > 8.2 else 0)


class Night(Scene):
    """sneaking up on the wrong one"""
    base, back, length, north = pv.NIGHT, 'bd_night.png', 9.4, 344
    flash = ((40, 120, 60), 1500, 1150, 700)
    begin = dict(HPCur=71, AmmoClip=4, StInCombat=0, SneakLevel=0, SneakAlert=0, EnemyIsActive=0, EnemyHPRatio=1.0, LimbLArm=.5)
    heading = [(0, 6), (1.2, 6), (2.6, 0), (4.2, -1), (5.0, -8), (10, -8)]

    def events(self):
        self.st.markers([(self.north - 8, 1, 0, 19, 12, 1), (self.north - 31, 1, 0, 19, 40, 1), (self.north + 14, 0, 1, 18, 260, 0)])
        self.st.stock(SneakText='HIDDEN')
        self.effect('Cazador Poison', 8, 1)
        self.effect('Psycho', 135)
        return [at(1.9, 'warn', 1, 'DETECTED', 0), at(2.6, 'warn', 2, 'CAUTION', 1), at(3.8, 'warn', 3, 'DANGER', 1), at(3.9, 'set', StInCombat=1), at(4.2, 'set', EnemyIsActive=1),
                at(4.7, 'shot'), at(4.8, 'ramp', 'EnemyHPRatio', .25, .66), at(5.4, 'shot'), at(5.5, 'ramp', 'EnemyHPRatio', .25, .37), at(5.9, 'hit', 26, 60), at(6.3, 'shot'),
                at(6.4, 'ramp', 'EnemyHPRatio', .25, .11), at(6.9, 'hit', 45, -10), at(6.95, 'set', LimbLArm=0, StIsSneaking=0), at(7.5, 'set', EnemyIsActive=0)]

    def warn(self, n, word, alert):
        self.set(SneakLevel=n, SneakAlert=alert)
        self.st.stock(SneakText=word)

    def more(self, d):
        d['EnemyScreenX'] = 935 - np.tan(np.radians(self.look)) * SX / 2 / np.tan(np.radians(37.5)) * pv.ZOOM
        d['ClkMin'] = 8


SCENES = [Day, Night]
FADE = 9                                                # frames in which the tube goes on or off


def tube(im, k):
    """a tube switched off: the picture falls together to a line (k 1 .. 0)"""
    if k >= 1:
        return im
    h = max(int(SY * k ** 2.2), 4)
    w = SX if k > .3 else max(int(SX * k / .3), 8)
    a = np.zeros_like(im)
    s = np.asarray(Image.fromarray(im).resize((w, h), Image.BILINEAR)).astype(np.uint32)
    s = (s * int(256 + 700 * (1 - k)) >> 8) + int(150 * (1 - k))
    y, x = (SY - h) // 2, (SX - w) // 2
    a[y:y + h, x:x + w] = s.clip(0, 255)
    return a


def frames(repo, folder, pick):
    """(number, picture) for the frames pick(n) wants; every frame is simulated, also those not drawn"""
    n = 0
    for S in SCENES:
        N = int(S.length * FPS)
        if not any(pick(n + i) for i in range(N)):
            n += N
            continue
        sc = S(repo, folder)
        for i in range(N):
            sc.step()
            if pick(n):
                k = min((i + 1) / FADE, (N - i) / FADE, 1.0)
                yield n, tube(sc.frame(), k)
            n += 1
        bad = [e for e in sc.s.errors if 'IsInInterior' not in e] + sorted(sc.s.missing)
        if bad:
            print(S.__name__, bad, flush=True)


def part(a):
    repo, folder, out, lo, hi = a
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (SX, SY), '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'fast',
                          '-crf', '20', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv',
                          '-threads', '1', out], stdin=subprocess.PIPE)
    for _, im in frames(repo, folder, lambda n: lo <= n < hi):
        p.stdin.write(im.tobytes())
    p.stdin.close()
    return p.wait()


def main():
    repo, folder, out = sys.argv[1:4]
    total = sum(int(S.length * FPS) for S in SCENES)
    if '--at' in sys.argv:
        want = {int(float(a) * FPS) for a in sys.argv[sys.argv.index('--at') + 1:]}
        for n, im in frames(repo, folder, lambda n: n in want):
            Image.fromarray(im).save(os.path.join(out, 'film_%05.2f.png' % (n / FPS)))
        return
    if '--sheet' in sys.argv:
        every = int(sys.argv[sys.argv.index('--sheet') + 1])
        ims = [Image.fromarray(im).resize((640, 360), Image.LANCZOS) for _, im in frames(repo, folder, lambda n: n % every == every // 2)]
        cols = 4
        sh = Image.new('RGB', (644 * cols, 364 * ((len(ims) + cols - 1) // cols)))
        for i, im in enumerate(ims):
            sh.paste(im, (644 * (i % cols), 364 * (i // cols)))
        sh.save(out)
        print(len(ims), 'of', total)
        return
    k = 4
    cut = [total * i // k for i in range(k + 1)]
    names = ['%s.%d.mp4' % (out, i) for i in range(k)]
    with mp.get_context('fork').Pool(k) as pool:
        print(pool.map(part, [(repo, folder, names[i], cut[i], cut[i + 1]) for i in range(k)], 1))
    with open(out + '.txt', 'w') as f:
        f.writelines("file '%s'\n" % os.path.abspath(n) for n in names)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', out + '.txt', '-c', 'copy', '-movflags', '+faststart', out], check=True)
    for n in names + [out + '.txt']:
        os.remove(n)
    print(total, 'frames', os.path.getsize(out) // 1000, 'KB')


if __name__ == '__main__':
    main()
