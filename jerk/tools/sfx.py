#!/usr/bin/env python3
"""The sound files of J.E.R.K., cut and mixed from generated raw takes (ElevenLabs, not in the repo) into jerk/sound/fx/jerk/*.wav:
one channel, 44.1 kHz, 16 bit. Bald's choice for the hits: the deep dull thunk, with a little of the rattling one under it.

  sfx.py            all files, one line for each, and sfx.json: group -> [dB the game has to take off, how many files]
  sfx.py sheet OUT  a picture of them
JERK_RAW = the folder with the takes (k_heavy_a1.mp3 ... and raw2/)"""
import json, os, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get('JERK_RAW') or os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'HSF_dev_attic', 'jerk-sfx-in'))
OUT = os.path.join(HERE, '..', 'sound', 'fx', 'jerk')
R = 44100
# how loud each group is heard in the game (loudest 50 ms, dB): the levels of the first set, which were the game's own sounds
# Then: the thunk alone 5.5 dB down (Bald: the drum lower), the springs and the hum on top
LEVEL = dict(heavy=-28.7, light=-34.5, hum=-32.0, hum_low=-36.0, s_hum=-34.0, press=-24.4, release=-30.3, k_draw=-28.2, s_draw=-28.2, k_stow=-28.8, s_stow=-28.6, turn=-29.7, flicker=-33.7, low=-27.0, dead=-24.7, back=-25.4, full=-25.9)


def rms(x, s): w = max(1, int(s * R)); return np.sqrt(np.convolve(x * x, np.ones(w) / w, 'same'))
def db(v): return 20 * np.log10(np.maximum(v, 1e-9))


def band(x, lo=0.0, hi=0.0, n=2):
    """quieter under lo and over hi, 6 n dB an octave, nothing moved in time"""
    F = np.fft.rfft(x, 2 * len(x)); f = np.fft.rfftfreq(2 * len(x), 1 / R); h = np.ones(len(f))
    if lo: h *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** (2 * n))
    if hi: h *= 1 / np.sqrt(1 + (f / hi) ** (2 * n))
    return np.fft.irfft(F * h)[:len(x)]


def heard(x):
    """the loudest 50 ms, about as the ear weighs it (K curve): 4 dB more over 1.5 kHz, no rumble"""
    x = np.concatenate([np.zeros(2205), x, np.zeros(2205)]); F = np.fft.rfft(x, 2 * len(x)); f = np.fft.rfftfreq(2 * len(x), 1 / R)
    h = (1 + 10 ** 0.2 * (f / 1500) ** 2) / (1 + (f / 1500) ** 2) * f * f / (f * f + 38 ** 2)
    return float(db(rms(np.fft.irfft(F * h), 0.05).max()))


def take(name, a, b, fade=0.05, rise=0.002, lo=45.0, hi=0.0, speed=1.0, _got={}):
    """seconds a..b of a take at the same loudness for all; a take whose channels do not add up gives its louder one"""
    if name not in _got:
        p = next(q for q in (os.path.join(RAW, name + '.mp3'), os.path.join(RAW, 'raw2', name + '.mp3'), os.path.join(RAW, 'raw3', name + '.mp3')) if os.path.exists(q))
        s = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True, check=True).stdout, '<f4').reshape(-1, 2).astype(float)
        _got[name] = s.mean(1) if np.corrcoef(s[:, 0], s[:, 1])[0, 1] > 0.6 else s[:, int((s[:, 1] ** 2).sum() > (s[:, 0] ** 2).sum())]
    x = band(_got[name], lo, hi); i, j = int(round(a * R)), int(round(b * R)); x = np.concatenate([np.zeros(max(0, -i)), x[max(0, i):max(0, j)]])
    if speed != 1: x = np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), x)
    x = x.copy(); k = max(2, int(rise * R)); x[:k] *= np.linspace(0, 1, k); k = min(len(x), int(fade * R)); x[-k:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k))
    return x * 10 ** (-heard(x) / 20)


def mix(*parts):
    """(sound, seconds, dB) on top of each other"""
    n = max(int(t * R) + len(x) for x, t, _ in parts); y = np.zeros(n)
    for x, t, q in parts: i = int(t * R); y[i:i + len(x)] += x * 10 ** (q / 20)
    return y


def under(x, first=-14.0, then=-5.0, at=0.045):
    """a rattle under a thunk: held down while the thunk hits, then up"""
    t = np.arange(len(x)) / R; return x * 10 ** (np.interp(t, [0, at * 0.4, at], [first, first, then]) / 20)


HIT = 0.10                                                              # sounds.HIT: the thunk so long after the start


def spring(creak, c, twang, speed=1.0, dc=-7.0, dt=-3.0):
    """the springs around the hit: a creak while they are squashed (loudest at c in its take, 25 ms before the hit), the twang from the
    hit on, short"""
    a = take(creak, c - 0.075, c + 0.055, 0.04, rise=0.03, lo=300, hi=4500); b = take(twang, 0.0, 0.26 * speed, 0.16, rise=0.001, lo=500, hi=5500, speed=speed); t = np.arange(len(b)) / R
    return (a, 0.0, dc), (b * np.exp(-t / 0.12), HIT, dt)


def heavy(body, a, tail, b, springs, hi=3800):
    """the dull thunk (starts at a), short and without its boom, the rattle of set B under it (its hit at b), the springs; heard as
    loud as LEVEL says when the thunk alone is at 0 dB"""
    return mix((take(body, a - 0.003, a + 0.13, 0.09, lo=170), HIT - 0.003, 0), (under(take(tail, b - 0.003, b + 0.217, 0.14, lo=250, hi=hi), -16, -8), HIT - 0.003, 0), *springs)


def light(body, a, tail, b, springs, hi=900):
    """the same machine, hardly touched: the thunk without its edge, a faint ring, less of the springs"""
    return mix((take(body, a - 0.003, a + 0.12, 0.08, rise=0.006, lo=150, hi=hi), HIT - 0.003, 0), (take(tail, b - 0.003, b + 0.20, 0.13, lo=300, hi=3000), HIT - 0.003, -10), *springs)


def press(name, home, end=0.15, speed=1.0, teeth=-5.0):
    """the ratchet; the lever is home at `home` = 0.09 s into the sound (sounds.LEAD), the teeth before it are held down"""
    x = take(name, home - 0.09 * speed, home + end * speed, 0.10, rise=0.008, hi=5000, speed=speed); t = np.arange(len(x)) / R
    return x * 10 ** (np.interp(t, [0.070, 0.082], [teeth, 0]) / 20)


def dying(name, a, b, dur=0.36, to=0.3):
    """a hum that runs down: slower and weaker to nothing"""
    x = take(name, a, b, 0.01, rise=0.01, hi=2600); t = np.arange(int(dur * R)) / R; pos = np.cumsum(1 + (to - 1) * (t / dur) ** 0.8); x = np.interp(pos, np.arange(len(x)), x)
    k = 441; x[:k] *= np.linspace(0, 1, k); return x * np.cos(t / dur * np.pi / 2) ** 0.8


def hum(name, a, b, pitch, dur, top, turns=((0, 0.80), (1, 1.12), (3, 0.72)), hi=2200, start=0.0):
    """the generator: a steady hum (seconds a..b of a take, joined to itself), that swells to the stroke at `top` seconds, faster as it
    does, and runs down after it. turns: speed at 0 the start, 1 the stroke, 3 the end"""
    x = take(name, a, b, 0.002, lo=70, hi=hi); k = int(0.12 * R); w = np.linspace(0, np.pi / 2, k); body = x[k:-k].copy(); join = x[-k:] * np.cos(w) + x[:k] * np.sin(w); loop = np.concatenate([body, join])
    t = np.arange(int(dur * R)) / R; at = {0: 0.0, 1: top, 3: dur}; s = np.interp(t, [at[q] for q, _ in turns], [v for _, v in turns]); s = np.convolve(np.pad(s, 1000, 'edge'), np.ones(2001) / 2001, 'valid') * pitch
    y = np.interp((np.cumsum(s) + start * R) % len(loop), np.arange(len(loop) + 1), np.append(loop, loop[0]))
    up = np.sin(np.clip(t / top, 0, 1) * np.pi / 2) ** 2; down = np.where(t > top, np.exp(-(t - top) / ((dur - top) / 2.6)), 1); y = y * up * down * np.clip((dur - t) / 0.15, 0, 1); return y * 10 ** (-heard(y) / 20)


def ring(x, hold=0.03, tau=0.07): t = np.arange(len(x)) / R; return x * np.exp(-np.maximum(t - hold, 0) / tau)


def files():
    """name -> list of variants"""
    low = lambda s: take('low3', 0.058, 0.115, 0.03, hi=3200, speed=s)
    return dict(
        heavy=[heavy('k_heavy_c4', 0.1315, 'k_heavy_b3', 0.1112, spring('spring_b3', 0.295, 'spring_a4')), heavy('k_heavy_a4', 0.1457, 'k_heavy_b2', 0.0988, spring('spring_b2', 0.279, 'spring_a2')),
               heavy('k_heavy_a1', 0.0, 'k_heavy_b4', 0.1133, spring('spring_b4', 0.502, 'spring_a1')), heavy('k_heavy_c3', 0.1840, 'k_heavy_b3', 0.1112, spring('spring_b2', 0.279, 'spring_a4', 1.07), 3000),
               heavy('k_heavy_a2', 0.0, 'k_heavy_b2', 0.0988, spring('spring_b3', 0.295, 'spring_a2', 0.92), 3000)],
        light=[light('k_heavy_c2', 0.0975, 'k_light1', 0.160, spring('spring_b2', 0.279, 'spring_a4', 0.95, -8, -9)), light('k_heavy_a4', 0.1457, 'k_light4', 0.190, spring('spring_b3', 0.295, 'spring_a2', 1.0, -8, -9)),
               light('k_heavy_c3', 0.1840, 'k_light2', 0.090, spring('spring_b4', 0.502, 'spring_a1', 0.95, -8, -9))],
        hum=[hum('hum_a3', 0.2, 3.8, q, 1.0, 0.24, start=v, hi=2600) for q, v in ((1.0, 0.0), (1.03, 1.2), (0.98, 2.3))],
        hum_low=[hum('hum_a3', 0.2, 3.8, q, 1.0, 0.24, start=v, hi=2000, turns=((0, 0.72), (1, 0.92), (3, 0.66))) for q, v in ((1.0, 0.6), (1.03, 1.9))],
        s_hum=[mix((hum('hum_b2', 0.2, 3.8, q, 0.85, 0.13, start=v, hi=3000), 0, 0), (hum('hum_a3', 0.2, 3.8, 1.35 * q, 0.85, 0.13, start=v, hi=2600), 0, -3)) for q, v in ((1.0, 0.0), (1.03, 1.3), (0.97, 2.4))],
        press=[press('s_press_n1', 0.160), press('s_press_n2', 0.163), press('s_press_n3', 0.128), press('s_press_n4', 0.240), mix((press('s_press_n4', 0.052, end=0.065), 0, 0), (take('s_press_n1', 0.155, 0.300, 0.10, hi=5000), 0.085, -6))],
        release=[mix((take('s_release2', 0.210, 0.300, 0.05, hi=5000), 0, 0), (take('spring_a2', 0, 0.15, 0.10, lo=700, hi=5000), 0.008, -8)), mix((take('s_release3', 0.290, 0.390, 0.05, hi=5000), 0, 0), (take('spring_a4', 0, 0.15, 0.10, lo=700, hi=5000, speed=1.1), 0.008, -8)),
                 mix((take('s_release4', 0.340, 0.430, 0.05, hi=5000), 0, 0), (take('spring_a2', 0, 0.15, 0.10, lo=700, hi=5000, speed=1.12), 0.008, -8))],
        k_draw=[take('k_draw3', 0.250, 0.900, 0.15, rise=0.02)],
        s_draw=[take('s_draw1', 0.060, 0.800, 0.10, rise=0.02)],
        k_stow=[mix((take('k_stow3', 0.150, 0.640, 0.2, rise=0.03), 0, 0), (take('k_stow1', 0.165, 0.45, 0.2, rise=0.004), 0.27, -4))],
        s_stow=[mix((take('k_stow3', 0.150, 0.400, 0.12, rise=0.03), 0, -9), (take('s_stow2', 0.080, 0.480, 0.12, rise=0.03), 0, 0))],
        turn=[take('look_n1', 0.040, 0.420, 0.14, rise=0.02), take('look_n2', 0.200, 0.530, 0.10, rise=0.03)],
        flicker=[take('flicker_n1', 0.255, 0.335, 0.04, hi=3500), take('flicker_n2', 0.250, 0.326, 0.04, hi=3500), take('flicker_n3', 0.268, 0.380, 0.06, hi=3500)],
        low=[mix((low(1.0), 0, 0), (low(0.93), 0.15, -2))],
        dead=[mix((dying('dead_n1', 0.20, 0.80), 0, -7), (take('dead_n3', 0.940, 1.060, 0.08, hi=5000), 0.35, 0))],
        back=[take('back2', 0.088, 0.230, 0.08, hi=6000)],
        full=[ring(take('full2', 0.022, 0.300, 0.10, lo=1500, hi=9000, speed=0.75))])


def main():
    if sys.argv[1:2] == ['sheet']: return sheet(sys.argv[2])
    os.makedirs(OUT, exist_ok=True); table = {}
    for g, q in files().items():
        q = [x * 10 ** ((LEVEL[g] - (0 if g in ('heavy', 'light') else heard(x))) / 20) for x in q]; top = max(np.abs(x).max() for x in q); up = int(np.floor(-1 - db(top)))      # as loud as the file can hold: the form takes `up` dB off again
        table[g] = [up, len(q)]
        for i, x in enumerate(q):
            n = '%s_%d' % (g, i + 1) if len(q) > 1 else g; y = np.round(x * 10 ** (up / 20) * 32767).astype('<i2'); w = wave.open(os.path.join(OUT, n + '.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes(y.tobytes()); w.close()
            e = db(rms(x, 0.004)); e -= e.max(); F = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / R); c = np.cumsum(F) / F.sum()
            print('%-10s %3.0f ms, off by %2d dB, heard %5.1f, peak of the file %5.1f, loudest at %3.0f ms, over -20 dB until %3.0f, half of the energy under %5.0f Hz, over 4 kHz %2.0f %%' % (
                n, len(x) / R * 1000, up, heard(x), db(np.abs(y).max() / 32767), e.argmax() / R * 1000, (len(e) - np.argmax(e[::-1] > -20)) / R * 1000, f[np.searchsorted(c, 0.5)], 100 * (1 - c[np.searchsorted(f, 4000)])))

    json.dump(table, open(os.path.join(HERE, 'sfx.json'), 'w'), indent=1)


def sheet(out):
    from PIL import Image, ImageDraw
    names = sorted(os.listdir(OUT)); W = Image.new('RGB', (4 * 464, 154 * ((len(names) + 3) // 4)), (0, 0, 0)); d = ImageDraw.Draw(W)
    for k, n in enumerate(names):
        w = wave.open(os.path.join(OUT, n)); x = np.frombuffer(w.readframes(10 ** 8), '<i2') / 32768; x = np.concatenate([x, np.zeros(max(0, int(0.8 * R) - len(x)))]); X, Y = 464 * (k % 4), 154 * (k // 4)
        S = np.array([np.abs(np.fft.rfft(x[i:i + 512] * np.hanning(512), 512)) if i + 512 <= len(x) else np.zeros(257) for i in np.linspace(0, len(x) - 512, 460).astype(int)]).T; S = np.clip((db(S) - db(S.max()) + 65) / 65, 0, 1)
        a = S[np.clip(np.geomspace(90, 16000, 100)[::-1] / (R / 512), 1, 256).astype(int)]; W.paste(Image.fromarray(np.uint8(np.stack([a * 255, a * a * 220, 240 * (1 - a) * a], -1))), (X, Y + 50))
        for i in range(460): s = x[int(i * len(x) / 460):int((i + 1) * len(x) / 460) + 1]; d.line((X + i, Y + 25 - 24 * s.max(), X + i, Y + 25 - 24 * s.min()), fill=(90, 160, 230))
        for t in np.arange(0, 0.8, 0.1): d.line((X + t * 575, Y + 45, X + t * 575, Y + 50), fill=(255, 255, 255))
        d.text((X + 3, Y + 52), n, fill=(255, 255, 255))
    W.save(out)


if __name__ == '__main__': main()
