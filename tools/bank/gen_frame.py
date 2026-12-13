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
        SearchBox=0x101111, SearchBoxFocus=0x233844, SearchText=0xB1B3B4, SearchTextActive=0xF9FBFB,
        CellCat0=0x252729, CellCat1=0x1C2C34, CellCat2=0x38371D, CellCat3=0x090A0B,
        CellCat4=0x25282B, CellCat5=0x3B2B1F, CellCat6=0x31243A, CellCat7=0x262F21, CellCat8=0x481B19,
        Accent=0xD8DBDC, HoverVeil=0xEEF4F6, WarningText=0xF4725F,
        DealNormal=0x302705, DealHover=0x594810, DealDisabled=0x1B1C1D,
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
        WHITE=0xF7F7F5, PAPER=0xE4E6E5, DIM=0xB8BBB9, COUNT=0xC6CACB,
        EDGE=0x545655, LINE=0x292929, PANEL=0x1A1A1A, TAB=0x2E3030, DARK=0x090A0A,
        STRIP=0x111314, BACK=0x060707, SWITCH=0x191A19, FILTER=0x323435, BAR=0x515452,
        INPUT_RIM=0x4D5151, BUTTON_FOOT=0x7A703E, BUTTON_SIDE=0x938A61, INFO=0x252725,
        LANE=0x292929, SUMMARY=0x393322, ROW=0x253037, RAIL=0x070809, SHADE=0x777572,
        ICON=0xD0D0D0, HIGHLIGHT=0xFAFEFF, GHOST=0xCBD5D7, PRICE=0xFFFFFF,
        SILVER=0xB7B7B3, GOLD=0xDCBA46, BRASS=0xB7AA73, EXIT=0x203B4B,
        INK=0x181A19, KEY_INK=0xD5D9D8, DARK_BAND=0x050505, MUTED=0xB9BFBC,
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
    'A': dict(veil=17, cell=204, hover=27, outline=221, ghost=43, row=229, shade=8,
              tab=212, filter=27, thumb=241, page=83, bar=124, input=123, arrow=150,
              gloss=9, lip=214, rim=72, drag=73, metal=76, reflection=47,
              key=255, tag=169, edge=185, sheen=36, gold=54, stripe=83),
    'C': dict(veil=25, cell=193, hover=41, outline=236, ghost=67, row=249, shade=21,
              tab=75, filter=80, thumb=252, page=146, bar=216, input=220, arrow=240,
              gloss=31, lip=245, rim=101, drag=69, metal=218, reflection=54, scan=10, slot=186),
}

# (FNV font slot, zoom percent). Font 8 is for capitals and digits only.
# Font 5 at 48% fits the 20-character query plus caret before the clear X.
# Page = TPg / SPg. Filter = TF0t..TF5t / SF0t..SF5t (label above the icon), AmmoFilter = TF2t / SF2t.
# DealQuote (A) = the DlSum text repeated under DEAL! (ChatGPT's EFT Classic look).
# P and N are slot price / quantity (trader, stash and deal grids). SpKt = the SPACE chip, DlTot = the total on DEAL!.
FONTS = {
    'A': dict(Logo=(8, 47), Ttl=(2, 68), Esc=(8, 38), TrT=(8, 37), TrR=(2, 52),
              TbBt=(8, 38), TbSt=(8, 38), DealT=(8, 46), DealQuote=(8, 28), SpKt=(8, 16), DlTot=(8, 40),
              DlT=(8, 33), Info=(2, 51), DlSum=(8, 42), DlCap=(2, 52), DlWarn=(8, 31), StT=(8, 37), StQt=(5, 48),
              StQx=(1, 65), Filter=(8, 26), AmmoFilter=(8, 25), Page=(1, 53),
              P=(8, 26), N=(2, 40)),
    'C': dict(Logo=(8, 58), Ttl=(5, 81), Esc=(5, 88), TrT=(8, 48), TrR=(5, 65),
              TbBt=(5, 89), TbSt=(5, 89), DealT=(8, 61), SpKt=(5, 40), DlTot=(8, 44), DlT=(5, 76), Info=(2, 58),
              DlSum=(8, 48), DlCap=(2, 55), DlWarn=(8, 31), StT=(8, 48), StQt=(5, 48),
              StQx=(5, 79), Filter=(5, 56), AmmoFilter=(5, 55), Page=(5, 80),
              P=(8, 32), N=(5, 55)),
}

# All paths are relative to textures\ in Fallout - Textures2.bsa.
SOLID = r'interface\shared\solid.dds'
DOWN = r'interface\shared\line\fade_to_bottom.dds'
LEFT = r'interface\shared\line\fade_to_left.dds'
RIGHT = r'interface\shared\line\fade_to_right.dds'
CUT = r'interface\stats\cond_triangle.dds'
BUY = r'interface\barter\barter_arrow_buy_on.dds'
SELL = r'interface\barter\barter_arrow_sell_on.dds'
# M6: B.A.N.K.'s own icons (tools/bank/make_icons.py -> bank/textures/FORESKIN/Addons/BANK/icons/<name>.dds: white
# glyph on transparent, 64 x 64 with mips, tinted by the tile). Texture keys 'i_<name>' in every style.
ICONS = ('cur', 'swap', 'deal', 'cart', 'clear', 'cat_all', 'cat_wpn', 'cat_ammo', 'cat_gear', 'cat_aid', 'cat_misc')
ICON_TEX = {'i_' + n: 'FORESKIN\\Addons\\BANK\\icons\\' + n + '.dds' for n in ICONS}
FILTER_ICONS = ('cat_all', 'cat_wpn', 'cat_ammo', 'cat_gear', 'cat_aid', 'cat_misc')
FILTER_NAMES = ('ALL', 'WPN', 'AMMO', 'GEAR', 'AID', 'MISC')
TEXTURES = {
    'A': dict(solid=SOLID, down=DOWN, left=LEFT, right=RIGHT, cut=CUT, buy=BUY, sell=SELL,
              tab=DOWN, filter=DOWN, summary=LEFT,
              idle=r'interface\shared\button\frame_idle.dds',
              cap=r'interface\icons\pipboyimages\items\items_nuka_cola_cap.dds',
              **ICON_TEX),
    'C': dict(solid=SOLID, down=DOWN, left=LEFT, right=RIGHT, cut=CUT, buy=BUY, sell=SELL,
              tab=RIGHT, filter=DOWN, summary=DOWN, **ICON_TEX),
}
TRAITS = ["_st 1", "_on 0", "_dll 0", "_disc 0", "_bm 0", "_sm 0", "_tab 0", "_mp 0", "_hz 0", "_quit 0", "_tk 0",
          "_fc 0", "_md 3", "_ow 0", "_kq 1", "_ox 0", "_oy 0",
          # M3: drag state (0 idle, 1 pressed, 2 dragging), item, press point, right button, caps
          "_dg 0", "_dj -1", "_dx 0", "_dy 0", "_rq 0", "_pc 0", "_tc 0",
          # M4: FORESKIN:BuyPerk in / out
          "_pfh 0", "_pfl 0", "_pa 0", "_pok 0",
          # M6: deal entries (0 = empty; DEAL! faces), Space last frame, drag source (0 grid, 1 deal grid)
          "_dn 0", "_sp 0", "_ds 0"]

# M7: every number the scripts hit-test or position by. gen_frame.py writes them into Style_<X>.ini [Layout];
# Make.gek reads them once per trade menu into *BkLy (index = position in this list), and Tick / GridIn / Drag /
# Page / DGrid use them instead of constants. The tiles that ARE those areas are built from the same numbers below
# (tabs, DEAL!, LEAVE, search box, grids, filter buttons), so a change here moves the art and the click area together.
# Rules (tools/bank/check_frame.py): every key present, > 0, whole numbers, rectangles inside the 1640 x 880 frame.
# Pools stay fixed: trader / stash grids 10 x 13 cells (80 slots a page), deal grid 5 x 9 (45 slots), 6 filters.
LAYOUT_KEYS = (
    ('BuyX', 680), ('BuyY', 60), ('BuyW', 118), ('BuyH', 44),
    ('SellX', 802), ('SellY', 60), ('SellW', 118), ('SellH', 44),
    ('ClearX', 924), ('ClearY', 60), ('ClearW', 36), ('ClearH', 44),
    ('DealX', 680), ('DealY', 114), ('DealW', 280), ('DealH', 56),
    ('LeaveX', 1480), ('LeaveY', 6), ('LeaveW', 150), ('LeaveH', 34),
    ('SearchX', 1400), ('SearchY', 64), ('SearchW', 210), ('SearchH', 28), ('SearchClearW', 28),
    # hover / drop zones: 4 trader side, 6 stash side, 5 deal side (Tick.gek)
    ('TZoneX', 20), ('TZoneY', 96), ('TZoneW', 640), ('TZoneH', 764),
    ('SZoneX', 980), ('SZoneY', 96), ('SZoneW', 640), ('SZoneH', 764),
    ('DZoneX', 680), ('DZoneY', 180), ('DZoneW', 280), ('DZoneH', 680),
    # grid origins and cell sizes (T trader 10 x 13, S stash 10 x 13, D deal 5 x 9)
    ('TGridX', 20), ('TGridY', 96), ('TCell', 56),
    ('SGridX', 1030), ('SGridY', 96), ('SCell', 56),
    ('DGridX', 680), ('DGridY', 240), ('DCell', 56),
    # filter buttons: column x per side, first y, pitch, button size
    ('TFiltX', 610), ('SFiltX', 980), ('FiltY', 96), ('FiltPitch', 60), ('FiltW', 50), ('FiltH', 56),
)
LAYOUT = {key: dict(LAYOUT_KEYS) for key in ('A', 'C')}

HIDDEN = '<visible>0</visible>'
PAR = '<copy src="parent()" trait="%s"/>'
GRIDS = (('T', 20, 610), ('S', 1030, 980))
BADGES = (('Brand', 0, 0, 135, 46), ('Show', 20, 60, 146, 36), ('Store', 1030, 60, 96, 36))

# Shared geometry. The click areas' own tiles (TbB TbS TbC TbOn Deal EscB StQ, grids, filters) are rebuilt from
# LAYOUT in frame(), so their numbers here are only the M6 defaults.
# Images: name, x, y, w, h, colour key, alpha or alpha key, depth, [texture], [extra XML].
BOX = (
    ('Bg', 0, 0, 1640, 880, 'BACK', 255, 1), ('TtlBar', 0, 0, 1640, 46, 'STRIP', 255, 2),
    ('EscB', 1480, 6, 150, 34, 'TAB', 255, 3),
    ('TrPl', 20, 60, 640, 800, 'PANEL', 255, 2), ('TrHd', 20, 60, 640, 36, 'STRIP', 255, 3),
    ('TrF', 610, 96, 50, 764, 'DARK', 255, 3),
    ('TbB', 680, 60, 118, 44, 'SWITCH', 255, 3), ('TbS', 802, 60, 118, 44, 'SWITCH', 255, 3),
    ('TbC', 924, 60, 36, 44, 'SWITCH', 255, 3),
    ('TbOn', 680, 100, 118, 4, 'Accent', 255, 4), ('Deal', 680, 114, 280, 56, 'DealNormal', 255, 3),
    ('DlPl', 680, 180, 280, 680, 'PANEL', 255, 2),
    ('StPl', 980, 60, 640, 800, 'PANEL', 255, 2), ('StHd', 980, 60, 640, 36, 'STRIP', 255, 3),
    ('StQ', 1400, 64, 210, 28, 'SearchBox', 255, 4), ('StF', 980, 96, 50, 764, 'DARK', 255, 3),
    ('Hov', 0, 0, 10, 10, 'HoverVeil', 'veil', 20, 'solid', HIDDEN),
    # M6: icons on the tabs, the clear button, DEAL! (SPACE chip, handshake, total with the currency mark)
    ('TbBi', 770, 70, 24, 24, 'WHITE', 255, 5, 'i_cart'), ('TbSi', 892, 70, 24, 24, 'WHITE', 255, 5, 'i_cart'),
    ('TbCi', 930, 70, 24, 24, 'PAPER', 255, 5, 'i_clear'),
    ('SpK', 684, 117, 38, 13, 'BACK', 220, 5), ('DlHs', 712, 124, 36, 36, 'WHITE', 255, 5, 'i_deal'),
    # the total's currency icon only while the deal holds something (M6b: it stood alone on an empty DEAL bar)
    ('DlCuB', 858, 131, 18, 18, 'BACK', 230, 5, 'solid', '<visible>' + PAR % '_dn' + '<gt>0</gt></visible>'),
    ('DlCu', 859, 132, 16, 16, 'WHITE', 255, 5.5, 'i_cur', '<visible>' + PAR % '_dn' + '<gt>0</gt></visible>'),
)
# Text: name, x, y, initial string, justification, colour key, [font role], [extra XML].
TXT = (
    ('Logo', 20, 10, 'B.A.N.K.', 1, 'WHITE'), ('Ttl', 170, 12, '.', 1, 'PAPER'),
    ('Esc', 1555, 11, 'LEAVE', 2, 'WHITE'),
    ('TrT', 32, 66, 'SHOWCASE', 1, 'WHITE'), ('TrR', 596, 68, 'REFRESH STORE', 4, 'DIM'),
    ('TbBt', 742, 70, 'BUY', 2, 'WHITE'), ('TbSt', 864, 70, 'SELL', 2, 'WHITE'),
    ('DealT', 800, 126, 'DEAL!', 2, 'WHITE'), ('DlT', 820, 480, 'DRAG ITEMS HERE', 2, 'DIM'),
    ('SpKt', 703, 116, 'SPACE', 2, 'PAPER'), ('DlTot', 952, 128, ' ', 4, 'WHITE'),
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
    yield ('TabSilver', sibling('TbOn', 'x'), 60, 118, 40, 'SILVER', 255, 3.7)
    yield ('TabSheen', 680, 60, 240, 42, 'PAPER', 'sheen', 3.6, 'down')
    yield ('TabLip', 680, 60, 280, 1, 'PAPER', 'reflection', 4.2)
    yield ('TabGap', 798, 60, 4, 44, 'BACK', 255, 4.3)
    yield ('TabGap2', 920, 60, 4, 44, 'BACK', 255, 4.3)
    yield ('TabCut', 680, 60, 30, 64, 'BACK', 255, 4.8, 'cut')
    # the gold sheen only while the deal holds something (BANK/_dn, Tray.gek)
    yield ('DealGold', 683, 117, 274, 50, 'GOLD', 'gold', 4.1, 'down',
           '<visible>' + PAR % '_dn' + '<gt>0</gt></visible>')
    for name, x, y, w, h in (('Top', 682, 116, 276, 1), ('Foot', 682, 167, 276, 1),
                             ('Left', 682, 117, 1, 50), ('Right', 957, 117, 1, 50)):
        yield ('DealInset'+name, x, y, w, h, 'BACK', 'edge', 4.3)


def classic_trim():
    """Thin steel edges, banded stock rows, and a dark page rail (ChatGPT's EFT Classic pass, ported onto M6)."""
    # The two grids start at y=96. One stripe every other 56-unit row
    # spans the three wells beneath the dividers, art, captions and input.
    for i in range(6):
        yield (f'StockBand{i}', 20, 152+112*i, 1600, 56, 'DARK_BAND', 'stripe', 2.5)
    yield ('TitleLight', 151, 0, 1329, 44, 'PAPER', 12, 2.5, 'right')
    yield ('RefreshRim', 431, 65, 178, 24, 'DIM', 77, 3.7, 'idle')
    yield ('RefreshCut', 431, 65, 23, 35, 'STRIP', 255, 3.9, 'cut')
    yield ('StashRule', 1146, 88, 247, 1, 'BAR', 153, 3.8, 'right')
    yield ('RefreshLight', 371, 60, 239, 36, 'PAPER', 19, 3.5, 'left')
    # DEAL! as in her preview: the big bottle cap on the right (the quote line is CAPTIONS below)
    yield ('DealCap', 888, 107, 64, 64, 'WHITE', 255, 4.5, 'cap')
    yield ('ExitLight', 1500, 6, 130, 1, 'WHITE', 'metal', 4)
    yield ('SumCut', 681, 820, 27, 56, 'PANEL', 255, 3.5, 'cut')
    for name, x, y, w, _ in BADGES:
        yield (name + 'Lip', x, y, w, 1, 'PAPER', 'metal', 4.5)
    for side, gx, fx in GRIDS:
        yield (side + 'Shelf', gx, 825, 561, 35, 'PAPER', 9, 3, 'down')
        yield (side + 'Recess', gx + 561, 96, 29, 728, 'BACK', 183, 3, 'right')
        for i in range(6):
            yield (f'{side}Key{i}', fx, 96 + 60 * i, 50, 1, 'PAPER', 'reflection', 4.5)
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
# M7: decoration INSIDE every item cell (trader, stash and deal grids: rect C<k>, the runtime tile the scripts
# place). Any number of extra image children, any depth, sized from the cell with PAR % '_w' / PAR % '_h' (the
# item's footprint in units; also _ix _iy _iw _ih = the picture's box). The scripts only set the cell's own x y _w
# _h _ix _iy _iw _ih visible and, by name, B (red green blue), I (filename alpha), P / N (string), Sw (visible), and
# never walk a cell's children, so new names are safe - just never B, I, P, N, Sw, Cu, CuB.
SLOT_TRIM = {'A': (('PriceShade', 1, 1, 54, 18, 'BACK', 'tag', 1.5, 'right'),), 'C': ()}
# Tray.gek already formats both direction and amount in DlSum. Mirror that
# string as-is so rounding and perk discounts never diverge from the tray.
CAPTIONS = {'A': (('DealQuote', 820, 150, sibling('DlSum', 'string'), 2, 'PAPER'),), 'C': ()}
TINTS = {
    'A': dict(TbBt=BUY_INK, BuyMark=BUY_INK, TbBi=BUY_INK, TbSt=SELL_INK, SellMark=SELL_INK, TbSi=SELL_INK,
              TabWash='WHITE', DealEdge='BRASS', EscB='EXIT', Ttl='MUTED', TrT='PAPER', StT='PAPER',
              TrR='PAPER', DlT='MUTED', TrHd='BACK', StHd='BACK'),
    'C': {},
}
for side, _, _ in GRIDS:
    for i in range(6):
        TINTS['A'][f'{side}F{i}'] = filter_ink(side, i, background=True)
        TINTS['A'][f'{side}F{i}i'] = filter_ink(side, i)
        TINTS['A'][f'{side}F{i}t'] = filter_ink(side, i)

# Page.gek sets I/alpha to 70 for a stack already in the deal, 255 otherwise.
# Read that existing value so the price and count dim with the item.
ITEM_INK = {'A': sibling('I', 'alpha') + '<mul>0.8</mul><add>51</add>', 'C': 255}
# Per-style replacements of shared BOX / TXT entries (same name, same parent; scripts only set their text / visible).
# A: DEAL! centred with the total quoted under it (DealQuote) and the big cap, so the small total + coin go.
PLACE = {
    'A': {'DealT': ('DealT', 820, 124, 'DEAL!', 2, 'WHITE'),
          'DlTot': ('DlTot', 952, 128, ' ', 4, 'WHITE', None, HIDDEN),
          'DlCuB': ('DlCuB', 858, 131, 18, 18, 'BACK', 230, 5, 'solid', HIDDEN),
          'DlCu': ('DlCu', 859, 132, 16, 16, 'WHITE', 255, 5.5, 'i_cur', HIDDEN)},
    'C': {},
}

STYLES = {
    key: dict(colours=PALETTE[key], runtime=RUNTIME[key], alphas=ALPHAS[key], fonts=FONTS[key],
              textures=TEXTURES[key], decorations=DECORATIONS[key], tints=TINTS[key],
              slot_trim=SLOT_TRIM[key], captions=CAPTIONS[key], item_ink=ITEM_INK[key], place=PLACE[key])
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

    def txt(n, x, y, s, j, c, role=None, extra='', d=30, alpha=255):
        font, z = skin['fonts'][role or n]
        return (f'<text name="{n}"><string>{s}</string><font>{font}</font><justify>{j}</justify>'
                f'<systemcolor>0</systemcolor>{extra}{rgb(n, c)}<alpha>{alpha}</alpha><x>{x}</x><y>{y}</y>'
                f'<zoom>{z}</zoom><depth>{d}</depth></text>')

    out = [f'<!-- B.A.N.K. {style} / {STYLE_NAMES[style]} (tools/bank/gen_frame.py). Static BarterMenu include. -->',
           '<rect name="BANK"><locus>1</locus><visible>0</visible><x>0</x><y>0</y><width>1640</width><height>880</height>'
           '<depth>150</depth>']
    for trait in TRAITS:
        k, v = trait.split()
        out.append(f'\t<{k}>{v}</{k}>')
    place = dict(skin['place'])
    L = LAYOUT[style]
    # the click areas' own tiles from the layout (M7)
    for name, k, c in (('TbB', 'Buy', 'SWITCH'), ('TbS', 'Sell', 'SWITCH'), ('TbC', 'Clear', 'SWITCH'),
                       ('Deal', 'Deal', 'DealNormal'), ('EscB', 'Leave', 'TAB'), ('StQ', 'Search', 'SearchBox')):
        old = next(a for a in BOX if a[0] == name)
        place.setdefault(name, (name, L[k+'X'], L[k+'Y'], L[k+'W'], L[k+'H']) + tuple(old[5:]))
    place.setdefault('TbOn', ('TbOn', L['BuyX'], L['BuyY'] + L['BuyH'] - 4, L['BuyW'], 4, 'Accent', 255, 4))
    out.extend('\t' + box(*place.get(args[0], args)) for args in BOX)
    out.extend('\t' + txt(*place.get(args[0], args)) for args in TXT)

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
    trim('TabWash', sibling('TbOn', 'x'), 60, 118, 40, 'Accent', 'tab', 4, 'tab')
    trim('BuyMark', 684, 74, 30, 28, 'WHITE', 'arrow', 5, 'buy')
    trim('SellMark', 806, 74, 30, 28, 'WHITE', 'arrow', 5, 'sell')
    trim('DealLight', 680, 114, 280, 56, 'PAPER', 'gloss', 4, 'down')
    trim('DealEdge', 680, 114, 280, 1, 'DIM', 'lip', 5)
    trim('DealFoot', 680, 169, 280, 1, 'BUTTON_FOOT', 255, 4)
    trim('DealLeft', 680, 115, 1, 54, 'BUTTON_SIDE', 255, 4)
    trim('DealRight', 959, 115, 1, 54, 'BUTTON_SIDE', 255, 4)

    trim('TrayInfo', 681, 181, 278, 56, 'INFO', 255, 3, 'down')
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
            + box('CuB', 2, 3, 13, 13, 'BACK', 200, 4.5) + box('Cu', 3, 4, 11, 11, 'WHITE', 255, 4.6, 'i_cur')
            + txt('P', 17, 1, '.', 1, 'PRICE', d=5, alpha=skin['item_ink'])
            + txt('N', PAR % '_w' + '<add>-4</add>', PAR % '_h' + '<add>-19</add>', '.', 4, 'COUNT', d=5,
                  alpha=skin['item_ink'])
            # M6: the item is in the deal (Page.gek shows it): the swap mark in the middle of the item
            + box('Sw', PAR % '_w' + '<div>2</div><sub>14</sub>', PAR % '_h' + '<div>2</div><sub>14</sub>', 28, 28,
                  'WHITE', 235, 6, 'i_swap', HIDDEN)
            + '</rect>')
    for side, _, _ in GRIDS:
        gx, gy, cs, fx = L[side+'GridX'], L[side+'GridY'], L[side+'Cell'], L[side+'FiltX']
        gw, gh = 10*cs, 13*cs
        fy, fp, fw, fh = L['FiltY'], L['FiltPitch'], L['FiltW'], L['FiltH']
        out.append(f'\t<rect name="{side}"><locus>1</locus><x>{gx}</x><y>{gy}</y><depth>5</depth><_pg>0</_pg>'
                   '<_pgn>1</_pgn><_ft>0</_ft><_hj>-1</_hj><_cnt>0</_cnt><_hf>-1</_hf>')
        for i in range(11):
            out.append('\t\t' + box(f'V{i}', i*cs, 0, 1, gh, 'EDGE' if i in (0, 10) else 'LINE', 255, 3))
        for i in range(14):
            out.append('\t\t' + box(f'H{i}', 0, i*cs, gw+1, 1, 'EDGE' if i in (0, 13) else 'LINE', 255, 3))
        out.extend('\t\t' + slot % k for k in range(80))
        out.append('\t\t' + box('Hv', 0, 0, cs, cs, 'HIGHLIGHT', 'hover', 8, extra=HIDDEN))

        # Original hover edges and zero-based page indicator. Pack.gek guarantees _pgn >= 1.
        hx, hy, hw, hh = (sibling('Hv', key) for key in ('x', 'y', 'width', 'height'))
        right = hx + '<add src="sibling(Hv)" trait="width"/><sub>1</sub>'
        bottom = hy + '<add src="sibling(Hv)" trait="height"/><sub>1</sub>'
        for name, x, y, w, h in (('Top', hx, hy, hw, 1), ('Bottom', hx, bottom, hw, 1),
                                 ('Left', hx, hy, 1, hh), ('Right', right, hy, 1, hh)):
            out.append('\t\t' + box('Rim' + name, x, y, w, h, 'Accent', 'outline', 9,
                                    extra='<visible>' + sibling('Hv', 'visible') + '</visible>'))
        step = f'<copy>{gh}</copy><div src="parent()" trait="_pgn"/>'
        out.append('\t\t' + box('Rail', gw+4, 0, 5, gh, 'RAIL', 255, 2))
        out.append('\t\t' + box('Thumb', gw+4, step + '<mul src="parent()" trait="_pg"/>', 5, step,
                                'Accent', 'thumb', 3, extra='<visible>' + PAR % '_pgn' + '<gt>1</gt></visible>'))
        out.append('\t\t' + box('Shade', 1, 1, gw-1, gh-1, 'SHADE', 'shade', 2, 'down'))
        out.append('\t</rect>')

        for i, ico in enumerate(FILTER_ICONS):
            # M6: icon buttons with their label above (ChatGPT's preview); GridIn.gek shows the long name on hover
            trim(f'{side}F{i}', fx, fy + i*fp, fw, fh, 'FILTER', 255, 4)
            trim(f'{side}F{i}i', fx + (fw-22)//2, fy + i*fp + fh//2, 22, 22, 'PAPER', 255, 4.7, 'i_' + ico)
            lab = FILTER_NAMES[i]
            out.append('\t' + txt(f'{side}F{i}t', fx + fw//2, fy + i*fp + 6, lab, 2, 'PAPER',
                                   'AmmoFilter' if lab == 'AMMO' else 'Filter'))
        # GridIn.gek moves FOn to FiltY + filter * FiltPitch
        trim(side + 'FOn', fx, fy, 4, fh, 'Accent', 255, 5)
        out.append('\t' + txt(side+'Pg', gx+280, 830, '1 / 1', 2, 'PAPER', 'Page'))
        trim(side + 'FilterLight', fx+4, sibling(side+'FOn', 'y'), fw-4, fh, 'Accent', 'filter', 5, 'filter')
        trim(side + 'PageLeft', gx+40, 841, 191, 1, 'DIM', 'page', 4, 'left')
        trim(side + 'PageRight', gx+330, 841, 191, 1, 'DIM', 'page', 4, 'right')

    # M6: the deal grid D (5 x 9 cells of 56 at 680, 240; Tray.gek packs the deal into it, 45 slots C0..C44 like the
    # trader / stash grids). Items wider than 5 cells are shown scaled down to 5 (Tray.gek).
    dc = L['DCell']
    out.append(f'\t<rect name="D"><locus>1</locus><x>{L["DGridX"]}</x><y>{L["DGridY"]}</y><depth>5</depth><_hj>-1</_hj>')
    for i in range(6):
        out.append('\t\t' + box(f'V{i}', i*dc, 0, 1, 9*dc, 'EDGE' if i in (0, 5) else 'LINE', 255, 3))
    for i in range(10):
        out.append('\t\t' + box(f'H{i}', 0, i*dc, 5*dc+1, 1, 'EDGE' if i in (0, 9) else 'LINE', 255, 3))
    out.extend('\t\t' + slot % k for k in range(45))
    out.append('\t\t' + box('Hv', 0, 0, dc, dc, 'HIGHLIGHT', 'hover', 8, extra=HIDDEN))
    out.append('\t</rect>')
    out.append('\t<rect name="Gh"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><visible>0</visible><depth>60</depth>'
               + box('B', 0, 0, PAR % '_w', PAR % '_h', 'GHOST', 'ghost', 1)
               + box('I', 4, 4, PAR % '_w' + '<add>-8</add>', PAR % '_h' + '<add>-8</add>', None, 210, 2) + '</rect>')

    # These static BANK children read only existing state. Tick.gek maps _hz=3
    # to DEAL. BANK/_dn = 0 (Tray.gek): the deal is empty, so the disabled face
    # covers the hover face. Deal.gek still owns all payment checks and input.
    trim('DealHot', L['DealX'], L['DealY'], L['DealW'], L['DealH'], 'DealHover', 255, 3.25,
         extra='<visible>' + PAR % '_hz' + '<eq>3</eq></visible>')
    trim('DealOff', L['DealX'], L['DealY'], L['DealW'], L['DealH'], 'DealDisabled', 255, 3.5,
         extra='<visible>' + PAR % '_dn' + '<eq>0</eq></visible>')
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
                    '[Runtime]'] + [f'{k}={v}' for k, v in skin['runtime'].items()]
                   + ['', '[Layout]'] + [f'{k}={LAYOUT[key][k]}' for k, _ in LAYOUT_KEYS])
        (menus / f'Frame_{key}.xml').write_bytes(xml)
        (cfg / f'Style_{key}.ini').write_bytes(ini)
        if key == ACTIVE:
            (menus / 'Frame.xml').write_bytes(xml)
            (cfg / 'style.ini').write_bytes(ini)
    (uio / 'BANK.txt').write_bytes(crlf([r'BANK\Frame.xml::BarterMenu', 'true']))


def build_flat(folder):
    """Hand-off mode: Frame_<X>.xml, Style_<X>.ini, Frame.xml and style.ini side by side in one folder."""
    import tempfile, shutil
    folder = Path(folder)
    with tempfile.TemporaryDirectory() as tmp:
        build(Path(tmp))
        for f in Path(tmp).rglob('*'):
            if f.is_file() and f.suffix in ('.xml', '.ini'):
                shutil.copyfile(f, folder / f.name)


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        build_flat(sys.argv[1])
    else:
        build(Path(__file__).resolve().parents[2] / 'bank')
    print('ok - styles', ', '.join(STYLES), '- active', ACTIVE)
