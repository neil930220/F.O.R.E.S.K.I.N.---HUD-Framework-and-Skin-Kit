"""O.V.U.M. look machinery (Claude's side - ChatGPT does not need to edit this file).

A look file describes every tile of one O.V.U.M. page with the small API below (panel_A.py = the panel frame P,
overall_A.py = the OVERALL page P/O, gear_A.py = GEAR P/G, health_A.py = HEALTH P/H, skills_A.py = SKILLS P/S, tasks_A.py = TASKS P/K, map_A.py = MAP P/Map; PAGES lists them). make.py turns it into
  - the game scripts that build it (NVSE UDFs OVUM\\PnLook*.gek / OvLook*.gek, InjectUIComponent of plain XML
    strings), and
  - look_<page>.xml, the same tiles as one XML file, for preview.py and check.py.

Units: HUD units, 960 = screen height (1.5 px per unit at 1440p). x / y are relative to the parent tile; top-level
tiles are relative to the panel's top left (0.46: the panel is the whole screen, 1706 x 960; the pages sit at 0, 0 in it).

API (all numbers are HUD units, colours (r, g, b) or (r, g, b, a) 0-255):
    L = Look('overall')
    L.image(name, x, y, w, h, tex='FORESKIN\\white.dds', color=(255,255,255,255), depth=1, visible=None, **traits)
    L.text(name, x, y, string=' ', font='F', justify=1, color=..., zoom=100, depth=30, visible=None, wrap=None)
    L.shadow_text(name, ...)  -> a black copy '<name>s' 1.5 units down-right (alpha 170) under the text
    r = L.rect(name, x, y, depth=6, visible=None, **traits)   -> a group; r.image / r.text / r.rect add children
    L.raw(xml)               -> any bethXML you write yourself (checked like the rest)
    w = L.window(name, x, y, w, h, depth=6, visible=None, **traits)  -> a clip window (MAP's Mw): a rect that cuts off
                               what lies outside it; every tile inside gets <clips>1</clips> by itself
    L.repeat(prefix, count, x, y, dx=0, dy=0, ...)        -> rects <prefix>0 .. (see repeat below)
    L.image_repeat(prefix, count, x, y, w, h, dx=0, dy=0, ...) -> images <prefix>0 .. (no children)
font: 'F' = the O.V.U.M. text font, 'B' = its bold font (both chosen at run time: Bender with the EFT skin's fonts,
else game font 3), or a game font number 1-8.
justify: 1 left, 2 centre, 4 right (x is the left edge / centre / right edge).
visible: None (always), a trait name of the PARENT ('_act' -> shown while parent's _act is 1), 0 / 1, or X('...') raw
bethXML (e.g. X('<copy src="me()" trait="_has"/>') = the tile's own trait). color= also takes X('...') (copies).
x / y / w / h take X('...') too (a formula, e.g. the MAP's marker places); in a repeat only with dx / dy 0.
**traits: user traits for scripts, names starting with '_' (numbers only), e.g. _hw=210.
"""
import re

FONTS = ('F', 'B')
WHITE = 'FORESKIN\\white.dds'


class X(str):
    """raw bethXML for a number trait, e.g. width=X('<copy src="parent()" trait="_fr"/><mul>240</mul>')"""


def _num(v):
    if isinstance(v, X):
        return str(v)
    if isinstance(v, bool):
        return '1' if v else '0'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        s = ('%.4f' % v).rstrip('0').rstrip('.')
        return s if s not in ('', '-0') else '0'
    raise TypeError('not a number: %r' % (v,))


def _lit(v):
    """a number for a script expression (no negative literals in O.V.U.M. scripts: CLAUDE.md)"""
    return _num(v) if v >= 0 else '(0 - %s)' % _num(-v)


def _esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _colour(c):
    if c is None:
        return ''
    if isinstance(c, X):        # raw bethXML for red..alpha, e.g. copies of the parent's _r _g _b _a
        return str(c)
    if len(c) == 3:
        c = tuple(c) + (255,)
    r, g, b, a = [int(round(v)) for v in c]
    for v in (r, g, b, a):
        if not 0 <= v <= 255:
            raise ValueError('colour value out of 0..255: %r' % (c,))
    return '<red>%d</red><green>%d</green><blue>%d</blue><alpha>%d</alpha>' % (r, g, b, a)


def _visible(v):
    if v is None:
        return ''
    if isinstance(v, X):        # raw bethXML, e.g. X('<copy src="me()" trait="_has"/>')
        return '<visible>%s</visible>' % v
    if isinstance(v, (int, float)):
        return '<visible>%s</visible>' % _num(v)
    if not re.match(r'^_[A-Za-z0-9]+$', v):
        raise ValueError('visible= takes a parent trait name like _act, got %r' % v)
    return '<visible><copy src="parent()" trait="%s"/></visible>' % v


def _traits(tr):
    out = ''
    for k, v in tr.items():
        if k in ('rotateangle', 'rotateaxisx', 'rotateaxisy'):     # the engine's own: radians, + = counter-clockwise,
            out += '<%s>%s</%s>' % (k, _num(v), k)                  # the turning point in units from the top left
            continue
        if not re.match(r'^_[A-Za-z0-9]+$', k):
            raise ValueError('user trait names start with _ and hold letters / digits only: %r' % k)
        out += '<%s>%s</%s>' % (k, _num(v), k)
    return out


class Node:
    def __init__(self, tag, name, parent):
        if not re.match(r'^[A-Za-z][A-Za-z0-9]*$', name):
            raise ValueError('tile names: a letter, then letters / digits (%r)' % name)
        self.tag, self.name, self.parent = tag, name, parent
        self.body = ''          # traits as XML
        self.kids = []
        self.win = False        # a clip window (Node.window)
        self.inwin = bool(parent is not None and (parent.win or parent.inwin))     # inside one: tiles need clips 1

    # children (rects only)
    def _add(self, node):
        if self.tag != 'rect' and self.tag != 'page':
            raise ValueError('only rects hold children (%s)' % self.name)
        for k in self.kids:
            if k.name.lower() == node.name.lower():
                raise ValueError('two tiles named %r under %s (names are not case sensitive in game)' % (node.name, self.name))
        self.kids.append(node)
        return node

    def _clips(self):
        """<clips>1</clips> for a child of this tile when it sits in a clip window"""
        return '<clips>1</clips>' if self.win or self.inwin else ''

    def rect(self, name, x, y, depth=6, visible=None, **traits):
        n = Node('rect', name, self)
        n.body = '<locus>1</locus><x>%s</x><y>%s</y><depth>%s</depth>%s%s%s' % (_num(x), _num(y), _num(depth), self._clips(),
                                                                            _visible(visible), _traits(traits))
        return self._add(n)

    def window(self, name, x, y, w, h, depth=6, visible=None, **traits):
        """a clip window: a rect of w x h that cuts off its tiles outside it (they all get clips 1 by themselves)"""
        n = Node('rect', name, self)
        n.win = True
        n.body = ('<locus>1</locus><clipwindow>1</clipwindow><x>%s</x><y>%s</y><width>%s</width><height>%s</height>'
                  '<depth>%s</depth>%s%s%s') % (_num(x), _num(y), _num(w), _num(h), _num(depth), self._clips(),
                                                _visible(visible), _traits(traits))
        return self._add(n)

    def image(self, name, x, y, w, h, tex=WHITE, color=(255, 255, 255, 255), depth=1, visible=None, **traits):
        n = Node('image', name, self)
        n.body = ('<filename>%s</filename><systemcolor>0</systemcolor>%s<x>%s</x><y>%s</y><width>%s</width><height>%s</height>'
                  '<zoom>-1</zoom><depth>%s</depth>%s%s%s') % (_esc(tex), _colour(color), _num(x), _num(y), _num(w), _num(h),
                                                                _num(depth), self._clips(), _visible(visible), _traits(traits))
        return self._add(n)

    def text(self, name, x, y, string=' ', font='F', justify=1, color=(208, 214, 220, 255), zoom=100, depth=30, visible=None,
             wrap=None, **traits):
        if font not in FONTS and not (isinstance(font, int) and 1 <= font <= 8):
            raise ValueError("font: 'F', 'B' or 1-8 (%r)" % (font,))
        if justify not in (1, 2, 4):
            raise ValueError('justify: 1 left, 2 centre, 4 right')
        if string == '':
            string = ' '
        n = Node('text', name, self)
        f = '@%s@' % font if font in FONTS else str(font)
        n.body = ('<string>%s</string><font>%s</font><justify>%d</justify><systemcolor>0</systemcolor>%s<x>%s</x><y>%s</y>'
                  '%s<zoom>%s</zoom><depth>%s</depth>%s%s%s') % (_esc(string), f, justify, _colour(color), _num(x), _num(y),
                                                               '<wrapwidth>%s</wrapwidth>' % _num(wrap) if wrap else '',
                                                               _num(zoom), _num(depth), self._clips(), _visible(visible),
                                                               _traits(traits))
        return self._add(n)

    def shadow_text(self, name, x, y, string=' ', font='F', justify=1, color=(208, 214, 220, 255), zoom=100, depth=30,
                    shadow=(0, 0, 0, 170), offset=1.5, **kw):
        self.text(name + 's', x + offset, y + offset, string, font, justify, shadow, zoom, depth - 1, **kw)
        return self.text(name, x, y, string, font, justify, color, zoom, depth, **kw)

    def repeat(self, prefix, count, x, y, dx=0, dy=0, depth=6, visible=None, batch=1, **traits):
        """count rects <prefix>0 .. <prefix><count-1>, all alike but the name and x + i * dx, y + i * dy; returns the
        template rect: add its children once (r = L.repeat('C', 80, 0, 0); r.image(...)). The game builds them in a
        loop (one script line set instead of count copies), batch copies to an inject (keep each copy x batch well
        under 12000 bytes of XML). x / y may be X('...') formulas when dx / dy are 0."""
        n = self._repeat('rect', prefix, count, x, y, dx, dy, batch)
        n.body = '<locus>1</locus><x>%s</x><y>%s</y><depth>%s</depth>%s%s%s' % (n.xs, n.ys, _num(depth), self._clips(),
                                                                            _visible(visible), _traits(traits))
        return n

    def image_repeat(self, prefix, count, x, y, w, h, dx=0, dy=0, tex=WHITE, color=(255, 255, 255, 255), depth=1,
                     visible=None, batch=1, **traits):
        """count images <prefix>0 .. <prefix><count-1> (like repeat(), images have no children)"""
        n = self._repeat('image', prefix, count, x, y, dx, dy, batch)
        n.body = ('<filename>%s</filename><systemcolor>0</systemcolor>%s<x>%s</x><y>%s</y><width>%s</width><height>%s</height>'
                  '<zoom>-1</zoom><depth>%s</depth>%s%s%s') % (_esc(tex), _colour(color), n.xs, n.ys, _num(w), _num(h),
                                                                _num(depth), self._clips(), _visible(visible), _traits(traits))
        return n

    def _repeat(self, tag, prefix, count, x, y, dx, dy, batch):
        if self.tag != 'rect' and self.tag != 'page':
            raise ValueError('only rects hold children (%s)' % self.name)
        if not isinstance(count, int) or count < 1:
            raise ValueError('repeat(): count is a whole number >= 1')
        if not isinstance(batch, int) or not 1 <= batch <= 32:
            raise ValueError('repeat(): batch is a whole number 1..32')
        for v, d in ((x, dx), (y, dy)):
            if isinstance(v, X) and d != 0:
                raise ValueError('repeat %s: a formula x / y (X(...)) needs dx / dy 0' % prefix)
        # the script counts with four decimals: the XML (preview, check) uses the same numbers
        x, y, dx, dy = (v if isinstance(v, X) else round(v, 4) for v in (x, y, dx, dy))
        n = Repeat(prefix, count, x, y, dx, dy, self)
        n.tag, n.batch = tag, batch
        n.xs = str(x) if isinstance(x, X) else '@X@'
        n.ys = str(y) if isinstance(y, X) else '@Y@'
        for k in self.kids:
            if re.match(r'^%s\d+$' % re.escape(prefix), k.name, re.I) or k.name.lower() == prefix.lower():
                raise ValueError('repeat %s: a tile %s is already there' % (prefix, k.name))
        self.kids.append(n)
        return n

    def raw(self, xml):
        n = Node('raw', 'Raw%d' % len(self.kids), self)
        n.body = xml
        self.kids.append(n)
        return n

    def xml(self):
        if self.tag == 'raw':
            return self.body
        return '<%s name="%s">%s%s</%s>' % (self.tag, self.name, self.body, ''.join(k.xml() for k in self.kids), self.tag)

    def find(self, path):
        t = self
        for part in path.split('/'):
            t = next((k for k in t.kids if k.name.lower() == part.lower()), None)
            if t is None:
                return None
        return t


class Repeat(Node):
    """a rect made count times (Node.repeat)"""

    def __init__(self, prefix, count, x, y, dx, dy, parent):
        Node.__init__(self, 'rect', prefix + 'N', parent)
        self.name, self.count, self.x, self.y, self.dx, self.dy = prefix, count, x, y, dx, dy

    def template(self):
        """the XML with @N@ (index) @X@ @Y@ markers"""
        return '<%s name="%s@N@">%s%s</%s>' % (self.tag, self.name, self.body, ''.join(k.xml() for k in self.kids), self.tag)

    def copy(self, i):
        s = self.template().replace('@N@', str(i), 1)
        if not isinstance(self.x, X):
            s = s.replace('@X@', _num(self.x + i * self.dx))
        if not isinstance(self.y, X):
            s = s.replace('@Y@', _num(self.y + i * self.dy))
        return s

    def xml(self):
        return ''.join(self.copy(i) for i in range(self.count))


ROOT = 'HUDMainMenu/HSF_Root/OVUM/'
# page -> (tile path under OVUM/, script prefix): the generated scripts are OVUM\<prefix>.gek, <prefix>1.gek, ...
PAGES = {
    'panel': ('P', 'PnLook'),           # the frame every page sits in (Build.gek calls PnLook.gek)
    'overall': ('P/O', 'OvLook'),       # OVERALL (OvBuild.gek calls OvLook.gek)
    'gear': ('P/G', 'GrLook'),          # GEAR (GearBuild.gek calls GrLook.gek)
    'health': ('P/H', 'HlLook'),        # HEALTH (HlBuild.gek calls HlLook.gek)
    'skills': ('P/S', 'SkLook'),        # SKILLS (SkBuild.gek calls SkLook.gek)
    'tasks': ('P/K', 'TkLook'),         # TASKS (TkBuild.gek calls TkLook.gek)
    'map': ('P/Map', 'MpLook'),         # MAP (MpBuild.gek calls MpLook.gek)
    # 0.57: DATA's rail (DtBuild.gek calls DtLook.gek) and the views built the first time they show (SubBuild.gek)
    'data': ('P/D', 'DtLook'),
    'notes': ('P/D/Nt', 'NtLook'),
    'challenges': ('P/D/Cg', 'CgLook'),
    'radio': ('P/D/Rd', 'RdLook'),
    'records': ('P/O/Rc', 'RcLook'),        # OVERALL's sub-tabs RECORDS / REPUTATION
    'reputation': ('P/O/Rp', 'RpLook'),
}


class Look(Node):
    """a page: top-level tiles go under HUDMainMenu/HSF_Root/OVUM/<PAGES[page][0]> (panel = P, OVERALL = P/O)"""
    PAGES = PAGES

    def __init__(self, page):
        if page not in PAGES:
            raise ValueError('Look(): page is one of %s, not %r' % (', '.join(sorted(PAGES)), page))
        self.page = page
        self.path, self.prefix = PAGES[page]
        self.tag, self.name, self.parent = 'page', self.path.split('/')[-1], None
        self.body, self.kids = '', []
        self.win = self.inwin = False
        self.notes = []

    def xml(self):
        return ''.join(k.xml() for k in self.kids)


# ---------------------------------------------------------------- the game scripts
MAX_INJECT = 12000      # bytes per InjectUIComponent string (xNVSE's format buffer is 16 KB, CLAUDE.md: keep < 15000)
MAX_GEK = 11000         # bytes per generated .gek (CLAUDE.md: keep each .gek well under ~15 KB)
MAX_LINE = 490          # characters per script line (CLAUDE.md: under 500)


PIECE = 360             # characters of XML per Sv_Construct line


def _pieces(xml):
    """the XML cut at tag starts into pieces of at most PIECE characters (each becomes one Sv_Construct line)"""
    out, cur = [], ''
    for part in re.split(r'(?=<)', xml):
        if cur and len(cur) + len(part) > PIECE:
            out.append(cur)
            cur = ''
        while len(part) > PIECE:        # a long text value: cut it anywhere (inside the text, never in a tag)
            out.append(part[:PIECE])
            part = part[PIECE:]
        cur += part
    if cur:
        out.append(cur)
    return out


def _construct(piece):
    """one Sv_Construct argument list for a piece: quotes -> %q, % -> %%, @F@ / @B@ -> %g with the font variables"""
    for bad in (';', '{', '}'):
        if bad in piece:
            raise ValueError("'%s' cannot be in an O.V.U.M. script string (it breaks the script): %s" % (bad, piece[:80]))
    args = []
    def font(m):
        args.append({'F': 'fHSFLkF', 'B': 'fHSFLkB', 'N': 'iHSFLk', 'X': 'fHSFLkX', 'Y': 'fHSFLkY'}[m.group(1)])
        return '%g'
    s = piece.replace('%', '%%').replace('"', '%q')
    s = re.sub(r'@([FBNXY])@', font, s)
    return '"%s"%s' % (s, ''.join(' ' + a for a in args))


# the first part calls the others one after the other. Each calling the next one from inside itself went 38 calls deep for
# SKILLS, xNVSE stops at 30 ("Max nest depth 30 exceeded in function call": the page stayed without its last tiles)
PARTS = '''	Let iHSFLk := 1
	While iHSFLk < %d
		Let rHSFLkN := CompileScript ("OVUM\\%s" + $iHSFLk + ".gek")
		If Eval IsFormValid rHSFLkN
			Call rHSFLkN
			Let iHSFLk += 1
		Else
			Let iHSFLk := 999
		EndIf
	Loop
'''

HEAD = '''Begin Function {{}}

	; GENERATED by tools/ovum/look/make.py from {src} - do not edit; edit the look file and run make.py again.
	; Part {part} of the {page} look: InjectUIComponent of each top-level tile (with its children) into OVUM/{tile}.
	String_Var sHSFLk
	Float fHSFLkF
	Float fHSFLkB
	Float fHSFLkX
	Float fHSFLkY
	Int iHSFLk
	Ref rHSFLkN
{extra}
	Let fHSFLkF := GetUIFloat "HUDMainMenu/HSF_Root/OVUM/_fn"
	Let fHSFLkB := GetUIFloat "HUDMainMenu/HSF_Root/OVUM/_fb"
	If fHSFLkF < 1
		Let fHSFLkF := 3
	EndIf
	If fHSFLkB < 1
		Let fHSFLkB := fHSFLkF
	EndIf
'''


def scripts(look, src_name):
    """{file name: text} of the generated UDFs; <prefix>.gek (OvLook.gek: called by OvBuild) calls <prefix>1.gek ..."""
    blocks = []
    need_j = [False]

    def block(path, label, x):
        x += ' '                        # RULE 12-19: every InjectUIComponent XML string ends with a space
        lines = []
        for i, p in enumerate(_pieces(x)):
            lines.append('\tLet sHSFLk %s Sv_Construct %s' % (':=' if i == 0 else '+=', _construct(p)))
        lines.append('\tInjectUIComponent "%s" "%%z " sHSFLk' % path)   # format ends with a space too (= tools/inject_pad.py)
        for ln in lines:
            if len(ln) > MAX_LINE:
                raise ValueError('script line too long (%d): %s' % (len(ln), ln[:80]))
        blocks.append('\t; %s\n' % label + '\n'.join(lines) + '\n')

    def emit(k, path, label):
        if isinstance(k, Repeat):
            x = k.template() + ' '
            if len(x.encode('cp1252')) > MAX_INJECT:
                raise ValueError('repeat %s: one copy is %d bytes of XML, over %d' % (label, len(x), MAX_INJECT))
            if len(x.encode('cp1252')) * k.batch > MAX_INJECT:
                raise ValueError('repeat %s: %d copies are over %d bytes of XML, make batch smaller' % (label, k.batch, MAX_INJECT))
            xy = []
            if not isinstance(k.x, X):
                xy.append('Let fHSFLkX := %s + iHSFLk * %s' % (_lit(k.x), _lit(k.dx)))
            if not isinstance(k.y, X):
                xy.append('Let fHSFLkY := %s + iHSFLk * %s' % (_lit(k.y), _lit(k.dy)))
            if k.batch == 1:
                lines = ['\tLet iHSFLk := 0', '\tWhile iHSFLk < %d' % k.count] + ['\t\t' + a for a in xy]
                for i, p in enumerate(_pieces(x)):
                    lines.append('\t\tLet sHSFLk %s Sv_Construct %s' % (':=' if i == 0 else '+=', _construct(p)))
                lines += ['\t\tInjectUIComponent "%s" "%%z " sHSFLk' % path, '\t\tLet iHSFLk += 1', '\tLoop']
            else:
                # batch copies to an inject: an inner loop adds them up (iHSFLkJ counts them)
                need_j[0] = True
                lines = ['\tLet iHSFLk := 0', '\tWhile iHSFLk < %d' % k.count, '\t\tLet sHSFLk := Sv_Construct " "',
                         '\t\tLet iHSFLkJ := 0', '\t\tWhile iHSFLkJ < %d && iHSFLk < %d' % (k.batch, k.count)]
                lines += ['\t\t\t' + a for a in xy]
                for p in _pieces(x):
                    lines.append('\t\t\tLet sHSFLk += Sv_Construct %s' % _construct(p))
                lines += ['\t\t\tLet iHSFLk += 1', '\t\t\tLet iHSFLkJ += 1', '\t\tLoop',
                          '\t\tInjectUIComponent "%s" "%%z " sHSFLk' % path, '\tLoop']
            for ln in lines:
                if len(ln) > MAX_LINE:
                    raise ValueError('script line too long (%d): %s' % (len(ln), ln[:80]))
            blocks.append('\t; %s0..%s%d\n' % (label, label, k.count - 1) + '\n'.join(lines) + '\n')
            return
        x = k.xml()
        if len(x.encode('cp1252')) + 1 <= MAX_INJECT:
            block(path, label, x)
            return
        if k.tag != 'rect' or not k.kids:
            raise ValueError('tile %s is %d bytes of XML: over %d, split it into several tiles' % (label, len(x), MAX_INJECT))
        # a big group: the rect alone first, then each child into it (same tiles, same order)
        block(path, label, '<rect name="%s">%s</rect>' % (k.name, k.body))
        for c in k.kids:
            if c.tag == 'raw':
                raise ValueError('raw XML inside the big group %s: put it in a smaller rect' % label)
            emit(c, path + '/' + k.name, label + '/' + c.name)

    for k in look.kids:
        emit(k, ROOT + look.path, k.name)
    files, cur, part = [], [], 0
    def flush():
        nonlocal cur, part
        name = look.prefix + ('.gek' if part == 0 else '%d.gek' % part)
        extra = '\tInt iHSFLkJ\n' if need_j[0] and any('iHSFLkJ' in b for b in cur) else ''
        body = HEAD.format(src=src_name, part=part, page=look.page, tile=look.path, extra=extra) + '\n' + ''.join(cur)
        files.append((name, body))
        cur = []
        part += 1
    size = len(HEAD) + 400
    for b in blocks:
        if cur and size + len(b) > MAX_GEK:
            flush()
            size = len(HEAD) + 400
        cur.append(b)
        size += len(b)
    flush()
    out = {}
    for k, (name, body) in enumerate(files):
        if k == 0 and part > 1:
            body += PARTS % (part, look.prefix)
        body += '\tSv_Destruct sHSFLk\n\nEnd\n'
        out[name] = body.replace('\n', '\r\n')
    return out


def page_xml(look):
    """the page's tiles as one XML file (fonts as 'F' / 'B' markers left in, preview.py maps them)"""
    return '<!-- generated by tools/ovum/look/make.py - the %s look (top-level tiles of OVUM/%s) -->\n%s\n' % (
        look.page, look.path, re.sub(r'(?=<(rect|image|text) )', '\n', look.xml()).strip())
