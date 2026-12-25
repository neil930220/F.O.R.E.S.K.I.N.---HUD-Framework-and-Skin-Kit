#!/usr/bin/env python3
"""The sounds of J.E.R.K.: which file belongs to what, how much quieter, and when. The files are made by sfx.py.

  sounds.py                the script Sounds.gek
  sounds.py list OUT.wav   all of them one after the other, as loud against each other as in the game"""
import json, os, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
UDF = os.path.join(HERE, '..', 'NVSE', 'user_defined_functions', 'JERK')
# group: name, switch (0 device, 1 handling, 2 electric, 3 hum), its files under Data\Sound\ and the dB taken off each (sfx.py)
SFX = json.load(open(os.path.join(HERE, 'sfx.json')))
GROUPS = [(g, k, [('fx\\jerk\\%s.wav' % (g if SFX[g][1] == 1 else '%s_%d' % (g, i + 1)), SFX[g][0]) for i in range(SFX[g][1])]) for g, k in (
    ('heavy', 0), ('light', 0), ('press', 0), ('release', 0), ('hum', 3), ('hum_low', 3), ('s_hum', 3), ('k_draw', 1), ('s_draw', 1), ('k_stow', 1), ('s_stow', 1), ('turn', 1), ('flicker', 2), ('low', 2), ('dead', 2), ('back', 2), ('full', 2))]
G = {q[0]: i for i, q in enumerate(GROUPS)}
FIRST = np.cumsum([0] + [len(q[2]) for q in GROUPS]).tolist()              # slot of each group's first sound
VARY = 7                                                                # the groups below this one (the strokes) also change their pitch a little
PITCH = (-6, 4)                                                         # trait 2 of a sound form: a step up is 1 percent, one down half a percent
SWELL = dict(hum=0.24, hum_low=0.24, s_hum=0.13)                         # the generator's hum is loudest so long after its start: at the hit, at the end of a squeeze
HIT = 0.10                                                              # the hits of the Kinetic: before it the springs creak
LEAD = 0.09                                                             # the ratchets are loudest so long after their start: that is when the lever is home
# what is heard in the clips around the strokes: seconds, group
CUES = dict(
    Kinetic=dict(Draw=[(0.0, 'k_draw'), (0.60 - HIT, 'light')], Inspect=[(0.10, 'turn')], Look=[(0.08, 'turn')], Stow=[(0.0, 'k_stow')]),
    Squeeze=dict(Draw=[(0.0, 's_draw'), (1.03, 'release')], Inspect=[(0.10, 'turn')], Look=[(0.08, 'turn')], Stow=[(0.0, 's_stow')]))


def pack(cues):
    """[(seconds, group)] -> numbers for the scripts: milliseconds * 100 + group, in order"""
    return [int(round(t * 1000)) * 100 + G[g] for t, g in sorted(cues, key=lambda c: (round(c[0] * 1000), G[c[1]]))]


def lines(q, var, name='aHSFA', extra='aHSFB'):
    """script lines that put a list of numbers into an AuxVar, 20 to a line"""
    out = []
    for i in range(0, len(q), 20):
        out.append('\tLet %s := Ar_List %s' % (name if i == 0 else extra, ', '.join(map(str, q[i:i + 20]))))
        if i: out.append('\tAr_Cat %s %s' % (name, extra))
    return out + ['\tPlayerRef.AuxVarSetFromArr "%s" %s' % (var, name)]


def script():
    n = FIRST[-1]; k = 0; out = ['Array_Var aHSFA', 'Int iHSFDb', 'Int iHSFHu', 'Int iHSFI', 'Ref rHSFFn', 'Ref rHSFS', '', 'Begin Function { iHSFDb, iHSFHu }', '',
        "\t; made by jerk/tools/sounds.py: a form for each sound (Clone.gek), every one so many dB quieter and iHSFDb",
        '\t; more for the master volume, the hum iHSFHu on top. *JERKSr the forms, *JERKSo the first one of each group, *JERKSn how many it has, *JERKSl the',
        '\t; one that was heard last. The forms live until the game is closed: they are made again only when one is gone',
        '\tIf Eval (PlayerRef.AuxVarSize "*JERKSr") == %d' % n, '\t\tLet iHSFI := 0', '\t\tWhile iHSFI < %d' % n, '\t\t\tLet rHSFS := PlayerRef.AuxVarGetRef "*JERKSr" iHSFI',
        '\t\t\tIf Eval !(IsFormValid rHSFS)', '\t\t\t\tPlayerRef.AuxVarErase "*JERKSr"', '\t\t\t\tLet iHSFI := %d' % n, '\t\t\tEndIf', '\t\t\tLet iHSFI += 1', '\t\tLoop',
        '\tElse', '\t\tPlayerRef.AuxVarErase "*JERKSr"', '\tEndIf', '\tLet rHSFFn := CompileScript "JERK\\Clone.gek"']
    for g, (name, _, files) in enumerate(GROUPS):
        out.append('\t; %d %s' % (g, name))
        for f, q in files: out.append('\tCall rHSFFn %d "%s" (%d + iHSFDb%s)' % (k, f, q, ' + iHSFHu' if name in SWELL else '')); k += 1
    out += lines(FIRST[:-1], '*JERKSo') + lines([len(q[2]) for q in GROUPS], '*JERKSn') + lines([0] * len(GROUPS), '*JERKSl') + ['\tLet aHSFA := Ar_Null', '', 'End', '']
    open(os.path.join(UDF, 'Sounds.gek'), 'w').write('\n'.join(out)); print('Sounds.gek: %d sounds in %d groups' % (n, len(GROUPS)))


# ---- the files, for the preview --------------------------------------------------------------------------------------------------
RATE = 44100


def load(name):
    w = wave.open(os.path.join(HERE, '..', 'sound', *name.split('\\'))); assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2), name
    return np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768


class Player:
    """what Sound.gek does: never the same variant twice in a row, a little pitch for the strokes"""

    def __init__(self, seed=1): self.rng = np.random.default_rng(seed); self.last = [0] * len(GROUPS); self.got = {}; self.log = []; self.charge = 50.0

    def play(self, mix, t, group, which=None):
        """adds a sound to the mix at t seconds; which: this one of the group"""
        g = G[group] if isinstance(group, str) else group; files = GROUPS[g][2]; i = 0
        if len(files) > 1: i = int(self.rng.integers(len(files) - 1)); i += i >= self.last[g]; i = i if which is None else which; self.last[g] = i
        f, q = files[i]; x = self.got.setdefault(f, None)
        if x is None: x = self.got[f] = load(f)
        if g < VARY: v = self.rng.uniform(*PITCH); v = int(v * 0.5 + self.charge * 0.12 if GROUPS[g][0] in SWELL else v); s = 1 + v * (0.01 if v > 0 else 0.005); x = np.interp(np.arange(0, len(x) - 1, s), np.arange(len(x)), x)
        a = int(round(t * RATE)); n = min(len(x), len(mix) - a); mix[a:a + n] += x[:n] * 10 ** (-q / 20); self.log.append((t, GROUPS[g][0], os.path.basename(f.replace('\\', '/'))))


def wav(path, x, gain=1.0):
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((np.clip(x * gain, -1, 1) * 32767).astype('<i2').tobytes()); w.close()


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    if what == 'list':
        n = FIRST[-1]; mix = np.zeros(int((n * 0.9 + 1) * RATE)); k = 0
        for name, _, files in GROUPS:
            for f, q in files: x = load(f) * 10 ** (-q / 20); a = int(k * 0.9 * RATE); mix[a:a + len(x)] += x; print('%5.1f s  %-11s %s' % (k * 0.9, name, f)); k += 1
        wav(sys.argv[2], mix, 2.0)
    else: script()


if __name__ == '__main__': main()
