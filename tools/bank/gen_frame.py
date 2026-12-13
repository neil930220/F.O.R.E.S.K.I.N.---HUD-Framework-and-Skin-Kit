#!/usr/bin/env -S python3
"""Build both static B.A.N.K. BarterMenu skins with the Python 3 standard library.

Run with python3 tools/bank/gen_frame.py at the repo root. Each Frame_<key>.xml
belongs with Style_<key>.ini. The active pair is also written under the two
names used by UIO and Make.gek. All artwork is defined here, never in scripts.
"""
from pathlib import Path

STYLE_NAMES = {'A': 'EFT Classic', 'C': 'Mojave Edition'}
ACTIVE = 'A'

# 0xRRGGBB in Python, decimal in the INIs. Keep the first 13 names in Make.gek
# order: *BkSty[0..3] for Search.gek, [4..12] for Page.gek. A zero RGB value
# means "use fallback" to that reader. Categories: default, blue, yellow,
# black, grey, orange, purple, green, red.
#
# The other keys are also exported for script readers. Use them directly in
# the XML so those colours work with the original 13-key script as well.
# Accent -> TbOn and the filter indicators, HoverVeil -> Hov, WarningText ->
# DlWarn. DealNormal is the base, DealHover and DealDisabled are static faces.
RUNTIME = {
    'A': dict(
        SearchBox=0x0B0C0D, SearchBoxFocus=0x293E4B, SearchText=0xC0C0BB, SearchTextActive=0xFFFFFF,
        CellCat0=0x323436, CellCat1=0x203542, CellCat2=0x474322, CellCat3=0x0A0B0B,
        CellCat4=0x292D30, CellCat5=0x51321F, CellCat6=0x3B2844, CellCat7=0x293C24, CellCat8=0x4A2521,
        Accent=0xD4D4CE, HoverVeil=0xFFFCEE, WarningText=0xFF7661,
        DealNormal=0x392D09, DealHover=0x685015, DealDisabled=0x1D1E1D,
    ),
    'C': dict(
        SearchBox=0x0C120D, SearchBoxFocus=0x423514, SearchText=0xC2AF74, SearchTextActive=0xFFE599,
        CellCat0=0x3D4027, CellCat1=0x1D3939, CellCat2=0x544418, CellCat3=0x0B100B,
        CellCat4=0x35382E, CellCat5=0x593419, CellCat6=0x442A39, CellCat7=0x2E4820, CellCat8=0x53241A,
        Accent=0xFFC34F, HoverVeil=0xFFCB62, WarningText=0xFF8860,
        DealNormal=0x634316, DealHover=0x865A17, DealDisabled=0x2D301D,
    ),
}

PALETTE = {
    'A': dict(
        WHITE=0xFFFFFF, PAPER=0xECECE8, DIM=0xC2C3BD, COUNT=0xCECEC8,
        EDGE=0x585956, LINE=0x303132, PANEL=0x141516, TAB=0x454641, DARK=0x0C0D0E,
        STRIP=0x181919, BACK=0x080909, SWITCH=0x1A1B1A, FILTER=0x303130, BAR=0x747571,
        INPUT_RIM=0x767975, BUTTON_FOOT=0x8C804F, BUTTON_SIDE=0xA39463, INFO=0x252622,
        LANE=0x252628, SUMMARY=0x56451A, ROW=0x292B2B, RAIL=0x080809, SHADE=0x666663,
        ICON=0xDADADA, HIGHLIGHT=0xFFFFF4, GHOST=0xC2C7BE, PRICE=0xFFFFFF,
        SILVER=0xA8A9A5, GOLD=0xF3CE57, BRASS=0xCEB572, EXIT=0x304553,
        INK=0x1B1C19, KEY_INK=0xD9D9D4,
    ),
    'C': dict(
        WHITE=0xFFE6A0, PAPER=0xF1DC9B, DIM=0xD2BB7F, COUNT=0xECDFAB,
        EDGE=0x756740, LINE=0x353B24, PANEL=0x12190F, TAB=0x554827, DARK=0x0E140C,
        STRIP=0x272B1C, BACK=0x0A0E08, SWITCH=0x323523, FILTER=0x363A25, BAR=0xCEAA5A,
        INPUT_RIM=0x9E8647, BUTTON_FOOT=0x3B2C12, BUTTON_SIDE=0xB68B3D, INFO=0x313824,
        LANE=0x2A311C, SUMMARY=0x54421B, ROW=0x313922, RAIL=0x090E08, SHADE=0x64652E,
        ICON=0xCCC4AB, HIGHLIGHT=0xFFD676, GHOST=0xF7B84A, PRICE=0xFFDA74,
        PHOSPHOR=0xEDC962, BRASS=0xBC984D, LIP=0x817544, RECESS=0x070A05, STEEL=0x55563A,
    ),
}

# Unlisted opacities default to 255. The tray rim is base + drag * _dg.
ALPHAS = {
    'A': dict(veil=20, cell=188, hover=36, outline=235, ghost=53, row=248, shade=16,
              tab=206, filter=36, thumb=235, page=104, bar=150, input=180, arrow=240,
              gloss=15, lip=220, rim=72, drag=73, metal=145, reflection=52,
              key=242, tag=196, edge=180, sheen=42, gold=74),
    'C': dict(veil=25, cell=193, hover=41, outline=236, ghost=67, row=249, shade=21,
              tab=75, filter=80, thumb=252, page=146, bar=216, input=220, arrow=240,
              gloss=31, lip=245, rim=101, drag=69, metal=218, reflection=54, scan=10, slot=186),
}

# (FNV font slot, zoom percent). Font 8 is for capitals and digits only.
# Font 5 at 48% fits the 20-character query plus caret before the clear X.
# Filter = TF0t..TF5t / SF0t..SF5t, AmmoFilter = TF2t / SF2t, Page = TPg / SPg.
# P and N are slot price / quantity, Nm and Pr are tray name / line total.
FONTS = {
    'A': dict(Logo=(8, 57), Ttl=(1, 82), Esc=(8, 44), TrT=(8, 48), TrR=(2, 68),
              TbBt=(8, 43), TbSt=(8, 43), DealT=(8, 48), DealQuote=(8, 28), DlT=(8, 42), Info=(2, 58),
              DlSum=(8, 48), DlCap=(2, 55), DlWarn=(8, 31), StT=(8, 48), StQt=(5, 48),
              StQx=(1, 70), Filter=(8, 32), AmmoFilter=(8, 29), Page=(1, 66),
              P=(8, 29), N=(1, 44), Nm=(2, 54), Pr=(8, 36)),
    'C': dict(Logo=(8, 58), Ttl=(5, 81), Esc=(5, 88), TrT=(8, 48), TrR=(5, 65),
              TbBt=(5, 89), TbSt=(5, 89), DealT=(8, 61), DlT=(5, 76), Info=(2, 58),
              DlSum=(8, 48), DlCap=(2, 55), DlWarn=(8, 31), StT=(8, 48), StQt=(5, 48),
              StQx=(5, 79), Filter=(5, 56), AmmoFilter=(5, 55), Page=(5, 80),
              P=(8, 32), N=(5, 55), Nm=(2, 54), Pr=(5, 61)),
}

# All paths are relative to textures\ in Fallout - Textures2.bsa.
SOLID = r'interface\shared\solid.dds'
DOWN = r'interface\shared\line\fade_to_bottom.dds'
LEFT = r'interface\shared\line\fade_to_left.dds'
RIGHT = r'interface\shared\line\fade_to_right.dds'
CUT = r'interface\stats\cond_triangle.dds'
BUY = r'interface\barter\barter_arrow_buy_on.dds'
SELL = r'interface\barter\barter_arrow_sell_on.dds'
TYPE_ICONS = ('smallguns', 'ammoswap', 'bodywear', 'surgerykit', 'repair_kit')
TEXTURES = {
    'A': dict(solid=SOLID, down=DOWN, left=LEFT, right=RIGHT, cut=CUT, buy=BUY, sell=SELL,
              tab=DOWN, filter=RIGHT, summary=LEFT,
              cap=r'interface\icons\pipboyimages\items\items_nuka_cola_cap.dds',
              **{key: fr'interface\icons\typeicons\hot_keys_icon_{key}.dds' for key in TYPE_ICONS}),
    'C': dict(solid=SOLID, down=DOWN, left=LEFT, right=RIGHT, cut=CUT, buy=BUY, sell=SELL,
              tab=RIGHT, filter=DOWN, summary=DOWN),
}
TRAITS = ["_st 1", "_on 0", "_dll 0", "_disc 0", "_bm 0", "_sm 0", "_tab 0", "_mp 0", "_hz 0", "_quit 0", "_tk 0",
          "_fc 0", "_md 3", "_ow 0", "_kq 1", "_ox 0", "_oy 0",
          # M3: drag state (0 idle, 1 pressed, 2 dragging), item, press point, right button, caps
          "_dg 0", "_dj -1", "_dx 0", "_dy 0", "_rq 0", "_pc 0", "_tc 0",
          # M4: FORESKIN:BuyPerk in / out
          "_pfh 0", "_pfl 0", "_pa 0", "_pok 0"]

HIDDEN = '<visible>0</visible>'
PAR = '<copy src="parent()" trait="%s"/>'
GRIDS = (('T', 20, 610), ('S', 1030, 980))
BADGES = (('Brand', 0, 0, 135, 46), ('Show', 20, 60, 146, 36), ('Store', 1030, 60, 96, 36))

# Shared geometry. Click rectangles are also hard-coded in Tick.gek and GridIn.gek.
# Images: name, x, y, w, h, colour key, alpha or alpha key, depth, [texture], [extra XML].
BOX = (
    ('Bg', 0, 0, 1640, 880, 'BACK', 255, 1), ('TtlBar', 0, 0, 1640, 46, 'STRIP', 255, 2),
    ('EscB', 1480, 6, 150, 34, 'TAB', 255, 3),
    ('TrPl', 20, 60, 640, 800, 'PANEL', 255, 2), ('TrHd', 20, 60, 640, 36, 'STRIP', 255, 3),
    ('TrF', 610, 96, 50, 764, 'DARK', 255, 3),
    ('TbB', 680, 60, 138, 44, 'SWITCH', 255, 3), ('TbS', 822, 60, 138, 44, 'SWITCH', 255, 3),
    ('TbOn', 680, 100, 138, 4, 'Accent', 255, 4), ('Deal', 680, 114, 280, 56, 'DealNormal', 255, 3),
    ('DlPl', 680, 180, 280, 680, 'PANEL', 255, 2),
    ('StPl', 980, 60, 640, 800, 'PANEL', 255, 2), ('StHd', 980, 60, 640, 36, 'STRIP', 255, 3),
    ('StQ', 1400, 64, 210, 28, 'SearchBox', 255, 4), ('StF', 980, 96, 50, 764, 'DARK', 255, 3),
    ('Hov', 0, 0, 10, 10, 'HoverVeil', 'veil', 20, 'solid', HIDDEN),
)
# Text: name, x, y, initial string, justification, colour key, [font role], [extra XML].
TXT = (
    ('Logo', 20, 10, 'B.A.N.K.', 1, 'WHITE'), ('Ttl', 170, 12, '.', 1, 'PAPER'),
    ('Esc', 1555, 11, 'LEAVE', 2, 'WHITE'),
    ('TrT', 32, 66, 'SHOWCASE', 1, 'WHITE'), ('TrR', 596, 68, 'REFRESH STORE', 4, 'DIM'),
    ('TbBt', 749, 70, 'BUY', 2, 'WHITE'), ('TbSt', 891, 70, 'SELL', 2, 'WHITE'),
    ('DealT', 820, 126, 'DEAL!', 2, 'WHITE'), ('DlT', 820, 500, 'DRAG ITEMS HERE', 2, 'DIM'),
    ('Info', 690, 190, 'hover an item', 1, 'PAPER', None, '<wrapwidth>262</wrapwidth>'),
    ('DlSum', 820, 826, ' ', 2, 'WHITE'), ('DlCap', 820, 796, ' ', 2, 'DIM'),
    ('DlWarn', 820, 772, ' ', 2, 'WarningText'), ('StT', 1040, 66, 'STASH', 1, 'WHITE'),
    ('StQt', 1410, 68, 'SEARCH', 1, 'SearchText'), ('StQx', 1596, 67, 'X', 2, 'PAPER', None, HIDDEN),
)


def sibling(name, trait):
    return f'<copy src="sibling({name})" trait="{trait}"/>'


# Variable colours are triples of (state expression, colour at 0, colour at 1).
# Tick.gek sets BANK/_tab to 0 (buy) or 1 (sell). GridIn.gek writes T/S/_ft.
BUY_INK = (PAR % '_tab', 'INK', 'PAPER')
SELL_INK = (PAR % '_tab', 'PAPER', 'INK')


def filter_ink(side, index, background=False):
    selected = sibling(side, '_ft') + f'<eq>{index}</eq>'
    return (selected, 'FILTER', 'SILVER') if background else (selected, 'KEY_INK', 'INK')


def trade_controls():
    """Silver active tab, twin carts, and the brass transaction button."""
    # The original underline moves with the scripts. Keep both skins' hit
    # boxes intact, and follow its x for the entire selected surface.
    yield ('TabSilver', sibling('TbOn', 'x'), 60, 138, 40, 'SILVER', 255, 3.7)
    yield ('TabSheen', 680, 60, 280, 42, 'PAPER', 'sheen', 3.6, 'down')
    yield ('TabLip', 680, 60, 280, 1, 'PAPER', 'reflection', 4.2)
    yield ('TabGap', 818, 60, 4, 44, 'BACK', 255, 4.3)
    yield ('TabCut', 680, 60, 30, 64, 'BACK', 255, 4.8, 'cut')
    for i in range(11):
        yield (f'TabSlope{i}', 938+2*i, 60+4*i, 22-2*i, 4, 'BACK', 255, 4.8)

    # Each stroke is a static solid image. Coordinates are local to a glyph.
    cart = ((0, 0, 6, 2), (4, 2, 2, 5), (5, 7, 2, 5), (6, 12, 2, 5),
            (6, 4, 16, 2), (20, 6, 2, 4), (19, 10, 2, 4), (8, 12, 11, 2),
            (10, 6, 2, 6), (15, 6, 2, 6), (8, 15, 13, 2), (7, 19, 3, 3), (17, 19, 3, 3))
    for name, origin, ink in (('Buy', 781, BUY_INK), ('Sell', 919, SELL_INK)):
        for i, (x, y, w, h) in enumerate(cart):
            yield (f'{name}Cart{i}', origin+x, 71+y, w, h, ink, 255, 4.6)

    # The gold sheen is present only when R0 contains an item. DealOff
    # still controls the disabled face, even if the cursor rests on DEAL.
    yield ('DealGold', 683, 117, 274, 50, 'GOLD', 'gold', 4.1, 'down',
           '<visible>' + sibling('R0', 'visible') + '</visible>')
    for name, x, y, w, h in (('Top', 682, 116, 276, 1), ('Foot', 682, 167, 276, 1),
                             ('Left', 682, 117, 1, 50), ('Right', 957, 117, 1, 50)):
        yield ('DealInset'+name, x, y, w, h, 'BACK', 'edge', 4.3)
    # The visible cap occupies only the middle of its transparent texture.
    yield ('DealCap', 888, 107, 64, 64, 'WHITE', 255, 4.5, 'cap')
    # Cuffs and clasp, in two-unit runs. Only the stock white fill is used.
    for i in range(4):
        for x in (3-i, 17+i):
            yield (f'Cuff{i}x{x}', 701+2*x, 127+4*i, 4, 4, 'PAPER', 255, 4.6)
    grip = (
        '   ##### ####',
        '   #### ######',
        '  #### ### ###',
        '  ### ###   ##',
        ' #####   ## ###',
        '#######   ## ##',
        ' # #####   ## #',
        '##  #####   ##',
        '  ##  ####   #',
        '    ##  ###',
        '      ##  #',
    )
    for row, line in enumerate(grip):
        x = 0
        for run in line.split(' '):
            if run:
                yield (f'Clasp{row}x{x}', 707+2*x, 129+2*row, 2*len(run), 2, 'PAPER', 255, 4.6)
            x += len(run)+1


def classic_trim():
    """Thin steel edges, stacked category pictograms, and a dark page rail."""
    yield ('TitleLight', 151, 0, 1329, 44, 'PAPER', 9, 2.5, 'down')
    yield ('RefreshLight', 371, 60, 239, 36, 'PAPER', 29, 3.5, 'left')
    yield ('ExitLight', 1500, 6, 130, 1, 'WHITE', 'metal', 4)
    yield ('SumCut', 681, 820, 27, 56, 'PANEL', 255, 3.5, 'cut')
    for name, x, y, w, _ in BADGES:
        yield (name + 'Lip', x, y, w, 1, 'PAPER', 'metal', 4.5)
    for side, gx, fx in GRIDS:
        yield (side + 'Shelf', gx, 825, 561, 35, 'PAPER', 9, 3, 'down')
        yield (side + 'Recess', gx + 561, 96, 29, 728, 'BACK', 183, 3, 'right')
        for i in range(6):
            yield (f'{side}Key{i}', fx, 96 + 60 * i, 50, 1, 'PAPER', 'reflection', 4.5)
        for i in range(4):
            yield (f'{side}All{i}', fx+19+8*(i%2), 134+8*(i//2), 6, 6, filter_ink(side, 0), 'key', 4.6)
        for i, tex in enumerate(TYPE_ICONS, 1):
            size = 14 if tex == 'ammoswap' else 20
            yield (f'{side}Icon{i}', fx+26-size//2, 141+i*60-size//2, size, size,
                   filter_ink(side, i), 'key', 4.6, tex)
    yield from trade_controls()


def mojave_trim():
    """Recessed olive display behind three machined brass frames."""
    # One low-alpha stroke per scan line crosses all three wells at once. The
    # banks of slots, their labels and the 13 rows all draw above this layer.
    for i in range(91):
        yield (f'CRT{i}', 20, 100 + 8 * i, 1600, 1, 'PHOSPHOR', 'scan', 2.5)

    # Two nested plates behind each panel leave a narrow bevel around it.
    for name, x, y, w, h in (('Vendor', 20, 60, 640, 800), ('Vault', 980, 60, 640, 800),
                             ('Basket', 680, 180, 280, 680)):
        yield (name + 'Case', x-4, y-4, w+8, h+8, 'STEEL', 255, 1.2)
        yield (name + 'Inset', x-2, y-2, w+4, h+4, 'RECESS', 255, 1.4)
        yield (name + 'Lip', x-4, y-4, w+8, 1, 'BRASS', 'metal', 1.6)
        yield (name + 'Return', x-4, y-3, 1, h+7, 'LIP', 255, 1.6)
        yield (name + 'Foot', x-3, y+h+3, w+7, 1, 'RECESS', 'metal', 1.6)

    yield ('ConsoleGlow', 155, 0, 1325, 44, 'BRASS', 24, 2.5, 'down')
    yield ('ConsoleEdge', 0, 0, 1640, 2, 'BRASS', 'metal', 4.5)
    yield ('ConsoleFoot', 0, 46, 1640, 2, 'STEEL', 'metal', 2)
    yield ('ExitLip', 1500, 6, 130, 1, 'BRASS', 'metal', 4)
    yield ('ExitFoot', 1480, 39, 150, 1, 'RECESS', 255, 4)
    for name, x, y, w, _ in BADGES:
        yield (name + 'Lip', x, y, w, 2, 'BRASS', 'metal', 4.5)
        yield (name + 'Face', x, y+2, w, 14, 'PHOSPHOR', 'reflection', 4.5, 'down')

    for side, gx, fx in GRIDS:
        yield (side + 'RailWell', gx+561, 96, 29, 728, 'RECESS', 'slot', 3, 'right')
        yield (side + 'PageLip', gx, 825, 561, 2, 'BRASS', 'metal', 3)
        yield (side + 'Shelf', gx, 827, 561, 33, 'STEEL', 'slot', 3, 'down')
        for i in range(6):
            y = 96 + 60*i
            yield (f'{side}Key{i}', fx, y, 50, 1, 'LIP', 255, 4.5)
            yield (f'{side}KeyFoot{i}', fx, y+54, 50, 2, 'RECESS', 'slot', 4.5)
        for i in range(5):
            yield (f'{side}Vent{i}', fx+10, 787 + 6*i, 30, 2, 'STEEL', 'slot', 4)
        for i in range(3):
            x = 705 + 9*i if side == 'T' else 931 - 9*i
            yield (f'{side}Contact{i}', x, 134, 4, 16, 'Accent', 'metal', 4.5)

    # Square, slotted rivets are made only of solid rectangles. They sit in
    # the margins of the header, filter rails and footers, outside item art.
    studs = ((9, 23), (1464, 23), (1617, 23), (635, 78), (1005, 78),
             (635, 842), (1005, 842), (34, 842), (1606, 842), (741, 142), (899, 142))
    for i, (x, y) in enumerate(studs):
        yield (f'Bolt{i}Well', x-6, y-6, 12, 12, 'RECESS', 255, 4.6)
        yield (f'Bolt{i}Cap', x-4, y-4, 8, 8, 'LIP', 255, 4.7)
        yield (f'Bolt{i}Shine', x-4, y-4, 8, 1, 'PHOSPHOR', 'metal', 4.8)
        yield (f'Bolt{i}Slot', x-3, y-1, 6, 2, 'RECESS', 'slot', 4.9)


DECORATIONS = {'A': tuple(classic_trim()), 'C': tuple(mojave_trim())}
# Optional decoration inside the slot itself, below the art (depth 2). A
# single shared template covers all 80 slots per side, including large items.
SLOT_TRIM = {'A': (('PriceShade', 1, 1, 54, 18, 'BACK', 'tag', 1.5, 'right'),), 'C': ()}
# Tray.gek already formats both direction and amount in DlSum. Mirror that
# string as-is so rounding and perk discounts never diverge from the tray.
CAPTIONS = {'A': (('DealQuote', 820, 150, sibling('DlSum', 'string'), 2, 'PAPER'),), 'C': ()}
TINTS = {
    'A': dict(TbBt=BUY_INK, BuyMark=BUY_INK, TbSt=SELL_INK, SellMark=SELL_INK,
              TabWash='WHITE', DealEdge='BRASS', Logo='INK', BrandBand='Accent', BrandCut='Accent', EscB='EXIT'),
    'C': {},
}
for side, _, _ in GRIDS:
    for i in range(6):
        TINTS['A'][f'{side}F{i}'] = filter_ink(side, i, background=True)
        TINTS['A'][f'{side}F{i}t'] = filter_ink(side, i)

STYLES = {
    key: dict(colours=PALETTE[key], runtime=RUNTIME[key], alphas=ALPHAS[key], fonts=FONTS[key],
              textures=TEXTURES[key], decorations=DECORATIONS[key], tints=TINTS[key],
              slot_trim=SLOT_TRIM[key], captions=CAPTIONS[key])
    for key in STYLE_NAMES
}


def frame(style):
    """Return XML lines for the single shared layout, using one skin table."""
    skin = STYLES[style]
    colours = {**skin['colours'], **skin['runtime']}
    textures, alphas = skin['textures'], skin['alphas'].copy()
    alphas['rim'] = PAR % '_dg' + f'<mul>{alphas["drag"]}</mul><add>{alphas["rim"]}</add>'

    def rgb(name, key):
        key = skin['tints'].get(name, key)
        if isinstance(key, tuple):
            state, base, active = key
            parts = []
            for channel, shift in (('red', 16), ('green', 8), ('blue', 0)):
                start, end = (colours[k] >> shift & 255 for k in (base, active))
                expr = state + f'<mul>{end-start}</mul><add>{start}</add>'
                parts.append(f'<{channel}>{expr}</{channel}>')
            return ''.join(parts)
        c = colours[key]
        return f'<red>{c >> 16}</red><green>{c >> 8 & 255}</green><blue>{c & 255}</blue>'

    def box(n, x, y, w, h, c, a, d, tex='solid', extra=''):
        colour = '<systemcolor>0</systemcolor>' + rgb(n, c) if c else ''
        alpha = alphas[a] if isinstance(a, str) else a
        return (f'<image name="{n}"><filename>{textures[tex]}</filename>{colour}'
                f'<alpha>{alpha}</alpha><x>{x}</x><y>{y}</y><width>{w}</width><height>{h}</height>'
                f'<zoom>-1</zoom><depth>{d}</depth>{extra}</image>')

    def txt(n, x, y, s, j, c, role=None, extra='', d=30):
        font, z = skin['fonts'][role or n]
        return (f'<text name="{n}"><string>{s}</string><font>{font}</font><justify>{j}</justify>'
                f'<systemcolor>0</systemcolor>{extra}{rgb(n, c)}<alpha>255</alpha><x>{x}</x><y>{y}</y>'
                f'<zoom>{z}</zoom><depth>{d}</depth></text>')

    out = [f'<!-- B.A.N.K. {style} / {STYLE_NAMES[style]} (tools/bank/gen_frame.py). Static BarterMenu include. -->',
           '<rect name="BANK"><locus>1</locus><visible>0</visible><x>0</x><y>0</y><width>1640</width><height>880</height>'
           '<depth>150</depth>']
    for trait in TRAITS:
        k, v = trait.split()
        out.append(f'\t<{k}>{v}</{k}>')
    out.extend('\t' + box(*args) for args in BOX)
    out.extend('\t' + txt(*args) for args in TXT)

    def trim(*args, **kwargs):
        out.append('\t' + box(*args, **kwargs))

    # 11 of the 16 texels in the stock triangle form the slanted edge.
    for name, x, y, w, h in BADGES:
        trim(name + 'Band', x, y, w, h, 'TAB', 255, 4)
        trim(name + 'Cut', x+w, y, 28, round(h*16/11), 'TAB', 255, 4, 'cut')
    trim('ExitCut', 1480, 6, 24, 49, 'STRIP', 255, 4, 'cut')
    trim('BarEdge', 0, 45, 1640, 1, 'BAR', 'bar', 5)
    trim('QueryRim', 1399, 63, 212, 30, 'INPUT_RIM', 255, 3.5)
    trim('QueryLine', 1400, 91, 210, 1, 'DIM', 'input', 5)
    trim('TabWash', sibling('TbOn', 'x'), 60, 138, 40, 'Accent', 'tab', 4, 'tab')
    trim('BuyMark', 698, 74, 30, 28, 'WHITE', 'arrow', 5, 'buy')
    trim('SellMark', 839, 74, 30, 28, 'WHITE', 'arrow', 5, 'sell')
    trim('DealLight', 680, 114, 280, 56, 'PAPER', 'gloss', 4, 'down')
    trim('DealEdge', 680, 114, 280, 1, 'DIM', 'lip', 5)
    trim('DealFoot', 680, 169, 280, 1, 'BUTTON_FOOT', 255, 4)
    trim('DealLeft', 680, 115, 1, 54, 'BUTTON_SIDE', 255, 4)
    trim('DealRight', 959, 115, 1, 54, 'BUTTON_SIDE', 255, 4)

    trim('TrayInfo', 681, 181, 278, 56, 'INFO', 255, 3, 'down')
    for i in range(1, 5):
        trim(f'TrayV{i}', 680 + 56*i, 237, 1, 520, 'LANE', 255, 3)
    for i in range(14):
        trim(f'TrayH{i}', 681, 237 + 40*i, 278, 1, 'LINE' if 0 < i < 13 else 'EDGE', 255, 3)
    trim('SumBand', 681, 820, 278, 39, 'SUMMARY', 255, 3, 'summary')
    trim('SumEdge', 681, 820, 278, 1, 'EDGE', 255, 4)
    for name, x, y, w, h in (('Top', 680, 180, 280, 1), ('Bottom', 680, 859, 280, 1),
                             ('Left', 680, 181, 1, 678), ('Right', 959, 181, 1, 678)):
        trim('Tray' + name, x, y, w, h, 'Accent', 'rim', 5)

    # Page.gek sets B's category colour and I's filename/alpha. Both are leaves.
    slot = ('<rect name="C%d"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><_ix>4</_ix><_iy>4</_iy>'
            '<_iw>48</_iw><_ih>48</_ih><visible>0</visible><depth>4</depth>'
            + box('B', 1, 1, PAR % '_w' + '<add>-1</add>', PAR % '_h' + '<add>-1</add>', 'CellCat0', 'cell', 1)
            + ''.join(box(*args) for args in skin['slot_trim'])
            + box('I', PAR % '_ix', PAR % '_iy', PAR % '_iw', PAR % '_ih', 'ICON', 255, 2)
            + txt('P', 4, 1, '.', 1, 'PRICE', d=5)
            + txt('N', PAR % '_w' + '<add>-4</add>', PAR % '_h' + '<add>-19</add>', '.', 4, 'COUNT', d=5)
            + '</rect>')
    for side, gx, fx in GRIDS:
        out.append(f'\t<rect name="{side}"><locus>1</locus><x>{gx}</x><y>96</y><depth>5</depth><_pg>0</_pg>'
                   '<_pgn>1</_pgn><_ft>0</_ft><_hj>-1</_hj><_cnt>0</_cnt>')
        for i in range(11):
            out.append('\t\t' + box(f'V{i}', i*56, 0, 1, 728, 'EDGE' if i in (0, 10) else 'LINE', 255, 3))
        for i in range(14):
            out.append('\t\t' + box(f'H{i}', 0, i*56, 561, 1, 'EDGE' if i in (0, 13) else 'LINE', 255, 3))
        out.extend('\t\t' + slot % k for k in range(80))
        out.append('\t\t' + box('Hv', 0, 0, 56, 56, 'HIGHLIGHT', 'hover', 8, extra=HIDDEN))

        # Original hover edges and zero-based page indicator. Pack.gek guarantees _pgn >= 1.
        hx, hy, hw, hh = (sibling('Hv', key) for key in ('x', 'y', 'width', 'height'))
        right = hx + '<add src="sibling(Hv)" trait="width"/><sub>1</sub>'
        bottom = hy + '<add src="sibling(Hv)" trait="height"/><sub>1</sub>'
        for name, x, y, w, h in (('Top', hx, hy, hw, 1), ('Bottom', hx, bottom, hw, 1),
                                 ('Left', hx, hy, 1, hh), ('Right', right, hy, 1, hh)):
            out.append('\t\t' + box('Rim' + name, x, y, w, h, 'Accent', 'outline', 9,
                                    extra='<visible>' + sibling('Hv', 'visible') + '</visible>'))
        step = '<copy>728</copy><div src="parent()" trait="_pgn"/>'
        out.append('\t\t' + box('Rail', 564, 0, 5, 728, 'RAIL', 255, 2))
        out.append('\t\t' + box('Thumb', 564, step + '<mul src="parent()" trait="_pg"/>', 5, step,
                                'Accent', 'thumb', 3, extra='<visible>' + PAR % '_pgn' + '<gt>1</gt></visible>'))
        out.append('\t\t' + box('Shade', 1, 1, 559, 727, 'SHADE', 'shade', 2, 'down'))
        out.append('\t</rect>')

        for i, lab in enumerate(('ALL', 'WPN', 'AMMO', 'GEAR', 'AID', 'MISC')):
            trim(f'{side}F{i}', fx, 96 + i*60, 50, 56, 'FILTER', 255, 4)
            role = 'AmmoFilter' if lab == 'AMMO' else 'Filter'
            out.append('\t' + txt(f'{side}F{i}t', fx+25, 114 + i*60, lab, 2, 'PAPER', role))
        trim(side + 'FOn', fx, 96, 4, 56, 'Accent', 255, 5)
        out.append('\t' + txt(side+'Pg', gx+280, 830, '1 / 1', 2, 'PAPER', 'Page'))
        trim(side + 'FilterLight', fx+4, sibling(side+'FOn', 'y'), 46, 56, 'Accent', 'filter', 5, 'filter')
        trim(side + 'PageLeft', gx+40, 841, 191, 1, 'DIM', 'page', 4, 'left')
        trim(side + 'PageRight', gx+330, 841, 191, 1, 'DIM', 'page', 4, 'right')

    for i in range(13):
        out.append(f'\t<rect name="R{i}"><locus>1</locus><x>686</x><y>{240+i*40}</y><visible>0</visible><depth>6</depth>'
                   + box('B', 0, 0, 268, 36, 'ROW', 'row', 1)
                   + txt('Nm', 8, 6, '.', 1, 'PAPER', extra='<wrapwidth>190</wrapwidth>', d=3)
                   + txt('Pr', 262, 6, '.', 4, 'PRICE', d=3) + '</rect>')
    out.append('\t<rect name="Gh"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><visible>0</visible><depth>60</depth>'
               + box('B', 0, 0, PAR % '_w', PAR % '_h', 'GHOST', 'ghost', 1)
               + box('I', 4, 4, PAR % '_w' + '<add>-8</add>', PAR % '_h' + '<add>-8</add>', None, 210, 2) + '</rect>')

    # These static BANK children read only existing state. Tick.gek maps _hz=3
    # to DEAL. When Tray.gek hides R0 the tray is empty, so the disabled face
    # covers the hover face. Deal.gek still owns all payment checks and input.
    trim('DealHot', 680, 114, 280, 56, 'DealHover', 255, 3.25,
         extra='<visible>' + PAR % '_hz' + '<eq>3</eq></visible>')
    trim('DealOff', 680, 114, 280, 56, 'DealDisabled', 255, 3.5,
         extra='<visible>' + sibling('R0', 'visible') + '<eq>0</eq></visible>')
    for decoration in skin['decorations']:
        trim(*decoration)
    out.extend('\t' + txt(*args, d=4.7) for args in skin['captions'])
    out.append('</rect>')
    return out


def build(root):
    """Write the two style pairs and the UIO defaults with exact ASCII/CRLF bytes."""
    menus = root / 'menus/prefabs/BANK'
    cfg = root / 'Config/FORESKIN/Addons/BANK'
    uio = root / 'uio/public'
    for folder in (menus, cfg, uio):
        folder.mkdir(parents=True, exist_ok=True)

    def crlf(lines):
        return ('\r\n'.join(lines) + '\r\n').encode('ascii')

    for key, skin in STYLES.items():
        xml = crlf(frame(key))
        ini = crlf([f'; B.A.N.K. style {key} - {STYLE_NAMES[key]} (tools/bank/gen_frame.py writes this file)',
                    '[Runtime]'] + [f'{k}={v}' for k, v in skin['runtime'].items()])
        (menus / f'Frame_{key}.xml').write_bytes(xml)
        (cfg / f'Style_{key}.ini').write_bytes(ini)
        if key == ACTIVE:
            (menus / 'Frame.xml').write_bytes(xml)
            (cfg / 'style.ini').write_bytes(ini)
    (uio / 'BANK.txt').write_bytes(crlf([r'BANK\Frame.xml::BarterMenu', 'true']))


if __name__ == '__main__':
    build(Path(__file__).resolve().parents[2] / 'bank')
    print('ok - styles', ', '.join(STYLES), '- active', ACTIVE)
