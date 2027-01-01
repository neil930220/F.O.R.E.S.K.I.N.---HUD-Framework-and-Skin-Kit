#!/usr/bin/env python3
r"""Check a look against what the game needs - before anything goes into the game.

usage:  python3 check.py [LOOK_FILE ...] [--out DIR]       (runs make.py first; default: every look file)

Exit 0 = nothing that would break the game (warnings may still be listed), 1 = errors.

ERRORS (the game would break, show nothing, or the scripts could not fill the page):
  - the CONTRACT (the look file's docstring): tiles the scripts write into, with their kind, children, traits; all
    of them directly on the page (scripts address them as P/<name> for the panel, P/O/<name> for OVERALL); the
    tabs and buttons of the panel at their fixed places (the click areas do not move)
  - the generated scripts: lint clean, each file < 15000 bytes, each inject string < 15000 bytes and ending with a
    space, lines < 500 characters; and they really build the look's tiles (gekplay runs them like the game)
  - a picture that is not there (art/, O.V.U.M.'s own, FORESKIN's, or - on Bald's PC - the game's)
  - layers of overlapping tiles less than 0.1 depth apart but not equal (the game then draws them in either order)
  - <copy src="sibling(X)"> of a tile made after it (the game reads 0), or of no tile
  - a text whose string is only a number (the game does not draw it - scripts must set it)
  - a tile named like a trait (x, y, width, depth, string, ...: paths are not case sensitive)
WARNINGS: tiles outside the page's free area, panel plates that cover the pages, very many tiles.
"""
import argparse, os, re, subprocess, sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True   # no __pycache__ in the hand-off folder
sys.path.insert(0, HERE)
import gekplay  # noqa: E402
import lookenv  # noqa: E402
import looklib  # noqa: E402
import make  # noqa: E402

TRAIT_NAMES = {'x', 'y', 'width', 'height', 'depth', 'visible', 'alpha', 'red', 'green', 'blue', 'string', 'font',
               'zoom', 'filename', 'justify', 'wrapwidth', 'locus', 'systemcolor', 'target', 'id', 'clicksound',
               'cropx', 'cropy', 'filewidth', 'fileheight', 'texatlas', 'tile', 'clips', 'wraplines', 'wrapwidth',
               'isHTML', 'mouseover', 'listindex', 'user0', 'user1', 'user2', 'menufade', 'explorefade', 'value'}
W, H = 1706, 960      # 0.46: the panel is the whole 16:9 screen
# the pages' own tiles in the panel P (GEAR, HEALTH, SKILLS, TASKS, MAP, OVERALL) - the panel look may not use the names
PAGE_ROOTS = ('G', 'H', 'S', 'K', 'Map', 'O', 'D')
# names OVUM.dll finds by name (GetChildByName searches the whole tree, so one more tile with such a name anywhere in
# the panel takes its place: 0.24d, the MAP markers named O stopped the player picture). Only the contract tile itself
# may use one (Gl in the panel look, Pv in the OVERALL look).
DLL_NAMES = ('Map', 'OVUM', 'OVPV', 'HSF_Root')
# 0.24e: OVUM.dll finds P, P/O, O/Pv, P/Gl among direct children only, so those names only matter where they are
# (the panel look's own tiles are direct children of P: no page-root names there - check_panel). The names above it
# still finds by a search through the whole tree.
# the page area under the tab strip (its line ends at y 42) and above the footer line (900)
PAGE_AREA = (0, 42, W, 900)

# name: (kind, children {name: kind}, traits the scripts read / write, fixed (x, y) or None)
OVERALL = {
    'Pv': ('image', {}, [], None), 'Pb': ('image', {}, [], None), 'Pt': ('text', {}, [], None),
    'BaV': ('text', {}, [], None), 'BaVs': ('text', {}, [], None), 'Nm': ('text', {}, [], None),
    'Nms': ('text', {}, [], None), 'Kt': ('text', {}, [], None), 'Kts': ('text', {}, [], None),
    'Kv': ('text', {}, [], None), 'Kvs': ('text', {}, [], None), 'Ke': ('image', {}, [], None),
    'Xv': ('text', {}, [], None), 'Xvs': ('text', {}, [], None), 'Xn': ('text', {}, [], None),
    'Xp': ('rect', {}, ['_fr'], None),
}
for i in range(6):
    OVERALL['Mn%d' % i] = ('rect', {'V': 'text'}, [], None)
for i in range(5):         # 0.57: + RECORDS / REPUTATION
    OVERALL['Ot%d' % i] = ('rect', {}, ['_act', '_ina', '_hov', '_hw', '_hh'], None)
for i in range(14):
    OVERALL['M%d' % i] = ('rect', {'I': 'image', 'Ic': 'text', 'V': 'text', 'L': 'text'}, [], None)
for i in range(34):
    OVERALL['R%d' % i] = ('rect', {'K': 'text', 'V': 'text'}, ['_hd', '_kx', '_kxh'], None)

# page n -> tab place: GEAR HEALTH SKILLS TASKS MAP OVERALL DATA (Tick.gek's click areas: x place * 160, y 0, 160 x 40 - 0.46)
TAB_PLACE = (1, 2, 3, 5, 4, 0, 6)
PANEL = {
    'Dim': ('image', {}, [], None), 'Gl': ('image', {}, ['_glr'], None), 'Pl': ('image', {}, [], None),
    'N': ('text', {}, [], None), 'C': ('text', {}, [], None), 'Hint': ('text', {}, [], None),
    'B1': ('rect', {}, ['_hov'], (W - 184, H - 48)), 'B0': ('rect', {}, ['_hov'], (W - 436, H - 48)),
}
for i in range(7):
    PANEL['T%d' % i] = ('rect', {}, ['_act', '_hov'], (TAB_PLACE[i] * 160, 0))

# GEAR (0.25): S slots, the card, page / category buttons, the grid, pouches, quick use, stats
CLICK = ('_hw', '_hh')
GEAR_POOL_MAX = 400   # GearBuild.gek counts the item tiles C0, C1 .. up to here
GEAR = {
    'Cd': ('rect', dict({'I': 'image', 'Nm': 'text', 'Inf': 'text', 'Hk': 'text', 'Ab': 'rect'},
                        **{'V%d' % i: 'text' for i in range(4)}), ['_has', '_act', '_ix', '_iy', '_iw', '_ih'], None),
    'IvW': ('text', {}, [], None),
    'IvC': ('text', {}, [], None),
    # 0.33: Gi is a clip window the long grid scrolls under (no PREV / NEXT / page line); Sb its scroll bar
    # (C0, C1 .. = the item tiles, _cols x (_rows + 1) of them: check_gear)
    'Gi': ('rect', {'Sf': 'rect', 'Hf': 'rect', 'Gg': 'image', 'Dm': 'rect'},
           ['_cs', '_cols', '_rows', '_gs'], None),
    'Sb': ('rect', {'Th': 'image'}, ['_on', '_hov', '_ty', '_th'] + list(CLICK), None),
}
# 0.41: drag and drop (ghost Dg, dimmed source Dm, slot hint Dh) and the right-click menu Mn (rows R0..R5)
GEAR['Dg'] = ('rect', {'I': 'image'}, ['_on', '_gw', '_gh'], None)
GEAR['Dm'] = ('rect', {}, ['_on', '_w', '_h'], None)
GEAR['Dh'] = ('rect', {}, ['_on', '_ok', '_w', '_h'], None)
GEAR['Mn'] = ('rect', {'R%d' % i: 'rect' for i in range(6)}, ['_on', '_n', '_rw', '_rh', '_in'], None)
# 0.41b: the INSPECT window (B.A.N.K.'s)
GEAR['Isp'] = ('rect', {'N': 'text', 'Pa': 'text', 'Wg': 'text', 'I': 'image', 'Cls': 'rect', 'Rows': 'rect', 'DR': 'image',
                        'D': 'text'}, ['_on', '_w', '_h', '_ds'], None)
# 0.40: Ow = the OTHER worn list (rows W0..W11 at _ry + i * _rh), S7..S10 = BACKPACK RIG GLOVES NECK
GEAR['Ow'] = ('rect', dict({'Ct': 'text'}, **{'W%d' % i: 'rect' for i in range(12)}),
              ['_n', '_top', '_rows', '_ry', '_rh', '_nc'] + list(CLICK), None)
for i in range(11):
    GEAR['S%d' % i] = ('rect', {'I': 'image', 'L': 'text', 'N': 'text', 'Q': 'text'},
                       ['_hov', '_sel', '_has', '_cw', '_ix', '_iy', '_iw', '_ih'] + list(CLICK), None)
for i in range(6):
    GEAR['F%d' % i] = ('rect', {}, ['_hov', '_act'] + list(CLICK), None)
    GEAR['St%d' % i] = ('rect', {'V': 'text'}, ['_fr'], None)
for pre, n in (('A', 7), ('D', 7), ('Q', 8)):
    for i in range(n):
        GEAR['%s%d' % (pre, i)] = ('rect', dict({'I': 'image', 'K': 'text', 'N': 'text'}, **({'Ky': 'text'} if pre == 'Q' else {})),
                                   ['_has', '_hov', '_cv'] + list(CLICK), None)
# the clickable GEAR tiles (GearHit.gek / GearHitG.gek read x / y + _hw / _hh) - their boxes may not overlap
GEAR_CLICK = (['S%d' % i for i in range(11)] + ['Ow'] + ['F%d' % i for i in range(6)] + ['Sb'] + ['A%d' % i for i in range(7)]
              + ['D%d' % i for i in range(7)] + ['Q%d' % i for i in range(8)])

# HEALTH (0.26): HP / AP, the figure, limb rows, the two buttons, NEEDS, ACTIVE EFFECTS
HEALTH = {
    'HpV': ('text', {}, [], None), 'ApV': ('text', {}, [], None), 'Fl': ('image', {}, [], None),
    'NdR': ('text', {}, [], None), 'EfR': ('text', {}, [], None), 'EfN': ('text', {}, [], None),
    # 0.46: _ix _iy _iw _ih = the box the game fits the item's picture I into (HlPic.gek)
    'Bs': ('rect', {'L': 'text', 'I': 'image'}, ['_hov', '_has', '_ix', '_iy', '_iw', '_ih'] + list(CLICK), None),
    'Bd': ('rect', {'L': 'text', 'I': 'image'}, ['_hov', '_has', '_ix', '_iy', '_iw', '_ih'] + list(CLICK), None),
    # 0.62: RadAway / Rad-X
    'Br': ('rect', {'L': 'text', 'I': 'image'}, ['_hov', '_has', '_ix', '_iy', '_iw', '_ih'] + list(CLICK), None),
    'Bx': ('rect', {'L': 'text', 'I': 'image'}, ['_hov', '_has', '_ix', '_iy', '_iw', '_ih'] + list(CLICK), None),
}
for i in range(6):
    HEALTH['Q%d' % i] = ('rect', {'P0': 'image', 'P1': 'image', 'P2': 'image'}, ['_s0', '_s1', '_s2', '_fw', '_fh'], None)
    HEALTH['L%d' % i] = ('rect', {'N': 'text', 'V': 'text'}, ['_fr', '_cr', '_hu', '_hov', '_pk'] + list(CLICK), None)
    HEALTH['Z%d' % i] = ('rect', {}, list(CLICK), None)         # 0.61: the figure's click areas (may lie under a row)
for i in range(4):
    HEALTH['N%d' % i] = ('rect', {'Nm': 'text', 'V': 'text', 'St': 'text'}, ['_fr', '_bad'], None)
# E0, E1 .. = the effect rows: 12 or more, as many as the look has (0.46: check_health; OVUM.dll counts them up to 64)
HEALTH_ROW = ('rect', {'Ic': 'image', 'Nm': 'text', 'Kd': 'text', 'T': 'text', 'Fx': 'text'},
              ['_has', '_k0', '_k1', '_k2', '_k3', '_cat', '_fid', '_hw'], None)
for i in range(12):
    HEALTH['E%d' % i] = HEALTH_ROW
# 0.42: the effects list's scroll track / knob and the hover card (OVUM.dll OVUM:Fx fills Ed)
HEALTH['Eb'] = ('image', {}, [], None)
HEALTH['Ek'] = ('image', {}, [], None)
HEALTH['Ed'] = ('rect', dict([('N', 'text'), ('K', 'text'), ('D', 'text')] + [('L%d' % i, 'text') for i in range(10)]),
                ['_on', '_row', '_n', '_ds', '_h', '_w'], None)
HEALTH_CLICK = ['Bs', 'Bd', 'Br', 'Bx'] + ['L%d' % i for i in range(6)]     # 0.61: the limb rows too

# SKILLS (0.27): level / XP bar, sub-tabs, the views Kv (skill cards) Pv (perks) Sv (S.P.E.C.I.A.L.)
SKILLS = {
    'XL': ('text', {}, [], None), 'XN': ('text', {}, [], None), 'XC': ('text', {}, [], None),
    'XR': ('text', {}, [], None), 'XB': ('rect', {}, ['_fr'], None), 'Kn': ('text', {}, [], None),
    'Kv': ('rect', {'K%d' % i: 'rect' for i in range(14)}, ['_on', '_bg', '_bgv'], (0, 0)),
    'Pv': ('rect', dict({'P%d' % i: 'rect' for i in range(13)}, Ps='rect', Pd='rect'), ['_on'],
           (0, 0)),
    'Sv': ('rect', {'Q%d' % i: 'rect' for i in range(7)}, ['_on', '_scale'], (0, 0)),
}
for i in range(3):
    SKILLS['Ks%d' % i] = ('rect', {}, ['_act', '_hov'] + list(CLICK), None)
SKILLS_CLICK = ['Ks0', 'Ks1', 'Ks2']
# children of the views: (kind, children, traits)
SKILLS_KIDS = {'Kv/K%d' % i: ('rect', {'Ab': 'text', 'N': 'text', 'Tg': 'text', 'Gv': 'text', 'V': 'text'},
                              ['_fr', '_tg', '_mx', '_col', '_row'] + (['_on'] if i == 13 else []))
               for i in range(14)}   # 0.45: K13 Big Guns, places from _col / _row
SKILLS_KIDS.update({'Pv/P%d' % i: ('rect', {'N': 'text', 'Kd': 'text'}, ['_has', '_hov', '_sel'] + list(CLICK))
                    for i in range(20)})   # 0.47: up to 20 rows (Pv _rows; P0..P12 always), checked where present
# 0.33: the perk list's scroll bar (was PREV / NEXT / page)
SKILLS_KIDS['Pv/Ps'] = ('rect', {'Th': 'image'}, ['_on', '_hov', '_ty', '_th'] + list(CLICK))
SKILLS_KIDS['Pv/Pd'] = ('rect', {'Nm': 'text', 'Kd': 'text', 'Ds': 'text', 'Im': 'image'}, ['_has'])
# 0.38: the S.P.E.C.I.A.L. breakdown (SkFill.gek): base + gear + chem + other - pen = total, Sv/_scale shared
SPECIAL_PARTS = ['_base', '_gear', '_chem', '_other', '_pen', '_total']
SKILLS_KIDS.update({'Sv/Q%d' % i: ('rect', {'N': 'text', 'V': 'text', 'Nt': 'text'}, ['_fr'] + SPECIAL_PARTS)
                    for i in range(7)})

# TASKS (0.28): sub-tabs, quest rows, pages, the picked quest with its objectives and the TRACK button
TASKS = {
    'Tn': ('text', {}, [], None), 'Pg': ('text', {}, [], None), 'Nm': ('text', {}, [], None),
    'St': ('text', {}, [], None), 'Ol': ('text', {}, [], None), 'Om': ('text', {}, [], None),
    'Bt': ('rect', {'L': 'text'}, ['_on', '_hov', '_has'] + list(CLICK), None),
}
# 0.54: the quest mini map, the words below the name
TASKS['Tw'] = ('rect', dict({'Tm': 'image', 'Tg': 'rect', 'Ty': 'rect'}, **{'Td%d' % i: 'image' for i in range(48)},
                            **{'Tq%d' % i: 'rect' for i in range(8)}), ['_has', '_sz', '_ox', '_oy'], None)
TASKS['State'] = ('rect', {}, ['_nl'], None)
for n in ('Tk', 'Tp', 'Tx'):
    TASKS[n] = ('text', {}, [], None)
for i in range(2):
    TASKS['Ts%d' % i] = ('rect', {}, ['_act', '_hov'] + list(CLICK), None)
    TASKS['Pb%d' % i] = ('rect', {}, ['_hov'] + list(CLICK), None)
# R0, R1 .. = the quest rows, 10 .. 20 of them (0.46: TkBuild.gek counts them; TkHit's codes 410 .. 429)
TASKS_ROW = ('rect', {'N': 'text', 'Mk': 'text'}, ['_has', '_hov', '_sel'] + list(CLICK), None)
for i in range(10):
    TASKS['R%d' % i] = TASKS_ROW
for i in range(10):
    TASKS['O%d' % i] = ('rect', {'T': 'text'}, ['_has', '_dn'], None)
TASKS_CLICK = ['Ts0', 'Ts1', 'Pb0', 'Pb1', 'Bt']     # and the rows

# MAP (0.29): the map window Mw (a square, 0.46: MpCtl / MpGo / MpView / MpClick / MpZoomAt / MpHit read its place)
# with the map picture, markers, targets, the player; the card, the tracked quest, the buttons
MAP = {
    'Mw': ('rect', dict({'Mi': 'image', 'Hr': 'rect', 'Hs': 'rect', 'Pc': 'rect'},
                        **{'Qt%d' % i: 'rect' for i in range(9)}, **{'Mk%d' % i: 'image' for i in range(360)},
                        **{'Lt%d' % i: 'image' for i in range(25)}),
           ['_sz', '_ox', '_oy', '_lm'], None),
    'Mx': ('text', {}, [], None), 'Wn': ('text', {}, [], None), 'Lc': ('text', {}, [], None),
    'Ct': ('text', {}, [], None), 'Cn': ('text', {}, [], None), 'Ck': ('text', {}, [], None),
    'Cb': ('rect', {'L': 'text'}, ['_hov'] + list(CLICK), None),
    'Qh': ('text', {}, [], None), 'Qn': ('text', {}, [], None), 'Cc': ('text', {}, [], None),
}
for n in ('Fv0', 'Fv1', 'Fv2', 'Fk2'):     # 0.54: the header's figures
    MAP[n] = ('text', {}, [], None)
for i in range(6):
    MAP['Qo%d' % i] = ('rect', {'T': 'text'}, ['_has'], None)
for i in range(3):
    MAP['Z%d' % i] = ('rect', {}, ['_hov'] + list(CLICK), None)
# 0.30: the WORLD MAP / LOCAL MAP switch (MpMode.gek), its label L set by MpFill.gek
MAP['Z3'] = ('rect', {'L': 'text'}, ['_hov'] + list(CLICK), None)
MAP_CLICK = ['Cb', 'Z0', 'Z1', 'Z2', 'Z3']
# the map things in Mw: traits; each places itself with the look's AT() formula
MAP_PLACED = dict({'Hr': ['_fx', '_fy', '_has'], 'Hs': ['_fx', '_fy', '_has'], 'Pc': ['_fx', '_fy', '_has', '_rz']},
                  **{'Qt%d' % i: ['_fx', '_fy', '_has', '_own'] for i in range(9)},
                  **{'Mk%d' % i: ['_fx', '_fy', '_has', '_tr'] for i in range(360)},
                  **{'Lt%d' % i: ['_fx', '_fy', '_fw', '_fh', '_has'] for i in range(25)})

# 0.57 DATA: the rail with the sub-tabs, the views NOTES / CHALLENGES / RADIO; OVERALL's RECORDS / REPUTATION
DATA = {'Dn': ('text', {}, [], None)}
for i in range(3):
    DATA['Ds%d' % i] = ('rect', {}, ['_act', '_hov'] + list(CLICK), None)
DATA_CLICK = ['Ds0', 'Ds1', 'Ds2']

NOTES = {
    'Pg': ('text', {}, [], None),
    'Hd': ('rect', {'Kd': 'text', 'Nm': 'text', 'Qs': 'text'}, ['_has', '_kd', '_qs', '_tw'], None),
    'Bp': ('rect', {'L': 'text'}, ['_on', '_hov', '_ply', '_rz'] + list(CLICK), None),
    'Bw': ('rect', {'Tx': 'text', 'Ty': 'text', 'Tz': 'text'}, ['_sy', '_h'], None),
    'Ib': ('rect', {}, ['_bw', '_bh'], None),
    'Im': ('image', {}, [], None),
    'Sb': ('rect', {'Th': 'image'}, ['_on', '_hov', '_ty', '_th'] + list(CLICK), None),
}
for i in range(4):
    NOTES['Nf%d' % i] = ('rect', {}, ['_act', '_hov'] + list(CLICK), None)
for i in range(2):
    NOTES['Pb%d' % i] = ('rect', {}, ['_hov'] + list(CLICK), None)
NOTES_ROWS = 17
for i in range(NOTES_ROWS):
    NOTES['R%d' % i] = ('rect', {'N': 'text', 'Ic': 'image'}, ['_has', '_hov', '_sel', '_nw', '_qs', '_tw'] + list(CLICK), None)
NOTES_CLICK = ['Nf%d' % i for i in range(4)] + ['Pb0', 'Pb1', 'Bp', 'Sb'] + ['R%d' % i for i in range(NOTES_ROWS)]

CHALLENGES = {'Pg': ('text', {}, [], None)}
for i in range(4):
    CHALLENGES['Cf%d' % i] = ('rect', {}, ['_act', '_hov'] + list(CLICK), None)
for i in range(2):
    CHALLENGES['Cs%d' % i] = ('rect', {}, ['_act', '_hov'] + list(CLICK), None)
    CHALLENGES['Pb%d' % i] = ('rect', {}, ['_hov'] + list(CLICK), None)
CHALLENGE_CARDS = ['%s%d' % (c, i) for c in 'ABC' for i in range(6)]
for n in CHALLENGE_CARDS:
    CHALLENGES[n] = ('rect', {'I': 'image', 'N': 'text', 'D': 'text', 'V': 'text'},
                     ['_has', '_hov', '_dn', '_nw', '_fr', '_st', '_tw', '_ix', '_iy', '_iw', '_ih'] + list(CLICK), None)
CHALLENGES_CLICK = ['Cf%d' % i for i in range(4)] + ['Cs0', 'Cs1', 'Pb0', 'Pb1'] + CHALLENGE_CARDS

RADIO = {
    'Hs': ('rect', {'Nm': 'text', 'St': 'text'}, ['_has', '_ply'], None),
    'Bt': ('rect', {'L': 'text'}, ['_on', '_hov', '_ply'] + list(CLICK), None),
    'Wv': ('rect', {}, ['_wa', '_wb', '_ww', '_am'], None),
    'Sg': ('rect', {'V': 'text'}, ['_fr'], None),
    'Nd': ('image', {}, [], None),
}
RADIO_ROWS = 12
for i in range(RADIO_ROWS):
    RADIO['R%d' % i] = ('rect', {'N': 'text', 'S': 'text'}, ['_has', '_hov', '_sel', '_ply', '_far'] + list(CLICK), None)
    RADIO['Dm%d' % i] = ('rect', {'N': 'text'}, ['_has', '_fx', '_sel', '_ply', '_lb'], None)
RADIO_CLICK = ['Bt'] + ['R%d' % i for i in range(RADIO_ROWS)]

RECORDS = {'Ki': ('image', {}, [], None), 'Kn': ('rect', {}, ['_fx'], None), 'Kb': ('rect', {}, ['_bw', '_bh'], None),
           'Xt': ('rect', {}, ['_has', '_n'], None)}
for i in range(5):
    RECORDS['X%d' % i] = ('rect', {'K': 'text', 'V': 'text'}, ['_has', '_z'], None)
for n in ('Kt', 'Ks', 'Kv'):
    RECORDS[n] = ('text', {}, [], None)
for i in range(43):
    RECORDS['R%d' % i] = ('rect', {'K': 'text', 'V': 'text'}, ['_z'], None)

REPUTATION = {'Rz': ('text', {}, [], None),
              'Rs': ('rect', {'Th': 'image'}, ['_on', '_hov', '_ty', '_th'] + list(CLICK), None)}
REPUTATION_CARDS = ['%s%d' % (c, i) for c in 'AB' for i in range(6)]
for n in REPUTATION_CARDS:
    REPUTATION[n] = ('rect', {'I': 'image', 'N': 'text', 'T': 'text', 'Vf': 'text', 'Vi': 'text'},
                     ['_has', '_hov', '_good', '_bad', '_fm', '_in', '_ix', '_iy', '_iw', '_ih'] + list(CLICK), None)
REPUTATION_CLICK = ['Rs'] + REPUTATION_CARDS
VIEW_AREA = (24, 98, 1682, 888)         # below DATA's rail
SIDE_AREA = (634, 98, 1682, 888)        # OVERALL's right side below its sub-tabs

# page: (tile path, free area, contract)
PAGES = {
    'panel': ('HUDMainMenu/HSF_Root/OVUM/P', (0, 0, W, H), PANEL),
    'overall': ('HUDMainMenu/HSF_Root/OVUM/P/O', PAGE_AREA, OVERALL),
    # GEAR uses the footer too (its stats / QUICK USE stand where the key hint is on the other pages)
    'gear': ('HUDMainMenu/HSF_Root/OVUM/P/G', (0, PAGE_AREA[1], W, H), GEAR),
    'health': ('HUDMainMenu/HSF_Root/OVUM/P/H', PAGE_AREA, HEALTH),
    'skills': ('HUDMainMenu/HSF_Root/OVUM/P/S', PAGE_AREA, SKILLS),
    'tasks': ('HUDMainMenu/HSF_Root/OVUM/P/K', PAGE_AREA, TASKS),
    'map': ('HUDMainMenu/HSF_Root/OVUM/P/Map', PAGE_AREA, MAP),
    'data': ('HUDMainMenu/HSF_Root/OVUM/P/D', PAGE_AREA, DATA),
    'notes': ('HUDMainMenu/HSF_Root/OVUM/P/D/Nt', VIEW_AREA, NOTES),
    'challenges': ('HUDMainMenu/HSF_Root/OVUM/P/D/Cg', VIEW_AREA, CHALLENGES),
    'radio': ('HUDMainMenu/HSF_Root/OVUM/P/D/Rd', VIEW_AREA, RADIO),
    'records': ('HUDMainMenu/HSF_Root/OVUM/P/O/Rc', SIDE_AREA, RECORDS),
    'reputation': ('HUDMainMenu/HSF_Root/OVUM/P/O/Rp', SIDE_AREA, REPUTATION),
}

TILES = ('rect', 'image', 'text')


class Report:
    def __init__(self):
        self.err, self.warn = [], []

    def e(self, msg):
        self.err.append(msg)

    def w(self, msg):
        self.warn.append(msg)


def tiles_of(el):
    return [c for c in el if c.tag in TILES]


def trait(el, name):
    for c in el:
        if c.tag not in TILES and c.tag.lower() == name.lower():
            return c
    return None


def num_trait(el, name, default=None):
    t = trait(el, name)
    if t is not None and len(t):
        return me_formula(el, t, default)
    if t is None:
        return default
    try:
        return float((t.text or '').strip())
    except ValueError:
        return default


def me_formula(el, t, default):
    """0.45: a place made from the tile's own number trait (SKILLS cards: x = _col * 752 + 42) - <copy src="me()"
    trait="_t"/> then add / sub / mul / div of plain numbers, read with the trait's default; else the default"""
    kids = list(t)
    if not kids or kids[0].tag != 'copy' or kids[0].get('src') != 'me()':
        return default
    v = num_trait(el, kids[0].get('trait') or '', None) if trait(el, kids[0].get('trait') or '') is not None else None
    if v is None:
        return default
    for k in kids[1:]:
        try:
            n = float((k.text or '').strip())
        except ValueError:
            return default
        if len(k) or k.tag not in ('add', 'sub', 'mul', 'div') or (k.tag == 'div' and n == 0):
            return default
        v = v + n if k.tag == 'add' else v - n if k.tag == 'sub' else v * n if k.tag == 'mul' else v / n
    return v


def plain(el, name):
    """the trait is a plain number (no copy / operators)"""
    t = trait(el, name)
    return t is not None and not len(t) and num_trait(el, name) is not None


def more_rows(contract, top, prefix, spec, most):
    """rows <prefix>n past the ones the contract lists (a look may have more of them), up to <most>: the same spec"""
    out = dict(contract)
    n = 0
    while n < most and ('%s%d' % (prefix, n)).lower() in top:
        out['%s%d' % (prefix, n)] = spec
        n += 1
    return out


def count_rows(top, prefix):
    n = 0
    while ('%s%d' % (prefix, n)).lower() in top:
        n += 1
    return n


def check_contract(page, pname, r):
    contract = PAGES[pname][2]
    top = {(c.get('name') or '').lower(): c for c in tiles_of(page)}
    if pname == 'health':
        contract = more_rows(contract, top, 'E', HEALTH_ROW, 40)
    elif pname == 'tasks':
        contract = more_rows(contract, top, 'R', TASKS_ROW, 20)
    for name, (kind, kids, traits, fixed) in contract.items():
        t = top.get(name.lower())
        if t is None:
            # nested somewhere else?
            deep = [x for x in page.iter() if x.tag in TILES and (x.get('name') or '').lower() == name.lower()]
            r.e('CONTRACT: %s (%s) is missing%s' % (name, kind, ' as a top-level tile (it is nested inside another tile)'
                                                     if deep else ''))
            continue
        if t.tag != kind:
            r.e('CONTRACT: %s must be a %s, it is a %s' % (name, kind, t.tag))
        for kn, kk in kids.items():
            k = next((c for c in tiles_of(t) if (c.get('name') or '').lower() == kn.lower()), None)
            if k is None:
                r.e('CONTRACT: %s needs a child %s (%s)' % (name, kn, kk))
            elif k.tag != kk:
                r.e('CONTRACT: %s/%s must be a %s' % (name, kn, kk))
        for tr in traits:
            if trait(t, tr) is None:
                r.e('CONTRACT: %s needs the trait %s' % (name, tr))
        if fixed and (num_trait(t, 'x') != fixed[0] or num_trait(t, 'y') != fixed[1] or not plain(t, 'x')
                      or not plain(t, 'y')):
            r.e('CONTRACT: %s stays at x %g y %g (the game\'s scripts rely on that place)' % ((name,) + fixed))
    for t, p, _, _, _ in walk(page):
        nm = (t.get('name') or '').lower()
        if nm in {n.lower() for n in DLL_NAMES}:
            r.e('CONTRACT: %s - the name %s is one OVUM.dll looks up by name (another tile with it would be found '
                'instead): rename it' % (p, t.get('name')))
    if pname == 'overall':
        check_overall(top, r)
    elif pname == 'panel':
        check_panel(page, top, r)
    elif pname == 'gear':
        check_gear(top, r)
    elif pname == 'health':
        check_health(top, r)
    elif pname == 'skills':
        check_skills(top, r)
    elif pname == 'tasks':
        check_tasks(top, r)
    elif pname == 'map':
        check_map(page, top, r)
    elif pname == 'data':
        check_clicks(top, DATA_CLICK, r)
    elif pname in ('notes', 'challenges', 'radio', 'records', 'reputation'):
        check_view(pname, top, r)


def check_view(pname, top, r):
    """0.57: the views of DATA and OVERALL"""
    if pname == 'notes':
        check_clicks(top, NOTES_CLICK, r)
        check_rows(top, 'R', NOTES_ROWS, r, 'the hit script')
        bw = top.get('bw')
        if bw is not None and (kid_trait_clipwindow(bw) != '1' or not all(plain(bw, k) for k in ('width', 'height'))):
            r.e('CONTRACT: Bw is a clip window (L.window) with a plain number width / height (the text scrolls in it)')
        for n in ('Tx', 'Ty', 'Tz'):
            tx = kid(bw, n)
            if tx is not None and (num_trait(tx, 'justify') != 1 or not num_trait(tx, 'wrapwidth', 0)):
                r.e('CONTRACT: Bw/%s is left-justified (centred text clips wrongly in game) and has wrap=' % n)
    elif pname == 'challenges':
        check_clicks(top, CHALLENGES_CLICK, r)
        for c in 'ABC':
            check_rows(top, c, 6, r, 'the hit script')
    elif pname == 'radio':
        check_clicks(top, RADIO_CLICK, r)
        check_rows(top, 'R', RADIO_ROWS, r, 'the hit script')
        wv = top.get('wv')
        if wv is not None and (kid_trait_clipwindow(wv) != '1' or num_trait(wv, '_ww') != num_trait(wv, 'width')):
            r.e('CONTRACT: Wv is a clip window (L.window) and _ww its width (the waves roll by _wa / _wb, 0 .. _ww)')
    for n in (('Ib',) if pname == 'notes' else ('Kb',) if pname == 'records' else ()):
        if n.lower() in top and not all(num_trait(top[n.lower()], k, 0) for k in ('_bw', '_bh')):
            r.e('CONTRACT: %s needs plain numbers _bw _bh > 0 (the box the picture is fitted into)' % n)
    if pname == 'reputation':
        check_clicks(top, REPUTATION_CLICK, r)
        for c in 'AB':
            check_rows(top, c, 6, r, 'the hit script')
    for nm in (CHALLENGE_CARDS if pname == 'challenges' else REPUTATION_CARDS if pname == 'reputation' else ()):
        t = top.get(nm.lower())
        if t is not None and (num_trait(t, '_ix') is None or num_trait(t, '_iy') is None or
                              not num_trait(t, '_iw', 0) or not num_trait(t, '_ih', 0)):
            r.e('CONTRACT: %s needs plain numbers _ix _iy and _iw _ih > 0 (the picture box)' % nm)


def check_overall(top, r):
    for n in ('rc', 'rp'):
        if n in top:
            r.e('CONTRACT: OVERALL may not have a tile named %s - that is a sub-tab view of its own' % n)
    pv = top.get('pv')
    if pv is not None:
        fn = (trait(pv, 'filename').text if trait(pv, 'filename') is not None else '') or ''
        if fn.lower() != 'foreskin\\white.dds':
            r.e('CONTRACT: Pv keeps the texture FORESKIN\\white.dds (OVUM.dll puts the player picture into it)')
        if any(num_trait(pv, c, 255) != 255 for c in ('red', 'green', 'blue')):
            r.e('CONTRACT: Pv stays white (its colour multiplies the player picture)')
        v = trait(pv, 'visible')
        if v is None or not len(v) or v[0].get('trait') != '_pvon':
            r.e("CONTRACT: Pv needs visible='_pvon' (shown only when the picture is ready)")
        w, h = num_trait(pv, 'width', 0), num_trait(pv, 'height', 0)
        if not w or not h:
            r.e('CONTRACT: Pv needs a plain number width and height (they set the picture\'s aspect)')
        elif not 0.3 <= w / h <= 2.0:
            r.w('Pv is %g x %g: the picture renders at most 1024 px each way' % (w, h))
    pb = top.get('pb')
    if pb is not None and num_trait(pb, 'visible', 1) != 0:
        r.e('CONTRACT: Pb must be hidden (visible=0); only its colour is used')
    for i in range(5):
        o = top.get('ot%d' % i)
        if o is not None and (not num_trait(o, '_hw', 0) or not num_trait(o, '_hh', 0)):
            r.e('CONTRACT: Ot%d needs plain numbers _hw / _hh > 0 (its click area)' % i)


def kid(t, name):
    return next((c for c in tiles_of(t) if (c.get('name') or '').lower() == name.lower()), None) if t is not None else None


def check_clicks(top, names, r):
    """clickable top-level tiles: plain x / y, _hw / _hh > 0, boxes that do not overlap"""
    boxes = []
    for nm in names:
        t = top.get(nm.lower())
        if t is None:
            continue
        if not plain(t, 'x') or not plain(t, 'y'):
            r.e('CONTRACT: %s needs plain numbers x / y (the game reads them for its click area)' % nm)
            continue
        w, h = num_trait(t, '_hw', 0), num_trait(t, '_hh', 0)
        if not w or not h or w <= 0 or h <= 0:
            r.e('CONTRACT: %s needs _hw / _hh > 0 (its click area)' % nm)
            continue
        x, y = num_trait(t, 'x'), num_trait(t, 'y')
        for b in boxes:
            if x < b[3] - .01 and b[1] < x + w - .01 and y < b[4] - .01 and b[2] < y + h - .01:     # (rows end where the next begins)
                r.e('CONTRACT: the click areas of %s and %s overlap' % (b[0], nm))
        boxes.append((nm, x, y, x + w, y + h))


def visible_is(t, src, tr):
    v = trait(t, 'visible') if t is not None else None
    return v is not None and len(v) == 1 and v[0].tag == 'copy' and v[0].get('src') == src and v[0].get('trait') == tr


def check_health(top, r):
    check_clicks(top, HEALTH_CLICK, r)
    if not visible_is(top.get('fl'), 'parent()', '_fig'):
        r.e("CONTRACT: Fl needs visible='_fig' (shown only when a figure is installed)")
    for i in range(6):
        q = top.get('q%d' % i)
        if q is None:
            continue
        if num_trait(q, '_fw', 0) <= 0 or num_trait(q, '_fh', 0) <= 0:
            r.e('CONTRACT: Q%d needs plain numbers _fw / _fh > 0 (the figure picture size)' % i)
        for j in range(3):
            if kid(q, 'P%d' % j) is not None and not visible_is(kid(q, 'P%d' % j), 'parent()', '_s%d' % j):
                r.e("CONTRACT: Q%d/P%d needs visible='_s%d' (one state shows at a time)" % (i, j, j))
    n = count_rows(top, 'E')
    if not 12 <= n <= 40:
        r.e('CONTRACT: the effect rows E0, E1 .. must be 12 .. 40 (there are %d)' % n)
    check_rows(top, 'E', n, r, 'HlFxHov.gek')
    if top.get('e0') is not None and not num_trait(top['e0'], '_hw', 0):
        r.e('CONTRACT: E0 needs a plain number _hw > 0 (the rows\' width for the cursor)')
    for nm in ('Bs', 'Bd', 'Br', 'Bx'):
        t = top.get(nm.lower())
        if t is not None and (num_trait(t, '_ix') is None or num_trait(t, '_iy') is None
                              or not num_trait(t, '_iw', 0) or not num_trait(t, '_ih', 0)):
            r.e('CONTRACT: %s needs plain numbers _ix _iy and _iw _ih > 0 (the item picture box)' % nm)
    ed = top.get('ed')
    if ed is not None:
        if not visible_is(ed, 'me()', '_on'):
            r.e("CONTRACT: Ed needs visible=X('<copy src=\"me()\" trait=\"_on\"/>') (shown while a row is hovered)")
        for i in range(10):
            l = kid(ed, 'L%d' % i)
            if l is not None and trait(l, '_has') is None:
                r.e('CONTRACT: Ed/L%d needs the trait _has (the game sets it)' % i)


def check_skills(top, r):
    check_clicks(top, SKILLS_CLICK, r)
    for path, (kind, kids, traits) in SKILLS_KIDS.items():
        v, nm = path.split('/')
        t = kid(top.get(v.lower()), nm)
        if top.get(v.lower()) is None:
            continue
        if t is None or t.tag != kind:
            continue            # check_contract already said so
        for kn, kk in kids.items():
            k = kid(t, kn)
            if k is None:
                r.e('CONTRACT: %s needs a child %s (%s)' % (path, kn, kk))
            elif k.tag != kk:
                r.e('CONTRACT: %s/%s must be a %s' % (path, kn, kk))
        for tr in traits:
            if trait(t, tr) is None:
                r.e('CONTRACT: %s needs the trait %s' % (path, tr))
    kv = top.get('kv')
    k13 = kid(kv, 'K13') if kv is not None else None
    if k13 is not None and not visible_is(k13, 'me()', '_on'):
        r.e("CONTRACT: Kv/K13 needs visible=X('<copy src=\"me()\" trait=\"_on\"/>') (Big Guns shows only while on)")
    for v in ('kv', 'pv', 'sv'):
        if top.get(v) is not None and not visible_is(top.get(v), 'me()', '_on'):
            r.e("CONTRACT: %s needs visible=X('<copy src=\"me()\" trait=\"_on\"/>') (one view shows at a time)"
                % top[v].get('name'))
    pv = top.get('pv')
    if pv is None:
        return
    rows = {(c.get('name') or '').lower(): c for c in tiles_of(pv)}
    # 0.47: Pv _rows = the number of perk rows (13..20; no trait = 13), the scripts read it (SkHit / SkHov / SkList /
    # SkPerks / SkWheel / SkClick / SkSnap); hit codes are 210 + row, 230..232 stay the scroll bar's
    n = 13
    if trait(pv, '_rows') is not None:
        if not num_trait(pv, '_rows', 0) or not 13 <= num_trait(pv, '_rows', 0) <= 20:
            r.e('CONTRACT: Pv _rows must be a plain number 13..20 (the perk rows P0..P<_rows - 1>)')
        else:
            n = int(num_trait(pv, '_rows', 0))
    for i in range(n, 20):
        if rows.get('p%d' % i) is not None:
            r.w('Pv/P%d is past Pv _rows (%d): the scripts never fill it' % (i, n))
    for i in range(n):
        if rows.get('p%d' % i) is None:
            r.e('CONTRACT: Pv needs the perk rows P0..P%d (Pv _rows %d)' % (n - 1, n))
            break
    check_clicks(rows, ['P%d' % i for i in range(n)] + ['Ps'], r)
    if rows.get('ps') is not None and not visible_is(rows['ps'], 'me()', '_on'):
        r.e("CONTRACT: Pv/Ps needs visible=X('<copy src=\"me()\" trait=\"_on\"/>') (hidden while all rows fit)")
    check_rows(rows, 'P', n, r, 'SkHit.gek')


def check_rows(rows, prefix, n, r, who):
    """rows <prefix>0..<prefix>n-1 in one column, the same distance apart (the Hit script finds the row under the
    cursor from rows 0 and 1), each hidden while unused"""
    ys, xs = [], set()
    for i in range(n):
        p = rows.get('%s%d' % (prefix.lower(), i))
        if p is None or not plain(p, 'y') or not plain(p, 'x'):
            return
        if not visible_is(p, 'me()', '_has'):
            r.e("CONTRACT: %s%d needs visible=X('<copy src=\"me()\" trait=\"_has\"/>') (unused rows hide)" % (prefix, i))
        ys.append(num_trait(p, 'y'))
        xs.add(num_trait(p, 'x'))
    steps = {round(b - a, 3) for a, b in zip(ys, ys[1:])}
    if len(xs) != 1 or len(steps) != 1 or min(steps) <= 0:
        r.e('CONTRACT: %s0..%s%d stay in one column, top to bottom the same distance apart (%s finds the row under '
            'the cursor from %s0 / %s1) - use L.repeat' % (prefix, prefix, n - 1, who, prefix, prefix))


def check_tasks(top, r):
    n = count_rows(top, 'R')
    if not 10 <= n <= 20:
        r.e('CONTRACT: the quest rows R0, R1 .. must be 10 .. 20 (there are %d)' % n)
    check_clicks(top, TASKS_CLICK + ['R%d' % i for i in range(n)], r)
    check_rows(top, 'R', n, r, 'TkHit.gek')
    for i in range(10):
        o = top.get('o%d' % i)
        if o is not None and not visible_is(o, 'me()', '_has'):
            r.e("CONTRACT: O%d needs visible=X('<copy src=\"me()\" trait=\"_has\"/>') (unused rows hide)" % i)
    if top.get('bt') is not None and not visible_is(top['bt'], 'me()', '_on'):
        r.e("CONTRACT: Bt needs visible=X('<copy src=\"me()\" trait=\"_on\"/>') (shown only for a quest that can be tracked)")


def copy_is(el, src, tr):
    return el is not None and el.tag == 'copy' and el.get('src') == src and el.get('trait') == tr


def is_copy(t, name, src, tr):
    """the trait is exactly one copy of src's trait"""
    v = trait(t, name)
    return v is not None and len(v) == 1 and copy_is(v[0], src, tr) and not (v.text or '').strip()


def placed(t, axis):
    """x / y is the look's AT(axis, n): _f<axis> x parent's _sz + parent's _o<axis> (- n)"""
    v = trait(t, axis)
    if v is None or len(v) not in (3, 4):
        return False
    ok = copy_is(v[0], 'me()', '_f' + axis) and v[1].tag == 'mul' and len(v[1]) == 1 and \
        copy_is(v[1][0], 'parent()', '_sz') and v[2].tag == 'add' and len(v[2]) == 1 and \
        copy_is(v[2][0], 'parent()', '_o' + axis)
    if len(v) == 4:
        ok = ok and v[3].tag in ('sub', 'add') and not len(v[3])
    return ok


def check_map(page, top, r):
    check_clicks(top, MAP_CLICK, r)
    # 0.46: the window is where the look puts it - plain numbers, a square on the page
    mw = top.get('mw')
    if mw is None or mw.tag != 'rect':
        return
    if not all(plain(mw, k) for k in ('x', 'y', 'width', 'height')):
        r.e('CONTRACT: Mw needs plain numbers x / y / width / height (the scripts that zoom, drag and pick read them)')
        return
    x0, y0, w0, h0 = [num_trait(mw, k) for k in ('x', 'y', 'width', 'height')]
    if w0 != h0 or w0 < 300 or x0 < 0 or y0 < PAGE_AREA[1] or x0 + w0 > W or y0 + h0 > PAGE_AREA[3]:
        r.e('CONTRACT: Mw is a square of 300 or more inside the page area (it is %g x %g at %g, %g)' % (w0, h0, x0, y0))
    if abs(num_trait(mw, '_sz', 0) - w0 * 1.25) > .01 or abs(num_trait(mw, '_ox', 0) + w0 * .125) > .01 or \
            abs(num_trait(mw, '_oy', 0) + w0 * .125) > .01:
        r.e('CONTRACT: Mw starts with _sz = 1.25 x its side, _ox = _oy = -0.125 x its side (%g, %g)' % (w0 * 1.25,
                                                                                                        -w0 * .125))
    for nm in MAP_CLICK:            # the buttons may not lie on the map window either
        t = top.get(nm.lower())
        if t is None or not plain(t, 'x') or not plain(t, 'y'):
            continue
        x, y, w, h = num_trait(t, 'x'), num_trait(t, 'y'), num_trait(t, '_hw', 0), num_trait(t, '_hh', 0)
        if x < x0 + w0 and x0 < x + w and y < y0 + h0 and y0 < y + h:
            r.e('CONTRACT: the click area of %s lies on the map window Mw (%g,%g %gx%g)' % (nm, x0, y0, w0, h0))
    if top.get('cb') is not None and not visible_is(top['cb'], 'parent()', '_sb'):
        r.e("CONTRACT: Cb needs visible='_sb' (shown only when the picked marker has an action)")
    for i in range(6):
        o = top.get('qo%d' % i)
        if o is not None and not visible_is(o, 'me()', '_has'):
            r.e("CONTRACT: Qo%d needs visible=X('<copy src=\"me()\" trait=\"_has\"/>') (unused rows hide)" % i)
    # names OVUM.dll and the scripts find by a search under Map / Mw: only the contract tiles may use them
    special = re.compile(r'^(mw|mi|pc|hr|hs|qt\d+|mk\d+|lt\d+)$', re.I)
    for t, p, _, _, _ in walk(page):
        nm = t.get('name') or ''
        if special.match(nm) and not (p == 'Mw' or (p.startswith('Mw/') and p.count('/') == 1)):
            r.e('CONTRACT: %s - the name %s is one the game finds by name in the map (another tile with it would be '
                'found instead): rename it' % (p, nm))
    if num_trait(mw, 'clipwindow') != 1:
        r.e('CONTRACT: Mw is a clip window (L.window)')
    v = trait(mw, 'visible')
    if v is None or len(v) != 2 or not copy_is(v[0], 'parent()', '_ok') or v[1].tag != 'eq' or (v[1].text or '').strip() != '1':
        r.e("CONTRACT: Mw needs visible=X('<copy src=\"parent()\" trait=\"_ok\"/><eq>1</eq>') (shown when there is a map)")
    for t, p, _, _, _ in walk(mw, path='Mw'):
        if num_trait(t, 'clips') != 1:
            r.e('CONTRACT: %s is in the map window and needs <clips>1</clips> (L.window adds it - raw XML?)' % p)
            break
    mi = kid(mw, 'Mi')
    if mi is not None and not (is_copy(mi, 'x', 'parent()', '_ox') and is_copy(mi, 'y', 'parent()', '_oy') and
                               is_copy(mi, 'width', 'parent()', '_sz') and is_copy(mi, 'height', 'parent()', '_sz')):
        r.e("CONTRACT: Mw/Mi keeps x / y / width / height = MAP_PIC (copies of Mw's _ox _oy _sz)")
    if mi is not None:
        v = trait(mi, 'visible')
        if v is None or len(v) != 2 or not copy_is(v[0], 'parent()', '_lm') or v[1].tag != 'eq' or \
                (v[1].text or '').strip() != '0':
            r.e("CONTRACT: Mw/Mi needs visible=WORLD_ONLY (hidden on the local map, Mw's _lm 1)")
    for i in range(25):             # the local map cell pictures: size = _fw / _fh x the picture size
        t = kid(mw, 'Lt%d' % i)
        if t is None:
            continue
        ok = True
        for dim, f in (('width', '_fw'), ('height', '_fh')):
            v = trait(t, dim)
            ok = ok and v is not None and len(v) == 2 and copy_is(v[0], 'me()', f) and v[1].tag == 'mul' and \
                len(v[1]) == 1 and copy_is(v[1][0], 'parent()', '_sz')
        if not ok:
            r.e('CONTRACT: Mw/Lt%d needs width / height = LT_W / LT_H (its _fw / _fh x Mw\'s _sz)' % i)
            break
    for nm, traits in MAP_PLACED.items():
        t = kid(mw, nm)
        if t is None:
            continue            # check_contract said so
        for tr in traits:
            if trait(t, tr) is None:
                r.e('CONTRACT: Mw/%s needs the trait %s' % (nm, tr))
        if not visible_is(t, 'me()', '_has'):
            r.e("CONTRACT: Mw/%s needs visible=USED (X('<copy src=\"me()\" trait=\"_has\"/>'))" % nm)
        if not placed(t, 'x') or not placed(t, 'y'):
            r.e("CONTRACT: Mw/%s needs x / y = AT('x', half width) / AT('y', half height) (it places itself on the map)"
                % nm)
        if r.err and nm.startswith('Mk'):
            break
    pc = kid(mw, 'Pc')
    n = kid(pc, 'A')
    if pc is not None and (n is None or n.tag != 'image' or not is_copy(n, 'rotateangle', 'parent()', '_rz')):
        r.e("CONTRACT: Mw/Pc needs an image child A with rotateangle = a copy of Pc's _rz (the way the player faces)")


def check_gear(top, r):
    check_clicks(top, GEAR_CLICK, r)
    mn = top.get('mn')
    if mn is not None:
        if not num_trait(mn, '_rw', 0) or not num_trait(mn, '_rh', 0):
            r.e('CONTRACT: Mn needs plain numbers _rw / _rh > 0 (the menu rows\' click area)')
        for i in range(6):
            row = kid(mn, 'R%d' % i)
            if row is None:
                continue
            for tr in ('_has', '_hov', '_act', '_en'):
                if trait(row, tr) is None:
                    r.e('CONTRACT: Mn/R%d needs the trait %s' % (i, tr))
            for ch, tag in (('L', 'text'), ('LH', 'text'), ('Ic', 'image')):
                if kid(row, ch) is None or kid(row, ch).tag != tag:
                    r.e('CONTRACT: Mn/R%d needs a %s child %s' % (i, tag, ch))
    isp = top.get('isp')
    if isp is not None:
        if not num_trait(isp, '_w', 0):
            r.e('CONTRACT: Isp needs a plain number _w > 0 (its click width)')
        # 0.41c: the 3D model's camera cut (GearI3d.gek -> OVUM.dll OVUM:IspPort) reads / writes these on Isp
        for tr in ('_vp', '_vl', '_vr', '_vt', '_vb', '_vok', '_rfh', '_rfl'):
            if trait(isp, tr) is None:
                r.e('CONTRACT: Isp needs the trait %s (the 3D model camera cut)' % tr)
        cls = kid(isp, 'Cls')
        if cls is not None and trait(cls, '_hov') is None:
            r.e('CONTRACT: Isp/Cls needs the trait _hov')
        rows = kid(isp, 'Rows')
        for i in range(16):
            k = kid(rows, 'K%d' % i) if rows is not None else None
            if k is None:
                r.e('CONTRACT: Isp/Rows needs the rect K%d' % i)
                break
            if trait(k, '_has') is None:
                r.e('CONTRACT: Isp/Rows/K%d needs the trait _has' % i)
            for ch, tag in (('Ic', 'image'), ('L', 'text'), ('V', 'text')):
                if kid(k, ch) is None or kid(k, ch).tag != tag:
                    r.e('CONTRACT: Isp/Rows/K%d needs a %s child %s' % (i, tag, ch))
    gi_dm = kid(top.get('gi'), 'Dm') if top.get('gi') is not None else None
    if gi_dm is not None:
        for tr in ('_on', '_ry', '_w', '_h'):
            if trait(gi_dm, tr) is None:
                r.e('CONTRACT: Gi/Dm needs the trait %s' % tr)
    ow = top.get('ow')
    if ow is not None:
        rows, ry, rh = num_trait(ow, '_rows', 0), num_trait(ow, '_ry', 0), num_trait(ow, '_rh', 0)
        if rows != int(rows or 0) or not 1 <= (rows or 0) <= 12 or ry is None or not rh or rh <= 0:
            r.e('CONTRACT: Ow needs plain numbers _rows (1..12) _ry and _rh > 0 (the rows of the OTHER list)')
        elif num_trait(ow, '_hh', 0) < ry + rows * rh - 0.01:
            r.e('CONTRACT: Ow _hh must cover _ry + _rows * _rh (the wheel / click area of its rows)')
        for i in range(12):
            w = kid(ow, 'W%d' % i)
            if w is None:
                continue
            for tr in ('_has', '_hov', '_sel', '_cw', '_ix', '_iy', '_iw', '_ih'):
                if trait(w, tr) is None:
                    r.e('CONTRACT: Ow/W%d needs the trait %s' % (i, tr))
            if kid(w, 'I') is None or kid(w, 'N') is None:
                r.e('CONTRACT: Ow/W%d needs an image child I and a text child N' % i)
    for nm in ['S%d' % i for i in range(11)] + ['Cd']:
        t = top.get(nm.lower())
        if t is not None and not all(num_trait(t, k, 0) is not None for k in ('_ix', '_iy')) or \
                t is not None and (num_trait(t, '_iw', 0) <= 0 or num_trait(t, '_ih', 0) <= 0):
            r.e('CONTRACT: %s needs plain numbers _ix _iy and _iw _ih > 0 (the item picture box)' % nm)
    cd = top.get('cd')
    ab = kid(cd, 'Ab')
    if ab is not None:
        for tr in ('_hov',) + CLICK:
            if trait(ab, tr) is None:
                r.e('CONTRACT: Cd/Ab needs the trait %s' % tr)
        if kid(ab, 'L') is None or kid(ab, 'L').tag != 'text':
            r.e('CONTRACT: Cd/Ab needs a text child L (EQUIP / UNEQUIP / USE)')
        if not plain(ab, 'x') or not plain(ab, 'y') or not num_trait(ab, '_hw', 0) or not num_trait(ab, '_hh', 0):
            r.e('CONTRACT: Cd/Ab needs plain x / y and _hw / _hh > 0 (its click area); Cd plain x / y too')
        if cd is not None and (not plain(cd, 'x') or not plain(cd, 'y')):
            r.e('CONTRACT: Cd needs plain numbers x / y (the action button\'s click area is read from it)')
    gi = top.get('gi')
    if gi is not None:
        cs, cols, rows = num_trait(gi, '_cs', 0), num_trait(gi, '_cols', 0), num_trait(gi, '_rows', 0)
        if not plain(gi, 'x') or not plain(gi, 'y'):
            r.e('CONTRACT: Gi needs plain numbers x / y (the grid\'s click area)')
        if not cs or cs < 20 or cols != int(cols or 0) or rows != int(rows or 0) or not 4 <= (cols or 0) <= 20 \
                or not 4 <= (rows or 0) <= 20:
            r.e('CONTRACT: Gi _cs (cell size >= 20) and whole numbers _cols / _rows 4..20')
        elif num_trait(gi, 'y', 0) + cs * rows > H or num_trait(gi, 'x', 0) + cs * cols > W:
            r.e('CONTRACT: the grid (%g x %g cells of %g from Gi\'s x / y) does not fit in the panel' % (cols, rows, cs))
        if kid_trait_clipwindow(gi) != '1':
            r.e('CONTRACT: Gi must be a clip window - L.window(...) (the long grid scrolls under it)')
        # 0.33: one item tile per one-cell item in the view plus the row scrolling in
        pool = int((cols or 0) * ((rows or 0) + 1))
        if pool > GEAR_POOL_MAX:
            r.e('CONTRACT: Gi _cols x (_rows + 1) = %d item tiles, at most %d' % (pool, GEAR_POOL_MAX))
        for i in range(min(pool, GEAR_POOL_MAX)):
            c = kid(gi, 'C%d' % i)
            if c is None or c.tag != 'rect':
                r.e('CONTRACT: Gi needs the item tiles C0..C%d (rects, _cols x (_rows + 1)) - C%d is missing' % (
                    pool - 1, i))
                break
            for tr in ('_has', '_ry', '_w', '_h', '_r', '_g', '_b', '_a', '_cv'):
                if trait(c, tr) is None:
                    r.e('CONTRACT: Gi/C%d needs the trait %s' % (i, tr))
                    break
            v = trait(c, 'visible')
            if v is None or not len(v) or v[0].get('src') != 'me()' or v[0].get('trait') != '_has':
                r.e("CONTRACT: Gi/C%d needs visible=X('<copy src=\"me()\" trait=\"_has\"/>')" % i)
            for k, kk in (('I', 'image'), ('K', 'text'), ('N', 'text')):
                if kid(c, k) is None or kid(c, k).tag != kk:
                    r.e('CONTRACT: Gi/C%d needs a child %s (%s)' % (i, k, kk))
            if r.err:
                break
        for f in ('Sf', 'Hf'):
            t = kid(gi, f)
            if t is not None:
                for tr in ('_w', '_h', '_on', '_ry'):
                    if trait(t, tr) is None:
                        r.e('CONTRACT: Gi/%s needs the trait %s' % (f, tr))


def kid_trait_clipwindow(t):
    v = trait(t, 'clipwindow')
    return (v.text or '').strip() if v is not None else ''


def check_panel(page, top, r):
    for n in PAGE_ROOTS:
        if n.lower() in top:
            r.e('CONTRACT: the panel may not have a tile named %s - that is a page\'s own tile in P' % n)
    for n in ('dim', 'gl', 'pl'):
        t = top.get(n)
        if t is None:
            continue
        nm = t.get('name')
        if not all(plain(t, k) for k in ('x', 'y', 'width', 'height')):
            r.e('CONTRACT: %s needs plain numbers x / y / width / height (the game sets them to the whole screen)' % nm)
    gl = top.get('gl')
    if gl is not None:
        fn = (trait(gl, 'filename').text if trait(gl, 'filename') is not None else '') or ''
        if fn.lower() != 'foreskin\\white.dds':
            r.e('CONTRACT: Gl keeps the texture FORESKIN\\white.dds (OVUM.dll puts the glass picture into it)')
        v = trait(gl, 'visible')
        if v is None or not len(v) or v[0].get('trait') != '_glok':
            r.e("CONTRACT: Gl needs visible='_glok' (shown only when OVUM.dll has a picture)")
        g = num_trait(gl, '_glr')
        if g is None or g != int(g) or not 1 <= g <= 6:
            r.e('CONTRACT: Gl _glr is a whole number 1..6 (how frosted)')


def walk(el, ox=0.0, oy=0.0, od=0.0, path=''):
    """(tile, path, abs x, abs y, abs depth) for every tile, in creation order"""
    for c in tiles_of(el):
        x = num_trait(c, 'x', 0.0) or 0.0
        y = num_trait(c, 'y', 0.0) or 0.0
        d = num_trait(c, 'depth', 0.0) or 0.0
        p = (path + '/' if path else '') + (c.get('name') or '?')
        yield c, p, ox + x, oy + y, od + d
        yield from walk(c, ox + x, oy + y, od + d, p)


def check_tiles(page, pname, env, assets, r):
    free = PAGES[pname][1]
    items = list(walk(page))
    order = {id(t): n for n, (t, _, _, _, _) in enumerate(items)}
    boxes = []
    for t, p, ax, ay, ad in items:
        nm = t.get('name') or ''
        if nm.lower() in TRAIT_NAMES:
            r.e('%s: a tile may not be named like a trait (%s) - the game would read its trait instead' % (p, nm))
        # a formula must start from a copy (or a plain number): the game works a formula out again whenever a
        # source changes and an operator first in line works on the OLD value - <add> first keeps adding
        # (0.31 TASKS picture grew and smeared after a few clicks)
        for tr in t:
            if tr.tag in TILES or not len(tr):
                continue
            head = tr[0]
            if head.tag != 'copy' and not (tr.text or '').strip():
                r.e('%s: <%s> starts with <%s> - start a formula with <copy .../> (the game re-works it on the old '
                    'value, so it keeps growing)' % (p, tr.tag, head.tag))
        # 0.33: an image without <zoom>-1</zoom> draws its texture at the texture's own size, cut by the tile
        # (0.32 HEALTH TREATMENT pictures came out cropped). A crop on purpose sets its own zoom.
        if t.tag == 'image' and t.find('zoom') is None:
            r.e('%s: image without <zoom> - the game draws the texture at its own size and cuts it; use <zoom>-1</zoom> '
                'to fit width / height' % p)
        # copies
        own = [el for tr in t if tr.tag not in TILES for el in tr.iter()]
        for el in own:
            if el.tag == 'copy' and el.get('src'):
                src = el.get('src')
                m = re.match(r'sibling\((.*)\)$', src)
                if m:
                    sib = next((c for c in tiles_of(parent_of(page, t)) if (c.get('name') or '') == m.group(1)), None)
                    if sib is None:
                        r.e('%s: <copy src="%s"> - no such sibling' % (p, src))
                    elif order[id(sib)] > order[id(t)]:
                        r.e('%s: <copy src="%s"> - that tile is made after this one (the game reads 0)' % (p, src))
                elif src.startswith('child('):
                    r.w('%s: <copy src="%s"> reads a tile made after this one' % (p, src))
                elif not re.match(r'(parent|me|screen)\(\)$', src):
                    r.w('%s: <copy src="%s"> is not checked here' % (p, src))
        if t.tag == 'text':
            st = trait(t, 'string')
            s = (st.text or '') if st is not None and not len(st) else ''
            if re.fullmatch(r'\s*-?\d+(\.\d+)?\s*', s or ''):
                r.e('%s: the string "%s" is only a number - the game does not draw it (add a letter, or let a '
                    'script set it)' % (p, s.strip()))
            f = trait(t, 'font')
            fv = (f.text or '').strip() if f is not None else ''
            if fv not in ('@F@', '@B@') and not re.fullmatch(r'[1-8]', fv):
                r.e("%s: font %r - use 'F', 'B' or 1-8" % (p, fv))
        if t.tag == 'image':
            fn = trait(t, 'filename')
            fn = (fn.text or '').strip() if fn is not None and not len(fn) else ''
            if fn:
                found = env.find_texture(fn) or art_png(env, fn)
                if not found and assets is not None:
                    found = assets.get('textures/' + fn.replace('\\', '/')) is not None
                if not found:
                    (r.e if assets is not None and assets_have_game(assets) else r.w)(
                        '%s: picture %s not found%s' % (p, fn, '' if assets is not None and assets_have_game(assets)
                                                        else ' here (no game folder - checked again on Bald\'s PC)'))
            w, h = num_trait(t, 'width'), num_trait(t, 'height')
            vis = trait(t, 'visible')
            always = vis is None
            if w is not None and h is not None:
                boxes.append((t, p, ax, ay, ax + w, ay + h, ad, always))
                if (w or h) and (ax < free[0] or ay < free[1] or ax + w > free[2] or ay + h > free[3]):
                    r.w('%s: %g,%g %gx%g reaches outside the %s area x %g..%g, y %g..%g' % (
                        p, ax, ay, w, h, 'panel' if pname == 'panel' else 'page', free[0], free[2], free[1], free[3]))
                if pname == 'panel' and ad >= 12 and min(w, h) > 4 and ax < PAGE_AREA[2] and PAGE_AREA[0] < ax + w \
                        and ay < PAGE_AREA[3] and PAGE_AREA[1] < ay + h:
                    r.w('%s: depth %g, %gx%g over the page area - it covers every page (keep frame plates below 12)'
                        % (p, ad, w, h))
        if t.tag == 'text':
            boxes.append((t, p, ax, ay, ax + 1, ay + 1, ad, trait(t, 'visible') is None))
    # depth: overlapping images at almost the same depth
    imgs = [b for b in boxes if b[0].tag == 'image']
    for i in range(len(imgs)):
        a = imgs[i]
        for b in imgs[i + 1:]:
            dd = abs(a[6] - b[6])
            if 0 < dd < 0.1 and a[2] < b[4] and b[2] < a[4] and a[3] < b[5] and b[3] < a[5]:
                r.e('%s (depth %g) and %s (depth %g) overlap less than 0.1 apart - keep layers 0.1 or more apart'
                    % (a[1], a[6], b[1], b[6]))
    n = len(items)
    if n > 900:
        r.w('%d tiles - the page opens slower with every tile (today\'s look has about 300)' % n)
    return n


def parent_of(page, tile):
    for el in page.iter():
        if tile in list(el):
            return el
    return page


def art_png(env, fn):
    m = re.match(r'(?i)FORESKIN\\Addons\\OVUM\\(.+)\.dds$', fn)
    return bool(m and os.path.isfile(os.path.join(env.art, m.group(1) + '.png')))


def assets_have_game(assets):
    return bool(assets._game_mods()) or bool(assets._bsa_index())


def check_scripts(env, files, r):
    paths = [os.path.join(env.gek_out, n) for n in files]
    lint = os.path.join(lookenv.REPO, 'tools', 'lint', 'gek_lint.py') if env.repo else os.path.join(HERE, 'gek_lint.py')
    if os.path.isfile(lint):
        p = subprocess.run([sys.executable, lint] + paths, capture_output=True, text=True)
        if p.returncode != 0 or ' 0 problem' not in p.stdout:
            r.e('gek_lint: ' + (p.stdout + p.stderr).strip()[-800:])
    else:
        r.w('gek_lint.py not found - lint skipped')
    for n, body in files.items():
        if len(body.encode('cp1252')) >= 15000:
            r.e('%s is %d bytes (keep each script under 15000)' % (n, len(body)))
        for ln in body.split('\r\n'):
            if len(ln) >= 500:
                r.e('%s: a line of %d characters (under 500)' % (n, len(ln)))
            if re.search(r'InjectUIComponent\s+"[^"]*"\s+"[^"]*[^ "]"', ln):
                r.e('%s: an InjectUIComponent format that does not end with a space: %s' % (n, ln.strip()[:120]))


VIEWS = ('notes', 'challenges', 'radio', 'records', 'reputation')       # SubBuild.gek's view numbers
VIEW_ROOTS = {'data': {'nt', 'cg', 'rd'}, 'overall': {'rc', 'rp'}}


# texts the page script sets right after the look (the comparison blanks them on both sides)
SCRIPT_SET = {'gear': (re.compile(r'^Q\d+$', re.I), 'Ky')}


def blank_script_set(pname, el, parent=''):
    if pname not in SCRIPT_SET:
        return
    rx, kid = SCRIPT_SET[pname]
    for c in tiles_of(el):
        if (c.get('name') or '').lower() == kid.lower() and rx.match(parent):
            st = trait(c, 'string')
            if st is not None:
                st.text = ''
        blank_script_set(pname, c, c.get('name') or '')


def run_game(env, looks, r):
    """build the panel + OVERALL with gekplay like the game does; compare each look's tiles with its XML"""
    exist = ['textures\\fonts\\FORESKIN_Bender.fnt', 'nvse\\plugins\\xfonts\\FORESKIN_EFT.txt',
             'textures\\fonts\\FORESKIN_Bender_Bold.fnt']
    pl = gekplay.Player(env.udf_dirs, env.ini_dirs, exists=exist)
    try:
        pl.run('OVUM\\Build.gek')
        pl.run('OVUM\\OvBuild.gek')
        if 'gear' in looks:
            pl.run('OVUM\\GearBuild.gek')
        if 'health' in looks:
            pl.run('OVUM\\HlBuild.gek')
        if 'skills' in looks:
            pl.run('OVUM\\SkBuild.gek')
        if 'tasks' in looks:
            pl.run('OVUM\\TkBuild.gek')
        if 'map' in looks:
            pl.run('OVUM\\MpBuild.gek')
        # 0.57: DATA and the views of DATA / OVERALL (SubBuild.gek's numbers)
        if any(n in looks for n in ('data', 'notes', 'challenges', 'radio')):
            pl.run('OVUM\\DtBuild.gek')
        for n, view in enumerate(VIEWS):
            if view in looks:
                if pl.run('OVUM\\SubBuild.gek', (n,)) != 1:
                    r.e('%s: SubBuild.gek says the view was not built' % view)
    except gekplay.GekError as e:
        r.e('the scripts did not run: %s' % e)
        return None
    # 0.59.1: a SetUIFloat / SetUIString of the build scripts on a trait no XML declared is lost in the game
    for where, path in pl.lost:
        r.e('%s: SetUI* on %s - that trait is not declared, the game drops the write' % (where, path))
    prefixes = tuple(lk.prefix.lower() for lk in looks.values())
    for where, path, xml in pl.injects:
        if os.path.basename(where.split(':')[0]).lower().startswith(prefixes):
            if not xml.endswith(' '):
                r.e('%s: inject string does not end with a space' % where)
            if len(xml.encode('cp1252')) >= 15000:
                r.e('%s: inject string of %d bytes (under 15000)' % (where, len(xml)))
    for pname, look in looks.items():
        path, _, contract = PAGES[pname]
        page = pl.ui.tile(path)
        if page is None:
            r.e('%s: the page tile %s was not built' % (pname, path.split('/')[-1]))
            continue
        probe = next(iter(contract))
        if pl.ui.tile(path + '/' + probe) is None:
            r.e('%s.gek did not build the %s look (no %s) - log: %s' % (look.prefix, pname, probe,
                                                                      ' | '.join(pl.log[-3:])))
            continue
        # the look's own XML, fonts as the scripts put them (Bender 27 / 28 here)
        want = ET.fromstring('<O>' + look.xml().replace('@F@', '27').replace('@B@', '28') + '</O>')
        # the pages in the panel, the views in DATA / OVERALL (0.57) are looks of their own
        roots = {n.lower() for n in PAGE_ROOTS} if pname == 'panel' else VIEW_ROOTS.get(pname, set())
        got = [c for c in tiles_of(page) if (c.get('name') or '').lower() not in roots]
        for el in (want, page):
            blank_script_set(pname, el)
        got_lines = sum((gekplay.canon(c) for c in got), [])
        want_lines = sum((gekplay.canon(c) for c in tiles_of(want)), [])
        if got_lines != want_lines:
            import difflib
            d = list(difflib.unified_diff(want_lines, got_lines, 'look file', 'scripts', lineterm='', n=0))
            r.e('%s: the generated scripts do not build exactly the look\'s tiles:\n    ' % pname
                + '\n    '.join(d[:20]))
    return pl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('look', nargs='*', help='look files (default: %s)' % ', '.join(make.LOOKS))
    ap.add_argument('--out')
    a = ap.parse_args()
    r = Report()
    try:
        made = make.make_all(a.out, quiet=True, paths=a.look or None)
    except (ValueError, SyntaxError, NameError, TypeError, AttributeError) as e:
        print('ERROR in the look file: %s: %s' % (type(e).__name__, e))
        return 1
    env = lookenv.Env(a.out)
    try:
        sys.path.insert(0, HERE)
        import fnvdraw
        assets = fnvdraw.Assets(env.cache)
    except Exception:
        assets = None
    looks = {}
    for pname, (look, files, gdir, xml_path) in made.items():
        if pname not in PAGES:
            r.e('%s: check.py does not know the page %r yet' % (look.source, pname))
            continue
        looks[pname] = look
        page = ET.fromstring('<O>' + open(xml_path, encoding='cp1252').read().split('-->', 1)[1] + '</O>')
        mark = len(r.err), len(r.warn)
        check_contract(page, pname, r)
        n = check_tiles(page, pname, env, assets, r)
        check_scripts(env, files, r)
        print('%s: %d tiles, %d script file(s)' % (os.path.basename(look.source), n, len(files)))
        r.err[mark[0]:] = ['%s: %s' % (pname, x) for x in r.err[mark[0]:]]
        r.warn[mark[1]:] = ['%s: %s' % (pname, x) for x in r.warn[mark[1]:]]
    run_game(env, looks, r)
    for w in r.warn:
        print('  warning: ' + w)
    for e in r.err:
        print('  ERROR: ' + e)
    print('OK - nothing that breaks the game' if not r.err else '%d error(s) - fix them before it goes into the game'
          % len(r.err))
    return 1 if r.err else 0


if __name__ == '__main__':
    sys.exit(main())
