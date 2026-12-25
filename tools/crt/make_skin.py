"""Writes the skin.ini of the CRT & paper skin (and the small ini files beside it) from the measures in layout.py.

    python make_skin.py <mod folder>

The first version of the skin comes from here, because the cases are modelled to the same numbers. Once the skin has
been arranged in the game (the editor saves into skin.ini), skin.ini is the original and this is only its history."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ammo import TAGS
from layout import *        # noqa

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
        k = dict(Size=size)
        k.update({a: kw.pop(a) for a in ('Parent', 'Anchor', 'Pivot') if a in kw})
        if tex:
            k['Texture'] = tex
        k['Color'] = color or WHITE
        k.update(kw)
        self.add('Icon', name, x, y, depth, k)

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


WHITE = '255,255,255'
CRT, TYPE, TAPE, HAND = '[Opt.FontCrt]', '[Opt.FontType]', '[Opt.FontTape]', '[Opt.FontHand]'


# ---------------------------------------------------------------------------------------------- digits of a number
def digit(v, place, places):
    """flip-book frame of one digit of v: 0 - 9, 10 (nothing lit) for a leading place that is not needed"""
    p = 10 ** place
    f = 'floor(%s / %d)' % (v, p) if place else v
    if place < places - 1:
        f += ' - 10 * floor(%s / %d)' % (v, p * 10)
    if place:
        f += ' + 10 * (%s < %d)' % (v, p)
    return f


# =================================================================================================== the file
def skin():
    OUT.append('; The CRT & paper skin of F.O.R.E.S.K.I.N. by ImBald: tubes for what lives (health, ammo, time), paper for what is')
    OUT.append('; written down (messages, quests, places). Needs FORESKIN. Only English letters, digits and symbols; a comment stands on')
    OUT.append('; its own line. Sizes and places are pixels on a screen 1440 high. A Parent must stand above its children.')
    OUT.append('')
    sec('Skin', Name='CRT', Author='ImBald', Version='0.1.3', Api='0.9', BaseHeight=1440,
        Includes='SHAFT,SHAFT_Operator,SHAFT_VaultBoy,SHAFT_Smooth,SHAFT_SmoothClear,SHAFT_OperatorSmooth,SHAFT_OperatorSmoothClassic,SHAFT_VaultBoySmooth,SHAFT_VaultBoySmoothClassic,CONDOM',
        HideStock='EnemyHealth,XPMeter,SneakMeter,Messages,Quest')
    OUT.append('; the whole HUD this see-through: Options, HUD opacity')
    OUT.append('Opacity=Opt.Opacity / 100')
    options()
    note('The skin is made for its own font 23 (capitals 18 px at Size 18). A game font picked on the Options page (Chinese,',
         'Japanese, Korean, Russian ...) is drawn at the same capital height.')
    sec('Fonts', Design=23)
    note('Crt / Crt2: the phosphor (main, second). Ink, Pencil, Stamp: what is written on paper. Paper: the paper pictures are',
         'multiplied by it. Strip: small paper strips. Tape / Tape2: label tape, its letters are Press.')
    sec('Palette', Crt='@Opt.CrtColor', Crt2='@Opt.CrtColor2', Danger='255,58,34', Warn='255,176,46', Ink='36,30,26', InkDim='36,30,26,150',
        Pencil='172,34,28', Blue='38,56,108', Paper='@Opt.PaperColor', Strip='226,212,178,240', Tape='@Opt.TapeColor', Tape2='30,30,33',
        Press='240,238,230')
    vitals()
    ammo()
    clock()
    compass()
    sneak()
    xp()
    enemy()
    prompt()
    log()
    quest()
    banner()
    stock()


# ------------------------------------------------------------------------------------------------------ options
def options():
    note('Options (the editor, Options page; your choices are kept in Config\\FORESKIN\\User\\CRT.ini by name). "(restart)" in a',
         'help text: seen after a game restart, the rest changes live.')
    rows = []

    def H(t):
        rows.append(('- | %s | heading | |' % t, None))

    def O(name, label, kind, spec, default, hlp):
        rows.append(('%s | %s | %s | %s | %s' % (name, label, kind, spec, default), (name, hlp)))
    H('Medi-Scope (health, AP, rads)')
    O('VitShow', 'Show it', 'choice', 'Always,Needed', 'Always', 'Always. Needed: only in combat, while health or AP is not full, while you take rads, and for a moment after a change. Changes live.')
    O('VitSize', 'Size (%)', 'slider', '60,140,5', '100', 'The whole machine at the bottom left. (restart)')
    O('Face', 'Face on the small screen', 'folder', 'config/FORESKIN/Skins/CRT/face, face.ini', 'Courier', 'Courier, Lady or Ghoul. A new one: a folder with a face.ini in Config\\FORESKIN\\Skins\\CRT\\face and the pictures in textures\\FORESKIN\\Skins\\CRT\\face (see the readme). (restart)')
    O('FaceScr', 'Small screen shows', 'choice', 'Face,Numbers', 'Face', 'Face: the face that looks around and reacts. Numbers: health, AP and rads as big numbers instead. (restart)')
    O('VitNums', 'HP and AP numbers on the X-ray', 'toggle', '', '1', 'The numbers in the upper corners of the big screen. Changes live.')
    O('HpLow', 'HP number turns red below (%)', 'slider', '10,60,5', '25', 'Below this the HP number is red and blinks. Changes live.')
    O('LedBar', 'LED bar on the left shows', 'choice', 'Rads,HP,AP', 'Rads', 'What the row of lamps on the board measures. Rads: every lamp is 50 rads. (restart)')
    O('Limbs', 'Little figure with the body parts', 'choice', 'Hurt,Always,Off', 'Hurt', 'Hurt: only while a part is hurt. Each part goes from the phosphor colour to red. Changes live.')
    O('Needs', 'Water, food and sleep tubes', 'choice', 'Auto,Always,Off', 'Auto', 'Auto: the rack with the three tubes is only there in hardcore mode. Changes live.')
    O('Labels', 'Labels for chems and effects', 'slider', '0,%d,1' % RX_MAX, 4, 'At most so many pharmacy labels stand at the right of the tubes, with the time left: harmful ones and withdrawal first. 0: none.')
    O('Flick', 'Tube flicker', 'toggle', '', '1', 'The screens tremble very slightly, like old tubes. Off = steady. Changes live.')
    H('Ammo and weapon')
    O('AmmoShow', 'Show it', 'choice', 'Drawn,Always', 'Drawn', 'Drawn: while a weapon is out (and for a moment after a shot or a change). Always: also with the weapon away. Changes live.')
    O('AmmoSize', 'Size (%)', 'slider', '60,140,5', '100', 'The ammo box at the bottom right. (restart)')
    O('AmmoMode', 'Small number', 'choice', 'Reserve,Total', 'Reserve', 'Reserve: the rounds in your pack. Total: those and the ones in the weapon. Changes live.')
    O('AmmoLow', 'Digits turn red at (%)', 'slider', '0,50,5', '25', 'At or below this part of a full magazine the clip digits are red. Changes live.')
    O('ShowMelee', 'Small box for melee weapons', 'toggle', '', '1', 'A weapon without ammo gets a small box with its picture and condition. Changes live.')
    H('Clock and place')
    O('ClockShow', 'Show the clock', 'choice', 'Always,Arrival,Off', 'Always', 'Arrival: for some seconds after you come to a new place. Changes live.')
    O('ClkSize', 'Size (%)', 'slider', '60,140,5', '100', 'The clock at the top right. (restart)')
    O('Clock', 'Clock', 'choice', '24h,12h', '24h', '12h: with AM / PM on the calendar. Changes live.')
    O('ShowLoc', 'Name of the place', 'toggle', '', '1', 'Label tape under the clock for some seconds after you come to a new place. Changes live.')
    H('Compass, sneaking, enemies')
    O('ShowCompass', 'Compass', 'toggle', '', '1', 'The paper compass at the top. (restart)')
    O('ShowSneak', 'Polygraph while sneaking', 'toggle', '', '1', 'The machine at the bottom whose pen shows how close they are to finding you. (restart)')
    O('ShowEnemyBar', 'Enemy health', 'toggle', '', '1', 'The strip of lamps over the head of the enemy you are fighting. Changes live.')
    O('ShowEnemyName', 'Enemy name', 'toggle', '', '1', 'The name over that strip. Changes live.')
    H('Print-out, quests, telegrams')
    O('NtfCards', 'Messages at once', 'slider', '1,4,1', '4', 'How many messages hang from the printer at the same time (the newest ones). Changes live.')
    O('NtfSeconds', 'Message time (s)', 'slider', '1,4,0.5', '4', 'Seconds a message stays, at most Seconds in Config\\FORESKIN\\Notify.ini (4); a save message always stays until the game is saved. Changes live.')
    O('NtfTracker', 'Quest clipboard', 'toggle', '', '1', 'The active quest and its objectives on the clipboard at the right. Changes live.')
    O('NtfTrackerMode', 'Clipboard shows', 'choice', 'Notify.ini,Flash,Always,Key', 'Notify.ini', 'Notify.ini: as TrackerMode there says. Flash: for 5 seconds when the quest or its objectives change, and while the tracker key (J) is held. Always. Key: only while the tracker key is held. Changes live.')
    O('NtfBanner', 'Telegram when a quest ends', 'toggle', '', '1', 'Changes live.')
    O('ShowXP', 'Punched tape for XP', 'toggle', '', '1', 'Changes live.')
    H('Colours')
    O('CrtColor', 'Phosphor', 'color', '', '255,158,52', 'The tubes: face, X-ray, digits. Amber as made, green would be 90,255,120. Changes live.')
    O('CrtColor2', 'Second phosphor (lungs, AP)', 'color', '', '240,214,176', 'The paler colour beside it. Changes live.')
    O('PaperColor', 'Paper', 'color', '', '255,255,255', 'The paper pictures are multiplied by it: 255,255,255 as made, darker = older or less bright at night. Changes live.')
    O('TapeColor', 'Label tape', 'color', '', '150,24,24', 'The tape with the name of a place and of a stolen thing. Changes live.')
    O('Opacity', 'HUD opacity (%)', 'slider', '20,100,5', '100', 'The whole HUD a bit see-through. Changes live.')
    H('Fonts')
    for n, l, d in (('FontCrt', 'Tube letters', 23), ('FontType', 'Typewriter', 24), ('FontTape', 'Label tape', 25), ('FontHand', 'Marker pen', 26)):
        O(n, l, 'choice', '%d,7,1,2,3,4,5,6,8' % d, d, 'Font %d is the skin\'s own (Latin letters). For Chinese, Japanese, Korean, Russian ... pick a game font your language patch has (7 for texts, 8 for bold usually). (restart)' % d)
    sec('Options')
    for i, (line, h) in enumerate(rows):
        OUT.append('Option%d=%s' % (i + 1, line))
        if h:
            OUT.append('Help.%s=%s' % h)


# --------------------------------------------------------------------------------------------- the vitals machine
SWEEP = '(CrtFace * 10 - floor(CrtFace * 10))'
BEAT = '(floor(CrtFace * 10) - 10 * floor(CrtFace)) / 9'
TIER = '((HPRatio < 0.75) + (HPRatio < 0.5) + (HPRatio < 0.25))'
ALIVE = 'HPCur > 0'
RACK = '(HcIsActive & Opt.Needs == 0) | Opt.Needs == 1'


def glass(a, b):
    """a colour that trembles between two strengths with the option Flick"""
    return '%s > %s by Opt.Flick * Flicker / 3' % (a, b)


def vitals():
    head('MEDI-SCOPE 6, bottom left: the face (small tube), heart = HP and lungs = AP (big tube), rads (LED bar)')
    g = Group('HP', 0, Scale='Opt.VitSize')
    note('The metal box; everything else on it is its child: drag [HP] and all of it moves. HP, AP, RadIcon keep the names of the',
         'other skins, so addons that move or hide those (power armour HUD) work here too.')
    g.icon('HP', 14, -12, TOWER, 'tower/case.dds', 4, Anchor='BottomLeft',
           ShowWhen='Opt.VitShow == 0 | HPRatio < 0.995 | APRatio < 0.995 | StInCombat | RadRate > 0.05 | HPRecent < 4 | RadRecent < 4 | (Fx0Timed & Opt.Labels > 0)', FadeIn=0.3, FadeOut=0.8)
    note('The board: 20 lamps and the rad lamp, which blinks while you take rads and stays lit from 200 rads (radiation sickness).')
    lx, ly = T_LED[0] - 1, T_LED[1]
    for opt, f, tex in (('Rads', 'RadRatio', 'leds'), ('HP', 'HPRatio', 'leds_hp'), ('AP', 'APRatio', 'leds_hp')):
        g.icon('VitLed' + opt, lx, ly, (28, 396), 'tower/%s.dds' % tex, 8, Fill='ceil(%s * %d) / %d' % (f, LED_N, LED_N), FillFrom='Bottom', FillDim=0,
               FillBox='0.0101,0.9899', IfSetting='Options:LedBar=' + opt)
    g.icon('RadIcon', T_LAMP[0] - 24, T_LAMP[1] - 24, (48, 48), 'tower/lamp.dds', 8, ShowWhen='(RadRate > 0.05 & Blink) | (RadRate <= 0.05 & RadRatio >= 0.2)')

    note('---- The small tube. The face is a flip-book of 64: a = quiet ones, b = rarer ones. The little script of this skin says',
         'which in CrtFace (100 + picture + heart beat and sweep behind the point); without it the face only follows your health.')
    fx, fy = T_FACE_SCR[0], T_FACE_SCR[1]
    jit = ' + HitPulse * (Flicker - 1.5) * 4'
    col = glass('@Crt', '@Crt,226')
    if1 = dict(IfSetting='Options:FaceScr=Face')
    g.icon('VitFaceA', num(fx + 13) + jit, fy + 1, (108, 132), 'face/[Opt.Face]/a_#.dds', 8, col, Frames=32,
           Frame='(CrtFace >= 100) * (floor(CrtFace) - 100) + (CrtFace < 100) * 8 * ' + TIER, ShowWhen='CrtFace < 132 & ' + ALIVE, **if1)
    g.icon('VitFaceB', num(fx + 13) + jit, fy + 1, (108, 132), 'face/[Opt.Face]/b_#.dds', 8, col, Frames=32,
           Frame='floor(CrtFace) - 132', ShowWhen='CrtFace >= 132 & ' + ALIVE, **if1)
    g.icon('VitVisor', fx, fy, (136, 136), 'tower/visor.dds', 12, ShowWhen='StIsInPowerArmor & ' + ALIVE, **if1)
    note('Numbers instead of the face (Options: Small screen shows).')
    if2 = dict(IfSetting='Options:FaceScr=Numbers')
    g.text('VitBigHP', fx + 122, fy + 32, '{HPCur}', CRT, 40, '@Danger if HPRatio < Opt.HpLow / 100 else @Crt', 8, Align='Right', **if2)
    g.text('VitBigHPl', fx + 12, fy + 25, 'HP', CRT, 14, '@Crt,170', 8, **if2)
    g.text('VitBigAP', fx + 122, fy + 74, '{APCur}', CRT, 30, '@Crt2', 8, Align='Right', **if2)
    g.text('VitBigAPl', fx + 12, fy + 69, 'AP', CRT, 14, '@Crt2,170', 8, **if2)
    g.text('VitBigRad', fx + 122, fy + 109, '{RadValue}', CRT, 22, '@Danger if RadRate > 0.05 else @Crt', 8, Align='Right', **if2)
    g.text('VitBigRadl', fx + 12, fy + 109, 'RAD', CRT, 14, '@Crt,170', 8, **if2)
    note('Rads while they change, at the foot of the face.')
    p = plate(13, '14,8,3,190', 5, 1)
    g.text('RadValue', fx + 67, fy + 122, 'RAD {RadValue} +{RadRate:1}', CRT, 13, '@Danger', 14, Align='Center', ShowWhen='RadRate > 0.05 & ' + ALIVE, **p, **if1)
    g.text('RadValueQ', fx + 67, fy + 122, 'RAD {RadValue}', CRT, 13, '@Crt', 14, Align='Center', ShowWhen='RadRate <= 0.05 & RadRecent < 4 & ' + ALIVE,
           FadeOut=0.6, **p, **if1)
    note('A hit: static over the picture. No health left: static and NO SIGNAL.')
    g.icon('VitStatic', fx, fy, (136, 136), 'tower/static_#.dds', 16, '@Crt,0 > @Crt,215 by max(HitPulse, HPCur <= 0)', Frames=4, Frame='Flicker',
           ShowWhen='HitPulse > 0.02 | HPCur <= 0')
    g.icon('VitNoSig', fx, fy, (136, 136), 'tower/nosignal.dds', 20, '@Crt', ShowWhen='HPCur <= 0')
    g.icon('VitGlassF', fx, fy, (136, 136), 'tower/glass_face.dds', 24)

    note('---- The big tube: an X-ray. The lungs fill with AP (under water: with the breath you have left, blue), the heart with HP.')
    cx, cy = T_CHEST_SCR[0], T_CHEST_SCR[1]
    big = (252, 232)
    g.icon('VitBody', cx, cy, big, 'tower/body.dds', 8, glass('@Crt', '@Crt,232'))
    g.icon('AP', cx, cy, big, 'tower/lungs.dds', 12, '110,190,255 if BreathIsActive else @Crt2', Fill='BreathIsActive * BreathRatio + (1 - BreathIsActive) * APRatio',
           FillFrom='Bottom', FillDim=22, FillBox='0.13,0.765')
    g.icon('VitHeart', cx + 93, cy + 70, (84, 96), 'tower/heart.dds', 16, Fill='HPRatio', FillFrom='Bottom', FillDim=34, FillBox='0,0.92')
    g.icon('VitBeat', cx + 89, cy + 66.5, (92, 104), 'tower/beat.dds', 20, '%s,0 > %s,200 by %s' % (WHITE, WHITE, BEAT), Fill='HPRatio', FillFrom='Bottom',
           FillDim=0, FillBox='0.03,0.89', ShowWhen='CrtFace >= 100')
    note('The pulse: well, strained, bad, dying, gone. A dark gap runs over it, its left end is where the tube writes.')
    ex, ey, ew = cx + 12, cy + 186, 226
    g.icon('VitPulse', ex, ey, (228, 40), 'tower/ecg_#.dds', 24, '@Danger if HPRatio < Opt.HpLow / 100 else @Crt', Frames=5,
           Frame='(HPRatio < 0.75) + (HPRatio < 0.5) + (HPRatio < 0.25) + (HPCur <= 0)')
    g.icon('VitSweep', '%s + %s * %d' % (num(ex - 4), SWEEP, ew), ey, (48, 40), 'tower/sweep.dds', 28, Fill='(%d - %s * %d) / 48' % (T_CHEST_SCR[2] - 2 - ex + 4, SWEEP, ew),
           FillFrom='Left', FillDim=0, ShowWhen='CrtFace >= 100')
    note('Body parts.')
    lx, ly = cx + 200, cy + 110
    for tex, ch in (('head', 'Head'), ('torso', 'Torso'), ('larm', 'LArm'), ('rarm', 'RArm'), ('lleg', 'LLeg'), ('rleg', 'RLeg')):
        i = ('Head', 'Torso', 'LArm', 'RArm', 'LLeg', 'RLeg').index(ch)
        g.icon('VitLimb' + ch, lx, ly, (44, 68), 'tower/limb_%s.dds' % tex, 24, '@Danger > 255,112,36 > @Crt,170 by Limb%s' % ch,
               ShowWhen='(Opt.Limbs == 1 | (Opt.Limbs == 0 & LimbMin < 0.995)) & !(Limb%s < 0.01 & Blink)' % ch, )
    note('Numbers.')
    g.text('HPText', cx + 12, cy + 16, 'HP {HPCur}', CRT, 17, '@Danger if HPRatio < Opt.HpLow / 100 else @Crt', 32,
           ShowWhen='Opt.VitNums & !(HPRatio < Opt.HpLow / 100 & Blink)')
    g.text('APText', cx + 238, cy + 16, 'AP {APCur}', CRT, 17, '@Crt2', 32, Align='Right', ShowWhen='Opt.VitNums & !BreathIsActive')
    g.text('BreathText', cx + 238, cy + 16, 'AIR {BreathSec}', CRT, 17, '110,190,255', 32, Align='Right', ShowWhen='BreathIsActive')
    g.icon('VitGlassC', cx, cy, big, 'tower/glass_chest.dds', 36)

    note('---- The strip under it: damage threshold, armour and helmet condition.')
    lx, ly = T_LCD[0] + 5, T_LCD[1] + 4
    g.text('PlayerDTl', lx + 7, ly + 8.5, 'DT', CRT, 10, '@Crt,170', 8)
    g.text('PlayerDT', lx + 26, ly + 14, '{DtValue}', CRT, 23, '@Crt', 8)
    for i, (n, l) in enumerate((('Armor', 'ARMOR'), ('Helmet', 'HELMET'))):
        c = ly + 8 + 13 * i
        g.text(n + 'Cndl', lx + 66, c, l, CRT, 11, '@Crt,170', 8)
        g.text(n + 'Cnd', lx + 149, c, '{%sCnd}%%' % n, CRT, 11, '@Danger if %sCndRatio < 0.25 else @Crt' % n, 8, Align='Right', ShowWhen=n + 'HasCnd')
        g.text(n + 'CndNo', lx + 149, c, '--', CRT, 11, '@Crt,120', 8, Align='Right', ShowWhen='!' + n + 'HasCnd')
    g.icon('VitGlassL', lx, ly, (156, 28), 'tower/glass_lcd.dds', 12)

    note('---- The rack with the three tubes (hardcore): what is left of water, food and sleep.')
    rx, ry = T_RACK[0] - 8, T_RACK[1] - 10
    g.icon('HcNeeds', rx, ry, RACK_SIZE, 'tower/rack.dds', 8, ShowWhen=RACK, FadeIn=0.4, FadeOut=0.4)
    vw, vt, vb = VIAL
    for i, (n, rim) in enumerate((('Water', '170,220,255'), ('Food', '255,214,150'), ('Sleep', '226,190,255'))):
        x = VIALS[i]
        left = 'Hc%sLeft / 100' % n
        g.icon('Hc' + n, x - 9 - rx, vt - ry, (20, 96), 'tower/vial_%d.dds' % i, 12, Parent='HcNeeds', Fill=left, FillFrom='Bottom', FillDim=0)
        g.icon('Hc%sTop' % n, x - 9 - rx, '%s + 96 * (1 - min(max(%s, 0), 1))' % (num(vt - ry - 3), left), (20, 8), 'tower/meniscus.dds', 16, rim + ',150', Parent='HcNeeds',
               ShowWhen='Hc%sLeft > 2 & Hc%sLeft < 98' % (n, n))
        g.text('Hc%sText' % n, x - rx, T_RACK[1] + 12.5 - ry, '{Hc%sLeft}' % n, TAPE, 10, '@Danger if Hc%s >= 400 else @Press' % n, 16, Parent='HcNeeds', Align='Center',
               Shadow=1)
    labels(g)


def labels(g):
    note('---- What is in your blood: a pharmacy label for each effect with the time it has left, harmful ones (red) first. Hardcore needs',
         'and radiation sickness have their own instruments.')
    for i in range(RX_MAX):
        n = 'Fx%d' % i
        x, y = RX_AT[0], RX_AT[1] - RX_STEP * i
        c = y + (RX_P[1] + RX_P[3]) / 2
        on = dict(ShowWhen='%sOn & %sKind < 3 & Opt.Labels > %d' % (n, n, i), FadeIn=0.2, FadeOut=0.4)
        for k, w in ((0, '%sKind == 0' % n), (1, '%sKind > 0' % n)):
            g.icon('Rx%d%s' % (i, 'ab'[k]), x, y, RX, 'rx/label_%d.dds' % k, 4, '@Paper', **dict(on, ShowWhen=on['ShowWhen'] + ' & ' + w))
        g.text('RxName%d' % i, x + RX_NAME, c, '{%sName}' % n, TYPE, 11, '@Ink', 8, MaxWidth=RX_TIME - RX_NAME - 2, Fit='Wrap', **on)
        g.text('RxTime%d' % i, x + RX_P[2] - 8, c, '{%sTime}' % n, TYPE, 13, '@Pencil if %sLeft < 10 else @Ink' % n, 8, Align='Right', **dict(on, ShowWhen=on['ShowWhen'] + ' & %sTimed' % n))


RACK_SIZE = (124, 180)


# ----------------------------------------------------------------------------------------------------- the ammo box
def ammo():
    head('AMMO, bottom right: the rounds in the magazine, one for one; digits; name; weapon; condition')
    g = Group('Ammo', 0, Scale='Opt.AmmoSize')
    note('The script of this skin puts the picture for the ammo in the weapon into CrtPic (one of 94 rows of cartridges, power cells or',
         'fuel, textures ammo/row; which one: config ammo.ini), into CrtRounds how many rounds the whole row stands for and into CrtRow how many',
         'pieces it has. Without the script a row of 5.56 stands in for everything.')
    g.icon('Ammo', -14, -12, AMMO, 'ammo/case.dds', 4, Anchor='BottomRight', ShowWhen='AmmoUsesAmmo & (Opt.AmmoShow == 1 | WpnIsOut | AmmoRecent < 3)', FadeIn=0.2, FadeOut=0.6)
    rx, ry = A_ROW[0], A_ROW[1]
    row = (392, 72)
    full = dict(FillFrom='Left', FillDim=0, FillBox='0,0.9949')
    k = 'max(floor(CrtRow), 1)'
    d = 'max(max(CrtRounds, AmmoClip), 1)'
    note('Empty places of the magazine, then the rounds that are left.')
    g.icon('AmmoSlots', rx, ry, row, None, 8, '255,255,255,34', Source='CrtPic', Fill='ceil(min(WpnClipSize / %s, 1) * %s) / %s' % (d, k, k), ShowWhen='CrtRow >= 1 & CrtRow < 60', **full)
    g.icon('AmmoCellsOff', rx, ry, row, 'ammo/cells_off.dds', 7, ShowWhen='CrtRow >= 10 & CrtRow < 11')
    g.icon('AmmoFuelOff', rx, ry, row, 'ammo/fuel_off.dds', 7, ShowWhen='CrtRow >= 60')
    g.icon('AmmoRow', rx, ry, row, None, 12, WHITE, Source='CrtPic', Fill='ceil(AmmoClip / %s * %s) / %s' % (d, k, k), ShowWhen='CrtRow >= 1 & CrtRow < 60', **full)
    g.icon('AmmoFuel', rx, ry, row, None, 12, WHITE, Source='CrtPic', Fill='AmmoClip / ' + d, ShowWhen='CrtRow >= 60', FillFrom='Left', FillDim=0, FillBox='0.0536,0.9413')
    g.icon('AmmoPlain', rx, ry, row, 'ammo/row/308_b.dds', 12, WHITE, Fill='ceil(min(AmmoClipRatio, 1) * 30) / 30', ShowWhen='CrtRow < 1', **full)
    g.icon('AmmoGlass', A_WIN[0], A_WIN[1], (400, 76), 'ammo/window.dds', 16)

    note('Digits: the magazine, the rounds in the pack (Options: Small number).')
    x, y, w, h, p = A_CLIP
    v = 'min(AmmoClip, 999)'
    low = '@Danger if AmmoClipRatio * 100 <= Opt.AmmoLow | AmmoClip == 0 else @Crt'
    for i in range(3):
        g.icon('AmmoC%d' % (3 - i), x + p * i, y, (32, 48), 'ammo/clip_#.dds', 8, low, Frames=12, Frame=digit(v, 2 - i, 3))
    x, y, w, h, p = A_RES
    v = 'min(AmmoReserve + (Opt.AmmoMode == 1) * AmmoClip, 9999)'
    for i in range(4):
        g.icon('AmmoR%d' % (4 - i), x + p * i, y, (16, 24), 'ammo/res_#.dds', 8, '@Crt,215', Frames=12, Frame=digit(v, 3 - i, 4))
    note('The kind of load: one of the words of ammo.ini [Tags] (its number is in CrtRow behind the letters), else what stands in brackets.')
    lead = 'floor((CrtRow * 100 - floor(CrtRow * 100)) * 100)'
    g.icon('AmmoLoad', A_DIG[2] - 5 - 64, A_DIG[1] + 5, (64, 16), 'ammo/load_#.dds', 8, '@Crt,225', Frames=len(TAGS), Frame='min(%s, %d)' % (lead, len(TAGS) - 1),
           ShowWhen='CrtRow >= 1 & %s < 99' % lead)
    g.text('AmmoVar', A_DIG[2] - 7, A_DIG[1] + 14, '{AmmoVarUp}', CRT, 10, '@Crt,215', 8, Align='Right', ShowWhen='AmmoHasVar & (CrtRow < 1 | %s >= 99)' % lead)
    g.icon('AmmoGlassD', A_DIG[0], A_DIG[1], (188, 56), 'ammo/glass_dig.dds', 12)

    note('The name on the paper label: the pen for a short one, the typewriter for a longer one (letters: behind the point of CrtRow). The',
         'script writes it there (the name up to the first bracket or comma); AmmoNameP stands in without the script.')
    cx, cy = (A_TAG[0] + A_TAG[2]) / 2, (A_TAG[1] + A_TAG[3]) / 2
    ln = '(CrtRow - floor(CrtRow)) * 100'
    for n, font, size, w in (('AmmoName', HAND, 12.5, '%s < 11' % ln), ('AmmoNameM', TYPE, 11.5, '%s >= 11 & %s < 14' % (ln, ln)), ('AmmoNameL', TYPE, 9.5, '%s >= 14' % ln)):
        g.text(n, cx, cy, '- - -', font, size, '@Ink', 8, Align='Center', ShowWhen='CrtRow >= 1 & ' + w)
    g.text('AmmoNameP', cx, cy, '{AmmoBaseUp}', TYPE, 9.5, '@Ink', 8, Align='Center', ShowWhen='CrtRow < 1')
    note('The weapon on the small screen, its condition on the meter.')
    gx, gy = A_GLY[0], A_GLY[1]
    g.icon('WeaponIcon', gx + 6.5, gy, (89, 34), None, 8, '@Crt', Source='WpnIconDetail', ShowWhen='WpnHasIcon')
    g.icon('AmmoGlassG', gx, gy, (104, 36), 'ammo/glass_gly.dds', 12)
    needle(g, 'WeaponCnd', *A_PIV)

    head('THE SMALL BOX for weapons without ammo')
    m = Group('Melee', 0, Scale='Opt.AmmoSize')
    m.icon('Melee', -14, -12, MELEE, 'ammo/melee.dds', 4, Anchor='BottomRight',
           ShowWhen='!AmmoUsesAmmo & WpnHasCnd & Opt.ShowMelee & (Opt.AmmoShow == 1 | WpnIsOut)', FadeIn=0.2, FadeOut=0.6)
    m.icon('MeleeIcon', M_GLY[0], M_GLY[1] + 6.5, (102, 39), None, 8, '@Crt', Source='WpnIconDetail', ShowWhen='WpnHasIcon')
    m.icon('MeleeGlass', M_GLY[0], M_GLY[1], (104, 52), 'ammo/glass_mel.dds', 12)
    needle(m, 'MeleeCnd', *M_PIV)


def needle(g, name, px, py):
    f = '(WpnHasCnd * WpnCndRatio * 2 - 1) * %d' % VU_SWING
    g.icon(name + 'S', px - 44 + 1.5, py - 44 + 2, (88, 88), 'ammo/needle.dds', 8, '0,0,0,80', Rotate=f)
    g.icon(name, px - 44, py - 44, (88, 88), 'ammo/needle.dds', 12, '34,26,20', Rotate=f)


# ------------------------------------------------------------------------------------------------------- the clock
def clock():
    head('CLOCK, top right: time, day of the week, calendar; the place on label tape')
    g = Group('ClkCase', 0, Scale='Opt.ClkSize')
    g.icon('ClkCase', -12, 8, CLOCK, 'clock/case.dds', 4, Anchor='TopRight', ShowWhen='Opt.ClockShow == 0 | (Opt.ClockShow == 1 & LocAge < 9)', FadeIn=0.5, FadeOut=1.2)
    x, y, w, h, p = C_DIG
    H = '((Opt.Clock == 0) * ClkHour + (Opt.Clock == 1) * ClkHour12)'
    fr = ['floor(%s / 10) + 10 * (%s < 10 & Opt.Clock == 1)' % (H, H), '%s - 10 * floor(%s / 10)' % (H, H), 'floor(ClkMin / 10)', 'ClkMin - 10 * floor(ClkMin / 10)']
    for i, n in enumerate(('ClkH1', 'ClkH2', 'ClkM1', 'ClkM2')):
        g.icon(n, x + p * i + (C_COLON if i > 1 else 0), y, (40, 48), 'clock/digit_#.dds', 8, '@Crt', Frames=12, Frame=fr[i])
    g.icon('ClkColon', x + p * 2, y, (16, 48), 'clock/colon.dds', 8, '@Crt,70 > @Crt by Blink')
    g.icon('ClkGlass', C_WIN[0], C_WIN[1], (204, 56), 'clock/glass.dds', 12)
    note('The seven lamps: the weekday of the date (counted from March, so that the leap day comes last).')
    m = '(ClkMonth + 12 * (ClkMonth < 3))'
    Y = '(ClkYear - (ClkMonth < 3))'
    d = '(ClkDay + floor(2.6 * (%s + 1)) + %s + floor(%s / 4) + 3)' % (m, Y, Y)
    g.icon('ClkDays', C_DAYS[0], C_DAYS[1] - 2, (280, 28), 'clock/days_#.dds', 8, Frames=7, Frame='%s - 7 * floor(%s / 7)' % (d, d))
    note('The calendar.')
    kx, ky = C_CAL[0] - 3, C_CAL[1] - 3
    mx = (C_CAL[0] + C_CAL[2]) / 2
    g.icon('ClkCal', kx, ky, (64, 72), 'clock/cal.dds', 8, '@Paper')
    g.icon('ClkMonth', mx - 24, C_CAL[1] + 5, (48, 16), 'clock/month_#.dds', 12, '248,240,224', Frames=12, Frame='ClkMonth - 1')
    g.text('ClkDay', mx, C_CAL[1] + 37, '{ClkDay}', TYPE, 27, '@Ink', 12, Align='Center')
    g.text('ClkYear', mx, C_CAL[1] + 58, '{ClkYear}', TYPE, 9, '@Pencil', 12, Align='Center', ShowWhen='Opt.Clock == 0')
    g.text('ClkAmPm', mx, C_CAL[1] + 58, '{ClkAmPm}', TYPE, 10, '@Pencil', 12, Align='Center', ShowWhen='Opt.Clock == 1')

    note('Where you are: label tape under the clock, for 7 seconds after you arrive.')
    t = Group(None, 0)
    sh = dict(ShowWhen='LocAge < 7 & Opt.ShowLoc', FadeIn=0.4, FadeOut=1.2, Anchor='TopRight', Align='Right')
    t.text('LocTitle', -32, 163, '{LocNameUp}', TAPE, 17, '@Press', 4, **dict(sh, **plate(17, '@Tape', 9, 4)))
    t.text('LocSub', -32, 191, '{LocAreaUp}', TAPE, 12, '@Press', 4, **dict(sh, ShowWhen='LocAge < 7 & LocHasArea & Opt.ShowLoc', **plate(12, '@Tape2', 9, 3)))


# ----------------------------------------------------------------------------------------------------- the compass
def compass():
    head('COMPASS, top middle: a paper band behind a window')
    note('Every ink mark on it is a place, a person or a quest target. The case hangs on [Compass]: move that one.')
    x0, y0, x1, y1 = CMP_WIN
    on = dict(IfSetting='Options:ShowCompass=1')
    sec('Compass', Widget='CompassStrip', Anchor='Top', X=0, Y=2 + y0, Depth=4, Width=x1 - x0, Height=y1 - y0, Fov=CMP_FOV,
        StripTexture='compass/strip.dds', StripY=-1, StripHeight=56, StripColor='@Paper', LetterFont=25, LetterSize=0,
        MarkerCount=24, MarkerSize=32, MarkerY=-4, MarkerTextures='compass/marks', MarkerPeopleSize=32, MarkerPeopleY=-4,
        MarkerColor='44,38,34', MarkerHostileColor='176,30,24', MarkerQuestColor='28,60,140', DistanceSize=0, **on)
    g = Group('Compass', 0)
    g.icon('CmpCase', -x0, -y0, CMP, 'compass/case.dds', 16, **on)


# ------------------------------------------------------------------------------------------------- the polygraph
def sneak():
    head('POLYGRAPH, bottom middle: only while you sneak')
    note('The pen: calm = nobody knows, wide swings = they are looking for you, wild = they have you. The red lamp is danger.')
    g = Group('Sneak', 0)
    on = dict(IfSetting='Options:ShowSneak=1')
    g.icon('Sneak', 0, -12, (500, 88), 'sneak/case.dds', 12, Anchor='Bottom', ShowWhen='StIsSneaking', FadeIn=0.25, FadeOut=0.5, **on)
    x0, y0, x1, y1 = SNK_WIN
    g.icon('SneakPaper', x0, y0, (408, 52), 'sneak/paper.dds', 4, '@Paper', **on)
    tx = x1 - SNK_TR[0]
    for i in range(4):
        w = 'SneakLevel < 0.5' if i == 0 else 'SneakLevel >= 2.5' if i == 3 else 'SneakLevel >= %g & SneakLevel < %g' % (i - 0.5, i + 0.5)
        g.icon('SneakPen%d' % i, tx, y0 + 2, (288, 48), 'sneak/trace_%d_#.dds' % i, 8, '@Pencil' if i > 1 else '@Ink', Frames=32,
               Frame='floor(%s * 32)' % SWEEP, ShowWhen=w, **on)
    g.text('SneakText', (x0 + tx) / 2 + 1, (y0 + y1) / 2, '{SneakText}', TYPE, 12, '@Pencil if SneakLevel >= 1.5 else @Ink', 8, Align='Center', **on)
    g.icon('SneakLamp', SNK_LAMP[0] - 12, SNK_LAMP[1] - 12, (24, 24), 'sneak/lamp.dds', 16, ShowWhen='SneakLevel >= 2.5 & Blink', **on)


SNK_LAMP = (471.5, 25)


# ------------------------------------------------------------------------------------------------------------- XP
def xp():
    head('EXPERIENCE: a punched tape under the compass, for some seconds when you earn some')
    g = Group('XPBar', 0)
    g.icon('XPBar', 0, 100, (480, 56), 'xp/tape.dds', 4, '@Paper', Anchor='Top', ShowWhen='XPIsActive & Opt.ShowXP', HideDelay=1, FadeIn=0.3, FadeOut=0.6)
    a, b = (XP_TAPE[0] + XP_LEAD) / 480, (XP_TAPE[2] - XP_LEAD) / 480
    g.icon('XPHoles', 0, 0, (480, 56), 'xp/punch.dds', 8, Fill='XPRatio', FillFrom='Left', FillDim=0, FillBox='%.4f,%.4f' % (a, b))
    c = (XP_TAPE[1] + XP_TAPE[3]) / 2
    g.text('XPLevel', XP_TAPE[0] + XP_LEAD / 2 + 2, c, '{XPLevel}', TYPE, 15, '@Ink', 8, Align='Center')
    g.text('XPNext', XP_TAPE[2] - XP_LEAD / 2 - 2, c, '{XPNextLevel}', TYPE, 15, '@Ink', 8, Align='Center')
    g.text('XPGain', 240, XP_TAPE[3] + 15, '{XPGain} XP', TAPE, 13, '@Press', 8, Align='Center', **plate(13, '@Tape2', 8, 3))
    t = Group(None, 0)
    t.text('XPLevelUp', 0, 184, '{XPLevelUp}', TAPE, 20, '@Press', 8, Anchor='Top', Align='Center', ShowWhen='XPLevelUpActive & Opt.ShowXP', FadeIn=0.2, FadeOut=0.6,
           **plate(20, '@Tape', 12, 5))


# ----------------------------------------------------------------------------------------------------------- enemy
def enemy():
    head('THE ENEMY you are fighting: a strip of 14 lamps over the head')
    g = Group(None, 0)
    at = dict(Pivot='BottomCenter', Anchor='TopLeft')
    g.icon('EnemyBar', 'EnemyScreenX', 'EnemyScreenY - 6', (156, 28), 'enemy/strip.dds', 4, ShowWhen='EnemyIsActive & Opt.ShowEnemyBar', **at)
    x, y, w, h, p, n = ENM_LED
    a = (x - 0.9) / 156
    g.icon('EnemyLit', 'EnemyScreenX', 'EnemyScreenY - 6', (156, 28), 'enemy/lit.dds', 8, Fill='ceil(EnemyHPRatio * %d) / %d' % (n, n), FillFrom='Left', FillDim=0,
           FillBox='%.4f,%.4f' % (a, a + n * p / 156), ShowWhen='EnemyIsActive & Opt.ShowEnemyBar', **at)
    g.text('EnemyName', 'EnemyScreenX', ('EnemyScreenY', -45), '{EnemyName}', TAPE, 11.5, '@Press', 4, Anchor='TopLeft', Align='Center',
           ShowWhen='EnemyIsActive & Opt.ShowEnemyName', **plate(11.5, '@Tape2', 7, 3))


# ---------------------------------------------------------------------------------------------------------- prompt
def prompt():
    head('WHAT YOU LOOK AT: key and action on tape, a tiny tube with its picture, the name and what there is to know on paper')
    note('It floats over the thing ([Stock.Prompt] Float). TgtPromptX / TgtPromptY = the top centre of the hidden game prompt.')
    g = Group(None, 0)
    P = 'TgtPromptY'
    X = 'TgtPromptX'
    g.text('PrmAct', X, (P, -131), '{TgtKey}  {TgtAction}', TAPE, 15, '@Press', 12, Anchor='TopLeft', Align='Center', ShowWhen='TgtOn', **plate(15, '@Tape if TgtSteal else @Tape2', 10, 4))
    g.icon('PrmTube', X + ' - 30', P + ' - 116', (60, 60), 'prompt/tube.dds', 4, Anchor='TopLeft', ShowWhen='TgtOn & TgtHasIcon')
    g.icon('TgtIcon', X + ' - 18', P + ' - 104', (36, 36), None, 8, '@Danger if TgtSteal else @Crt', Anchor='TopLeft', Source='TgtIcon', ShowWhen='TgtOn & TgtHasIcon')
    g.icon('PrmGlass', X + ' - 30', P + ' - 116', (60, 60), 'prompt/glass.dds', 12, Anchor='TopLeft', ShowWhen='TgtOn & TgtHasIcon')
    note('The state beside it: a lock to pick, a key, a terminal to hack, an empty box.')
    g.icon('TgtBadge', X + ' + 33', P + ' - 97', (22, 22), None, 12, '@Danger if TgtLocked & !TgtCanUnlock else @Crt', Anchor='TopLeft', Source='TgtBadge',
           ShowWhen='TgtOn & TgtHasBadge')
    g.icon('PrmBadgeBg', X + ' + 29', P + ' - 101', (30, 30), 'prompt/badge.dds', 8, Anchor='TopLeft', ShowWhen='TgtOn & TgtHasBadge')
    g.text('PrmName', X, (P, -41), '{TgtName}', TYPE, 15, '@Ink', 12, Anchor='TopLeft', Align='Center', ShowWhen='TgtOn & TgtHasName', **plate(15, '@Strip', 10, 4))
    note('Strips under the name, one below the other ([Prompt] Rows); one that does not show leaves no hole.')
    S = 12
    ink, red = '@Ink', '@Pencil'
    for n, t, c, w in (('TgtWorth', 'VAL {TgtValue}  WG {TgtWeight:1}', ink, 'TgtIsItem & TgtWeight > 0'),
                       ('TgtWorthNW', 'VAL {TgtValue}', ink, 'TgtIsItem & TgtWeight <= 0 & TgtValue > 0'),
                       ('TgtCarry', 'YOU CARRY {TgtCount}', '@InkDim', 'TgtIsItem & TgtCount > 0'),
                       ('TgtEmpty', 'EMPTY', '@InkDim', 'TgtEmpty & !TgtLocked'),
                       ('TgtOwned', 'NOT YOURS', red, 'TgtSteal & !TgtPickpocket'),
                       ('TgtLock', 'LOCK {TgtLockLevel}  SKILL {TgtLockSkill}', '@Ink if TgtCanUnlock else @Pencil', 'TgtLocked & TgtLockLevel <= 100'),
                       ('TgtKeyNeed', 'NEEDS A KEY', red, 'TgtLocked & TgtLockLevel > 100 & !TgtHasKey'),
                       ('TgtKeyHave', 'YOU HAVE THE KEY', ink, 'TgtLocked & TgtHasKey'),
                       ('TgtHeavy', 'TOO HEAVY', red, 'TgtOverW')):
        g.text(n, X, (P, -16), t, TYPE, S, c, 8, Anchor='TopLeft', Align='Center', ShowWhen='TgtOn & ' + w, **plate(S, '@Strip', 8, 3))
    note('At water: what the game says beside "Drink" - rads, and water (hardcore) or health. Under the name; open water has none, there the',
         'line takes its place.')
    for n, t, w in (('TgtDrink', 'RADS {TgtRads}  H2O {TgtH2O}', 'TgtHasH2O'),
                    ('TgtDrinkHP', 'RADS {TgtRads}  HP {TgtHeal}', 'TgtHasHeal & !TgtHasH2O'),
                    ('TgtDrinkRads', 'RADS {TgtRads}', 'TgtHasRads & !TgtHasH2O & !TgtHasHeal')):
        g.text(n, X, (P + ' + 25 * TgtHasName', -41), t, TYPE, S, '@Pencil if TgtRads > 0 else @Ink', 8, Anchor='TopLeft', Align='Center', ShowWhen='TgtOn & ' + w, **plate(S, '@Strip', 8, 3))
    sec('Prompt', Rows='TgtWorth, TgtWorthNW, TgtCarry, TgtEmpty, TgtOwned, TgtLock, TgtKeyNeed, TgtKeyHave, TgtHeavy', Gap=4)


# ------------------------------------------------------------------------------------------------- the print-out
def log():
    head('MESSAGES: a printer at the top left, the newest page comes out of it and pushes the others down')
    seen = ['(Ntf%dOn & (Ntf%dCat == 1 | Ntf%dAge < Opt.NtfSeconds) & Opt.NtfCards > %d)' % (i, i, i, i) for i in range(4)]
    g = Group('NtfPrinter', 0)
    g.icon('NtfPrinter', 14, 0, (464, 68), 'log/printer.dds', 24, Anchor='TopLeft', ShowWhen=' | '.join(seen), FadeIn=0.06, FadeOut=0.35)
    slide = '54 * (1 - min(Ntf0Age / 0.22, 1))'

    def y(n):
        return '%s - %s' % (num(n), slide)
    note('The torn end hangs under the last page.')
    g.icon('NtfEnd', NTF_X, '%d + 54 * max(max(%s, %s * 2), max(%s * 3, %s * 4)) - %s' % ((NTF_Y,) + tuple(seen) + (slide,)), (420, NTF_END), 'log/end.dds', 4, '@Paper')
    for i in range(4):
        top = NTF_Y + 54 * i
        note('Page %d.' % (i + 1) if i else 'Page 1, the newest.')
        g.icon('NtfCard%d' % i, NTF_X, y(top), (420, 56), 'log/page.dds', 4, '@Paper', ShowWhen=' | '.join(seen[i:]))
        n = 'Ntf%d' % i
        on = dict(ShowWhen=seen[i], FadeIn=0.05, FadeOut=0.25)
        good = '@Ink > @Warn2 > @Pencil by (%sHue > 0.9) * 0.5 + (%sGlyph == 11) * 0.5' % (n, n)
        good = '@Pencil if %sHue > 0.9 | %sGlyph == 11 else @Ink' % (n, n)
        g.icon('NtfGlyph%d' % i, NTF_X + 13, y(top + 9), (36, 36), 'log/glyph_#.dds', 8, good, Frames=12, Frame=n + 'Glyph', **dict(on, ShowWhen='%s & !%sSpin & %sCat != 3' % (seen[i], n, n)))
        g.icon('NtfItem%d' % i, NTF_X + 13, y(top + 9), (36, 36), None, 8, '@Ink', Source=n + 'Icon', **dict(on, ShowWhen='%s & %sCat == 3' % (seen[i], n)))
        g.icon('NtfSpin%d' % i, NTF_X + 13, y(top + 9), (36, 36), 'log/reel_#.dds', 8, '@Ink', Frames=12, Frame='NtfSpin', **dict(on, ShowWhen='%s & %sSpin' % (seen[i], n)))
        g.text('NtfSub%d' % i, NTF_X + 58, ('%s - %s' % (num(top + 12), slide), 0), '{%sSub}' % n, TYPE, 10.5, '@Pencil', 8, **dict(on, ShowWhen='%s & %sHasSub' % (seen[i], n)))
        g.text('NtfLine%d' % i, NTF_X + 58, ('%s + 8 * %sHasSub - %s' % (num(top + 27), n, slide), 0), '{%sTitle}' % n, TYPE, 13.5, '@Ink', 8, MaxWidth=348, Fit='Wrap', **on)


# -------------------------------------------------------------------------------------------------- the clipboard
LINES = (38, 74, 110, 146)            # letters that fill 1, 2, 3, 4 lines of the clipboard (measured with 20000 made-up tasks)


def quest():
    head('QUEST: a clipboard at the right with the active quest and its objectives')
    k = 'Opt.NtfTrackerMode'
    show = ('Opt.NtfTracker & ((%s == 0 & QstShow) | (%s == 1 & QstOn & (QstAge < 5 | QstHold | SysPeek | (SysIsEditing & SysShowAll))) | (%s == 2 & QstOn) | '
            '(%s == 3 & QstOn & (QstHold | (SysIsEditing & SysShowAll))))') % (k, k, k, k)
    g = Group('NtfQuest', 0)
    g.icon('NtfQuest', -10, 206, (CLIP_W, CLIP_HEAD), 'quest/head.dds', 4, '@Paper', Anchor='TopRight', ShowWhen=show, FadeIn=0.3, FadeOut=0.8)
    g.text('NtfQName', CLIP_PAPER[0] + 14, CLIP_HEAD - 18, '{QstNameUp}', TYPE, 15, '@Pencil', 8, MaxWidth=368, Fit='Wrap')
    note('The sheet is ruled in %d pixels, one typed line each. An objective takes as many lines as its letters need (up to %d, %d, %d, %d,' % ((CLIP_LINE,) + LINES),
         'more: 1 to 5 lines) and a blank one; as much of the sheet shows as is written on, and the foot comes behind it.')

    def lines(i):
        return ' + '.join('(Qst%dLen > %d)' % (i, v) for v in LINES)

    def above(i):
        return ' + '.join('Qst%dOn * (2 + %s)' % (j, lines(j)) for j in range(i)) or '0'
    g.icon('NtfQSheet', 0, CLIP_HEAD, (CLIP_W, CLIP_LINE * CLIP_LINES + CLIP_LAP), 'quest/sheet.dds', 4, '@Paper',
           Fill='(%d + %d * (%s)) / %d' % (CLIP_LAP, CLIP_LINE, above(CLIP_ROWS), CLIP_LINE * CLIP_LINES + CLIP_LAP), FillFrom='Top', FillDim=0,
           ShowWhen='QstRows > 0')
    g.icon('NtfQFoot', 0, '%d + %d * (%s)' % (CLIP_HEAD, CLIP_LINE, above(CLIP_ROWS)), (CLIP_W, CLIP_FOOT), 'quest/foot.dds', 5, '@Paper')
    for i in range(CLIP_ROWS):
        n = 'Qst%d' % i
        y = '%d * (%s)' % (CLIP_LINE, above(i))                               # the blank line above this one ends here
        first = CLIP_HEAD + CLIP_LINE
        note('Objective %d: box, text, the pencil through a done one: a line as long as the text, or a slash through 2 to 5 lines.' % (i + 1))
        g.icon('NtfQBox%d' % i, CLIP_PAPER[0] + 12, '%d + %s' % (first - 12, y), (24, 24), 'quest/box_#.dds', 8, '@Ink', Frames=3, Frame='min(%sDone, 1) + (%sDone >= 2)' % (n, n), ShowWhen=n + 'On')
        g.text('NtfQRow%d' % i, CLIP_PAPER[0] + 42, ('%d + %s + %d * (%s)' % (first, y, CLIP_LINE // 2, lines(i)), 0), '{%sText}' % n, TYPE, 13.25, '@InkDim if %sDone == 1 else @Ink' % n, 8,
               MaxWidth=342, Fit='Wrap', ShowWhen=n + 'On')
        g.icon('NtfQStrike%d' % i, CLIP_PAPER[0] + 40, '%d + %s' % (first - 6, y), (384, 12), 'quest/strike.dds', 12, '@Pencil', Fill='(%sLen * 8.55 + 6) / 384' % n, FillFrom='Left', FillDim=0,
               ShowWhen='%sOn & %sDone == 1 & %sLen <= %d' % (n, n, n, LINES[0]))
        g.icon('NtfQSlash%d' % i, CLIP_PAPER[0] + 40, '%d + %s' % (first - 8, y), (340, 84), 'quest/strikes_#.dds', 12, '@Pencil', Frames=4,
               Frame='max(%s - 1, 0)' % ' + '.join('(%sLen > %d)' % (n, v) for v in LINES), ShowWhen='%sOn & %sDone == 1 & %sLen > %d' % (n, n, n, LINES[0]))


# --------------------------------------------------------------------------------------------------- the telegram
def banner():
    head('QUEST DONE / FAILED: a telegram with a rubber stamp')
    g = Group('NtfBanner', 28)
    g.icon('NtfBanner', 0, 200, BNR, 'banner/telegram.dds', 0, '@Paper', Anchor='Top', ShowWhen='NtfBOn & Opt.NtfBanner', FadeIn=0.25, FadeOut=0.7)
    g.text('NtfBTitle', 34, 50, '{NtfBTitle}', TYPE, 26, '@Ink', 4)
    g.text('NtfBName', 34, 86, '{NtfBName}', TYPE, 16, '@Ink', 4, MaxWidth=470, Fit='Wrap')
    note('The stamp comes down a third of a second later: first big and faint, then on the paper.')
    for tex, w in (('ok', 'NtfBKind != 2'), ('fail', 'NtfBKind == 2')):
        n = 'NtfBStamp' + tex.capitalize()
        sx, sy = 505, 14
        g.icon(n, sx, sy, STAMP, 'banner/stamp_%s.dds' % tex, 8, ShowWhen=w + ' & NtfBAge > 0.45')
        g.icon(n + 'Fly', sx - STAMP[0] * 0.2, sy - STAMP[1] * 0.2, (STAMP[0] * 1.4, STAMP[1] * 1.4), 'banner/stamp_%s.dds' % tex, 8, '255,255,255,120',
               ShowWhen=w + ' & NtfBAge > 0.33 & NtfBAge <= 0.45')


# --------------------------------------------------------------------------------------------- the game's own parts
def stock():
    head("THE GAME'S OWN PARTS")
    sec('Stock.Crosshair', Color='@Crt', Alpha=205, Zoom=90, X=-0.25, Y=6.78)
    sec('Stock.Prompt', Float=1, FloatY=110, Font=TYPE, Size=16, Color='@Crt', Shadow=1, X=0.5, Y=102, Hide=1, SepHide=1, PromptAnchor=2)
    sec('Stock.Messages', Font=TYPE, Size=14, Color='@Crt', Shadow=1, Icons=0, X=-37.5, Y=-32.5)
    sec('Stock.Quest', Font=TYPE, Size=16, Color='@Crt', Shadow=1, X=-64, Y=137.49)
    sec('Stock.Subtitles', Font=TYPE, Size=16, Color='240,232,214', Shadow=1, X=0, Y=-78)
    sec('Stock.Hotkeys', Hide=1)
    sec('Stock.Location', Hide=1)
    sec('Stock.HitIndicator', Color='@Danger', Alpha=220)
    note("B42 Inspect's text, out of the way of the ammo box.")
    sec('Foreign.B42Inspect', Path='B42InsText', X=1710, Y=1090, Fixed=1)


def faces(mod):
    for n, t in (('Courier', 'The Courier'), ('Lady', 'The Lady'), ('Ghoul', 'The Ghoul')):
        p = os.path.join(mod, 'config', 'FORESKIN', 'Skins', 'CRT', 'face', n)
        os.makedirs(p, exist_ok=True)
        with open(os.path.join(p, 'face.ini'), 'w', newline='\r\n') as f:
            f.write('; A face for the small tube. Its pictures: textures\\FORESKIN\\Skins\\CRT\\face\\%s\\a_0.dds .. a_31.dds and b_0.dds .. b_31.dds,\n' % n)
            f.write('; 108 x 132, white with the brightness in the alpha (the skin gives them the phosphor colour), and the same frames as\n')
            f.write('; a_sheet.dds / b_sheet.dds with their ini in Config\\FORESKIN\\Sheets (not needed: without a sheet the single ones are used).\n')
            f.write('; Four rows of 8, from healthy (0 - 7) to nearly dead (24 - 31).\n')
            f.write(';   a: ahead, look left, look right, blink, grin, wince, big hit, aim\n')
            f.write(';   b: hit from the left, hit from the right, shout, sick (rads), tired, sneak left, sneak right, pleased\n')
            f.write('[Face]\nName=%s\n' % t)


if __name__ == '__main__':
    mod = sys.argv[1]
    skin()
    p = os.path.join(mod, 'config', 'FORESKIN', 'Skins', 'CRT')
    os.makedirs(p, exist_ok=True)
    txt = '\n'.join(OUT) + '\n'
    assert all(ord(c) < 127 for c in txt)
    with open(os.path.join(p, 'skin.ini'), 'w', newline='\r\n') as f:
        f.write(txt)
    faces(mod)
    print('%d sections, %d lines, %.0f KB' % (sum(ln.startswith('[') for ln in OUT), len(OUT), len(txt) / 1024))
