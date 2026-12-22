"""Writes widgets as sections of a skin.ini: the same helpers as tools/crt/make_skin.py."""
WHITE = '255,255,255'
OUT = []


def num(v):
    return '%g' % round(v, 2) if isinstance(v, (int, float)) else str(v)


def note(*lines):
    OUT.append('')
    OUT.extend('; ' + ln for ln in lines)


def head(title):
    OUT.append('')
    OUT.append('')
    OUT.append('; ' + '=' * 100)
    OUT.append('; ' + title)
    OUT.append('; ' + '=' * 100)


def sec(name, **kv):
    if OUT and not OUT[-1].startswith(';'):
        OUT.append('')
    OUT.append('[%s]' % name)
    for k, v in kv.items():
        if v is None:
            continue
        if k == 'Size' and isinstance(v, tuple):
            v = 'x'.join(num(a) for a in v)
        OUT.append('%s=%s' % (k, num(v)))


class Group:
    """widgets of one device: they share the parent, the size option and the base of their drawing order"""

    def __init__(self, parent=None, depth=0, **common):
        self.parent, self.depth, self.common = parent, depth, common

    def add(self, kind, name, x, y, depth, kw):
        d = dict(Widget=kind)
        if self.parent and name != self.parent and 'Parent' not in kw:
            d['Parent'] = self.parent
        d.update((k, v) for k, v in kw.items() if k in ('Parent', 'Anchor', 'Pivot'))
        d['X'], d['Y'], d['Depth'] = x, y, self.depth + depth
        d.update((k, v) for k, v in kw.items() if k not in d)
        for k, v in self.common.items():
            d.setdefault(k, v)
        sec(name, **d)

    def icon(self, name, x, y, size, tex, depth, color=None, **kw):
        """an Icon, or another kind that has its keys (Widget='Map')"""
        k = dict(Size=size)
        k.update({a: kw.pop(a) for a in ('Parent', 'Anchor', 'Pivot') if a in kw})
        if tex:
            k['Texture'] = tex
        k['Color'] = color or WHITE
        kind = kw.pop('Widget', 'Icon')
        k.update(kw)
        self.add(kind, name, x, y, depth, k)

    def text(self, name, x, c, text, font, size, color, depth, **kw):
        """c = where the middle of the capitals goes"""
        k = {a: kw.pop(a) for a in ('Parent', 'Anchor', 'Pivot') if a in kw}
        k.update(Text=text, Font=font, Size=size, Color=color)
        k.update(kw)
        self.add('Text', name, x, mid(c, size), depth, k)


def mid(c, size):
    """the Y of a text whose capitals have their middle at c (a number, or a formula the number is added to)"""
    if isinstance(c, tuple):
        f, n = c
        n = round(n - 0.289 * size, 2)
        return '%s %s %s' % (f, '-' if n < 0 else '+', num(abs(n)))
    return c - 0.289 * size


def plate(size, color, padx=7, pady=2):
    """a strip of paper or tape behind a text, its middle on the middle of the capitals"""
    return dict(Plate=color, PlatePadX=padx, PlatePadY=pady, PlateY=round(-0.23 * size, 1))
