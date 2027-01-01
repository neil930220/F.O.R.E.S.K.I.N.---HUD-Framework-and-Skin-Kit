"""O.V.U.M. HEALTH page - look A.  THIS IS THE LOOK FILE: ChatGPT owns it (layout, colours, fonts, pictures).

Run `python3 make.py` after editing (then `python3 check.py` and `python3 preview.py --page health`). API: see
looklib.py's top. 0.46: the page is the whole 16:9 screen, 1706 x 960 HUD units (960 = screen height), its tiles sit at
0, 0 in the panel (top-level x / y = panel units). Free area x 24 .. 1682, y 52 .. 888: the tab strip is above it, the
footer line at y 900 below it (the panel look draws them; the key hint line in the footer is the panel's).

CONTRACT (check.py enforces it) - the game's scripts write into these tiles, so keep their NAMES, KINDS and the listed
children / traits; position, size, colour, font, zoom, depth, pictures and anything else are yours.
  HpV ApV text  hit points "285 / 300" and action points "82 / 90"
  Q0..Q5  rect  the body figure, parts HEAD TORSO LEFT ARM RIGHT ARM LEFT LEG RIGHT LEG. Traits the scripts set: _s0
                fine, _s1 hurt, _s2 crippled (one of them is 1). _fw _fh = the size of the figure picture. Children
                P0 P1 P2 image = the part drawn fine / hurt / crippled (show each with visible='_s0' / '_s1' / '_s2';
                colour = that state's tint). Their x / y / width / height here are the plain boxes drawn when no
                figure is installed; with a figure (addon.ini HealthFigure=, B.O.N.E.R. pictures 256 x 512, every part
                in its place) the game puts the part's picture into P0..P2 at 0, 0, _fw x _fh of Q.
  Gear    image 0.52: a figure's outer layer (gear silhouette with the rifle, never tinted), only for a figure folder
                that has gear.dds: the game sets its file and H _gear 1. Keep visible='_gear'.
  Fl      image the figure's outline picture, shown only with a figure: keep visible='_fig' (the game sets its file).
  L0..L5  rect  limb rows (same order as Q): traits _fr (condition 0..1), _cr (crippled), _hu (hurt). Children
                N text (limb name), V text (condition "87%"). 0.61: also clickable (pick the limb a Doctor's Bag
                heals): _hw _hh = click area from x / y, _hov (cursor over it), _pk (the picked limb - one at a time).
  Z0..Z5  rect  0.61: the figure's click areas, same order as Q (x / y, _hw _hh in panel units, nothing drawn). A limb
                row wins where a row and a zone overlap (HlHit.gek asks the rows first).
  Bs Bd Br Bx rect  Stimpak / Doctor's Bag / 0.62 RadAway / Rad-X buttons: traits _hov _has, _hw _hh = click area from x / y. Child L text
                ("STIMPAK  x6"), child I image (0.32: the game puts the item's S.P.E.R.M. picture into it, fitted
                into the box _ix _iy _iw _ih of the button, 0.46 - keep the name).
  NdR     text  the NEEDS header's right side (hardcore on / off)
  N0..N3  rect  NEEDS rows HUNGER THIRST SLEEP RADIATION: traits _fr (0..1), _bad. Children Nm V St text.
  EfR     text  the ACTIVE EFFECTS header's right side (count)
  E0..E14 rect  ACTIVE EFFECTS rows (0.46: as many as you like, 12 .. 40, evenly spaced; _hw = the row's width for the
                cursor): traits _has (shown), _k0.._k3 (kind: 0 good, 1 bad, 2 withdrawal, 3 need - one
                is 1), _cat (0.42: the source, for the icon - 1 chem 2 medicine 3 food 4 alcohol 5 gear 6 ability
                7 withdrawal 8 disease 0 other), _fid (the source's form id, a string). Children Ic image (effect icon, the game sets its file), Nm Kd T text
                (name, kind tag, time left), 0.42: Fx text (what it does, the Pip-Boy's way: "PER -2, CHR -1, DR +10",
                cut to about 60 characters with "+N more"). The rows are the Pip-Boy's EFFECTS list (OVUM.dll OVUM:Fx);
                more rows than E tiles scroll with the wheel. Row height = the E rows' dy (HlFxHov.gek reads E0 / E1 y).
  Eb Ek   image 0.42: the effects list's scroll track and knob (the game sets Ek y / height and both visible)
  Ed      rect  0.42: the hover card of an effects row: traits _on (shown), _row (the row), _n (lines used), _ds
                (description shown), _h (height, the game sets it: 40 + 20 x _n + D's height + 22), _w (width). Children N K text (name, kind + time),
                L0..L9 text (one effect each with the full actor value name, trait _has), D text (the base effects'
                descriptions, wraps). The game sets its y next to the hovered row.
  EfN     text  "no active effects" line
Names OVUM.dll looks up (Map OVUM OVPV HSF_Root) are not allowed for any tile.
"""
from looklib import Look, X

OV = 'FORESKIN\\Addons\\OVUM\\'
NONE = 'FORESKIN\\Prompt\\none.dds'
PAPER = (230, 232, 222)
STEEL = (206, 215, 218)
MUTED = (171, 182, 182)
SAGE = (190, 206, 145)
AMBER = (232, 157, 78)
RED = (246, 88, 73)
BLUE = (134, 193, 219)
RULE = (202, 214, 215, 42)
HEADER = (4, 6, 9, 168)
HAIR = 2 / 3
# 0.46 (Claude, Bald 12-22 "cover the whole screen with o.v.u.m"): the figure 350 x 700 instead of 276 x 552, taller
# need rows, 15 effects in view instead of 12.
TOP, BOTTOM, EDGE = 52, 888, 1682
BODY, MID, RIGHT = 24, 658, 1072
BODY_W, MID_W, FX_W = 620, 400, EDGE - RIGHT
FW, FH = 350, 700
FX, FY = BODY + (BODY_W - FW) // 2, 78
GEAR_W = FW * 838 / 605              # healthfig.py: GEAR_BOX is wider than BOX (the rifle), same right edge and height
LIMB_W = 148
# Front view. Indices are the game's anatomical order, not screen order.
LIMBS = (('HEAD', 425, 116), ('TORSO', 260, 238),
         ('LEFT ARM', 479, 337), ('RIGHT ARM', 41, 337),
         ('LEFT LEG', 428, 550), ('RIGHT LEG', 92, 550))
ROWS, ROW_Y, ROW_H = 15, 91, 53
# 0.61: the figure's click areas, LIMBS order, x0 y0 x1 y1 in the 350 x 700 figure
ZONES = ((139, 5, 211, 92), (107, 92, 243, 347), (243, 116, 320, 392), (30, 116, 107, 392),
         (175, 347, 265, 686), (85, 347, 175, 686))
FINE = (175, 198, 208, 190)
# 0.52 (Claude, Bald 12-28 "using gear figure and a skull layer", "when hurt the body will change color, so 3 layers"):
# a figure with a Gear layer has body and bones in one picture per limb (healthfig.py). Its colours after Bald's EFT shots
# of 21:27 ("what is dark, and the limb color is not fill color, it has a bit of neon"): fine = barely lighter than the
# page, hurt = red light, stronger the less is left (own pictures hurt_<limb>.dds), crippled = black bones
THREE_FINE, GEAR = 58, (205, 208, 212, 24)
NEON = (240, 14, 10)
CRIPPLED = (247, 44, 36, 229)
NEEDS = (('gear_ico_rad', (224, 183, 100)), ('gear_ico_water', BLUE),
         ('gear_ico_food', (215, 202, 157)), ('stat_sleep', (181, 182, 215)))


def texture(name):
    return OV + name + '.dds'


def part(trait, ops=''):
    return X('<copy src="parent()" trait="%s"/>%s' % (trait, ops))


def fraction(length):
    return part('_fr', '<max>0</max><min>1</min><mul>%d</mul>' % length)


def tint(flag, off, on, alpha=255):
    """Interpolate two colours using a 0..1 trait of the parent."""
    return X(''.join('<%s><copy src="parent()" trait="%s"/><mul>%d</mul><add>%d</add></%s>'
                     % (ch, flag, b - a, a, ch)
                     for ch, a, b in zip(('red', 'green', 'blue'), off, on)) + '<alpha>%d</alpha>' % alpha)


def heading(L, key, x, y, width, label, meta=None):
    L.image(key + 'Band', x, y, width, 36, color=HEADER, depth=2)
    L.image(key + 'Rule', x, y + 36 - HAIR, width, HAIR, color=RULE, depth=3)
    L.text(key + 'H', x + 14, y + 14.5, label, font='B', zoom=70, color=PAPER)
    if meta:
        L.text(meta, x + width - 14, y + 15, justify=4, zoom=60, color=STEEL)


def figure(L):
    L.image('BodyGlass', BODY, TOP, BODY_W, BOTTOM - TOP, tex=texture('health_glass'), depth=1)
    w = LIMB_W
    for i, (name, x, y) in enumerate(LIMBS):
        r = L.rect('L%d' % i, x, y, depth=9, _fr=1, _cr=0, _hu=0, _hov=0, _pk=0, _hw=w, _hh=43)
        r.image('Tab', 0, 0, w, 22, tex=texture('gear_caption'), depth=1)
        r.text('N', 6, 8, name, font='B', zoom=58, color=STEEL)
        r.image('Warning', w - 34, 3, 16, 16, tex=texture('health_broken'), color=RED, depth=3, visible='_cr')
        r.image('Well', 0, 23, w, 20, tex=texture('health_well'), depth=1)
        r.image('Fill', 2, 25, fraction(w - 4), 16, tex=texture('health_fill'),
                color=tint('_hu', (114, 137, 77), (203, 89, 23)), depth=2)
        r.image('Critical', 2, 25, w - 4, 16, color=(111, 12, 8, 105), visible='_cr', depth=3)
        r.text('V', w / 2, 30, justify=2, font='B', zoom=57, color=tint('_cr', PAPER, RED))
        # 0.61 (Claude, Bald 01-01 "like Tarkov: click the part on the figure, the Doctor's Bag heals only that one"):
        # the cursor over the row / its figure part lights it as the TREATMENT buttons do, the picked limb gets a frame
        r.image('Hover', 0, 0, w, 43, tex=texture('gear_focus'), color=(232, 240, 226, 150), depth=4, visible='_hov')
        for k, (px, py, pw, ph) in enumerate(((0, 0, w, 2), (0, 41, w, 2), (0, 0, 2, 43), (w - 2, 0, 2, 43))):
            r.image('Pk%d' % k, px, py, pw, ph, color=SAGE, depth=5, visible='_pk')

    # HlBuild replaces these six original silhouette masks with the configured
    # figure when available. Both paths use the same 1:2 registration.
    # On a hurt limb, interpolate from deep red at 30% to amber at 60%.
    # L0..5 must exist before their matching Q reads the live condition.
    for i in range(6):
        warm = X('<copy src="sibling(L%d)" trait="_fr"/><sub>0.3</sub>'
                 '<div>0.3</div><max>0</max><min>1</min>' % i)
        q = L.rect('Q%d' % i, FX, FY, depth=3, _s0=1, _s1=0, _s2=0, _fw=FW, _fh=FH, _warm=warm,
                   _three=part('_gear'), _two=part('_gear', '<eq>0</eq>'),
                   _heat=X('<copy src="sibling(L%d)" trait="_fr"/><mul>-250</mul><add>280</add><max>110</max><min>255</min>' % i))
        fine = X(''.join('<%s>%d</%s>' % (ch, v, ch) for ch, v in zip(('red', 'green', 'blue'), FINE)) +
                 '<alpha><copy src="parent()" trait="_three"/><mul>%d</mul><add>%d</add></alpha>' % (THREE_FINE - FINE[3], FINE[3]))
        # _two = 1 for the older figures (outline, no Gear), _three = 1 for a figure in three layers: one of the two colours
        mix = lambda ch, old, new: ('<%s>' % ch + old + '<mul src="parent()" trait="_two"/><add><copy src="parent()" trait="_three"/>'
                                    + new + '</add></%s>' % ch)
        amber = '<copy src="parent()" trait="_warm"/><mul>%d</mul><add>%d</add>'
        hurt = X(''.join(mix(ch, amber % (b - a, a), '<mul>%d</mul>' % n) for ch, a, b, n in
                         zip(('red', 'green', 'blue'), (183, 25, 22), (244, 149, 56), NEON)) +
                 mix('alpha', '<copy>224</copy>', '<mul src="parent()" trait="_heat"/>'))
        dead = X(''.join('<%s><copy src="parent()" trait="_two"/><mul>%d</mul></%s>' % (ch, v, ch)
                         for ch, v in zip(('red', 'green', 'blue'), CRIPPLED)) + '<alpha>%d</alpha>' % CRIPPLED[3])
        for j, col in enumerate((fine, hurt, dead)):
            q.image('P%d' % j, 0, 0, FW, FH, tex=texture('health_part%d' % i),
                    color=col, depth=1, visible='_s%d' % j)
    # 0.61: the figure's click areas (boxes of the default part masks in the 350 x 700 figure, cut apart where they
    # met; every figure shares that 1:2 registration)
    for i, (x0, y0, x1, y1) in enumerate(ZONES):
        L.rect('Z%d' % i, FX + x0, FY + y0, depth=1, _hw=x1 - x0, _hh=y1 - y0)
    L.image('Gear', FX + FW - GEAR_W, FY, GEAR_W, FH, tex=NONE, color=GEAR, depth=2, visible='_gear')
    L.image('Fl', FX, FY, FW, FH, color=(60, 70, 74, 126), depth=5, visible='_fig')
    L.image('Film', FX, FY, FW, FH, tex=texture('health_film'), depth=6)

    # The game supplies one current / maximum string per vital.
    for key, x, label, icon, colour in (('Hp', 74, 'HEALTH', 'nav_health', (191, 220, 112)),
                                        ('Ap', 356, 'ACTION POINTS', 'health_ap', BLUE)):
        L.image(key + 'Icon', x, 810, 42, 42, tex=texture(icon), color=colour, depth=5)
        L.text(key + 'L', x + 54, 805, label, font='B', zoom=57, color=STEEL)
        L.text(key + 'V', x + 54, 834, font='B', zoom=124, color=colour)


# 0.62 (Claude, Bald 01-01: RadAway and Rad-X buttons on HEALTH): TREATMENT holds 2 x 2 buttons (Stimpak, Doctor's Bag /
# RadAway, Rad-X), each as wide as before so "BAG > RIGHT ARM  3" still fits, the wells lower (156 -> 98); NEEDS moves
# down by 70, its rows 135 -> 117.5 high (the bar at 94 .. 102 still inside)
KIT_H, NEEDS_Y = 316, 382


def treatment(L):
    L.image('KitGlass', MID, TOP, MID_W, KIT_H, color=(4, 7, 9, 115), depth=1)
    heading(L, 'Kit', MID, TOP, MID_W, 'TREATMENT')
    w, tab, well, gap = 178, 24, 98, 10
    for key, x, y in (('Bs', MID + 15, TOP + 50), ('Bd', MID + MID_W - 15 - w, TOP + 50),
                      ('Br', MID + 15, TOP + 50 + tab + well + gap), ('Bx', MID + MID_W - 15 - w, TOP + 50 + tab + well + gap)):
        # _ix _iy _iw _ih: the box the game fits the item's picture into (0.46, HlPic.gek)
        b = L.rect(key, x, y, depth=6, _hov=0, _has=0, _hw=w, _hh=tab + well,
                   _ix=9, _iy=tab + 7, _iw=w - 18, _ih=well - 14)
        b.image('Tab', 0, 0, w, tab, tex=texture('gear_caption'), depth=1)
        b.text('L', 7, 9, font='B', zoom=57, color=tint('_has', MUTED, PAPER))
        b.image('Well', 0, tab, w, well, tex=texture('health_supply'), depth=1)
        # 0.32 (Claude, Bald: "treatment will use sperm output"): the item's own picture - the game puts the
        # S.P.E.R.M. / S.A.C.K. picture into I (HlPic.gek: file, x, y, size, fitted into the button's box). 0.33: zoom -1
        # (stretch to width / height) - without it the game draws the texture at its own size, cut by the tile
        b.raw('<image name="I"><filename>%s</filename><systemcolor>0</systemcolor>'
              '<x>8</x><y>28</y><width>1</width><height>1</height><zoom>-1</zoom>'
              '<red>255</red><green>255</green><blue>255</blue>'
              '<alpha><copy src="parent()" trait="_has"/><mul>156</mul><add>99</add></alpha>'
              '<depth>2</depth></image>' % NONE)
        b.image('Empty', 0, tab, w, well, tex=texture('gear_empty'), color=(215, 218, 222, 194),
                visible=part('_has', '<eq>0</eq>'), depth=3)
        b.image('Available', 0, tab + well - 2, w, 2, color=SAGE, visible='_has', depth=4)
        b.image('Hover', 0, tab, w, well, tex=texture('gear_focus'), color=(232, 240, 226, 210),
                visible='_hov', depth=5)


def needs(L):
    L.image('NeedsGlass', MID, NEEDS_Y, MID_W, BOTTOM - NEEDS_Y, color=(5, 8, 10, 134), depth=1)
    heading(L, 'Nd', MID, NEEDS_Y, MID_W, 'NEEDS', 'NdR')
    step = (BOTTOM - NEEDS_Y - 36) / 4                  # 135
    bar = MID_W - 36
    for i, (icon, colour) in enumerate(NEEDS):
        n = L.rect('N%d' % i, MID, NEEDS_Y + 36 + i * step, depth=6, _fr=0, _bad=0)
        ink = tint('_bad', colour, AMBER)
        n.image('Icon', 18, 34, 42, 42, tex=texture(icon), color=colour, depth=2)
        n.text('Nm', 76, 31, font='B', color=STEEL, zoom=66)
        n.text('V', 76, 60, font='B', color=ink, zoom=106)
        n.text('St', MID_W - 19, 64, justify=4, zoom=74, color=tint('_bad', STEEL, AMBER))
        n.image('Track', 18, 94, bar, 8, color=(90, 100, 101, 117), depth=2)
        n.image('Fill', 18, 94, fraction(bar), 8, color=ink, depth=3)
        n.image('Ticks', 18, 94, bar, 8, tex=texture('health_marks'), depth=4)
        if i < 3:
            n.image('Rule', 0, step - HAIR, MID_W, HAIR, color=RULE, depth=2)


def effects(L):
    w, h = FX_W, ROW_H
    L.image('EffectsGlass', RIGHT, TOP, w, BOTTOM - TOP, color=(4, 7, 9, 99), depth=1)
    heading(L, 'Ef', RIGHT, TOP, w, 'ACTIVE EFFECTS', 'EfR')
    t = L.repeat('E', ROWS, RIGHT, ROW_Y, dy=h, depth=6, visible=X('<copy src="me()" trait="_has"/>'),
                 _has=0, _k0=1, _k1=0, _k2=0, _k3=0, _cat=0, _fid=X('-'), _hw=w, _vb=0)
    t.image('B', 0, 0, w, h, color=(4, 7, 9, 85), depth=1)
    t.image('U', 0, h - HAIR, w, HAIR, color=RULE, depth=2)
    # The four mutually exclusive flags also tint the effect kind.
    colours = (SAGE, RED, AMBER, BLUE)
    for k, col in enumerate(colours):
        t.image('S%d' % k, 0, 6, 2.5, h - 12, color=col, depth=2, visible='_k%d' % k)
    t.image('Ic', 16, 10, 32, 32, tex=NONE, depth=3, visible=X('<copy src="parent()" trait="_vb"/><eq>0</eq>'))
    # 0.60: F11 "Perk pictures: Vault Boy" - an ability that one of the player's perks gives shows that perk's own picture
    # (HlFxIc.gek / VbAb.gek write it, OVUM.dll fits its drawing into the box _bx _by _bs and sets the row's _vb)
    t.image('Vb', 16, 10, 32, 32, tex=NONE, color=PAPER, depth=3, visible='_vb', _bx=16, _by=10, _bs=32)
    t.text('Nm', 64, 11, font='B', color=PAPER, zoom=66)
    # 0.32 (Claude): each colour starts with a copy - a formula that starts with <add> adds onto the old value
    # every time the game works it out again.
    ink = X(''.join('<%s>' % ch + '<copy src="parent()" trait="_k0"/><mul>%d</mul>' % colours[0][idx] + ''.join(
        '<add><copy src="parent()" trait="_k%d"/><mul>%d</mul></add>' % (k, c[idx])
        for k, c in enumerate(colours) if k) + '</%s>' % ch
        for idx, ch in enumerate(('red', 'green', 'blue'))) + '<alpha>255</alpha>')
    # 0.56 (Bald 12-29 "B"): corner marks around the icon, in the kind's colour (make_badge.py)
    t.image('Fr', 8, 2, 48, 48, tex=OV + 'fx_corners.dds', color=ink, depth=4)
    # 0.42 placeholder (Claude): the kind tag and the time on the right, what the effect does under the name
    t.text('Kd', w - 16, 11.5, justify=4, color=ink, zoom=52)
    t.text('T', w - 16, 32.5, justify=4, color=STEEL, zoom=58)
    t.text('Fx', 64, 33, color=MUTED, zoom=55)
    L.text('EfN', RIGHT + 16, ROW_Y + 23, color=MUTED, zoom=68)
    # 0.42: scroll track and knob (the game sets Ek y / height, both visible when the list is longer than its rows)
    L.image('Eb', RIGHT + w - 4, ROW_Y, 3, ROWS * h, color=(202, 214, 215, 30), depth=7, visible=0)
    L.image('Ek', RIGHT + w - 5, ROW_Y, 5, 80, color=(202, 214, 215, 150), depth=8, visible=0)
    # 0.42: the hover card (B.A.N.K.'s INSPECT colours), left of the list
    d = L.rect('Ed', RIGHT - 432, ROW_Y, depth=40, visible=X('<copy src="me()" trait="_on"/>'), _on=0, _row=0, _n=0,
               _ds=0, _h=120, _w=420)
    d.image('Bg', 0, 0, X('<copy src="parent()" trait="_w"/>'), X('<copy src="parent()" trait="_h"/>'),
            color=(0, 0, 0, 235), depth=1)
    d.image('Rim', 0, 0, X('<copy src="parent()" trait="_w"/>'), 1, color=(202, 214, 215, 90), depth=2)
    d.text('N', 12, 8, font='B', color=PAPER, zoom=60, wrap=300)
    d.text('K', 408, 10, justify=4, color=STEEL, zoom=44)
    for i in range(10):
        d.text('L%d' % i, 14, 38 + 20 * i, color=PAPER, zoom=50, visible=X('<copy src="me()" trait="_has"/>'), _has=0)
    d.text('D', 14, X('<copy src="parent()" trait="_n"/><mul>20</mul><add>44</add>'), color=MUTED, zoom=46, wrap=392,
           visible=X('<copy src="parent()" trait="_ds"/>'))


def build():
    L = Look('health')
    figure(L)
    treatment(L)
    needs(L)
    effects(L)
    return L
