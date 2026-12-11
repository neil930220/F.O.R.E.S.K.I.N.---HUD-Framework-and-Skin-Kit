"""Writes the first B.O.N.E.R. addon.ini (boner/config/FORESKIN/Addons/BONER/addon.ini).
    python3 make_boner_ini.py [--force]
A scaffold, run once: after that the in-game editor saves drags and key changes into addon.ini itself, so running
this again would throw them away (it refuses when the file exists, unless --force).

Why generated: the figure (a folder option since 2026-12-11: one widget set, the folder name and its figure.ini
filled in by core) comes in two colour modes (ColorMode=Hud /
Custom). A blend colour (A > B > C by VALUE) takes only fixed colours - no option colour - so each coloured widget is
written once per mode and IfSetting= builds only the one the player picked (a restart after changing those two). The
other options (Show, HurtStyle, Shake, HitFlash ...) are read live in the formulas.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'boner', 'config', 'FORESKIN', 'Addons', 'BONER', 'addon.ini')

# FillBox (top, bottom of the drawing as parts of the picture's height) per figure: written into each figure folder's
# figure.ini (main() below); the EFT numbers are also the fallback in addon.ini
FILLBOX = {
    # the owner's Gemini X-ray figure (tools/limb/figure_eft_gemini.jpg, cut by tools/limb/cut_xray.py 2026-12-10)
    'EFT': {'head': '0.014,0.132', 'torso': '0.144,0.475', 'rarm': '0.186,0.538', 'larm': '0.172,0.529',
            'rleg': '0.462,0.961', 'lleg': '0.458,0.986'},
    # the owner's Gemini line-art "Operator" girl (tools/limb/figure_operator_gemini.jpg, cut_outline.py 2026-12-11)
    'Operator': {'head': '0.009,0.172', 'torso': '0.151,0.506', 'rarm': '0.206,0.534', 'larm': '0.207,0.469',
                 'rleg': '0.519,0.979', 'lleg': '0.510,0.991'},
}
NAMES = {'EFT': 'X-ray (grey bones)', 'Operator': 'Operator (line art)'}
PARTS = [('head', 'Head', 0), ('torso', 'Torso', 1), ('larm', 'LArm', 2), ('rarm', 'RArm', 3), ('lleg', 'LLeg', 4),
         ('rleg', 'RLeg', 5)]
# colour words that differ per ColorMode
MODES = {'Hud': {'BASE': 'HUD', 'LINE': 'HUD,190'}, 'Custom': {'BASE': '@BnrBase', 'LINE': '@BnrLine'}}

# the panel shake (every child carries it: a child does not follow its parent's formula X)
SHAKE = 'Opt.BnrShake * HitPulse * (Flicker - 1.5) * 5'
FIG_X, FIG_Y, FIG_W, FIG_H = 0, 0, 100, 200
# the ring: a column right of the figure, a tile per slot with the picture on it and the time bar under it
RING_X, RING_Y, TILE, STEP = 106, 0, 30, 36
FRAME_IN = 3      # BnrFrame=Frame: the icon this much smaller on each side, inside the frame line (1.5 px + a gap)

out = []


def sec(name, keys, comment=None):
    if comment:
        out.append('; ' + comment)
    out.append('[%s]' % name)
    for k, v in keys:
        out.append('%s=%s' % (k, v))
    out.append('')


def per_mode(name, keys, extra_if=None, comment=None):
    """one section per ColorMode; {BASE} / {LINE} in a value become that mode's colour"""
    if not any('{%s}' % w in v for k, v in keys for w in MODES['Hud']):
        ks = list(keys)
        if extra_if:
            ks.append(('IfSetting', extra_if))
        sec(name, ks, comment)
        return
    first = True
    for mode, words in MODES.items():
        ks = []
        for k, v in keys:
            for w, c in words.items():
                v = v.replace('{%s}' % w, c)
            ks.append((k, v))
        cond = 'Options:BnrColorMode=%s' % mode
        if extra_if:
            cond = extra_if + ' & ' + cond
        ks.append(('IfSetting', cond))
        sec(name + ('H' if mode == 'Hud' else 'C'), ks, comment if first else None)
        first = False


def header():
    out.extend([
        '; B.O.N.E.R. - Biometric Overlay: Needs, Effects & Radiation. An addon for F.O.R.E.S.K.I.N. 1.5.0 or later.',
        '; A body health panel: the six parts fill by their condition, the part that is hit flashes and shakes, a part',
        '; that heals refills with a green pulse; beside it a column of the active effects (chems, addiction, poison, Well',
        '; Rested ...), each on a tile with a bar under it that runs down with the time left. Hidden in power armour',
        '; (C.O.N.D.O.M. shows the suit there).',
        '; Only English letters, digits and symbols. A comment must be on its own line.',
        '; Written like a skin.ini (FORESKIN_Skin_Guide.txt, section 15). Sizes and positions are pixels at BaseHeight.',
        '; The options are on the editor\'s Options page. Figure and Colours build other widgets: restart after changing them.',
        '; Custom colours: BnrBase (the figure and the effect column) and BnrLine (the outline) in [Palette] below.',
        '; Made by tools/limb/make_boner_ini.py (once - the editor keeps it from then on). Widgets per figure / colour mode',
        '; are written once each (names end in H / C); only the picked ones are built. A figure is a folder in',
        '; config\\FORESKIN\\Addons\\BONER\\figure\\<Name>\\figure.ini ([FillBox] per part) + textures\\...\\figure\\<Name>\\ (pictures).',
        '',
        '[Addon]', 'Name=B.O.N.E.R.', 'Author=ImBald', 'Version=0.2', 'Api=0.9', 'BaseHeight=1440', '',
        '[Options]',
        'Option1=BnrShow | Show the panel | choice | Always,Hurt,Combat | Hurt',
        'Option2=BnrFigure | Figure | folder | config/FORESKIN/Addons/BONER/figure, figure.ini | EFT',
        'Option3=BnrColorMode | Colours | choice | Hud,Custom | Hud',
        'Option4=BnrHurtStyle | Hurt parts | choice | Shift,Dim | Shift',
        'Option5=BnrShake | Shake on hits | toggle | | 1',
        'Option6=BnrHitFlash | Flash the part that was hit | toggle | | 1',
        'Option7=BnrHealPulse | Green pulse while a part heals | toggle | | 1',
        'Option8=BnrRing | Active effects column | toggle | | 1',
        'Option9=BnrRingMax | Effect slots | slider | 0,8,1 | 6',
        'Option10=BnrNeedTiles | Water, food, sleep and rad tiles | toggle | | 0',
        'Option11=BnrIconColor | Effect icons | choice | Original,Tint | Original',
        'Option12=BnrFrame | Effect icon frame | choice | Off,Frame,Tile | Frame',
        'Option13=BnrFigSize | Figure size (%) | slider | 50,200,10 | 100',
        'Option14=BnrIconSize | Effect icon size (%) | slider | 50,200,10 | 100',
        'Help.BnrFigSize=The body figure in percent (the effect column moves with its edge). Restart after a change.',
        'Help.BnrIconSize=The effect icons, their time lines, the withdrawal badge and the spacing in the column, in percent. Restart after a change.',
        'Help.BnrIconColor=Original: the icons keep their own colours (and frame). Tint: white icons take the HUD colour, red when harmful. Restart after a change.',
        'Help.BnrFrame=Frame: a thin rounded line round each icon in the HUD colour (the icon a little smaller inside it). Tile: a dark rounded tile with a light frame behind each icon (for white icons). Off: the icon alone. Restart after a change.',
        'Help.BnrNeedTiles=Four tiles at the top of the column (water, food and sleep in hardcore, rad sickness with rads): red from the first stage, the line under each = what is left of this stage. The game\'s stage effects then leave the column.',
        'Help.BnrShow=Always. Hurt = while a part or HP is below full; Combat = in combat. Any hit shows it for a few seconds.',
        'Help.BnrFigure=EFT = the X-ray, Operator = the line-art girl. A new figure: a folder <Name> in Config\\FORESKIN\\Addons\\BONER\\figure with figure.ini (see EFT) and the same folder in textures\\FORESKIN\\Addons\\BONER\\figure with limb_head/torso/larm/rarm/lleg/rleg/line.dds. Restart after a change.',
        'Help.BnrColorMode=Hud follows the game\'s HUD colour; Custom uses BnrBase and BnrLine in addon.ini [Palette]. Restart after a change.',
        'Help.BnrHurtStyle=Shift: a hurt part turns amber, then red. Dim: it keeps its colour and only its fill drops (red when crippled).',
        '',
        '[Palette]',
        'Danger=225,60,55', 'Amber=205,160,30', 'BnrBase=208,214,220', 'BnrLine=208,214,220,190', 'BnrHeal=90,235,120,220',
        '',
    ])


def panel():
    show = ('Opt.BnrShow == 0 | LimbHitAge < 5 | HPRecent < 5 | (Opt.BnrShow == 1 & (LimbMin < 0.999 | HPRatio < 0.999))'
            ' | (Opt.BnrShow == 2 & StInCombat)')
    sec('BnrPanel', [('Widget', 'Rect'), ('Anchor', 'Left'), ('Pivot', 'Left'), ('X', '15 + ' + SHAKE), ('Y', '-530'),
                     ('Depth', '2'), ('Size', '%dx%d' % (RING_X + TILE, FIG_H)), ('Fill', '0,0,0,0'),
                     ('ShowWhen', show), ('HideOn', 'PowerArmor'), ('FadeIn', '0.25'), ('FadeOut', '0.8')],
        'the panel: an empty box that holds everything (hides, fades and shows by Show=); the figure shakes with HitPulse')


FIG_DIR = 'textures/FORESKIN/Addons/BONER/figure'


def figure():
    """one set of widgets for every figure: the picked folder's pictures ([Opt.BnrFigure]) and FillBox from its
    figure.ini ([Ini:...], the EFT numbers when it cannot be read) - core IniSub.gek fills them in when they are built"""
    ini = 'FORESKIN/Addons/BONER/figure/[Opt.BnrFigure]/figure'   # Data\Config\... (GetINIString reads only there)
    for i, (part, chan, idx) in enumerate(PARTS):
        ch = 'Limb' + chan
        jolt = 'Opt.BnrShake * LimbHit%d * (Flicker - 1.5) * 4' % idx
        value = '%s + (Opt.BnrHurtStyle == 1) * ((%s >= 0.01) - %s)' % (ch, ch, ch)
        per_mode('Bnr%s' % chan, [
            ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'),
            ('X', '%d + %s + %s' % (FIG_X, SHAKE, jolt)), ('Y', str(FIG_Y)), ('Depth', '4'),
            ('Size', '%dx%d' % (FIG_W, FIG_H)), ('Texture', 'figure/[Opt.BnrFigure]/limb_%s.dds' % part),
            ('Fill', '%s + Blink * (%s < 0.01)' % (ch, ch)),
            ('FillBox', '[Ini:%s:FillBox:%s|%s]' % (ini, part, FILLBOX['EFT'][part])), ('FillDim', '30'),
            ('Color', '@Danger > @Amber > {BASE} by ' + value), ('Scale', 'Opt.BnrFigSize')],
            comment=('the figure (Figure= picks a folder in %s: limb_<part>.dds + figure.ini): each part fills by '
                     'its condition, amber then red as it drops (Dim: red only when crippled), blinks when crippled, '
                     'jolts when hit' % FIG_DIR) if i == 0 else None)
    for i, (part, chan, idx) in enumerate(PARTS):
        sec('BnrFx%s' % chan, [
            ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'),
            ('X', '%d + %s + %s' % (FIG_X, SHAKE, 'Opt.BnrShake * LimbHit%d * (Flicker - 1.5) * 4' % idx)),
            ('Y', str(FIG_Y)), ('Depth', '5'),
            ('Size', '%dx%d' % (FIG_W, FIG_H)), ('Texture', 'figure/[Opt.BnrFigure]/limb_%s.dds' % part),
            ('Color', '@BnrHeal > 255,255,255,0 > 255,255,255,235 by 0.5 + Opt.BnrHitFlash * LimbHit%d * 0.5 - '
                      'Opt.BnrHealPulse * LimbHeal%d * 0.5' % (idx, idx)),
            ('Preview', '0'), ('Scale', 'Opt.BnrFigSize')],
            'the flash over each part: white when it is hit (LimbHit), green while it heals (LimbHeal), see-through '
            'otherwise' if i == 0 else None)
    per_mode('BnrLine', [
        ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (FIG_X, SHAKE)),
        ('Y', str(FIG_Y)), ('Depth', '6'), ('Size', '%dx%d' % (FIG_W, FIG_H)),
        ('Texture', 'figure/[Opt.BnrFigure]/limb_line.dds'), ('Color', '{LINE}'),
        ('Scale', 'Opt.BnrFigSize')], comment='the outline (keeps its colour - owner 2026-12-11: not red when a part is crippled)')


# tiles from FORESKIN channels at the top of the column, before the game's effects; each moves the ones below it down a
# step while it shows. (name, picture, shown when, bar value or None, colour, what)
NEED = 'Opt.BnrNeedTiles & Opt.BnrRing & '


def left_bar(ch):
    # what is left of the current stage: a stage is 20 of ..Left (200 of the need)
    return '(%sLeft - floor((%sLeft - 0.001) / 20) * 20) / 20' % (ch, ch)


TOP = [('Water', 'game:FORESKIN/Effects/thirst.dds', NEED + 'HcIsActive', left_bar('HcWater'),
        '@Danger if HcWater >= 200 else {BASE}', 'water'),
       ('Food', 'game:FORESKIN/Effects/hunger.dds', NEED + 'HcIsActive', left_bar('HcFood'), '@Danger if HcFood >= 200 else {BASE}', 'food'),
       ('Sleep', 'game:FORESKIN/Effects/sleepy.dds', NEED + 'HcIsActive', left_bar('HcSleep'),
        '@Danger if HcSleep >= 200 else {BASE}', 'sleep'),
       ('RadSick', 'game:FORESKIN/Effects/radsick.dds', NEED + 'RadValue > 0', '1 - (RadValue / 200 - floor(RadValue / 200))',
        '@Danger if RadValue >= 200 else {BASE}', 'rad sickness'),
       ('Rad', 'game:FORESKIN/Effects/radin.dds', 'Opt.BnrRing & RadRate > 0.05', None, '@Danger', 'taking rads now'),
       ('Load', 'game:FORESKIN/Effects/overweight.dds', 'Opt.BnrRing & LoadRatio > 1', None, '@Danger', 'over-encumbered')]


def shift(tiles):
    # the step the tiles above take, the same conditions counted together: '(A) * 108 + (B) * 36 + '
    n = {}
    for t in tiles:
        n[t[2]] = n.get(t[2], 0) + 1
    return ''.join('(%s) * %d + ' % (c, k * STEP) for c, k in n.items())


SYN_SHIFT = shift(TOP)[:-3]


def glyph(name, keys, tint, extra=None, comment=None):
    """the picture on a slot: BnrIconColor=Original - full tile size, untinted (the icons have their own colours and
    frame); Tint - smaller, on the tile, tinted (white icons)"""
    x, above, base, place = keys
    common = [('Widget', 'Icon'), ('Parent', 'BnrCol'), ('Anchor', 'TopLeft'), ('Scale', 'Opt.BnrIconSize')]
    for style in ('Off', 'Frame', 'Tile'):
        d = FRAME_IN if style == 'Frame' else 0
        cond = 'Options:BnrIconColor=Original & Options:BnrFrame=%s' % style
        sec(name + 'O' + ('F' if d else style[0]), common + [('X', '%d + %s' % (x + d, SHAKE)), ('Y', above + str(base + d)),
                                  ('Depth', '5'), ('Size', '%dx%d' % (TILE - 2 * d, TILE - 2 * d))] + place +
            [('Color', '255,255,255')] + extra + [('IfSetting', cond)], comment if style == 'Off' else None)
    per_mode(name, common + [('X', '%d + %s' % (x + 5, SHAKE)), ('Y', above + str(base + 5)), ('Depth', '5'),
                             ('Size', '%dx%d' % (TILE - 10, TILE - 10))] + place + [('Color', tint)] + extra,
             extra_if='Options:BnrIconColor=Tint')


def frame(name, x, y, show):
    """BnrFrame=Frame: a thin rounded line (frame.dds, make_boner_tile.py) on the slot's edge in the HUD colour (not red
    for a harmful effect: the red line under it says that); the icon sits FRAME_IN smaller inside it (glyph)"""
    per_mode(name, [('Widget', 'Icon'), ('Parent', 'BnrCol'), ('Anchor', 'TopLeft'), ('Scale', 'Opt.BnrIconSize'),
                    ('X', '%d + %s' % (x, SHAKE)), ('Y', y), ('Depth', '6'), ('Size', '%dx%d' % (TILE, TILE)),
                    ('Texture', 'frame.dds'), ('Color', '{BASE}'), ('ShowWhen', show)], extra_if='Options:BnrFrame=Frame')


def ring():
    sec('BnrCol', [('Widget', 'Rect'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', str(RING_X)),
                   ('Y', str(RING_Y)), ('Depth', '3'), ('Size', '%dx%d' % (TILE, FIG_H)), ('Fill', '0,0,0,0'),
                   ('Scale', 'Opt.BnrFigSize')],
        'the effect column: an empty box right of the figure, its place grows with the figure (Scale=); the tiles in it '
        'take the icon size')
    for k, (name, tex, show, bar, col, what) in enumerate(TOP):
        above = shift(TOP[:k])
        comment = None
        if k == 0:
            comment = ('first in the column, tiles from FORESKIN channels: water, food, sleep and rad sickness (option '
                       'BnrNeedTiles, off by default - red from the first stage, the line = what is left of this stage; '
                       'the game\'s stage effects then leave the column), then taking rads now and over-encumbered (a '
                       'full red line). Pictures: textures/FORESKIN/Effects, like the effects')
        per_mode('BnrTopTile%s' % name, [
            ('Widget', 'Icon'), ('Parent', 'BnrCol'), ('Anchor', 'TopLeft'), ('Scale', 'Opt.BnrIconSize'), ('X', '%d + %s' % (0, SHAKE)),
            ('Y', above + str(RING_Y)), ('Depth', '4'), ('Size', '%dx%d' % (TILE, TILE)), ('Texture', 'tile.dds'),
            ('Color', col), ('ShowWhen', show)], extra_if='Options:BnrFrame=Tile', comment=comment)
        frame('BnrTopFrame%s' % name, 0, above + str(RING_Y), show)
        glyph('BnrTop%s' % name, (0, above, RING_Y, [('Texture', tex)]), col,
              extra=[('ShowWhen', show)])
        per_mode('BnrTopB%s' % name, [
            ('Widget', 'Bar'), ('Parent', 'BnrCol'), ('Anchor', 'TopLeft'), ('Scale', 'Opt.BnrIconSize'), ('X', '%d + %s' % (1, SHAKE)),
            ('Y', above + str(RING_Y + TILE)), ('Depth', '4'), ('Size', '%dx3' % (TILE - 2)), ('Value', bar or '1'),
            ('Fill', col), ('EmptyColor', '0,0,0,140'), ('ShowWhen', show)])
    for i in range(8):
        x, y = 0, RING_Y + i * STEP
        # a need / rad stage effect (Kind 3) leaves the column while the fixed tiles show it (core lists those last)
        show = 'Fx%dOn & Opt.BnrRing & Opt.BnrRingMax > %d & !(Opt.BnrNeedTiles & Fx%dKind == 3)' % (i, i, i)
        per_mode('BnrFxTile%d' % i, [
            ('Widget', 'Icon'), ('Parent', 'BnrCol'), ('Anchor', 'TopLeft'), ('Scale', 'Opt.BnrIconSize'), ('X', '%d + %s' % (x, SHAKE)),
            ('Y', '%s + %d' % (SYN_SHIFT, y)), ('Depth', '4'), ('Size', '%dx%d' % (TILE, TILE)), ('Texture', 'tile.dds'),
            ('Color', '@Danger if Fx%dKind > 0 else {BASE}' % i), ('ShowWhen', show)], extra_if='Options:BnrFrame=Tile',
            comment=('active effects: a column of 8 slots (core Fx channels - harmful and withdrawal first, then by time '
                     'left; hardcore need stages and rad sickness are effects too). Each: the picture (on a tile with '
                     'BnrFrame=Tile, in a thin frame with BnrFrame=Frame), and under it a line - it runs down with the time left; red and full for a harmful '
                     'effect without a time, none for a helpful one')
            if i == 0 else None)
        frame('BnrFxFrame%d' % i, x, '%s + %d' % (SYN_SHIFT, y), show)
        glyph('BnrFx%d' % i, (x, SYN_SHIFT + ' + ', y, [('Source', 'Fx%dIcon' % i)]),
              '@Danger if Fx%dKind > 0 else {BASE}' % i, extra=[('ShowWhen', show)])
        # withdrawal (Kind 2): the chem's own picture plus the red corner badge, top right (own colours, untinted)
        sec('BnrFxW%d' % i, [
            ('Widget', 'Icon'), ('Parent', 'BnrCol'), ('Anchor', 'TopLeft'), ('Scale', 'Opt.BnrIconSize'), ('X', '%d + %s' % (x + TILE - 12, SHAKE)),
            ('Y', '%s + %d' % (SYN_SHIFT, y - 2)), ('Depth', '6'), ('Size', '14x14'),
            ('Texture', 'game:FORESKIN/Effects/withdrawal.dds'), ('Color', '255,255,255'),
            ('ShowWhen', show + ' & Fx%dKind == 2' % i)])
        per_mode('BnrFxB%d' % i, [
            ('Widget', 'Bar'), ('Parent', 'BnrCol'), ('Anchor', 'TopLeft'), ('Scale', 'Opt.BnrIconSize'), ('X', '%d + %s' % (x + 1, SHAKE)),
            ('Y', '%s + %d' % (SYN_SHIFT, y + TILE)), ('Depth', '4'), ('Size', '%dx3' % (TILE - 2)),
            ('Value', 'Fx%dRatio' % i), ('Fill', '@Danger if Fx%dKind > 0 else {BASE}' % i), ('EmptyColor', '0,0,0,140'),
            ('ShowWhen', show + ' & (Fx%dTimed | Fx%dKind > 0)' % (i, i))])


def main():
    if os.path.exists(OUT) and '--force' not in sys.argv:
        sys.exit('%s exists - the editor may have changed it; --force to write it again' % OUT)
    header(); panel(); figure(); ring()
    for fig, box in FILLBOX.items():
        d = os.path.join(ROOT, 'boner', 'config', 'FORESKIN', 'Addons', 'BONER', 'figure', fig)
        os.makedirs(d, exist_ok=True)
        if os.path.exists(os.path.join(d, 'figure.ini')):
            continue          # cut_outline.py --install writes a new figure's own (from the drawing)
        with open(os.path.join(d, 'figure.ini'), 'w', newline='\r\n') as f:
            f.write('; B.O.N.E.R. figure: its pictures are limb_<part>.dds (and limb_line.dds) in the folder of the same name in\n'
                    '; textures\\FORESKIN\\Addons\\BONER\\figure (256 x 512 is fine).\n'
                    '; FillBox = top,bottom of each part\'s drawing as parts of the picture\'s height (where the fill rises).\n'
                    '[Figure]\nName=%s\n\n[FillBox]\n' % NAMES[fig])
            for part, _, _ in PARTS:
                f.write('%s=%s\n' % (part, box[part]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        f.write('\n'.join(out).rstrip() + '\n')
    n = sum(1 for l in out if l.startswith('['))
    print('%s: %d sections' % (OUT, n))


if __name__ == '__main__':
    main()
