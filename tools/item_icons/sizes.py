"""S.A.C.K. item sizes: how many cells an item takes, from its model's size seen from the icon's view (game units).
  cells = round(a * size ^ p) for width and height, clamped to MAX_W x MAX_H; a and p fitted (least squares in log
  space) to the anchor items' longer side - sack/config/FORESKIN/Addons/SACK/sizes.ini [Anchor]. Anchors, [Size] and
  [SizeByName] lines keep exactly their size. Ammo is 1 x 1. Upper-body armour (BMDT 0x4) is at least 2 x 2.
A later file's lines win over an earlier one's (S.P.E.R.M.: app\\sizes.ini, then the player's sizes_local.ini)."""
import math, os, re

MAX_W, MAX_H = 7, 4
VERSION = 'c2'                 # the cell rules: bump when they change (S.P.E.R.M. draws a picture again when its size
                               # or this changes)

def ini_lines(path):
    """the lines of a player's ini file: UTF-8 (with or without a byte order mark), else cp1252"""
    data = open(path, 'rb').read()
    try: return data.decode('utf-8-sig').splitlines()
    except UnicodeDecodeError: return data.decode('cp1252', 'replace').splitlines()

class Sizes:
    def __init__(self):
        self.problems = []                      # lines that say nothing useful, for the player
        self.anchor, self.size, self.byname = {}, {}, {}
        self.flip = {}                          # [Flip] EditorID=1: the weapon's picture faces the other way
        self.max = {}                           # [Max] ARMO=4x3: the most cells for a kind of item
        self.model = {}                         # [Model] EditorID=mesh path: the picture is made from this model
        self.generic = {}                       # [Generic] Key=brass: the look of the made-up pictures (generic.py)
        self.a, self.p = 0.1214, 0.875          # [Curve] fallback; fit() replaces them
        self.fitted = None

    def read(self, path):
        if not path or not os.path.isfile(path): return self
        sec = ''
        for line in ini_lines(path):
            line = line.split(';', 1)[0].strip()
            if line.startswith('[') and line.endswith(']'): sec = line[1:-1].lower(); continue
            if '=' not in line: continue
            k, v = [x.strip() for x in line.split('=', 1)]
            if sec == 'curve':
                try:
                    if k.lower() == 'a': self.a = float(v)
                    if k.lower() == 'p': self.p = float(v)
                except ValueError: pass
                continue
            if sec == 'model':
                if k and v: self.model[k.lower()] = re.sub(r'^meshes[\\/]', '', v.strip(), flags=re.I)
                continue
            if sec == 'generic':
                if k and v: self.generic[k.lower()] = v.strip().lower()
                continue
            if sec == 'flip':
                self.flip[k.lower()] = v.strip() not in ('0', '')
                continue
            m = re.match(r'^(\d+)\s*[xX]\s*(\d+)$', v)
            if sec not in ('anchor', 'size', 'sizebyname', 'max'):
                self.problems.append('%s: [%s] is not a section (line "%s")' % (os.path.basename(path), sec, line)); continue
            if not m or not k:
                self.problems.append('%s: "%s" is not EditorID=<cells across>x<cells down>' % (os.path.basename(path), line)); continue
            wh = (min(MAX_W, max(1, int(m.group(1)))), min(MAX_H, max(1, int(m.group(2)))))
            if wh != (int(m.group(1)), int(m.group(2))):
                self.problems.append('%s: "%s" is taken as %dx%d (1x1 to %dx%d)' % ((os.path.basename(path), line) + wh + (MAX_W, MAX_H)))
            if sec == 'anchor': self.anchor[k.lower()] = wh
            elif sec == 'size': self.size[k.lower()] = wh
            elif sec == 'sizebyname': self.byname[k.lower()] = wh
            elif sec == 'max': self.max[k.upper()] = wh
        return self

    def fit(self, measured):
        """measured: {editor id (any case): (sx, sy)} - at least the anchors'. Fits a, p to each anchor's longer side;
        with fewer than two anchors measured the [Curve] values stay. Returns (a, p, [(edid, size, cells)])."""
        m = {k.lower(): v for k, v in measured.items()}
        pts = []
        for e, (w, h) in self.anchor.items():
            if e not in m: continue
            sx, sy = m[e]
            s, c = (sx, w) if w >= h else (sy, h)
            if s > 0 and c > 0: pts.append((e, s, c))
        if len(pts) >= 2 and len({round(math.log(s), 6) for _, s, _ in pts}) >= 2:
            X = [math.log(s) for _, s, _ in pts]; Y = [math.log(c) for _, _, c in pts]
            n = len(X); mx, my = sum(X) / n, sum(Y) / n
            sxx = sum((x - mx) ** 2 for x in X)
            self.p = sum((x - mx) * (y - my) for x, y in zip(X, Y)) / sxx
            self.a = math.exp(my - self.p * mx)
            self.fitted = pts
        return self.a, self.p, pts

    def raw(self, s):
        return self.a * max(s, 0.0) ** self.p

    def curve(self, s, top):
        return max(1, min(top, int(math.floor(self.raw(s) + 0.5))))

    def cells(self, sx, sy, r):
        """r: an item record (type, edid, name, biped)"""
        if r.get('type') == 'AMMO': return 1, 1
        e = (r.get('edid') or '').lower()
        if e in self.anchor: return self.anchor[e]
        if e in self.size: return self.size[e]
        n = (r.get('name') or '').lower()
        if n and n in self.byname: return self.byname[n]
        if r.get('generic'): return 1, 1               # a made-up key / note / holotape / card (generic.py)
        mw, mh = self.max.get((r.get('type') or '').upper(), (MAX_W, MAX_H))
        cw, ch = self.curve(sx, min(mw, MAX_W)), self.curve(sy, min(mh, MAX_H))
        if r.get('type') == 'ARMO' and r.get('biped', 0) & 0x4:      # upper body: at least 2 x 2
            cw, ch = max(cw, min(2, mw)), max(ch, min(2, mh))
        return cw, ch

    def flipped(self, r):
        return self.flip.get((r.get('edid') or '').lower(), False)

    def signature(self):
        """changes when the rules or the fitted curve change"""
        return '%s|%.5f|%.5f|%s|%s|%s|%s' % (VERSION, self.a, self.p, sorted(self.anchor.items()), sorted(self.size.items()),
                                             sorted(self.byname.items()), sorted(self.max.items()))

def default_paths(here):
    """the shipped sizes.ini (repo or S.P.E.R.M. app folder), then the player's sizes_local.ini"""
    out = []
    for c in (os.path.join(here, 'sizes.ini'),
              os.path.join(here, '..', '..', 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'sizes.ini')):
        if os.path.isfile(c): out.append(os.path.abspath(c)); break
    for c in (os.path.join(here, 'sizes_local.ini'), os.path.join(here, '..', 'sizes_local.ini')):
        if os.path.isfile(c): out.append(os.path.abspath(c)); break
    return out

def load(paths):
    s = Sizes()
    for p in paths: s.read(p)
    return s
