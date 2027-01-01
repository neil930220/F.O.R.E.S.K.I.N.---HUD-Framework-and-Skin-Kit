"""O.V.U.M. OVERALL page - look A.  THIS IS THE LOOK FILE: ChatGPT owns it (layout, colours, fonts, pictures).

Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py`). API: see looklib.py's top.
The page is 1706 x 960 HUD units = the whole 16:9 screen (960 = screen height); its free area is x 24 .. 1682,
y 52 .. 888 (above it the page tabs, below it the footer - the panel look draws them). Pictures: Data\\Textures\\..., your own PNGs go into art/
and become textures\\FORESKIN\\Addons\\OVUM\\<name>.dds (make_art.py).

CONTRACT (check.py enforces it) - the game's scripts write into these tiles, so keep their NAMES, KINDS and the listed
children / traits; position, size, colour, font, zoom, depth, pictures are yours:
  Pv  image   the live 3D player picture (OVUM.dll renders into it; its width / height set the render's aspect)
              visible='_pvon' (the page's trait). Keep the texture FORESKIN\\white.dds and colour white.
  Pb  image   hidden (visible=0); its colour = the clear colour behind the player (only seen with PreviewBackdrop=0)
  Pt  text    status line over the picture ("PLAYER PREVIEW", errors)
  BaV + BaVs  level (text + its shadow copy)          Nm + Nms  character name
  Kt + Kts    karma title       Kv + Kvs  karma value Ke  image  karma emblem (scripts swap karma_0..4.dds)
  Xv + Xvs    XP value          Xn  text  "x XP to level n"
  Xp  rect    XP bar group: trait _fr (0..1, scripts set it); draw the fill with width X('<copy src="parent()"
              trait="_fr"/><mul>W</mul>')
  Mn0..Mn5 rect  each with text child V (value) - Q / D / K / L / C / KARMA numbers
  Ot0..Ot4 rect  sub-tab buttons GENERAL / COMBAT / SURVIVAL / RECORDS / REPUTATION: traits _act _ina _hov (scripts set
              them) and _hw _hh (click area width / height from the rect's x / y). 0.57: the last two are look files of
              their own (records_A.py = P/O/Rc, reputation_A.py = P/O/Rp, x 634 .. 1682, y 98 .. 888); while one of them
              shows (the page's trait _sub 3 / 4) the tiles below the tabs hide: visible=MAIN
  M0..M13 rect   number tiles: children I (image, scripts tint it), Ic (icon letter), V (value), L (label)
  R0..R33 rect   STATISTICS rows: trait _hd (1 = header row, scripts set it), _kx / _kxh (K's x on normal / header
              rows); children K (key text) and V (value text)
Anything else (plates, lines, pictures, labels) you may add, move or remove freely.
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
WHITE = (255, 255, 255)
PAPER = (231, 231, 217)
SILVER = (213, 220, 222)
MUTED = (173, 178, 170)
SAGE = (199, 204, 165)
INK = (24, 27, 22)

# 0.46 (Claude, Bald: "cover the whole screen with ovum"): the page fills x 24 .. 1682, y 52 .. 888.
TOP, BOTTOM, EDGE = 52, 888, 1682
# Retain the camera's aspect (470 : 664 before 0.46) and the space it reserves below the feet.
VIEW = (24, TOP, 592, BOTTOM - TOP)
RIGHT = VIEW[0] + VIEW[2] + 18
WIDTH = EDGE - RIGHT
TAB_H, STATS_TOP = 46, 298
METRICS_TOP = TOP + TAB_H
TABLE_TOP, ROW = 352, 31.5          # 17 rows to the bottom edge
TABLE_W = (WIDTH - 12) / 2
SECTIONS = {0: 'record', 9: 'health', 17: 'people', 29: 'cards'}
MAIN = X('<copy src="parent()" trait="_sub"/><lt>3</lt>')      # GENERAL / COMBAT / SURVIVAL
SUBS = ('GENERAL', 'COMBAT', 'SURVIVAL', 'RECORDS', 'REPUTATION')
GENERAL = (
    ('quests', (184, 200, 135)), ('places', (151, 185, 195)),
    ('medal', (221, 192, 122)), ('days', (201, 202, 182)),
    ('sleep', (170, 178, 196)), ('books', (166, 190, 184)),
    ('speech', (186, 201, 147)),
)


def profile(L):
    x0, y0, w, h = VIEW
    mid, foot = x0 + w / 2, y0 + h
    # The DLL can supply an opaque room or a cutout of the player. Keep
    # the area behind the latter open to the same glass as the statistics.
    L.image('Bg', *VIEW, color=(5, 8, 10, 62), depth=1)
    L.image('Identity', x0 + 6, y0 + 6, w - 12, 82, color=(5, 7, 9, 100), depth=2)
    L.image('Pb', *VIEW, color=(34, 36, 34), depth=2, visible=0)
    L.image('Pv', *VIEW, color=WHITE, depth=3, visible='_pvon')
    L.image('Shade', *VIEW, tex=OV + 'profile_mask.dds', color=(*WHITE, 202), depth=4)
    L.text('Pt', mid, y0 + h / 2 - 9, 'PLAYER PREVIEW', justify=2, color=PAPER, zoom=62)

    # Keep the centre of the portrait clear even with bulky headgear.
    L.image('Le', x0 + 16, y0 + 13, 68, 68, tex=OV + 'level\\25.dds', depth=5)   # 0.56: the game sets level\\<level>.dds
    L.shadow_text('BaV', x0 + 92, y0 + 35, color=PAPER, zoom=244)
    for i, key in enumerate(('QST', 'DAYS', 'KILLS', 'LOC', 'CHAL', 'KARMA')):
        col = i % 2
        r = L.rect('Mn%d' % i, x0 + w - (220, 112)[col], y0 + 19 + 23.5 * (i // 2))
        r.text('K', 0, .5, key, color=MUTED, zoom=52)
        r.text('V', (92, 96)[col], 0, justify=4, color=PAPER, zoom=59)

    L.image('Ke', x0 + 22, y0 + 108, 90, 90, tex=OV + 'karma_2.dds', depth=5)
    L.shadow_text('Kt', x0 + 67, y0 + 207, font='B', justify=2, color=PAPER, zoom=60)
    L.shadow_text('Kv', x0 + 67, y0 + 228, justify=2, color=SILVER, zoom=57)

    # One baseline for current and remaining experience, with a common track.
    bar = w - 186
    left, right = x0 + 93, x0 + 93 + bar
    L.shadow_text('Nm', mid, foot - 78, font='B', justify=2, color=PAPER, zoom=100)
    L.image('Xb', left, foot - 48, 40, 18, tex=OV + 'exp_label.dds', color=SAGE, depth=5)
    L.text('Xk', left + 20, foot - 41.3, 'EXP', font='B', justify=2, color=INK, zoom=46)
    L.shadow_text('Xv', left + 48, foot - 42.5, color=PAPER, zoom=70)
    L.text('Xn', right, foot - 41.8, justify=4, color=SILVER, zoom=55)
    xp = L.rect('Xp', left, foot - 21, _fr=0)
    xp.image('Track', 0, 0, bar, 4, color=(81, 86, 81, 180), depth=1)
    xp.image('Fill', 0, 0, X('<copy src="parent()" trait="_fr"/><mul>%g</mul>' % bar),
             4, color=(190, 207, 133), depth=2)


def tabs(L):
    L.image('Rail', RIGHT, TOP, WIDTH, TAB_H, color=(6, 8, 10, 124), depth=2)
    # Click areas meet at the fifths (0.57). Only the current or hot tab gets ink.
    for i, label in enumerate(SUBS):
        w = WIDTH / 5
        t = L.rect('Ot%d' % i, RIGHT + i * w, TOP, depth=8,
                   _act=int(i == 0), _ina=int(i != 0), _hov=0, _hw=w, _hh=TAB_H)
        for key, trait, tint, depth in (('H', '_hov', (91, 97, 83, 172), 1),
                                        ('A', '_act', (214, 217, 181), 2)):
            t.image(key, w / 2 - 92, 7, 184, 32, tex=OV + 'index_tab.dds',
                    color=tint, depth=depth, visible=trait)
        t.text('L', w / 2, 19.2, label, justify=2, color=SILVER, zoom=75, visible='_ina')
        t.text('D', w / 2, 19.2, label, font='B', justify=2, color=INK, zoom=75, visible='_act')


def metrics(L):
    # The inset and the stripes share the exact bounds of the two rows.
    # Alpha in both textures lets the panel's live glass show through.
    L.image('Tint', RIGHT, METRICS_TOP, WIDTH, STATS_TOP - METRICS_TOP,
            color=(6, 8, 10, 105), depth=1, visible=MAIN)
    L.image('MetricGlass', RIGHT, METRICS_TOP, WIDTH, STATS_TOP - METRICS_TOP,
            tex=OV + 'stat_glass.dds', depth=2, visible=MAIN)
    # The first row carries the symbols. Combat and Survival use script-supplied
    # letters in field tags, so a different list of stats still reads correctly.
    modes = {key: X('<copy src="sibling(Ot%d)" trait="%s"/>' % (i, trait))
             for key, i, trait in (('_gen', 0, '_act'), ('_code', 0, '_ina'),
                                   ('_combat', 1, '_act'), ('_survival', 2, '_act'))}
    for i in range(14):
        col, first = i % 7, i < 7
        cx = RIGHT + (col + .5) * WIDTH / 7
        m = L.rect('M%d' % i, cx, METRICS_TOP + (13 if first else 134), visible=MAIN, **(modes if first else {}))
        if first:
            picture, tone = GENERAL[col]
            m.image('Symbol', -20, 0, 40, 40, tex=OV + 'stat_' + picture + '.dds',
                    color=tone, visible='_gen')
            m.image('Tag', -21, -1, 42, 42, tex=OV + 'stat_tag.dds',
                    color=(171, 177, 170), visible='_combat')
            m.image('Cap', -21, -1, 42, 42, tex=OV + 'stat_cap.dds',
                    color=(184, 181, 157), visible='_survival')
            m.image('I', -13.5, 6.5, 27, 27, tex=OV + 'stat_inlay.dds',
                    color=(*SAGE, 146), depth=2, visible='_code')
            m.text('Ic', 0, 15.8, font='B', justify=2, color=INK, zoom=84, visible='_code')
        else:
            # The contract writes these on both rows.
            m.image('I', 0, 0, 1, 1, color=MUTED, visible=0)
            m.text('Ic', 0, 0, visible=0)
        m.text('V', 0, 56 if first else 0, justify=2, color=PAPER, zoom=118)
        m.text('L', 0, 84 if first else 28, justify=2, color=(216, 217, 205), zoom=59)


def statistics(L):
    L.shadow_text('StT', RIGHT + 6, 320.5, 'STATISTICS', color=PAPER, zoom=88,
                  shadow=(0, 0, 0, 120), offset=1, visible=MAIN)
    L.image('Rule', RIGHT + 138, 325, WIDTH - 138, 2 / 3, color=(150, 156, 138, 63), depth=3, visible=MAIN)
    # Leave the heading and centre gap clear so the view continues between panes.
    for col in range(2):
        L.image('Table%d' % col, RIGHT + col * (TABLE_W + 12), TABLE_TOP, TABLE_W, 17 * ROW,
                color=(6, 8, 10, 96), depth=1, visible=MAIN)
    for i in range(34):
        col, line = divmod(i, 17)
        r = L.rect('R%d' % i, RIGHT + col * (TABLE_W + 12), TABLE_TOP + line * ROW, visible=MAIN, _hd=0, _kx=26, _kxh=40)
        r.image('H', 0, 0, TABLE_W, ROW, color=(3, 5, 6, 156), depth=1, visible='_hd')
        r.image('U', 0, ROW - 2 / 3, TABLE_W, 2 / 3, color=(206, 211, 199, 26), depth=2)
        if i in SECTIONS:
            r.image('Mark', 11, (ROW - 20) / 2, 20, 20, tex=OV + 'sec_' + SECTIONS[i] + '.dds',
                    color=SAGE, depth=3, visible='_hd')
        r.text('K', 26, ROW / 2 - 3.6, font='B' if i in SECTIONS else 'F',
               color=PAPER if i in SECTIONS else (209, 211, 201), zoom=67)
        r.text('V', TABLE_W - 15, ROW / 2 - 3.6, justify=4, color=SILVER, zoom=67)


def build():
    L = Look('overall')
    L.image('Field', RIGHT, TOP, WIDTH, BOTTOM - TOP, tex=OV + 'survey.dds',
            color=(*WHITE, 72), depth=.6)
    profile(L)
    tabs(L)
    metrics(L)
    statistics(L)
    return L
