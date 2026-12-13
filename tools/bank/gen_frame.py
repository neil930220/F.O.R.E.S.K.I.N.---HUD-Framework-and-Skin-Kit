#!/usr/bin/env python3
"""Generate the static B.A.N.K. BarterMenu include and its UIO entry.

All named elements exist when the game creates the menu. Keep the fixed hit
boxes in sync with Tick.gek and GridIn.gek. Page.gek and Tray.gek reuse the
slot and row pools. Decorations only read existing traits.
"""
from pathlib import Path

SOLID = r'interface\shared\solid.dds'
DOWN = r'interface\shared\line\fade_to_bottom.dds'
LEFT = r'interface\shared\line\fade_to_left.dds'
RIGHT = r'interface\shared\line\fade_to_right.dds'
CUT = r'interface\stats\cond_triangle.dds'
HIDDEN = '<visible>0</visible>'
PAR = '<copy src="parent()" trait="%s"/>'


# ==== STYLES ==================================================================================================
# One shared layout, one file per style: bank/menus/prefabs/BANK/Frame_<key>.xml and
# bank/Config/FORESKIN/Addons/BANK/Style_<key>.ini. ACTIVE is also written as Frame.xml (the file UIO includes) and
# style.ini (the file the scripts read when a trade menu opens). Switching = install the other pair + restart.
STYLE_NAMES = {'A': 'EFT Classic', 'C': 'Mojave Edition'}
ACTIVE = 'A'

# PALETTE: the static colours frame() builds the tiles with (0xRRGGBB). Same keys in every style.
PALETTE = {
    'A': dict(WHITE=0xFCFCF7, PAPER=0xE3E3DC, DIM=0xB5B6AD, EDGE=0x52524D, LINE=0x292927, PANEL=0x171716,
              TAB=0x50504B, DARK=0x10100F, STRIP=0x1B1B19),
    'C': dict(WHITE=0xFCFCF7, PAPER=0xE3E3DC, DIM=0xB5B6AD, EDGE=0x52524D, LINE=0x292927, PANEL=0x171716,
              TAB=0x50504B, DARK=0x10100F, STRIP=0x1B1B19),
}

# RUNTIME: the colours the SCRIPTS set while the menu is open (0xRRGGBB), written to Style_<key>.ini [Runtime] and
# read by Make.gek at every trade open. 0 or a missing key = the built-in default (the values of style A below).
#   SearchBox / SearchBoxFocus     the search field StQ, unfocused / focused          (Search.gek)
#   SearchText / SearchTextActive  its text StQt: the dim placeholder / typed text    (Search.gek)
#   CellCat0 .. CellCat8           grid cell background B per S.A.C.K. category       (Page.gek)
#                                  0 none, 1 blue, 2 yellow, 3 black, 4 grey, 5 orange, 6 purple, 7 green, 8 red
RUNTIME = {
    'A': dict(SearchBox=0x101112, SearchBoxFocus=0x2C2E28, SearchText=0x787A78, SearchTextActive=0xE6D28C,
              CellCat0=0x3C3E3D, CellCat1=0x162634, CellCat2=0x363216, CellCat3=0x080808, CellCat4=0x282828,
              CellCat5=0x422814, CellCat6=0x2E1C3E, CellCat7=0x18301C, CellCat8=0x3E1616),
    'C': dict(SearchBox=0x101112, SearchBoxFocus=0x2C2E28, SearchText=0x787A78, SearchTextActive=0xE6D28C,
              CellCat0=0x3C3E3D, CellCat1=0x162634, CellCat2=0x363216, CellCat3=0x080808, CellCat4=0x282828,
              CellCat5=0x422814, CellCat6=0x2E1C3E, CellCat7=0x18301C, CellCat8=0x3E1616),
}

TRAITS = ["_st 1", "_on 0", "_dll 0", "_disc 0", "_bm 0", "_sm 0", "_tab 0", "_mp 0", "_hz 0", "_quit 0", "_tk 0",
          "_fc 0", "_md 3", "_ow 0", "_kq 1", "_ox 0", "_oy 0",
          # M3: drag state (0 idle, 1 pressed, 2 dragging), item, press point, right button, caps
          "_dg 0", "_dj -1", "_dx 0", "_dy 0", "_rq 0", "_pc 0", "_tc 0",
          # M4: FORESKIN:BuyPerk in / out
          "_pfh 0", "_pfl 0", "_pa 0", "_pok 0"]



def rgb(c):
    return f'<red>{c >> 16}</red><green>{c >> 8 & 255}</green><blue>{c & 255}</blue>'


def box(n, x, y, w, h, c, a, d, extra='', tex=SOLID):
    return (f'<image name="{n}"><filename>{tex}</filename><systemcolor>0</systemcolor>{rgb(c)}'
            f'<alpha>{a}</alpha><x>{x}</x><y>{y}</y><width>{w}</width><height>{h}</height>'
            f'<zoom>-1</zoom><depth>{d}</depth>{extra}</image>')


def txt(n, x, y, s, z, j, c, font, d=30, extra=''):
    return (f'<text name="{n}"><string>{s}</string><font>{font}</font><justify>{j}</justify>'
            f'<systemcolor>0</systemcolor>{extra}{rgb(c)}<alpha>255</alpha><x>{x}</x><y>{y}</y>'
            f'<zoom>{z}</zoom><depth>{d}</depth></text>')


def icon(x, y, w, h, alpha, tint=None):
    # Page.gek / Drag.gek replace the placeholder before showing the slot.
    # Tone down bright inventory art beneath the white numerals without
    # changing the alpha used to signal items already in the tray.
    colour = '<systemcolor>0</systemcolor>' + rgb(tint) if tint is not None else ''
    return (f'<image name="I"><filename>{SOLID}</filename>{colour}<alpha>{alpha}</alpha><x>{x}</x><y>{y}</y>'
            f'<width>{w}</width><height>{h}</height><zoom>-1</zoom><depth>2</depth></image>')


def sibling(name, trait):
    return f'<copy src="sibling({name})" trait="{trait}"/>'



def frame(style):
    """All tiles of one style -> list of XML lines. Tile names, parents, "_" traits, positions, sizes, depth and
    visible of the functional tiles must be the same in every style (scripts and hit tests depend on them); only
    colours, fonts, textures and the decoration tiles (trim(...), new unique names) may differ."""
    P = PALETTE[style]
    WHITE, PAPER, DIM, EDGE, LINE, PANEL, TAB, DARK, STRIP = (P[k] for k in (
        'WHITE', 'PAPER', 'DIM', 'EDGE', 'LINE', 'PANEL', 'TAB', 'DARK', 'STRIP'))
    BOX = [  # name x y w h colour alpha depth
        # Make.gek keeps BM_ButtonB alive behind the frame for the stock cancel path.
        ("Bg", 0, 0, 1640, 880, 0x0A0A09, 255, 1), ("TtlBar", 0, 0, 1640, 46, STRIP, 255, 2),
        ("EscB", 1480, 6, 150, 34, TAB, 255, 3),
        ("TrPl", 20, 60, 640, 800, PANEL, 255, 2), ("TrHd", 20, 60, 640, 36, STRIP, 255, 3),
        ("TrF", 610, 96, 50, 764, DARK, 255, 3),
        ("TbB", 680, 60, 138, 44, 0x282825, 255, 3), ("TbS", 822, 60, 138, 44, 0x282825, 255, 3),
        ("TbOn", 680, 100, 138, 4, PAPER, 255, 4), ("Deal", 680, 114, 280, 56, 0x494943, 255, 3),
        ("DlPl", 680, 180, 280, 680, PANEL, 255, 2),
        ("StPl", 980, 60, 640, 800, PANEL, 255, 2), ("StHd", 980, 60, 640, 36, STRIP, 255, 3),
        ("StQ", 1400, 64, 210, 28, 0x101112, 255, 4), ("StF", 980, 96, 50, 764, DARK, 255, 3),
        ("Hov", 0, 0, 10, 10, 0xFFFFF4, 21, 20),
    ]
    TXT = [  # name x y string zoom justify colour font
        ("Logo", 20, 10, "B.A.N.K.", 57, 1, WHITE, 8), ("Ttl", 170, 12, ".", 82, 1, PAPER, 1),
        ("Esc", 1555, 11, "LEAVE", 44, 2, WHITE, 8),
        ("TrT", 32, 66, "SHOWCASE", 48, 1, WHITE, 8), ("TrR", 596, 68, "REFRESH STORE", 68, 4, DIM, 2),
        ("TbBt", 749, 70, "BUY", 46, 2, WHITE, 8), ("TbSt", 891, 70, "SELL", 46, 2, WHITE, 8),
        ("DealT", 820, 126, "DEAL!", 60, 2, WHITE, 8), ("DlT", 820, 500, "DRAG ITEMS HERE", 42, 2, DIM, 8),
        ("Info", 690, 190, "hover an item", 58, 1, PAPER, 2), ("DlSum", 820, 826, " ", 48, 2, WHITE, 8),
        ("DlCap", 820, 796, " ", 55, 2, DIM, 2), ("DlWarn", 820, 772, " ", 31, 2, 0xFF8570, 8),
        ("StT", 1040, 66, "STASH", 48, 1, WHITE, 8),
        # Font 5 fits the 20-character query and the caret before the X hit area.
        ("StQt", 1410, 68, "SEARCH", 48, 1, 0x787A78, 5),
        ("StQx", 1596, 67, "X", 70, 2, PAPER, 1),
    ]
    out = ['<!-- B.A.N.K. frame, static include of BarterMenu (tools/bank/gen_frame.py writes this file). Hidden until',
           '     BANK\\Make.gek shows it. -->',
           '<rect name="BANK"><locus>1</locus><visible>0</visible><x>0</x><y>0</y><width>1640</width><height>880</height>'
           '<depth>150</depth>']
    for t in TRAITS:
        k, v = t.split()
        out.append(f'\t<{k}>{v}</{k}>')
    for args in BOX:
        out.append('\t' + box(*args, extra=HIDDEN if args[0] == 'Hov' else ''))
    for args in TXT:
        extra = {'Info': '<wrapwidth>262</wrapwidth>', 'StQx': HIDDEN}.get(args[0], '')
        out.append('\t' + txt(*args, extra=extra))


    def trim(n, x, y, w, h, colour, alpha=255, depth=4, tex=SOLID):
        out.append('\t' + box(n, x, y, w, h, colour, alpha, depth, tex=tex))


    # Cond_triangle contains an upper-left wedge in 11 of its 16 texels.
    # Only the small ends need this texture. The solid part stays crisp at any scale.
    for name, x, y, w, h in (('Brand', 0, 0, 135, 46), ('Show', 20, 60, 146, 36), ('Store', 1030, 60, 96, 36)):
        trim(name + 'Band', x, y, w, h, TAB)
        trim(name + 'Cut', x + w, y, 28, round(h * 16 / 11), TAB, tex=CUT)
    trim('ExitCut', 1480, 6, 24, 49, STRIP, tex=CUT)
    trim('BarEdge', 0, 45, 1640, 1, 0x85857B, 150, 5)
    trim('QueryRim', 1399, 63, 212, 30, 0x64645C, 255, 3.5)
    trim('QueryLine', 1400, 91, 210, 1, DIM, 180, 5)

    # The wash follows the script-controlled underline. The arrows use the stock
    # barter textures, whose visible art occupies about 2/3 x 1/2 of each canvas.
    trim('TabWash', sibling('TbOn', 'x'), 60, 138, 40, PAPER, 86, 4, DOWN)
    trim('BuyMark', 698, 74, 30, 28, WHITE, 224, 5, r'interface\barter\barter_arrow_buy_on.dds')
    trim('SellMark', 839, 74, 30, 28, WHITE, 224, 5, r'interface\barter\barter_arrow_sell_on.dds')
    trim('DealLight', 680, 114, 280, 56, PAPER, 38, 4, DOWN)
    trim('DealEdge', 680, 114, 280, 1, DIM, 210, 5)
    trim('DealFoot', 680, 169, 280, 1, 0x77776F)
    trim('DealLeft', 680, 115, 1, 54, 0x828279)
    trim('DealRight', 959, 115, 1, 54, 0x828279)

    # The tray grid follows the 40-unit row pitch. Keep the info and settlement
    # lines outside the grid. A dragged item lights the drop area at its rim.
    trim('TrayInfo', 681, 181, 278, 56, 0x272725, 255, 3, DOWN)
    for i in range(1, 5):
        trim(f'TrayV{i}', 680 + 56 * i, 237, 1, 520, 0x232321, depth=3)
    for i in range(14):
        trim(f'TrayH{i}', 681, 237 + 40 * i, 278, 1, LINE if 0 < i < 13 else EDGE, depth=3)
    trim('SumBand', 681, 820, 278, 39, 0x373733, 255, 3, LEFT)
    trim('SumEdge', 681, 820, 278, 1, EDGE)
    for name, x, y, w, h in (('Top', 680, 180, 280, 1), ('Bottom', 680, 859, 280, 1),
                             ('Left', 680, 181, 1, 678), ('Right', 959, 181, 1, 678)):
        trim('Tray' + name, x, y, w, h, PAPER, PAR % '_dg' + '<mul>73</mul><add>72</add>', 5)

    # Both grids keep the same 80 reusable slots. Page.gek sets B's category
    # colour and I's picture/alpha. No extra per-item tiles or runtime components.
    SLOT = ('<rect name="C%d"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><_ix>4</_ix><_iy>4</_iy><_iw>48</_iw>'
            '<_ih>48</_ih><visible>0</visible><depth>4</depth>'
            + box('B', 1, 1, PAR % '_w' + '<add>-1</add>', PAR % '_h' + '<add>-1</add>', 0x3C3E3D, 164, 1)
            + icon(PAR % '_ix', PAR % '_iy', PAR % '_iw', PAR % '_ih', 255, 0xC9C9C9)
            + txt('P', 4, 1, '.', 32, 1, WHITE, 8, 5)
            + txt('N', PAR % '_w' + '<add>-4</add>', PAR % '_h' + '<add>-19</add>', '.', 29, 4, 0xD3D8D4, 8, 5)
            + '</rect>')
    for L, gx, fx in (("T", 20, 610), ("S", 1030, 980)):
        out.append(f'\t<rect name="{L}"><locus>1</locus><x>{gx}</x><y>96</y><depth>5</depth><_pg>0</_pg><_pgn>1</_pgn>'
                   f'<_ft>0</_ft><_hj>-1</_hj><_cnt>0</_cnt>')
        for i in range(11):
            out.append('\t\t' + box(f'V{i}', i * 56, 0, 1, 728, EDGE if i in (0, 10) else LINE, 255, 3))
        for i in range(14):
            out.append('\t\t' + box(f'H{i}', 0, i * 56, 561, 1, EDGE if i in (0, 13) else LINE, 255, 3))
        for k in range(80):
            out.append('\t\t' + SLOT % k)
        out.append('\t\t' + box('Hv', 0, 0, 56, 56, 0xF4F5EA, 33, 8, HIDDEN))

        # One outline per grid, bound to the whole item even for multi-cell icons.
        hx, hy, hw, hh = (sibling('Hv', key) for key in ('x', 'y', 'width', 'height'))
        right = hx + '<add src="sibling(Hv)" trait="width"/><sub>1</sub>'
        bottom = hy + '<add src="sibling(Hv)" trait="height"/><sub>1</sub>'
        for name, x, y, w, h in (('Top', hx, hy, hw, 1), ('Bottom', hx, bottom, hw, 1),
                                 ('Left', hx, hy, 1, hh), ('Right', right, hy, 1, hh)):
            out.append('\t\t' + box('Rim' + name, x, y, w, h, WHITE, 215, 9,
                                    '<visible>' + sibling('Hv', 'visible') + '</visible>'))

        # Pack.gek clamps _pgn to at least one. Page numbers are zero-based.
        step = '<copy>728</copy><div src="parent()" trait="_pgn"/>'
        out.append('\t\t' + box('Rail', 564, 0, 5, 728, 0x080808, 255, 2))
        out.append('\t\t' + box('Thumb', 564, step + '<mul src="parent()" trait="_pg"/>', 5, step, PAPER, 235, 3,
                                '<visible>' + PAR % '_pgn' + '<gt>1</gt></visible>'))
        out.append('\t\t' + box('Shade', 1, 1, 559, 727, 0x686867, 14, 2, tex=DOWN))
        out.append('\t</rect>')

        for i, lab in enumerate(("ALL", "WPN", "AMMO", "GEAR", "AID", "MISC")):
            out.append('\t' + box(f'{L}F{i}', fx, 96 + i * 60, 50, 56, 0x343431, 255, 4))
            out.append('\t' + txt(f'{L}F{i}t', fx + 25, 114 + i * 60, lab, 42 if lab == "AMMO" else 48, 2, PAPER, 1))
        out.append('\t' + box(f'{L}FOn', fx, 96, 4, 56, WHITE, 255, 5))
        out.append('\t' + txt(f'{L}Pg', gx + 280, 830, "1 / 1", 66, 2, PAPER, 1))
        trim(L + 'FilterLight', fx + 4, sibling(L + 'FOn', 'y'), 46, 56, PAPER, 82, 5, RIGHT)
        trim(L + 'PageLeft', gx + 40, 841, 191, 1, DIM, 104, 4, LEFT)
        trim(L + 'PageRight', gx + 330, 841, 191, 1, DIM, 104, 4, RIGHT)

    # Tray.gek fills R0..R12. Drag.gek controls the ghost.
    for i in range(13):
        out.append(f'\t<rect name="R{i}"><locus>1</locus><x>686</x><y>{240 + i * 40}</y><visible>0</visible><depth>6</depth>'
                   + box('B', 0, 0, 268, 36, 0x303433, 242, 1)
                   + txt('Nm', 8, 6, '.', 54, 1, PAPER, 2, 3, '<wrapwidth>190</wrapwidth>')
                   + txt('Pr', 262, 6, '.', 36, 4, WHITE, 8, 3) + '</rect>')
    out.append('\t<rect name="Gh"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><visible>0</visible><depth>60</depth>'
               + box('B', 0, 0, PAR % '_w', PAR % '_h', 0xBDC5B9, 53, 1)
               + icon(4, 4, PAR % '_w' + '<add>-8</add>', PAR % '_h' + '<add>-8</add>', 210) + '</rect>')
    out.append('</rect>')
    return out


root = Path(__file__).resolve().parents[2] / 'bank'
cfg = root / 'Config/FORESKIN/Addons/BANK'
cfg.mkdir(parents=True, exist_ok=True)
for key in STYLE_NAMES:
    xml = '\n'.join(frame(key)) + '\n'
    ini = (f'; B.A.N.K. style {key} - {STYLE_NAMES[key]} (tools/bank/gen_frame.py writes this file)\n[Runtime]\n'
           + ''.join(f'{k}={v}\n' for k, v in RUNTIME[key].items()))
    names = [('menus/prefabs/BANK/Frame_%s.xml' % key, xml), ('Config/FORESKIN/Addons/BANK/Style_%s.ini' % key, ini)]
    if key == ACTIVE:
        names += [('menus/prefabs/BANK/Frame.xml', xml), ('Config/FORESKIN/Addons/BANK/style.ini', ini)]
    for rel, text in names:
        with (root / rel).open('w', encoding='ascii', newline='\r\n') as f:
            f.write(text)
with (root / 'uio/public/BANK.txt').open('w', encoding='ascii', newline='\r\n') as f:
    f.write('BANK\\Frame.xml::BarterMenu\ntrue\n')
print('ok - styles', ', '.join(STYLE_NAMES), '- active', ACTIVE)
