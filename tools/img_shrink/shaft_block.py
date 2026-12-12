#!/usr/bin/env python3
"""Prints the S.H.A.F.T. 2.0 widget block (one set of layers for every figure folder) for the addon or the EFT skin.
  python3 tools/img_shrink/shaft_block.py addon|eft
Kept as a tool so the addon and the EFT skin stay the same; the output was pasted into their ini files."""
import sys

def block(kind):
    if kind == 'addon':
        root, pre, x, y = 'Shaft', 'Shaft', 34, -135
        ini = 'FORESKIN/Addons/SHAFT/figure/[Opt.ShaftFigure]/figure'
        tex = 'figure/[Opt.ShaftFigure]/'
    else:
        root, pre, x, y = 'Posture', 'Posture', 35, -140
        ini = 'FORESKIN/Skins/EFT/shaft/figure/[Opt.ShaftFigure]/figure'
        tex = 'shaft/figure/[Opt.ShaftFigure]/'
    F = lambda key, d: '[Ini:%s:Figure:%s|%s]' % (ini, key, d)
    out = []
    out.append(f"""; The figure (S.H.A.F.T. 2.0): standing / crouching / prone (prone needs Enhanced Movement), animated between them.
; Options: Figure = a figure folder ({'Config\\FORESKIN\\Addons\\SHAFT\\figure' if kind == 'addon' else 'Config\\FORESKIN\\Skins\\EFT\\shaft\\figure'}: its figure.ini says its size, frames and
; layers - see the README), when it shows, colours, faint armour / helmet when not worn, size. Layers on top of each
; other, all flip-books of the same frames: the dark see-through back, a faint tone (Operator), the drawing, and the
; body armour and helmet coloured by their condition (red broken, amber worn, bone good; hidden when not worn, or faint
; with the Off layers). Only the picked figure is built, so only its pictures load.
[{root}]
Widget=Rect
Anchor=BottomLeft
Pivot=BottomLeft
X={x}
Y={y}
Depth=1
Size=270x152
Fill=0,0,0,0
ShowWhen=Opt.ShaftShow == 0 | (Opt.ShaftShow == 1 & StInCombat) | (Opt.ShaftShow == 2 & WpnIsOut)
FadeIn=0.25
FadeOut=0.8
Enabled=1
""")
    common = (f"Widget=Icon\nParent={root}\nAnchor=BottomLeft\nPivot=BottomLeft\nX=0\nY=0\n"
              f"Size={F('Size','270x152')}\nFrames={F('Frames','24')}\n"
              f"Frame=min(PostureAnim,1) * {F('Crouch','10')} + max(PostureAnim - 1,0) * {F('Down','13')}\n"
              f"Scale=Opt.ShaftSize\n")
    def w(name, depth, texture, color, show=None, ifs=None):
        s = f"[{pre}{name}]\n{common}Depth={depth}\nTexture={tex}{texture}\nColor={color}\n"
        if show: s += f"ShowWhen={show}\n"
        s += "Enabled=1\n"
        if ifs: s += f"IfSetting={ifs}\n"
        out.append(s)
    w('Back', 1, F('Back', 'body') + '_#.dds', '0,0,0,140')
    w('Tone', 2, 'tone_#.dds', '208,214,220,56', ifs=F('Tone', '0') + '=1')
    w('Line', 3, F('Line', 'line') + '_#.dds', '@Bone', ifs='Options:ShaftColors=Skin')
    w('LineH', 3, F('Line', 'line') + '_#.dds', 'HUD', ifs='Options:ShaftColors=Hud')
    w('Armor', 4, 'armor_#.dds', '@Danger > @Amber > @Bone by ArmorCndRatio', 'ArmorHasCnd', 'Options:ShaftColors=Skin')
    w('ArmorH', 4, 'armor_#.dds', '@Danger > @Amber > HUD by ArmorCndRatio', 'ArmorHasCnd', 'Options:ShaftColors=Hud')
    w('ArmorOff', 4, 'armor_#.dds', '@Bone,90', '!ArmorHasCnd', 'Options:ShaftOff=1 & ' + F('Off', '0') + '=1')
    w('Helmet', 5, 'helmet_#.dds', '@Danger > @Amber > @Bone by HelmetCndRatio', 'HelmetHasCnd', 'Options:ShaftColors=Skin')
    w('HelmetH', 5, 'helmet_#.dds', '@Danger > @Amber > HUD by HelmetCndRatio', 'HelmetHasCnd', 'Options:ShaftColors=Hud')
    w('HelmetOff', 5, 'helmet_#.dds', '@Bone,90', '!HelmetHasCnd', 'Options:ShaftOff=1 & ' + F('Off', '0') + '=1')
    return '\n'.join(out)

def options(kind, first=1):
    folder = ('config/FORESKIN/Addons/SHAFT/figure' if kind == 'addon' else 'config/FORESKIN/Skins/EFT/shaft/figure')
    where = folder.replace('config/', 'Config\\').replace('/', '\\')
    o = [
        ('ShaftFigure', 'Figure', 'folder', f'{folder}, figure.ini', 'SHAFT',
         f'SHAFT = the soldier, Operator = the anime-style operator, VaultBoy = Vault Boy; the ...Clear ones are drawn in the clear style (the drawing on a soft shadow). A new figure: a folder in {where} with a figure.ini (see SHAFT) and the same folder in the textures with its pictures. (restart)'),
        ('ShaftShow', 'Show the figure', 'choice', 'Always,Combat,Weapon', 'Always',
         'Always. Combat = only in combat. Weapon = only while your weapon is out. Changes live.'),
        ('ShaftColors', 'Colours', 'choice', 'Skin,Hud', 'Skin',
         "Skin: the drawing in the skin's Bone colour. Hud: it follows the game's HUD colour. (restart)"),
        ('ShaftOff', 'Faint armour and helmet when not worn', 'toggle', '', '1',
         'For the figures that have it (the Clear ones): a piece you do not wear is drawn faint instead of left out. (restart)'),
        ('ShaftSize', 'Figure size (%)', 'slider', '50,200,10', '100',
         'The figure in percent; it grows up and right from its bottom left corner. Above 150 the pictures get a little soft. (restart)'),
    ]
    lines = []
    for i, (n, label, kind_, spec, d, help_) in enumerate(o):
        lines.append(f'Option{first + i}={n} | {label} | {kind_} | {spec} | {d}'.replace('|  |', '| |'))
        lines.append(f'Help.{n}={help_}')
    return '\n'.join(lines)

if __name__ == '__main__':
    k = sys.argv[1]
    print(options(k) if len(sys.argv) > 2 else block(k))
