#!/usr/bin/env python3
"""bench_fit (0.59.2): do the words of GEAR's REPAIR / WEAPON MODS / DROP... windows fit, with the longest real names of
the player's load order? Bald 2026-12-31: "9mm Pistol Extended Magazines" took two lines and lay over its card's words.

It reads every active plugin of the MO2 profile (tools/item_icons/loadorder.py: the winning record of each form):
  - every weapon with mod slots (WEAP WMI1..3 -> IMOD FULL / DESC): its cards as OVUM.dll fills them (bench.h
    BnModWrite: BnShortName with the other mods' names, the name's lines _nl, BnFitLines), laid out with the game's own
    fonts (FORESKIN_Bender / _Bold .fnt, the engine's word wrap): the name at most two lines, its bottom above the
    words, the words above the rule Er, the effect line G untouched;
  - every weapon / armour name in a REPAIR row (N must end before the gain G and its box) and as the window's big name
    Nm (REPAIR: above the condition bar's MAX label; WEAPON MODS: inside the stage);
  - every item name in the DROP... title ("DROP  " + the name, cut as bench.h cuts it).
Positions are bench_A.py's. Exit 1 with the cases that do not fit (the 10 worst of each kind, and how many).
  python3 bench_fit.py [profile]
"""
import os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ITEMS = os.path.normpath(os.path.join(HERE, '..', '..', 'item_icons'))
sys.path.insert(0, ITEMS)
import bench_A as B
import fnvdraw, lookenv
from preview import FONTS_X, TEXT_TOP, text_lines

F, BOLD = 27, 28            # the look's @F@ / @B@ (check.py)
NM_Y = 230                  # REPAIR's big name Nm (bench_A.py repair())


class Fonts:
    def __init__(self):
        env = lookenv.Env(None)
        cv = fnvdraw.Canvas(fnvdraw.Assets(env.cache), 8, 8)
        cv.font_rel.update(FONTS_X)
        self.f = {n: cv.font(n) for n in (F, BOLD)}
        if any(v is None for v in self.f.values()):
            raise SystemExit('bench_fit: the Bender fonts are not in the preview cache (run preview.py once)')

    def k(self, zoom):
        return zoom / 100.0 * fnvdraw.TEXT_K

    def wide(self, font, zoom, s):                      # OVUM.dll's TextWide: the engine's measure x zoom
        return self.f[font].width(s) * self.k(zoom)

    def lines(self, font, zoom, s, wrap):
        return text_lines(self.f[font], s, wrap / self.k(zoom) if wrap else 0)

    def box(self, font, zoom, y, n):                    # top / bottom of n lines placed at y
        k = self.k(zoom)
        top = y + (TEXT_TOP.get(font) or -0.41 * self.f[font].line) * k
        return top, top + n * self.f[font].line * k


# ---------------------------------------------------------------- bench.h, line for line
def words(s):
    return [w for w in s.split(' ') if w]


def short_name(mod, weap, mods=()):
    ww, mw = words(weap), words(mod)
    share = 0
    for o in mods:
        if o == mod:
            continue
        ow, n = words(o), 0
        while n < len(mw) and n < len(ow) and mw[n].lower() == ow[n].lower():
            n += 1
        share = max(share, n)
    i, w = 0, 0
    while True:
        a = mod.find(' ', i)
        if a < 0:
            break
        wm = mod[i:a]
        if not (w < share or any(wm and wm.lower() == x.lower() for x in ww)):
            break
        i, w = a + 1, w + 1
    return mod[i:] or mod


def fit_text(fs, font, zoom, s, room):                  # datapages.h FitText: the longest start + "..." that fits
    if room <= 0 or fs.wide(font, zoom, s) <= room:
        return s
    lo, hi = 0, len(s)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if fs.wide(font, zoom, s[:mid] + '...') <= room:
            lo = mid
        else:
            hi = mid - 1
    return s[:lo].rstrip() + '...'


def fit_lines(fs, font, zoom, s, room, n):              # bench.h BnFitLines
    allw = room * n * 0.9
    if fs.wide(font, zoom, s) <= allw:
        return s
    c = fit_text(fs, font, zoom, s, allw)
    return c[:-1] if c.endswith('...') else c


# ---------------------------------------------------------------- the load order
def load_order(profile=None):
    import loadorder, batch, itemcat
    game = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', '..', 'game'))
    if profile is None:
        profile = re.search(r'selected_profile=@ByteArray\((.*)\)',
                            open(os.path.join(game, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    src = loadorder.MO2(game, profile, batch.find_data())
    recs = {}
    for p in src.plugins:
        path = src.plugin_paths.get(p.lower())
        if not path:
            continue
        try:
            r, origin = itemcat.records(path, {b'WEAP', b'IMOD', b'ARMO', b'MISC', b'ALCH', b'AMMO', b'BOOK'})
        except Exception:
            continue
        for key, (t, subs, fl) in r.items():
            if t == b'WEAP':
                subs = dict(subs)
                subs['mods'] = [origin(struct.unpack_from('<I', subs[s])[0]) for s in (b'WMI1', b'WMI2', b'WMI3')
                                if len(subs.get(s, b'')) >= 4 and struct.unpack_from('<I', subs[s])[0]]
            recs[key] = (t, subs)
    return profile, recs


def text(subs, k):
    return subs.get(k, b'').rstrip(b'\0').decode('cp1252', 'replace')


# ---------------------------------------------------------------- the checks
def main():
    fs = Fonts()
    if len(sys.argv) > 2 and sys.argv[1] == '--fonts-out':
        # for dt_test BENCH_FONTS: each font's advance of each byte (FontManager's measure, zoom 100)
        with open(sys.argv[2], 'w') as f:
            for n, fo in fs.f.items():
                for c in range(256):
                    f.write('%d %d %g\n' % (n, c, fo.adv(c) * fnvdraw.TEXT_K))
        print('bench_fit: fonts written to ' + sys.argv[2])
        return 0
    profile, recs = load_order(sys.argv[1] if len(sys.argv) > 1 else None)
    bad = {}

    def fault(kind, what):
        bad.setdefault(kind, []).append(what)

    # WEAPON MODS cards
    cw = B.CARD_W - 108                                 # N / D wrap
    er = 109.3333
    n_w = 0
    for key, (t, s) in recs.items():
        if t != b'WEAP' or not s.get('mods'):
            continue
        wn = text(s, b'FULL')
        mods = [recs.get(m) for m in s['mods']]
        mods = [m[1] for m in mods if m and m[0] == b'IMOD']
        if not mods or not wn:
            continue
        n_w += 1
        names = [text(m, b'FULL') for m in mods]
        for m, full in zip(mods, names):
            nm = fit_lines(fs, BOLD, 68, short_name(full, wn, names), cw, 2)
            nl = 2 if fs.wide(BOLD, 68, short_name(full, wn, names)) > cw * 0.9 else 1
            ds = fit_lines(fs, F, 58, text(m, b'DESC'), cw, 2)
            nlines = fs.lines(BOLD, 68, nm, cw)
            dlines = fs.lines(F, 58, ds, cw) if ds.strip() else []
            _, nbot = fs.box(BOLD, 68, 40, len(nlines))
            dtop, dbot = fs.box(F, 58, 40 + 18 * nl, len(dlines))
            gtop, _ = fs.box(BOLD, 64, 120.6667, 1)
            tag = '%s: %r' % (wn, nm)
            if len(nlines) > 2:
                fault('card name over two lines', '%s (%d lines)' % (tag, len(nlines)))
            if dlines and nbot > dtop + 0.5:
                fault('card name over its words', '%s - name ends %.1f, words start %.1f' % (tag, nbot, dtop))
            if dlines and dbot > er + 0.5:
                fault('card words over the rule', '%s %r - %d lines end %.1f, rule %.1f' % (tag, ds, len(dlines), dbot, er))
            if dlines and dbot > gtop:
                fault('card words over the effect line', tag)
    # REPAIR rows and the big names
    rw = B.RW - B.LEFT - 2                              # the row's width
    gain = fs.wide(BOLD, 74, '+100%')
    n_end = (rw - 48 - gain) - 8                        # the name must end 8 before the widest gain
    _, cx_top = 0, fs.box(F, 56, B.BAR_Y - 23, 1)[0]    # REPAIR: "MAX 77%" over the bar
    cx_top = min(cx_top, B.BAR_Y - 26.6667)             # the arrow Ar
    n_items = 0
    x_left = next(x for lab, x, y, w, h in B.AMT_BTN if lab == 'X')
    for key, (t, s) in recs.items():
        nm = text(s, b'FULL')
        if not nm:
            continue
        n_items += 1
        if t in (b'WEAP', b'ARMO'):
            rn = fit_text(fs, BOLD, 66, nm, (rw - 48 - gain - 8) - 96)     # bench.h BnRepairWrite
            if 96 + fs.wide(BOLD, 66, rn) > n_end:
                fault('REPAIR row name under the gain', '%r ends %.0f, room to %.0f' % (rn, 96 + fs.wide(BOLD, 66, rn), n_end))
            ln = fs.lines(BOLD, 92, nm, B.LEFT - 32)
            if fs.box(BOLD, 92, NM_Y, len(ln))[1] > cx_top:
                fault('REPAIR big name into the bar', '%r - %d lines end %.1f, bar labels at %.1f'
                      % (nm, len(ln), fs.box(BOLD, 92, NM_Y, len(ln))[1], cx_top))
        if t == b'WEAP':
            ln = fs.lines(BOLD, 92, nm, 230)
            if fs.box(BOLD, 92, B.TB + 36, len(ln))[1] > B.TB + B.STAGE_H:
                fault('WEAPON MODS big name out of the stage', '%r (%d lines)' % (nm, len(ln)))
        up = nm.upper()                                 # BnAmt.gek: Upper.gek, over 20 letters cut to 17 + ".."
        title = 'DROP  ' + (up[:18] + '..' if len(up) > 20 else up)
        if 10 + fs.wide(F, 58, title) > x_left - 6:       # the X button at the right
            fault('DROP... title under the X', '%r' % title)
    print('bench_fit: profile %s - %d weapons with mods, %d named items' % (profile, n_w, n_items))
    for kind, xs in bad.items():
        print('  %s: %d' % (kind, len(xs)))
        for x in sorted(xs, key=len, reverse=True)[:10]:
            print('    ' + x)
    print('OK - every name fits' if not bad else 'FAULTS')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
