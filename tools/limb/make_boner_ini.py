"""Writes the first B.O.N.E.R. addon.ini (boner/config/FORESKIN/Addons/BONER/addon.ini).
    python3 make_boner_ini.py [--force]
A scaffold, run once: after that the in-game editor saves drags and key changes into addon.ini itself, so running
this again would throw them away (it refuses when the file exists, unless --force).

Why generated: the figure comes in three skins (Figure=EFT / VaultBoy / Anatomy) and two colour modes (ColorMode=Hud /
Custom). A blend colour (A > B > C by VALUE) takes only fixed colours - no option colour - so each coloured widget is
written once per mode and IfSetting= builds only the one the player picked (a restart after changing those two). The
other options (Show, HurtStyle, Shake, HitFlash ...) are read live in the formulas.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'boner', 'config', 'FORESKIN', 'Addons', 'BONER', 'addon.ini')

FIGURES = ['EFT', 'VaultBoy', 'Anatomy']
# FillBox (top, bottom of the drawing as parts of the picture's height) per figure; the placeholder blocks for now
# (tools/limb/make_boner_placeholder.py prints them) - set them again when the real pictures are cut
FILLBOX = {f: {'head': '0.020,0.145', 'torso': '0.160,0.434', 'larm': '0.164,0.516', 'rarm': '0.164,0.516',
               'lleg': '0.445,0.969', 'rleg': '0.445,0.969'} for f in FIGURES}
# EFT = the owner's Gemini X-ray figure (tools/limb/figure_eft_gemini.jpg, cut by tools/limb/cut_xray.py 2026-12-10)
FILLBOX['EFT'] = {'head': '0.014,0.132', 'torso': '0.144,0.475', 'rarm': '0.186,0.538', 'larm': '0.172,0.529',
                  'rleg': '0.462,0.961', 'lleg': '0.458,0.986'}
PARTS = [('head', 'Head', 0), ('torso', 'Torso', 1), ('larm', 'LArm', 2), ('rarm', 'RArm', 3), ('lleg', 'LLeg', 4),
         ('rleg', 'RLeg', 5)]
# colour words that differ per ColorMode
MODES = {'Hud': {'BASE': 'HUD', 'LINE': 'HUD,190'}, 'Custom': {'BASE': '@BnrBase', 'LINE': '@BnrLine'}}

# the panel shake (every child carries it: a child does not follow its parent's formula X)
SHAKE = 'Opt.BnrShake * HitPulse * (Flicker - 1.5) * 5'
FIG_X, FIG_Y, FIG_W, FIG_H = 18, 14, 150, 300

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
        '; that heals refills with a green pulse, the panel border flashes on a hit; a status ring of the active effects',
        '; (chems with the time left, addiction, poison, Well Rested ...), the hardcore needs with the time to the next',
        '; stage, rad sickness, over-encumbered and AP lost. Hidden in power armour (C.O.N.D.O.M. shows the suit there).',
        '; Only English letters, digits and symbols. A comment must be on its own line.',
        '; Written like a skin.ini (FORESKIN_Skin_Guide.txt, section 15). Sizes and positions are pixels at BaseHeight.',
        '; The options are on the editor\'s Options page. Figure and Colours build other widgets: restart after changing them.',
        '; Custom colours: BnrBase (the figure, texts, ring) and BnrLine (the outline and the frame) in [Palette] below.',
        '; Made by tools/limb/make_boner_ini.py (once - the editor keeps it from then on). Widgets per figure / colour mode',
        '; are written once each (names end in EFT / VaultBoy / Anatomy and H / C); only the picked ones are built.',
        '',
        '[Addon]', 'Name=B.O.N.E.R.', 'Author=ImBald', 'Version=0.1', 'Api=0.9', 'BaseHeight=1440', '',
        '[Options]',
        'Option1=BnrShow | Show the panel | choice | Always,Hurt,Combat | Hurt',
        'Option2=BnrFigure | Figure | choice | EFT,VaultBoy,Anatomy | EFT',
        'Option3=BnrColorMode | Colours | choice | Hud,Custom | Hud',
        'Option4=BnrHurtStyle | Hurt parts | choice | Shift,Dim | Shift',
        'Option5=BnrShake | Shake on hits | toggle | | 1',
        'Option6=BnrHitFlash | Flash the part that was hit | toggle | | 1',
        'Option7=BnrHealPulse | Green pulse while a part heals | toggle | | 1',
        'Option8=BnrFrame | Panel frame (flashes on hits) | toggle | | 1',
        'Option9=BnrPlate | Dark plate behind the panel | toggle | | 1',
        'Option10=BnrRing | Status ring (active effects) | toggle | | 1',
        'Option11=BnrRingMax | Ring slots | slider | 0,8,1 | 8',
        'Option12=BnrNeeds | Needs, rads, load and AP row | toggle | | 1',
        'Help.BnrShow=Always. Hurt = while a part or HP is below full; Combat = in combat. Any hit shows it for a few seconds.',
        'Help.BnrFigure=EFT is the X-ray figure (grey bones). VaultBoy and Anatomy are placeholders for now. The figure\'s pictures (textures\\FORESKIN\\Addons\\BONER\\figure\\<name>\\). Restart after a change.',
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
    sec('BnrPanel', [('Widget', 'Rect'), ('Anchor', 'Left'), ('Pivot', 'Left'), ('X', '40 + ' + SHAKE), ('Y', '140'),
                     ('Depth', '2'), ('Size', '420x400'), ('Fill', '0,0,0,90 if Opt.BnrPlate else 0,0,0,0'),
                     ('ShowWhen', show), ('HideOn', 'PowerArmor'), ('FadeIn', '0.25'), ('FadeOut', '0.8')],
        'the panel: a plate that holds everything (hides, fades and shows by Show=); it shakes with HitPulse')
    lines = [('Top', 0, 0, '420x2'), ('Bottom', 0, 398, '420x2'), ('Left', 0, 0, '2x400'), ('Right', 418, 0, '2x400')]
    first = True
    for n, x, y, size in lines:
        per_mode('BnrFrame' + n, [('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'),
                                  ('X', '%d + %s' % (x, SHAKE)), ('Y', str(y)), ('Depth', '3'), ('Size', size),
                                  ('Texture', 'lib:white'), ('Color', '{LINE} > @Danger by HitPulse'),
                                  ('ShowWhen', 'Opt.BnrFrame')],
                 comment='the frame: four lines that flash red with HitPulse (item 17)' if first else None)
        first = False


def figure():
    for fig in FIGURES:
        cond = 'Options:BnrFigure=%s' % fig
        for i, (part, chan, idx) in enumerate(PARTS):
            ch = 'Limb' + chan
            jolt = 'Opt.BnrShake * LimbHit%d * (Flicker - 1.5) * 4' % idx
            value = '%s + (Opt.BnrHurtStyle == 1) * ((%s >= 0.01) - %s)' % (ch, ch, ch)
            per_mode('Bnr%s%s' % (chan, fig), [
                ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'),
                ('X', '%d + %s + %s' % (FIG_X, SHAKE, jolt)), ('Y', str(FIG_Y)), ('Depth', '4'),
                ('Size', '%dx%d' % (FIG_W, FIG_H)), ('Texture', 'figure/%s/limb_%s.dds' % (fig, part)),
                ('Fill', '%s + Blink * (%s < 0.01)' % (ch, ch)), ('FillBox', FILLBOX[fig][part]), ('FillDim', '30'),
                ('Color', '@Danger > @Amber > {BASE} by ' + value)], extra_if=cond,
                comment=('figure %s: each part fills by its condition, amber then red as it drops (Dim: red only when '
                         'crippled), blinks when crippled, jolts when hit' % fig) if i == 0 else None)
        for i, (part, chan, idx) in enumerate(PARTS):
            jolt = 'Opt.BnrShake * LimbHit%d * (Flicker - 1.5) * 4' % idx
            sec('BnrFx%s%s' % (chan, fig), [
                ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'),
                ('X', '%d + %s + %s' % (FIG_X, SHAKE, jolt)), ('Y', str(FIG_Y)), ('Depth', '5'),
                ('Size', '%dx%d' % (FIG_W, FIG_H)), ('Texture', 'figure/%s/limb_%s.dds' % (fig, part)),
                ('Color', '@BnrHeal > 255,255,255,0 > 255,255,255,235 by 0.5 + Opt.BnrHitFlash * LimbHit%d * 0.5 - '
                          'Opt.BnrHealPulse * LimbHeal%d * 0.5' % (idx, idx)),
                ('Preview', '0'), ('IfSetting', cond)],
                ('figure %s, the flash over each part: white when it is hit (LimbHit), green while it heals (LimbHeal), '
                 'see-through otherwise' % fig) if i == 0 else None)
        per_mode('BnrLine%s' % fig, [
            ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (FIG_X, SHAKE)),
            ('Y', str(FIG_Y)), ('Depth', '6'), ('Size', '%dx%d' % (FIG_W, FIG_H)),
            ('Texture', 'figure/%s/limb_line.dds' % fig), ('Color', '@Danger > {LINE} by min(1, LimbMin * 100)')],
            extra_if=cond, comment='figure %s, the outline (red when a part is crippled)' % fig)


def ring():
    for i in range(8):
        col, row = i % 2, i // 2
        x, y = 190 + col * 112, 18 + row * 66
        show = 'Fx%dOn & Opt.BnrRing & Opt.BnrRingMax > %d' % (i, i)
        per_mode('BnrFx%d' % i, [
            ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (x, SHAKE)),
            ('Y', str(y)), ('Depth', '4'), ('Size', '42x42'), ('Source', 'Fx%dIcon' % i),
            ('Color', '@Danger if Fx%dKind > 0 else {BASE}' % i), ('ShowWhen', show)],
            comment=('status ring: 8 slots of the active effects (core Fx channels - harmful and withdrawal first, then '
                     'by time left), the time left and a bar that runs down') if i == 0 else None)
        per_mode('BnrFxT%d' % i, [
            ('Widget', 'Text'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (x + 48, SHAKE)),
            ('Y', str(y + 10)), ('Depth', '4'), ('Text', '{Fx%dTime}' % i), ('Font', '1'), ('Size', '18'),
            ('Align', 'Left'), ('Color', '@Danger if Fx%dKind > 0 else {BASE}' % i), ('Shadow', '1'),
            ('ShowWhen', show + ' & Fx%dTimed' % i)])
        per_mode('BnrFxB%d' % i, [
            ('Widget', 'Bar'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (x, SHAKE)),
            ('Y', str(y + 46)), ('Depth', '4'), ('Size', '42x4'), ('Value', 'Fx%dRatio' % i),
            ('Fill', '@Danger if Fx%dKind > 0 else {BASE}' % i), ('EmptyColor', '0,0,0,120'),
            ('ShowWhen', show + ' & Fx%dTimed' % i)])


def needs():
    y = 330
    items = [('Water', 'water', 'HcWater', 190), ('Food', 'food', 'HcFood', 250), ('Sleep', 'sleep', 'HcSleep', 310)]
    first = True
    for name, ico, ch, x in items:
        show = 'Opt.BnrNeeds & HcIsActive'
        stage = 'floor(%s / 200)' % ch
        per_mode('BnrNeed%s' % name, [
            ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (x, SHAKE)),
            ('Y', str(y)), ('Depth', '4'), ('Size', '28x28'), ('Texture', 'ico_%s.dds' % ico),
            ('Color', '@Danger if %s >= 3 else {BASE}' % stage), ('ShowWhen', show)],
            comment=('hardcore needs (item 10): the stage (a pip per 200) and the game hours to the next stage at the '
                     'current rate (HcWaterNext ...)') if first else None)
        first = False
        per_mode('BnrNeedP%s' % name, [
            ('Widget', 'Pips'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (x - 2, SHAKE)),
            ('Y', str(y + 32)), ('Depth', '4'), ('Value', '%s / 5' % stage), ('Count', '5'), ('PipSize', '5x4'),
            ('Gap', '2'), ('Color', '@Danger if %s >= 3 else {BASE}' % stage), ('ShowWhen', show)])
        per_mode('BnrNeedT%s' % name, [
            ('Widget', 'Text'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (x + 14, SHAKE)),
            ('Y', str(y + 40)), ('Depth', '4'), ('Text', '{%sNext:1}h' % ch), ('Font', '1'), ('Size', '14'),
            ('Align', 'Center'), ('Color', '{BASE}'), ('Shadow', '1'), ('ShowWhen', show + ' & %sNext < 999' % ch)])
    # rad sickness (item 9)
    show = 'Opt.BnrNeeds & RadStageId > 0'
    per_mode('BnrRad', [
        ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (18, SHAKE)),
        ('Y', str(y + 4)), ('Depth', '4'), ('Size', '28x28'), ('Texture', 'ico_rad.dds'),
        ('Color', '@Danger if RadStageId >= 3 else @Amber'), ('ShowWhen', show)],
        comment='rad sickness (item 9): the stage (RadStageId, a pip per 200 rads) and the rads')
    per_mode('BnrRadP', [
        ('Widget', 'Pips'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (50, SHAKE)),
        ('Y', str(y + 6)), ('Depth', '4'), ('Value', 'RadStageId / 5'), ('Count', '5'), ('PipSize', '10x8'),
        ('Gap', '3'), ('Color', '@Danger if RadStageId >= 3 else @Amber'), ('ShowWhen', show)])
    per_mode('BnrRadT', [
        ('Widget', 'Text'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (50, SHAKE)),
        ('Y', str(y + 18)), ('Depth', '4'), ('Text', '{RadValue} RAD'), ('Font', '1'), ('Size', '14'),
        ('Align', 'Left'), ('Color', '{BASE}'), ('Shadow', '1'), ('ShowWhen', show)])
    # over-encumbered and AP lost (item 11)
    per_mode('BnrLoad', [
        ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (18, SHAKE)),
        ('Y', str(y + 40)), ('Depth', '4'), ('Size', '24x24'), ('Texture', 'ico_weight.dds'), ('Color', '@Danger'),
        ('ShowWhen', 'Opt.BnrNeeds & LoadRatio > 1')],
        comment='over-encumbered and the AP lost to the needs (item 11)')
    per_mode('BnrLoadT', [
        ('Widget', 'Text'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (46, SHAKE)),
        ('Y', str(y + 44)), ('Depth', '4'), ('Text', '{LoadCur} / {LoadMax}'), ('Font', '1'), ('Size', '14'),
        ('Align', 'Left'), ('Color', '@Danger'), ('Shadow', '1'), ('ShowWhen', 'Opt.BnrNeeds & LoadRatio > 1')])
    per_mode('BnrAp', [
        ('Widget', 'Icon'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (370, SHAKE)),
        ('Y', str(y)), ('Depth', '4'), ('Size', '28x28'), ('Texture', 'ico_ap.dds'), ('Color', '@Amber'),
        ('ShowWhen', 'Opt.BnrNeeds & APLossRatio > 0')])
    per_mode('BnrApB', [
        ('Widget', 'Bar'), ('Parent', 'BnrPanel'), ('Anchor', 'TopLeft'), ('X', '%d + %s' % (366, SHAKE)),
        ('Y', str(y + 34)), ('Depth', '4'), ('Size', '36x5'), ('Value', 'APLossRatio'), ('Fill', '@Amber'),
        ('EmptyColor', '0,0,0,120'), ('ShowWhen', 'Opt.BnrNeeds & APLossRatio > 0')])


def main():
    if os.path.exists(OUT) and '--force' not in sys.argv:
        sys.exit('%s exists - the editor may have changed it; --force to write it again' % OUT)
    header(); panel(); figure(); ring(); needs()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        f.write('\n'.join(out).rstrip() + '\n')
    n = sum(1 for l in out if l.startswith('['))
    print('%s: %d sections' % (OUT, n))


if __name__ == '__main__':
    main()
