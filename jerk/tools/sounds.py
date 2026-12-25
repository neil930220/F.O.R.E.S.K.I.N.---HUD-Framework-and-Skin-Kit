#!/usr/bin/env python3
"""The sounds of J.E.R.K.: which of the game's own files, how much quieter, and when. Nothing is copied: the scripts name the files
and the game plays them out of its archive. The preview reads them from there as well and writes only its film.

  sounds.py                the script Sounds.gek
  sounds.py measure        length, loudness, attack and brightness of each one, as it is played
  sounds.py list OUT.wav   all of them one after the other (the game's audio: keep it on this computer)"""
import os, struct, sys, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
UDF = os.path.join(HERE, '..', 'NVSE', 'user_defined_functions', 'JERK')
# group: name, switch (0 device, 1 handling, 2 electric), its files under Data\Sound\ and the dB taken off each
GROUPS = [
    ('heavy', 0, [(r'fx\phy\metal\generic_medium_l\phy_metalmedium_l_%02d.wav' % i, q) for i, q in ((1, 8), (2, 9), (3, 10), (4, 8), (5, 10))]),
    ('spring', 0, [(r'fx\npc\robotsecuritron\fwdspring\npc_securitron_fwdspring_%02d.wav' % i, q) for i, q in ((1, 12), (2, 9), (4, 7), (6, 8))]),
    ('light', 0, [(r'fx\phy\weapon\weapon_rifle_l\phy_weapon_rifle_l_01.wav', 8), (r'fx\phy\weapon\weapon_rifle_l\phy_weapon_rifle_l_02.wav', 6), (r'fx\npc\robotsecuritron\fwdspring\npc_securitron_fwdspring_03.wav', 13)]),
    ('press', 0, [(r'fx\wpn\riflemarksmancarbine\wpn_markscarb_reloadpt3.wav', 10), (r'fx\wpn\riflehunting\reload\wpn_antimaterialrifle_reloadpt1.wav', 9), (r'fx\wpn\riflehunting\reload\wpn_antimaterialrifle_reloadpt4.wav', 10),
                  (r'fx\wpn\rifleplasma\wpn_plasmarifle_reloadpt3.wav', 9), (r'fx\wpn\smg_22_silenced\wpn_silenced22smg_reloadpt2.wav', 10)]),
    ('release', 0, [(r'fx\wpn\pistollaser\wpn_laserpistol_reloadpt1.wav', 5), (r'fx\wpn\riflemarksmancarbine\wpn_markscarb_reloadpt1.wav', 12), (r'fx\wpn\357revolver\wpn_357revolver_reloadclick.wav', 15)]),
    ('cloth out', 1, [(r'fx\wpn\hand\wpn_hand_equip.wav', 0)]),
    ('Kinetic out', 1, [(r'fx\wpn\mine\wpn_mine_equip.wav', 6)]),
    ('Squeeze out', 1, [(r'fx\wpn\mine\wpn_mine_unequip.wav', 5)]),
    ('cloth in', 1, [(r'fx\wpn\hand\wpn_hand_unequip.wav', 0)]),
    ('Kinetic in', 1, [(r'fx\wpn\riflecowboy\reload\wpn_cowboyreload_04.wav', 8)]),
    ('Squeeze in', 1, [(r'fx\wpn\riflecowboy\reload\wpn_cowboyreload_01.wav', 3)]),
    ('turn', 1, [(r'fx\wpn\shotgunhunting\reload\wpn_huntingshotgun_reload_01.wav', 4)]),
    ('flicker', 2, [(r'fx\npc\mrhouse\smflicker\npc_mrhouse_smflicker_%02d.wav' % i, q) for i, q in ((1, 10), (2, 9), (4, 3))]),
    ('low', 2, [(r'fx\wpn\pistol44magnum\wpn_44revolv_reloadpt1.wav', 10)]),
    ('dead', 2, [(r'fx\obj\obj_computerterminal_powerdown.wav', 8)]),
    ('back', 2, [(r'fx\obj\switch\obj_switch_elevator.wav', 8)]),
    ('full', 2, [(r'fx\phy\weapon\casing_rifle\wpn_casings_riflelarge_14.wav', 8)])]
G = {q[0]: i for i, q in enumerate(GROUPS)}
FIRST = np.cumsum([0] + [len(q[2]) for q in GROUPS]).tolist()              # slot of each group's first sound
VARY = 5                                                                # the groups below this one (the strokes) also change their pitch a little
PITCH = (-6, 4)                                                         # trait 2 of a sound form: a step up is 1 percent, one down half a percent
LEAD = 0.09                                                             # the ratchets are loudest so long after their start: that is when the lever is home
# what is heard in the clips around the strokes: seconds, group
CUES = dict(
    Kinetic=dict(Draw=[(0.0, 'cloth out'), (0.04, 'Kinetic out'), (0.60, 'light')], Inspect=[(0.12, 'turn')], Look=[(0.10, 'turn')], Stow=[(0.0, 'Kinetic in'), (0.08, 'cloth in')]),
    Squeeze=dict(Draw=[(0.0, 'cloth out'), (0.02, 'Squeeze out'), (1.03, 'release')], Inspect=[(0.12, 'turn')], Look=[(0.10, 'turn')], Stow=[(0.0, 'Squeeze in'), (0.06, 'cloth in')]))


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
    n = FIRST[-1]; k = 0; out = ['Array_Var aHSFA', 'Int iHSFDb', 'Int iHSFI', 'Ref rHSFFn', 'Ref rHSFS', '', 'Begin Function { iHSFDb }', '',
        "\t; made by jerk/tools/sounds.py: the game's own sounds, one form for each (Clone.gek), every one so many dB quieter and iHSFDb",
        '\t; more for the master volume. *JERKSr the forms, *JERKSo the first one of each group, *JERKSn how many it has, *JERKSl the',
        '\t; one that was heard last. The forms live until the game is closed: they are made again only when one is gone',
        '\tIf Eval (PlayerRef.AuxVarSize "*JERKSr") == %d' % n, '\t\tLet iHSFI := 0', '\t\tWhile iHSFI < %d' % n, '\t\t\tLet rHSFS := PlayerRef.AuxVarGetRef "*JERKSr" iHSFI',
        '\t\t\tIf Eval !(IsFormValid rHSFS)', '\t\t\t\tPlayerRef.AuxVarErase "*JERKSr"', '\t\t\t\tLet iHSFI := %d' % n, '\t\t\tEndIf', '\t\t\tLet iHSFI += 1', '\t\tLoop',
        '\tElse', '\t\tPlayerRef.AuxVarErase "*JERKSr"', '\tEndIf', '\tLet rHSFFn := CompileScript "JERK\\Clone.gek"']
    for g, (name, _, files) in enumerate(GROUPS):
        out.append('\t; %d %s' % (g, name))
        for f, q in files: out.append('\tCall rHSFFn %d "%s" (%d + iHSFDb)' % (k, f, q)); k += 1
    out += lines(FIRST[:-1], '*JERKSo') + lines([len(q[2]) for q in GROUPS], '*JERKSn') + lines([0] * len(GROUPS), '*JERKSl') + ['\tLet aHSFA := Ar_Null', '', 'End', '']
    open(os.path.join(UDF, 'Sounds.gek'), 'w').write('\n'.join(out)); print('Sounds.gek: %d sounds in %d groups' % (n, len(GROUPS)))


# ---- the files, for measuring and for the preview -------------------------------------------------------------------------------
def archive():
    d = os.environ.get('JERK_GAME') or os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game', '[NoDelete] Stock New Vegas', 'Data'))
    path = os.path.join(d, 'Fallout - Sound.bsa'); f = open(path, 'rb'); h = struct.unpack('<4sIIIIIIII', f.read(36)); f.seek(h[2]); nd, nf = h[4], h[5]
    b = f.read(nd * 16 + h[6] + nd + nf * 16 + h[7]); p = nd * 16; rec = []
    for i in range(nd):
        n = b[p]; name = b[p + 1:p + n].decode('cp1252').lower(); p += 1 + n
        for _ in range(struct.unpack_from('<QII', b, i * 16)[1]): rec.append((name, *struct.unpack_from('<QII', b, p)[1:])); p += 16
    return path, h[3], {a + '\\' + n.decode('cp1252').lower(): (s, o) for (a, s, o), n in zip(rec, b[p:p + h[7]].split(b'\0'))}


RATE = 48000


def load(name, _a=[]):
    """one file as numbers at RATE, one channel"""
    if not _a: _a.append(archive())
    path, fl, idx = _a[0]; size, off = idx['sound\\' + name]; f = open(path, 'rb'); f.seek(off); packed = bool(fl & 4) ^ bool(size & 0x40000000); size &= 0x3fffffff
    if fl & 0x100: n = f.read(1)[0]; f.read(n); size -= 1 + n
    b = (f.read(4), zlib.decompress(f.read(size - 4)))[1] if packed else f.read(size); p = 12
    while True:
        k, n = b[p:p + 4], struct.unpack_from('<I', b, p + 4)[0]
        if k == b'fmt ': tag, ch, rate, _, _, bits = struct.unpack_from('<HHIIHH', b, p + 8)
        if k == b'data': break
        p += 8 + n + (n & 1)
    assert tag == 1 and bits == 16, name
    x = np.frombuffer(b[p + 8:p + 8 + n][:n // 2 * 2], '<i2').reshape(-1, ch).mean(1) / 32768
    return np.interp(np.arange(0, len(x) / rate, 1 / RATE), np.arange(len(x)) / rate, x)


class Player:
    """what Sound.gek does: never the same variant twice in a row, a little pitch for the strokes"""

    def __init__(self, seed=1): self.rng = np.random.default_rng(seed); self.last = [0] * len(GROUPS); self.got = {}; self.log = []

    def play(self, mix, t, group, which=None):
        """adds a sound to the mix at t seconds; which: this one of the group"""
        g = G[group] if isinstance(group, str) else group; files = GROUPS[g][2]; i = 0
        if len(files) > 1: i = int(self.rng.integers(len(files) - 1)); i += i >= self.last[g]; i = i if which is None else which; self.last[g] = i
        f, q = files[i]; x = self.got.setdefault(f, None)
        if x is None: x = self.got[f] = load(f)
        if g < VARY: v = int(self.rng.uniform(*PITCH)); s = 1 + v * (0.01 if v > 0 else 0.005); x = np.interp(np.arange(0, len(x) - 1, s), np.arange(len(x)), x)
        a = int(round(t * RATE)); n = min(len(x), len(mix) - a); mix[a:a + n] += x[:n] * 10 ** (-q / 20); self.log.append((t, GROUPS[g][0], os.path.basename(f.replace('\\', '/'))))
        if g == 0: self.play(mix, t, 1)


def wav(path, x, gain=1.0):
    import wave
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((np.clip(x * gain, -1, 1) * 32767).astype('<i2').tobytes()); w.close()


def measure():
    for g, (name, _, files) in enumerate(GROUPS):
        for f, q in files:
            x = load(f) * 10 ** (-q / 20); e = lambda s: np.sqrt(np.convolve(x * x, np.ones(int(s * RATE)) / int(s * RATE), 'same')); a = e(0.01); on = np.flatnonzero(a > a.max() * 0.03) / RATE
            F = np.abs(np.fft.rfft(x)) ** 2; c = (F * np.fft.rfftfreq(len(x), 1 / RATE)).sum() / F.sum()
            print('%-11s %-46s heard %3.0f..%4.0f ms, loudest at %3.0f, %5.1f dB, %5.0f Hz' % (name, f.split('\\')[-1], on[0] * 1000, on[-1] * 1000, 1000 * a.argmax() / RATE, 20 * np.log10(e(0.05).max()), c))


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    if what == 'measure': measure()
    elif what == 'list':
        n = FIRST[-1]; mix = np.zeros(int((n * 0.9 + 1) * RATE)); k = 0
        for name, _, files in GROUPS:
            for f, q in files: x = load(f) * 10 ** (-q / 20); a = int(k * 0.9 * RATE); mix[a:a + len(x)] += x; print('%5.1f s  %-11s %s' % (k * 0.9, name, f)); k += 1
        wav(sys.argv[2], mix, 2.0)
    else: script()


if __name__ == '__main__': main()
