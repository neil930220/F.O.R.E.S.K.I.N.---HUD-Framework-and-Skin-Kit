"""Writes the skin.ini of the Outlaw skin from the measures in layout.py.      python make_skin.py <mod folder>

The first version of the skin comes from here. Once it has been arranged in the game (the editor saves into skin.ini), skin.ini
is the original and this is only its history."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import *        # noqa
from skinfile import *      # noqa

TEXT, ITAL, SERIF, SCRIPT, WOOD = '[Opt.FontText]', '[Opt.FontItalic]', '[Opt.FontSerif]', '[Opt.FontScript]', '[Opt.FontWood]'
BLINK = '(0.45 + 0.55 * Blink)'
FX = 6                      # effect discs


def skin():
    OUT.append('; The Outlaw skin of F.O.R.E.S.K.I.N. by ImBald: a frontier HUD with a round map, cores and leather bars. Needs FORESKIN.')
    OUT.append('; Only English letters, digits and symbols; a comment stands on its own line. Sizes and places are pixels on a screen 1440')
    OUT.append('; high. A Parent must stand above its children.')
    OUT.append('')
    sec('Skin', Name='Outlaw', Author='ImBald', Version='0.2', Api='0.9', BaseHeight=1440,
        Includes='SHAFT,SHAFT_Operator,SHAFT_VaultBoy,SHAFT_Smooth,SHAFT_SmoothClear,SHAFT_OperatorSmooth,SHAFT_OperatorSmoothClassic,SHAFT_VaultBoySmooth,SHAFT_VaultBoySmoothClassic,CONDOM',
        HideStock='EnemyHealth,XPMeter,SneakMeter,Messages,Quest')
    OUT.append('; the whole HUD this see-through: Options, HUD opacity')
    OUT.append('Opacity=Opt.Opacity / 100')
    options()
    note('The skin is made for its own fonts 16 to 20. A game font picked on the Options page (Chinese, Japanese, Korean, Russian ...)',
         'is drawn at the capital height of font 16; the skin\'s own fonts stay as they are (Fit = 1).')
    sec('Fonts', Design=16, Fit16=1, Fit17=1, Fit18=1, Fit19=1, Fit20=1)
    note('Bone: letters and pictures. Gold: the second line of a card, the quest. Red: danger. Health, Eye, Need, Rads, Air: the bars.')
    sec('Palette', Bone='@Opt.TextColor', Gold='@Opt.GoldColor', Red='@Opt.RedColor', Dim='214,210,202,150', Health='@Opt.HpColor', Eye='@Opt.ApColor',
        Need='@Opt.NeedColor', Rads='150,170,62', Air='112,164,186')
    corner()
    mapdisc()
    left()
    place()
    quest()
    banner()
    prompt()
    sneak()
    enemy()
    dead()
    stock()


def options():
    note('Options (the editor, Options page; your choices are kept in Config\\FORESKIN\\User\\Outlaw.ini by name). "(restart)" in a',
         'help text: seen after a game restart, the rest changes live.')
    rows = []

    def H(t):
        rows.append(('- | %s | heading | |' % t, None))

    def O(name, label, kind, spec, default, hlp):
        rows.append(('%s | %s | %s | %s | %s' % (name, label, kind, spec, default), (name, hlp)))
    H('Map')
    O('MapShow', 'Round map', 'choice', 'Map,Radar,Off', 'Map', 'Map: the picture of the world map with you in the middle. Radar: the same marks on dark glass. In a building it is always the radar. Changes live.')
    O('MapSize', 'Size (%)', 'slider', '60,160,5', '100', 'The map at the top left. (restart)')
    O('MapZoom', 'Zoom', 'slider', '4,24,1', '11', 'The higher, the closer: how many times the whole world map is as wide as the round one. Changes live.')
    O('MapTurn', 'North', 'choice', 'Fixed,Turning', 'Fixed', 'Turns with you: the way you look is always up and the arrow on the rim shows north. Changes live.')
    O('MapLight', 'Lighter map (%)', 'slider', '0,60,5', '20', 'A light veil over the map picture, which is dark in most games. Changes live.')
    O('MapPlaces', 'Places', 'choice', 'Known,Off', 'Known', 'The places of the world map you have found. Changes live.')
    O('MapPeople', 'People', 'choice', 'All,Enemies,Off', 'All', 'The dots of those your Perception notices, the same ones as on the compass: red = enemy. Changes live.')
    O('MapDoors', 'Doors', 'toggle', '', '1', 'Doors to other places near you. Changes live.')
    O('MapQuest', 'Quest targets', 'toggle', '', '1', 'Of the active quest; one that is off the map sits on the rim. Changes live.')
    H('Health and cores')
    O('VitShow', 'Show the bars', 'choice', 'Always,Needed', 'Always', 'Needed: only in combat, while something is not full, and for a moment after a change. Changes live.')
    O('VitSize', 'Size (%)', 'slider', '60,140,5', '100', 'Everything at the bottom left. (restart)')
    O('TopRow', 'Lightning bar shows', 'choice', 'Auto,Needs,Rads,Off', 'Auto', 'Auto: in hardcore mode the lowest of water, food and sleep, else rads; while rads change always rads. Under water it is your breath. Changes live.')
    O('Numbers', 'Numbers beside the bars', 'toggle', '', '0', 'Health, AP and what the top bar measures as numbers. Changes live.')
    O('HpLow', 'Heart flashes red below (%)', 'slider', '10,60,5', '25', 'Changes live.')
    O('Hurt', 'Red screen edge when nearly dead', 'toggle', '', '1', 'Below the same percent. Changes live.')
    O('Status', 'Effects and warnings', 'slider', '0,%d,1' % FX, '4', 'Small discs at the right of the bars: at most so many effects with their time, harmful ones first; also worn armour and too much weight. 0: none. Changes live.')
    O('Dead', 'The word DEAD', 'toggle', '', '1', 'Over a dark screen when your health is gone. Changes live.')
    H('Weapon and company')
    O('BoxShow', 'Weapon box', 'choice', 'Always,Drawn,Off', 'Always', 'Drawn: only while a weapon is out. Changes live.')
    O('AmmoMode', 'Small number', 'choice', 'Reserve,Total', 'Reserve', 'Reserve: the rounds in your pack. Total: those and the ones in the weapon. Changes live.')
    O('AmmoLow', 'Big number turns red at (%)', 'slider', '0,50,5', '20', 'At or below this part of a full magazine. Changes live.')
    O('Mate', 'Companion', 'choice', 'Always,Hurt,Off', 'Always', 'The box over the weapon: who follows you, health and strength (fatigue). With several the one who is worst off. Hurt: only while below full health or in combat. Changes live.')
    O('MateName', 'Name of the companion', 'toggle', '', '0', 'Changes live.')
    H('Messages, money, experience')
    O('NtfCards', 'Messages at once', 'slider', '1,4,1', '4', 'At the left, the newest on top. Changes live.')
    O('NtfSeconds', 'Message time (s)', 'slider', '1,4,0.5', '4', 'Seconds a message stays, at most Seconds in Config\\FORESKIN\\Notify.ini (4). Changes live.')
    O('Money', 'Money earned and spent', 'choice', 'Dollar,Caps,Off', 'Dollar', 'A line over the companion when your caps change. Dollar: with a $. Caps: with a bottle cap. Changes live.')
    O('ShowXP', 'Experience', 'toggle', '', '1', 'The line for XP and the banner for a new level. Changes live.')
    H('Place and quest')
    O('PlaceShow', 'Time and place', 'choice', 'Arrival,Always,Off', 'Arrival', 'At the top right. Arrival: for some seconds after you come to a new place. Changes live.')
    O('PlaceFont', 'Name of the place', 'choice', 'Auto,Written,Printed', 'Auto', 'Auto: written by hand outside, printed with wooden type in a building and for names with capitals or numbers in them (HELIOS One, Vault 22). Changes live.')
    O('Clock', 'Clock', 'choice', '12h,24h', '12h', 'Changes live.')
    O('Wanted', 'WANTED line', 'toggle', '', '1', 'Instead of the time while somebody is after you. Changes live.')
    O('Tracker', 'Quest', 'toggle', '', '1', 'The active quest and its objectives at the right. Changes live.')
    O('TrackerMode', 'Quest shows', 'choice', 'Notify.ini,Flash,Always,Key', 'Notify.ini', 'Notify.ini: as TrackerMode there says. Flash: for 5 seconds when the quest or its objectives change, and while the tracker key (J) is held. Always. Key: only while that key is held. Changes live.')
    O('Banner', 'Banner when a quest ends', 'toggle', '', '1', 'Changes live.')
    H('What you look at, enemies')
    O('PromptAt', 'Prompt', 'choice', 'Corner,Thing', 'Corner', 'Corner: at the bottom right. Thing: under the thing itself. (restart)')
    O('ShowSneak', 'Eye while sneaking', 'toggle', '', '1', 'The more it opens and the fuller its ring, the closer they are to finding you. Changes live.')
    O('EnemyBar', 'Enemy health', 'toggle', '', '1', 'Changes live.')
    O('EnemyName', 'Enemy name', 'toggle', '', '1', 'Changes live.')
    O('KillMark', 'Red cross for a kill', 'toggle', '', '1', 'At the crosshair. Changes live.')
    H('Colours')
    O('TextColor', 'Letters and pictures', 'color', '', '244,240,230', 'Changes live.')
    O('GoldColor', 'Second lines', 'color', '', '226,196,138', 'Changes live.')
    O('RedColor', 'Danger', 'color', '', '222,58,44', 'Changes live.')
    O('HpColor', 'Health bar', 'color', '', '176,26,24', 'Changes live.')
    O('ApColor', 'AP bar', 'color', '', '218,150,52', 'Changes live.')
    O('NeedColor', 'Lightning bar', 'color', '', '168,168,164', 'Changes live.')
    O('Opacity', 'HUD opacity (%)', 'slider', '20,100,5', '100', 'The whole HUD a bit see-through. Changes live.')
    H('Fonts')
    for n, l, d in (('FontText', 'Text', 16), ('FontItalic', 'Second lines', 17), ('FontSerif', 'Time, area, ammo', 18), ('FontScript', 'Written names', 19), ('FontWood', 'Printed names', 20)):
        O(n, l, 'choice', '%d,7,1,2,3,4,5,6,8' % d, d, 'Font %d is the skin\'s own (Latin letters). For Chinese, Japanese, Korean, Russian ... pick a game font your language patch has (7 for texts, 8 for bold usually). (restart)' % d)
    assert not any(ln.split(' | ')[2] == 'choice' and ' ' in ln.split(' | ')[3] for ln, _ in rows)          # Options.gek takes one word
    sec('Options')
    for i, (ln, h) in enumerate(rows):
        OUT.append('Option%d=%s' % (i + 1, ln))
        if h:
            OUT.append('Help.%s=%s' % h)


# ------------------------------------------------------------------------------------------------ bottom left
W, H = 700, 330
BY = H - EDGE - BOX                            # top of the weapon box in the invisible corner block
SHORT = '(OutKind - 2 * floor(OutKind / 2) == 1)'


def more(text):
    """lines after the first of a long text (FORESKIN counts them: Lines.<Widget>)"""
    return '(Lines.%s - 1)' % text


def row(g, i, name, cx, bx, y, core, ratio, color, when=None, core_color=None, core_when=None, bar_color=None, **kw):
    """bar, ring, disc, picture. y = middle"""
    on = dict(kw)
    if when:
        on['ShowWhen'] = when
    g.icon(name + 'Bar', bx - 4, y - BAR[1] / 2, BAR, 'bar/frame.dds', 4, WHITE, **on)
    a = [round(v / BAR[0], 4) for v in (FILL[0], FILL[2])]
    g.icon(name, bx - 4, y - BAR[1] / 2, BAR, 'bar/fill.dds', 6, bar_color or color, Fill=ratio, FillFrom='Left', FillDim=0, FillBox='%g,%g' % tuple(a), **on)
    g.icon(name + 'Disc', cx - CORE / 2, y - CORE / 2, (CORE, CORE), 'core/disc.dds', 8, WHITE, **on)
    if core:
        c = dict(on)
        if core_when:
            c['ShowWhen'] = ' & '.join(v for v in (when, core_when) if v)
        g.icon(name + 'Core', cx - CORE / 2, y - CORE / 2, (CORE, CORE), 'core/%s.dds' % core, 12, core_color or '@Bone', **c)


def corner():
    head('BOTTOM LEFT: weapon box, three cores with their bars, the companion over them')
    note('An invisible block; everything here is its child: drag [Corner] and all of it moves. The names HP, AP, RadIcon, Ammo, WeaponIcon',
         'are those of the other skins, so addons that move or hide them work here too.')
    g = Group('Corner', 0, Scale='Opt.VitSize')
    sec('Corner', Widget='Rect', Anchor='BottomLeft', X=0, Y=0, Depth=0, Size=(W, H), Fill='0,0,0,0', Scale='Opt.VitSize')
    x0 = EDGE
    box = dict(ShowWhen='WpnHasIcon & (Opt.BoxShow == 0 | (Opt.BoxShow == 1 & WpnIsOut))', FadeIn=0.2, FadeOut=0.5)
    note('---- The weapon box. The picture leans like a gun laid down; short ones (OutKind from the skin\'s script) are drawn larger.')
    g.icon('Ammo', x0 - 4, BY - 4, (BOXP, BOXP), 'box/weapon.dds', 2, **box)
    for n, w, ox, oy, rot, when in (('WeaponIcon', 172, 71, 62, -43, '!' + SHORT), ('WeaponShort', 200, 88, 40, -52, SHORT)):
        h = w * 96 / 252
        g.icon(n, x0 + ox - w / 2, BY + oy - h / 2, (w, round(h, 1)), None, 6, '@Bone', Source='WpnIconDetailFlip', Rotate=rot, **dict(box, ShowWhen=box['ShowWhen'] + ' & ' + when))
    ammo = dict(box, ShowWhen=box['ShowWhen'] + ' & AmmoUsesAmmo')
    low = '@Red if AmmoClipRatio * 100 <= Opt.AmmoLow | AmmoClip == 0 else @Bone'
    res = '{AmmoReserve}', '{AmmoTotal}'
    note('Magazine big, pack small. The big number moves left when the small one is long.')
    k = '((Opt.AmmoMode == 0) * AmmoReserve + (Opt.AmmoMode == 1) * (AmmoReserve + AmmoClip))'
    g.text('AmmoClip', '%d - 10 * ((%s > 99) + (%s > 999))' % (x0 + BOX - 38, k, k), BY + BOX - 22, '{AmmoClip}', SERIF, 27, low, 10, Align='Right', **ammo)
    for i, t in enumerate(('{AmmoReserve}', '{AmmoTotal}')):
        g.text('Ammo' + ('Reserve', 'All')[i], x0 + BOX - 12, BY + BOX - 28, t, SERIF, 16, '@Bone', 10, Align='Right', **dict(ammo, ShowWhen=ammo['ShowWhen'] + ' & Opt.AmmoMode == %d' % i))
    note('The mark over it: the kind of round when it is a special one, else a target; its ring is the condition of the weapon.')
    mx, my = x0 + BOX - 27, BY + BOX - 60
    g.icon('WeaponCnd', mx - 18, my - 18, (36, 36), 'box/cond_#.dds', 10, '@Red if WpnCndRatio < 0.25 else @Bone', Frames=13, Frame='ceil(WpnCndRatio * 12)', **dict(box, ShowWhen=box['ShowWhen'] + ' & WpnHasCnd'))
    g.icon('AmmoMark', mx - 18, my - 18, (36, 36), 'box/mark.dds', 10, '@Bone', **dict(ammo, ShowWhen=ammo['ShowWhen'] + ' & !AmmoHasVar'))
    g.text('AmmoVar', x0 + BOX - 10, my - 24, '{AmmoVarUp}', SERIF, 10.5, '@Gold', 10, Align='Right', **dict(ammo, ShowWhen=ammo['ShowWhen'] + ' & AmmoHasVar'))
    g.icon('AmmoMarkV', mx - 18, my - 18, (36, 36), 'box/mark.dds', 10, '@Gold', **dict(ammo, ShowWhen=ammo['ShowWhen'] + ' & AmmoHasVar'))

    note('---- The three rows. The ring round the heart: the six parts of the body (head at the top right, then clockwise body, arms, legs).')
    y0 = BY + 18
    y1, y2 = y0 + ROW, y0 + 2 * ROW
    cx, bx = x0 + CX, x0 + BX
    any_ = 'HPRatio < 0.995 | APRatio < 0.995 | StInCombat | RadRate > 0.05 | HPRecent < 4 | RadRecent < 4 | BreathIsActive | LimbMin < 0.995'
    show = '(Opt.VitShow == 0 | %s)' % any_
    f = dict(FadeIn=0.3, FadeOut=0.8)
    lowhp = 'HPRatio < Opt.HpLow / 100'
    row(g, 1, 'HP', cx, bx, y1, 'heart', 'HPRatio', '@Health', show, core_color='@Bone > @Red by (%s) * Blink' % lowhp, **f)
    for i, ch in enumerate(('Head', 'Torso', 'LArm', 'RArm', 'LLeg', 'RLeg')):
        g.icon('HPLimb' + ch, cx - 26, y1 - 26, (CORE, CORE), 'core/sixth.dds', 12, '@Red > @Bone by Limb%s' % ch, Rotate=60 * i, ShowWhen=show + ' & !(Limb%s < 0.01 & Blink)' % ch, **f)
    note('The eye: AP. Its ring: how far it is to the next level.')
    row(g, 2, 'AP', cx, bx, y2, 'eye', 'APRatio', '@Eye', show, **f)
    g.icon('APRing', cx - 26, y2 - 26, (CORE, CORE), 'core/ring_#.dds', 12, '@Bone', Frames=13, Frame='floor(XPRatio * 12)', ShowWhen=show, **f)
    note('The top row: breath, or rads, or what you need most (Options: Lightning bar). The ring: water, food, sleep, a third each; for',
         'rads and breath the same as the bar.')
    m = 'Opt.TopRow'
    air = 'BreathIsActive'
    rad = '(!BreathIsActive & (%s == 2 | (%s == 0 & (!HcIsActive | RadRecent < 4 | RadRate > 0.05))))' % (m, m)
    need = '(!BreathIsActive & (%s == 1 | (%s == 0 & HcIsActive & RadRecent >= 4 & RadRate <= 0.05)))' % (m, m)
    lowest = 'min(min(HcWaterLeft, HcFoodLeft), HcSleepLeft) / 100'
    row(g, 0, 'HcNeeds', cx, bx, y0, 'bolt', lowest, '@Need', show + ' & ' + need, bar_color='@Red if %s < 0.2 else @Need' % lowest,
        core_color='@Bone > @Red by (%s < 0.2) * Blink' % lowest)
    for i, n in enumerate(('Water', 'Food', 'Sleep')):
        left = 'Hc%sLeft' % n
        g.icon('Hc' + n, cx - 26, y0 - 26, (CORE, CORE), 'core/third_#.dds', 12, '@Red if %s < 20 else @Bone' % left, Frames=5, Frame='ceil(%s / 25)' % left, Rotate=120 * i, ShowWhen=show + ' & ' + need)
    row(g, 0, 'RadValue', cx, bx, y0, None, 'RadRatio', '@Rads', show + ' & ' + rad)
    g.icon('RadIcon', cx - 26, y0 - 26, (CORE, CORE), 'core/rads.dds', 12, '@Bone > 196,220,70 by (RadRate > 0.05) * Blink', ShowWhen=show + ' & ' + rad)
    g.icon('RadRing', cx - 26, y0 - 26, (CORE, CORE), 'core/ring_#.dds', 12, '196,220,70 if RadRate > 0.05 else @Bone', Frames=13, Frame='ceil(RadRatio * 12)', ShowWhen=show + ' & ' + rad)
    row(g, 0, 'Breath', cx, bx, y0, 'lungs', 'BreathRatio', '@Air', air, core_color='@Bone > @Red by (BreathRatio < 0.3) * Blink')
    g.icon('BreathRing', cx - 26, y0 - 26, (CORE, CORE), 'core/ring_#.dds', 12, '@Red if BreathRatio < 0.3 else @Bone', Frames=13, Frame='ceil(BreathRatio * 12)', ShowWhen=air)
    note('Numbers (Options), and rads while they change: how much a second.')
    tx = bx + BAR[0] + 6
    on = show + ' & Opt.Numbers'
    g.text('HPText', tx, y1, '{HPCur}', SERIF, 16, '@Bone', 10, ShowWhen=on, **f)
    g.text('APText', tx, y2, '{APCur}', SERIF, 16, '@Bone', 10, ShowWhen=on, **f)
    g.text('HcText', tx, y0, '{HcWaterLeft} / {HcFoodLeft}', SERIF, 16, '@Bone', 10, ShowWhen=on + ' & ' + need)
    g.text('RadText', tx, y0, '{RadValue}', SERIF, 16, '@Bone', 10, ShowWhen='%s & %s & (Opt.Numbers | RadRecent < 4) & RadRate <= 0.05' % (show, rad))
    g.text('RadRateT', tx, y0, '{RadValue}  +{RadRate:1}', SERIF, 16, '196,220,70', 10, ShowWhen='%s & %s & RadRate > 0.05' % (show, rad))
    g.text('BreathText', tx, y0, '{BreathSec}', SERIF, 16, '@Bone', 10, ShowWhen=air)

    note('---- Small discs at the right of the bars: effects (the ring is the time left), worn armour, too much weight.')
    sx = '%d + 74 * (Opt.Numbers > 0)' % (bx + BAR[0] + 6)
    for i in range(FX):
        n = 'Fx%d' % i
        w = '%sOn & %sKind < 3 & Opt.Status > %d' % (n, n, i)
        x = '%d + 74 * (Opt.Numbers > 0)' % (bx + BAR[0] + 6 + 42 * i)
        fd = dict(FadeIn=0.2, FadeOut=0.4)
        g.icon('FxDisc%d' % i, x, y2 - 20, (40, 40), 'core/small.dds', 4, ShowWhen=w, **fd)
        g.icon('FxIcon%d' % i, x.replace(str(bx + BAR[0] + 6 + 42 * i), str(bx + BAR[0] + 6 + 42 * i + 10), 1), y2 - 10, (20, 20), None, 8, WHITE, Source=n + 'Icon', ShowWhen=w, **fd)
        g.icon('FxRing%d' % i, x, y2 - 20, (40, 40), 'core/time_#.dds', 10, '@Red if %sKind > 0 else @Bone' % n, Frames=13, Frame='ceil(%sRatio * 12)' % n, ShowWhen=w, **fd)
    warn = (('Armor', 'armor', 'ArmorHasCnd & ArmorCndRatio < 0.5', 'ArmorCndRatio'), ('Helmet', 'helmet', 'HelmetHasCnd & HelmetCndRatio < 0.5', 'HelmetCndRatio'), ('Load', 'load', 'LoadRatio > 0.9', None))
    for i, (n, pic, w, r) in enumerate(warn):
        before = ' + '.join('(%s)' % v[2] for v in warn[:i]) or '0'
        x = '%d + 74 * (Opt.Numbers > 0) + 42 * (%s)' % (bx + BAR[0] + 6, before)
        w = '(%s) & Opt.Status > 0' % w
        g.icon(n + 'Disc', x, y1 - 20, (40, 40), 'core/small.dds', 4, ShowWhen=w)
        c = '@Red if %s else @Bone' % ('%s < 0.25' % r if r else 'LoadRatio > 1')
        g.icon(n + 'Icon', x, y1 - 20, (40, 40), 'core/%s.dds' % pic, 8, c, ShowWhen=w)
        g.icon(n + 'Ring', x, y1 - 20, (40, 40), 'core/time_#.dds', 10, c, Frames=13, Frame='ceil(%s * 12)' % (r or 'min(LoadRatio, 1)'), ShowWhen=w)
    mate(g)
    money(g)


def mate(g):
    note('---- The companion (MateKind = 1 person, 2 animal, 3 machine, 0 nobody; MateHP = health; MateStamina = strength).')
    x0, y = EDGE, BY - 31 - MATE
    on = dict(ShowWhen='MateKind > 0 & (Opt.Mate == 0 | (Opt.Mate == 1 & (MateHP < 0.95 | StInCombat)))', FadeIn=0.3, FadeOut=0.6)
    cx, bx = x0 + MCX, x0 + MBX
    g.icon('MateBox', x0 - 4, y - 4, (MATEP, MATEP), 'box/mate.dds', 2, **on)
    g.icon('MateWho', x0 + 16, y + 16, (56, 56), 'box/who_#.dds', 6, '@Red > @Bone by MateHP * 2', Frames=3, Frame='MateKind - 1', **on)
    row(g, 0, 'MateStr', cx, bx, y + 18, 'bolt', 'MateStamina', '@Need', on['ShowWhen'], FadeIn=0.3, FadeOut=0.6)
    row(g, 0, 'MateHP', cx, bx, y + 18 + ROW, 'heart', 'MateHP', '@Health', on['ShowWhen'], core_color='@Bone > @Red by (MateHP < 0.25) * Blink', FadeIn=0.3, FadeOut=0.6)
    g.icon('MateRing', cx - 26, y + 18 - 26, (CORE, CORE), 'core/ring_#.dds', 12, '@Bone', Frames=13, Frame='ceil(MateStamina * 12)', **on)
    g.icon('MateRingH', cx - 26, y + 18 + ROW - 26, (CORE, CORE), 'core/ring_#.dds', 12, '@Red if MateHP < 0.25 else @Bone', Frames=13, Frame='ceil(MateHP * 12)', **on)
    g.text('MateName', bx + BAR[0] + 4, y + 18 + ROW, '{MateName}', TEXT, 18, '@Bone', 10, **dict(on, ShowWhen=on['ShowWhen'] + ' & Opt.MateName'))


MONEY_X = EDGE


def money(g):
    note('---- Money (CapsDelta = how much, CapsDir = 1 earned, -1 spent, 0 nothing to say) and experience, over the companion or where it would be.')
    y = '%d + %d * (MateKind < 1 | Opt.Mate == 2)' % (BY - 31 - MATE - 34, MATE + 31)
    f = dict(FadeIn=0.15, FadeOut=0.7)
    for n, s, w, c in (('Out', '-', 'CapsDir < 0', '@Red'), ('In', '+', 'CapsDir > 0', '@Bone')):
        g.text('Money' + n, MONEY_X, (y, 0), '%s ${CapsDelta}' % s, TEXT, 23, c, 10, ShowWhen=w + ' & Opt.Money == 0', **f)
        g.text('Caps' + n, MONEY_X, (y, 0), '%s {CapsDelta}' % s, TEXT, 23, c, 10, ShowWhen=w + ' & Opt.Money == 1', **f)
        g.icon('CapsPic' + n, MONEY_X + 74, y + ' - 16', (32, 32), 'card/cap.dds', 10, c, ShowWhen=w + ' & Opt.Money == 1', **f)
    g.text('XPGain', MONEY_X + 130, (y, 0), '+ {XPGain} XP', TEXT, 23, '@Gold', 10, ShowWhen='XPIsActive & Opt.ShowXP', HideDelay=1, FadeIn=0.2, FadeOut=0.6)


# ------------------------------------------------------------------------------------------------------- the map
def mapdisc():
    head('THE MAP, top left: the ground here, the world\'s picture, the marks and you are drawn by FORESKIN (Widget=Map)')
    g = Group('Compass', 0, Scale='Opt.MapSize')
    c = MAPC[0] - MAPP // 2
    on = 'Opt.MapShow < 2'
    g.icon('Compass', c, c, (MAPP, MAPP), 'map/ground.dds', 2, Anchor='TopLeft', ShowWhen=on, Widget='Map', MapRadius=138, MapPicture='Opt.MapShow == 0', MapZoom='Opt.MapZoom',
           MapTurn='Opt.MapTurn', MapLight='Opt.MapLight', MapPlaces='Opt.MapPlaces == 0', MapPeople='2 - Opt.MapPeople', MapDoors='Opt.MapDoors', MapQuest='Opt.MapQuest')
    note('MapKind = 1 outside with a map picture, 2 without one. Then thin rings stand for the distance.')
    g.icon('MapRings', 0, 0, (MAPP, MAPP), 'map/rings.dds', 4, '@Bone,70', ShowWhen='MapKind != 1')
    g.icon('MapRing', 0, 0, (MAPP, MAPP), 'map/ring.dds', 16, '255,150,138 if StInCombat else 255,255,255')
    g.icon('MapNorth', 0, 0, (MAPP, MAPP), 'map/north.dds', 18, '@Bone', Rotate='0 - PlayerHeading * (Opt.MapTurn == 1)')
    note('You and the way you look, over the marks.')
    g.icon('MapYou', MAPP / 2 - 20, MAPP / 2 - 22, (40, 40), 'map/you.dds', 22, WHITE, Rotate='PlayerHeading * (Opt.MapTurn == 0)')


# -------------------------------------------------------------------------------------------------- left: cards
def left():
    head('MESSAGES at the left, the newest on top: a dark tile with its picture, the words, a second line in gold')
    g = Group(None, 0)
    seen = ['Ntf%dOn & (Ntf%dCat == 1 | Ntf%dAge < Opt.NtfSeconds) & Opt.NtfCards > %d' % (i, i, i, i) for i in range(4)]
    for i in range(4):
        n = 'Ntf%d' % i
        y = CARD_Y + CARD_STEP * i
        x = EDGE
        slide = '%d - 26 * (1 - min(Ntf0Age / 0.25, 1))' % (x - 4) if i == 0 else x - 4
        on = dict(ShowWhen=seen[i], FadeIn=0.12, FadeOut=0.4)
        note('Card %d.' % (i + 1))
        item = '(%sCat == 3 | %sCat == 4)' % (n, n)
        g.icon('NtfCard%d' % i, slide, y - 4, (84, 84), 'card/tile.dds', 4, Anchor='TopLeft', **dict(on, ShowWhen=seen[i] + ' & ' + item))
        g.icon('NtfHex%d' % i, slide, y - 4, (84, 84), 'card/hexagon.dds', 4, Anchor='TopLeft', **dict(on, ShowWhen=seen[i] + ' & !' + item))
        s16 = slide.replace(str(x - 4), str(x + 12), 1) if i == 0 else x + 12
        g.icon('NtfItem%d' % i, s16, y + 12, (52, 52), None, 8, '@Bone', Source=n + 'Icon', Anchor='TopLeft', **dict(on, ShowWhen=seen[i] + ' & ' + item))
        g.icon('NtfGlyph%d' % i, s16, y + 12, (52, 52), 'card/glyph_#.dds', 8, '@Red if %sGlyph == 11 | %sHue > 0.9 else @Bone' % (n, n), Frames=12, Frame=n + 'Glyph', Anchor='TopLeft',
               **dict(on, ShowWhen='%s & !%s & !%sSpin' % (seen[i], item, n)))
        g.icon('NtfSpin%d' % i, s16, y + 12, (52, 52), 'card/watch_#.dds', 8, '@Bone', Frames=12, Frame='NtfSpin', Anchor='TopLeft', **dict(on, ShowWhen=seen[i] + ' & %sSpin' % n))
        tx = slide.replace(str(x - 4), str(x + 94), 1) if i == 0 else x + 94
        g.text('NtfLine%d' % i, tx, ('%d - %sHasSub * (14 + 8 * %s)' % (y + 38, n, more('NtfLine%d' % i)), 0), '{%sTitle}' % n, TEXT, 23, '@Bone', 8, Anchor='TopLeft', MaxWidth=520, Fit='Wrap', **on)
        g.text('NtfSub%d' % i, tx, ('%d + 12 * %s' % (y + 56, more('NtfLine%d' % i)), 0), '{%sSub}' % n, ITAL, 19, '@Gold', 8, Anchor='TopLeft', **dict(on, ShowWhen=seen[i] + ' & %sHasSub' % n))


# ----------------------------------------------------------------------------------------- top right: the place
def place():
    head('TIME AND PLACE, top right: a stroke of black paint, the time, a worn line, the area, the name of the place')
    g = Group('LocPanel', 0)
    w = '(Opt.PlaceShow == 1 | (Opt.PlaceShow == 0 & (LocAge < 8 | SysPeek)))'
    f = dict(FadeIn=0.6, FadeOut=1.2)
    g.icon('LocPanel', 0, 44, BRUSH, 'place/brush.dds', 2, Anchor='TopRight', ShowWhen=w, **f)
    R = BRUSH[0] - EDGE
    want = 'Opt.Wanted & StInCombat'
    note('The time: with a point, as it was printed then; the minutes under ten need their own nought.')
    ty = 60
    calm = '!(%s)' % want
    pad = 'ClkMin < 10', 'ClkMin >= 10'
    for i in range(2):
        for j, ap in enumerate(('am', 'pm')):
            g.text('LocT12%s%d' % (ap, i), R - 162, ty, '{ClkHour12}.%s{ClkMin}%s' % (('0', '')[i], ap), SERIF, 21, '@Bone', 8, Align='Right',
                   ShowWhen='Opt.Clock == 0 & ClkPM == %d & %s & %s' % (j, pad[i], calm))
        g.text('LocT24%d' % i, R - 162, ty, '{ClkHour}.%s{ClkMin}' % ('0', '')[i], SERIF, 21, '@Bone', 8, Align='Right', ShowWhen='Opt.Clock == 1 & %s & %s' % (pad[i], calm))
    g.text('LocBar', R - 147, ty, '|', SERIF, 17, '@Bone', 8, Align='Center', ShowWhen=calm)
    g.text('LocDate', R, ty + 1, '{ClkDate}', SERIF, 16.5, '@Bone', 8, Align='Right', ShowWhen=calm)
    g.text('LocWanted', R, ty, 'Wanted Dead or Alive', SERIF, 22, '@Red', 8, Align='Right', ShowWhen=want)
    g.icon('LocLine', R - 556, ty + 20, (560, 12), 'place/line.dds', 8, '@Bone')
    g.text('LocSub', R, ty + 50, '{LocAreaUp}', SERIF, 17.5, '@Bone', 8, Align='Right', ShowWhen='LocHasArea')
    note('The name: OutKind has 2 in it for the printed one (the skin\'s script). One line higher when there is no area over it.')
    printed = '(Opt.PlaceFont == 2 | (Opt.PlaceFont == 0 & floor(OutKind / 2) == 1))'
    y = '%d - 26 * (1 - LocHasArea)'
    g.text('LocTitle', R - 6, (y % (ty + 118), 0), '{LocName}', SCRIPT, 86, '@Bone', 8, Align='Right', Shadow=2, MaxWidth=600, Fit='Wrap', ShowWhen='!' + printed)
    g.text('LocPrint', R, ('%d - 12 * (1 - LocHasArea)' % (ty + 108), 0), '{LocNameUp}', WOOD, 41, '@Bone', 8, Align='Right', MaxWidth=600, Fit='Wrap', ShowWhen=printed)


# ----------------------------------------------------------------------------------------------- right: the quest
QW, QL, QROWS = 680, 24, 5             # width of the band, a line, rows
QTEXT, QSIZE = 520, 20


def quest():
    head('THE ACTIVE QUEST at the right: its name, the objectives, right-aligned on a soft dark band')
    k = 'Opt.TrackerMode'
    show = ('Opt.Tracker & ((%s == 0 & QstShow) | (%s == 1 & QstOn & (QstAge < 5 | QstHold | SysPeek | (SysIsEditing & SysShowAll))) | (%s == 2 & QstOn) | '
            '(%s == 3 & QstOn & (QstHold | (SysIsEditing & SysShowAll))))') % (k, k, k, k)
    g = Group('NtfQuest', 0)
    R = QW - EDGE
    g.icon('NtfQuest', 0, TRACK_Y, (QW, 24), 'quest/top.dds', 2, Anchor='TopRight', ShowWhen=show, FadeIn=0.3, FadeOut=0.8)

    def above(i):
        return ' + '.join(['%d * %s' % (QL, more('NtfQName'))] + ['Qst%dOn * (%d + %d * %s)' % (j, 14 + QL, QL, more('NtfQRow%d' % j)) for j in range(i)])
    hd = 48
    g.icon('NtfQSheet', 0, 24, (QW, 560), 'quest/sheet.dds', 2, Fill='(%d + %s) / 560' % (hd, above(QROWS)), FillFrom='Top', FillDim=0)
    g.icon('NtfQFoot', 0, '%d + %s' % (24 + hd, above(QROWS)), (QW, 24), 'quest/foot.dds', 2)
    g.text('NtfQName', R, ('38 + %d * %s' % (QL // 2, more('NtfQName')), 0), '{QstName}', SERIF, 19, '@Gold', 8, Align='Right', MaxWidth=QTEXT + 30, Fit='Wrap')
    for i in range(QROWS):
        n = 'Qst%d' % i
        y = '%s' % above(i)
        first = 24 + hd + 10
        note('Objective %d.' % (i + 1))
        g.icon('NtfQBox%d' % i, R - 18, '%d + %s' % (first - 12, y), (24, 24), 'quest/point_#.dds', 8, '@Dim if %sDone == 1 else @Gold' % n, Frames=2, Frame='min(%sDone, 1)' % n, ShowWhen=n + 'On')
        g.text('NtfQRow%d' % i, R - 28, ('%d + %s + %d * %s' % (first, y, QL // 2, more('NtfQRow%d' % i)), 0), '{%sText}' % n, TEXT, QSIZE, '@Dim if %sDone == 1 else @Bone' % n, 8, Align='Right',
               MaxWidth=QTEXT, Fit='Wrap', ShowWhen=n + 'On')


# ---------------------------------------------------------------------------------------------- quest done, level
def banner():
    head('QUEST DONE / FAILED and a NEW LEVEL: one stroke across the upper middle')
    g = Group('NtfBanner', 28)
    g.icon('NtfBanner', 0, 236, (1000, 192), 'banner/brush.dds', 0, Anchor='Top', ShowWhen='NtfBOn & Opt.Banner', FadeIn=0.4, FadeOut=0.9)
    g.icon('NtfBMedal', 444, -34, (112, 112), 'banner/medal.dds', 4, '@Gold', ShowWhen='NtfBKind != 2')
    g.icon('NtfBSkull', 444, -34, (112, 112), 'banner/skull.dds', 4, '@Red', ShowWhen='NtfBKind == 2')
    g.text('NtfBName', 500, 106, '{NtfBNameUp}', WOOD, 44, '@Bone', 4, Align='Center', MaxWidth=860, Fit='Wrap')
    g.text('NtfBTitle', 500, 149, '{NtfBTitle}', ITAL, 23, '@Red if NtfBKind == 2 else @Gold', 4, Align='Center')
    n = Group('LvlBanner', 28)
    note('A new level. Not while a quest banner is there.')
    n.icon('LvlBanner', 0, 250, (760, 172), 'dead/brush.dds', 0, Anchor='Top', ShowWhen='XPLevelUpActive & Opt.ShowXP & !(NtfBOn & Opt.Banner)', FadeIn=0.3, FadeOut=0.8)
    n.text('XPLevelUp', 380, 60, '{XPLevelUp}', ITAL, 23, '@Gold', 4, Align='Center')
    n.text('XPLevel', 380, 108, 'LEVEL {XPLevel}', WOOD, 50, '@Bone', 4, Align='Center')


# --------------------------------------------------------------------------------------------- what you look at
def prompt():
    head('WHAT YOU LOOK AT: a white key and what it does; the name and what there is to know over it')
    note('Corner: bottom right. The lines stand on top of each other, one that does not show leaves no hole (its place is counted from the',
         'conditions of those under it).')
    rows = (('TgtWorth', 'Worth ${TgtValue},  {TgtWeight:1} lb', '@Gold', 'TgtIsItem & TgtWeight > 0'),
            ('TgtWorthNW', 'Worth ${TgtValue}', '@Gold', 'TgtIsItem & TgtWeight <= 0 & TgtValue > 0'),
            ('TgtCarry', 'You carry {TgtCount}', '@Dim', 'TgtIsItem & TgtCount > 0'),
            ('TgtEmpty', 'Empty', '@Dim', 'TgtEmpty & !TgtLocked'),
            ('TgtLock', 'Locked: {TgtLockText}, {TgtLockLevel}', '@Bone if TgtCanUnlock else @Red', 'TgtLocked & TgtLockLevel <= 100'),
            ('TgtKeyNeed', 'Needs a key', '@Red', 'TgtLocked & TgtLockLevel > 100 & !TgtHasKey'),
            ('TgtKeyHave', 'You have the key', '@Gold', 'TgtLocked & TgtHasKey'),
            ('TgtOwned', 'This is not yours', '@Red', 'TgtSteal & !TgtPickpocket'),
            ('TgtHeavy', 'Too heavy to run with', '@Red', 'TgtOverW'))
    # at water nothing of these shows, but what the game says beside "Drink"
    drink = (('TgtDrink', 'Rads {TgtRads},  H2O {TgtH2O}', 'TgtHasH2O'),
             ('TgtDrinkHP', 'Rads {TgtRads},  HP {TgtHeal}', 'TgtHasHeal & !TgtHasH2O'),
             ('TgtDrinkRads', 'Rads {TgtRads}', 'TgtHasRads & !TgtHasH2O & !TgtHasHeal'))
    acid = '@Rads if TgtRads > 0 else @Bone'
    keyw = '(floor(OutKind / 4) == 1)'
    g = Group(None, 0)
    A = dict(IfSetting='Options:PromptAt=Corner', Anchor='BottomRight')
    y = -EDGE - 23
    f = dict(FadeIn=0.08, FadeOut=0.15)
    note('The key. Its letter is written by the skin\'s script (the game says "E)").')
    g.icon('PrmDisc', -EDGE + 1, y + 24, (48, 48), 'prompt/key.dds', 8, WHITE, ShowWhen='TgtOn & !' + keyw, **A, **f)
    g.icon('PrmDiscW', -EDGE + 1, y + 24, (92, 48), 'prompt/key_wide.dds', 8, WHITE, ShowWhen='TgtOn & ' + keyw, **A, **f)
    g.text('PrmKey', -EDGE - 23, y, 'E', TEXT, 21, '24,22,20', 12, Align='Center', ShowWhen='TgtOn & !' + keyw, **A, **f)
    g.text('PrmKeyW', -EDGE - 45, y, 'E', TEXT, 17, '24,22,20', 12, Align='Center', ShowWhen='TgtOn & ' + keyw, **A, **f)
    g.text('PrmAct', '%d - 44 * %s' % (-EDGE - 58, keyw), y, '{TgtAction}', TEXT, 25, '@Red if TgtSteal else @Bone', 8, Align='Right', ShowWhen='TgtOn', **A, **f)
    g.text('PrmName', -EDGE - 4, ('%d - 12 * %s' % (y - 46, more('PrmName')), 0), '{TgtName}', SERIF, 20, '@Bone', 8, Align='Right', MaxWidth=620, Fit='Wrap', ShowWhen='TgtOn & TgtHasName', **A, **f)
    for i, (n, t, c, w) in enumerate(rows):
        under = ' + '.join('(%s)' % r[3] for r in rows[i + 1:]) or '0'
        g.text(n, -EDGE - 4, ('%d - 24 * %s - 28 * (%s)' % (y - 80, more('PrmName'), under), 0), t, ITAL, 19, c, 8, Align='Right', ShowWhen='TgtOn & ' + w, **A, **f)
    note('At water: rads, and water (hardcore) or health. Open water has no name, there the line takes its place.')
    for n, t, w in drink:
        g.text(n, -EDGE - 4, ('%d - (34 + 24 * %s) * TgtHasName' % (y - 46, more('PrmName')), 0), t, ITAL, 19, acid, 8, Align='Right', ShowWhen='TgtOn & ' + w, **A, **f)
    note('Thing: the same under the thing itself ([Stock.Prompt] Float).')
    B = dict(IfSetting='Options:PromptAt=Thing', Anchor='TopLeft')
    X, P = 'TgtPromptX', 'TgtPromptY'
    g.icon('PrmBlotT', X + ' - 200', P + ' - 92', (400, 48), 'prompt/blot.dds', 2, WHITE, ShowWhen='TgtOn & TgtHasName', **B, **f)
    g.icon('PrmDiscT', X + ' - 24', P + ' - 176', (48, 48), 'prompt/key.dds', 8, WHITE, ShowWhen='TgtOn & !' + keyw, **B, **f)
    g.icon('PrmDiscWT', X + ' - 46', P + ' - 176', (92, 48), 'prompt/key_wide.dds', 8, WHITE, ShowWhen='TgtOn & ' + keyw, **B, **f)
    g.text('PrmKeyT', X, (P, -152), 'E', TEXT, 21, '24,22,20', 12, Align='Center', ShowWhen='TgtOn & !' + keyw, **B, **f)
    g.text('PrmKeyWT', X, (P, -152), 'E', TEXT, 17, '24,22,20', 12, Align='Center', ShowWhen='TgtOn & ' + keyw, **B, **f)
    g.text('PrmActT', X, (P, -112), '{TgtAction}', TEXT, 23, '@Red if TgtSteal else @Bone', 8, Align='Center', ShowWhen='TgtOn', **B, **f)
    g.text('PrmNameT', X, (P, -70), '{TgtName}', SERIF, 19, '@Bone', 8, Align='Center', ShowWhen='TgtOn & TgtHasName', **B, **f)
    for i, (n, t, c, w) in enumerate(rows):
        over_ = ' + '.join('(%s)' % r[3] for r in rows[:i]) or '0'
        g.text(n + 'T', X, ('%s + 26 * (%s)' % (P, over_), -32), t, ITAL, 18, c, 8, Align='Center', ShowWhen='TgtOn & ' + w, **B, **f)
    for n, t, w in drink:
        g.text(n + 'T', X, (P + ' + 38 * TgtHasName', -70), t, ITAL, 18, acid, 8, Align='Center', ShowWhen='TgtOn & ' + w, **B, **f)


# --------------------------------------------------------------------------------------------- sneaking, enemies
def sneak():
    head('SNEAKING: the eye over the bottom middle. Closed = nobody knows, wide open and red = they have you')
    g = Group('Sneak', 0)
    g.icon('Sneak', 0, -150, (72, 72), 'sneak/disc.dds', 4, Anchor='Bottom', ShowWhen='StIsSneaking & Opt.ShowSneak', FadeIn=0.25, FadeOut=0.5)
    c = '@Red if SneakLevel >= 2.5 else @Gold if SneakLevel >= 1.5 else @Bone'
    c = '@Bone > @Gold > @Red by SneakLevel / 3'
    g.icon('SneakEye', 0, 0, (72, 72), 'sneak/eye_#.dds', 8, c, Frames=5, Frame='SneakMeter * 4 / 3')
    g.icon('SneakRing', 0, 0, (72, 72), 'sneak/ring_#.dds', 8, c, Frames=13, Frame='SneakMeter * 4')
    g.text('SneakText', 36, 90, '{SneakText}', SERIF, 15, c, 8, Align='Center')


def enemy():
    head('THE ENEMY you are fighting, a kill, a grenade')
    g = Group(None, 0)
    at = dict(Pivot='BottomCenter', Anchor='TopLeft')
    g.icon('EnemyBar', 'EnemyScreenX', 'EnemyScreenY - 6', (200, 16), 'enemy/frame.dds', 4, ShowWhen='EnemyIsActive & Opt.EnemyBar', **at)
    g.icon('EnemyLit', 'EnemyScreenX', 'EnemyScreenY - 6', (200, 16), 'enemy/fill.dds', 8, '@Health', Fill='EnemyHPRatio', FillFrom='Left', FillDim=0, FillBox='0.025,0.975', ShowWhen='EnemyIsActive & Opt.EnemyBar', **at)
    g.text('EnemyName', 'EnemyScreenX', ('EnemyScreenY', -38), '{EnemyName}', TEXT, 20, '@Bone', 8, Anchor='TopLeft', Align='Center', ShowWhen='EnemyIsActive & Opt.EnemyName')
    g.icon('KillMark', 0, 0, (48, 48), 'enemy/dead.dds', 12, '@Red', Anchor='Center', ShowWhen='EnemyKillAge < 0.45 & Opt.KillMark', FadeIn=0.03, FadeOut=0.35)
    g.icon('Dynamite', 'ExplScreenX', 'ExplScreenY - 8', (44, 44), 'enemy/dynamite.dds', 12, '@Red > @Bone by Blink', ShowWhen='ExplIsActive', **at)


def dead():
    head('NEARLY GONE, GONE')
    g = Group(None, -20)
    g.icon('HurtEdge', 0, 0, (3440, 1440), 'dead/hurt.dds', 0, '255,255,255,120 > 255,255,255,235 by Blink', Anchor='Center', ShowWhen='Opt.Hurt & HPRatio < Opt.HpLow / 100 & HPCur > 0', FadeIn=0.5, FadeOut=0.8)
    w = 'Opt.Dead & HPCur <= 0'
    g = Group(None, 60)
    g.icon('DeadDark', 0, 0, (3440, 1440), 'dead/dark.dds', 0, Anchor='Center', ShowWhen=w, FadeIn=0.6, FadeOut=0.2)
    g.text('DeadWord', 0, 0, 'DEAD', WOOD, 118, '@Red', 4, Anchor='Center', Align='Center', ShowWhen=w, FadeIn=1.4, FadeOut=0.1)


def stock():
    head("THE GAME'S OWN PARTS")
    sec('Stock.Crosshair', Color='255,255,255', Alpha=235, Zoom=60, Texture='dot.dds')
    sec('Stock.Prompt', Float=1, FloatY=110, Font=TEXT, Size=20, Color='@Bone', Shadow=1, X=0.5, Y=102, Hide=1, SepHide=1, PromptAnchor=2)
    sec('Stock.Messages', Font=TEXT, Size=20, Color='@Bone', Shadow=1, Icons=0, X=0, Y=0)
    sec('Stock.Quest', Font=TEXT, Size=20, Color='@Bone', Shadow=1)
    sec('Stock.Subtitles', Font=TEXT, Size=24, Color='246,242,232', Shadow=1, X=0, Y=-40)
    sec('Stock.Hotkeys', Hide=1)
    sec('Stock.Location', Hide=1)
    sec('Stock.HitIndicator', Color='@Red', Alpha=220)
    note("B42 Inspect's text, right of the bars and the small discs. Fixed: the mod's own place jumps with its font (FORESKIN 1.4.2).")
    sec('Foreign.B42Inspect', Path='B42InsText', X=800, Y=1240, Fixed=1)


if __name__ == '__main__':
    mod = sys.argv[1]
    skin()
    p = os.path.join(mod, 'config', 'FORESKIN', 'Skins', 'Outlaw')
    os.makedirs(p, exist_ok=True)
    txt = '\n'.join(OUT) + '\n'
    assert all(ord(c) < 127 for c in txt)
    with open(os.path.join(p, 'skin.ini'), 'w', newline='\r\n') as f:
        f.write(txt)
    print('%d sections, %d lines, %.0f KB' % (sum(ln.startswith('[') for ln in OUT), len(OUT), len(txt) / 1024))
