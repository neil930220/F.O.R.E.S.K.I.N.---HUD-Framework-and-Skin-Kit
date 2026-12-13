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
        SearchBox=0x121415, SearchBoxFocus=0x313431, SearchText=0xA6A9A6, SearchTextActive=0xF1F1E8,
        CellCat0=0x1D1E20, CellCat1=0x18272E, CellCat2=0x34331C, CellCat3=0x0C0D0E,
        CellCat4=0x202325, CellCat5=0x33231D, CellCat6=0x2A2030, CellCat7=0x212C1C, CellCat8=0x3A181A,
        Accent=0xE4E4DC, HoverVeil=0xF5F6F0, WarningText=0xFF876B,
        DealNormal=0x62521A, DealHover=0x806A22, DealDisabled=0x38341F,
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
        WHITE=0xF5F5F0, PAPER=0xDDDFDB, DIM=0xAFB1AC, COUNT=0xB1B4AF,
        EDGE=0x505250, LINE=0x27292A, PANEL=0x191A1B, TAB=0x343634, DARK=0x090A0B,
        STRIP=0x151718, BACK=0x090A0A, SWITCH=0x1D1F1E, FILTER=0x282B2C, BAR=0x606259,
        INPUT_RIM=0x454845, BUTTON_FOOT=0x837443, BUTTON_SIDE=0x938555, INFO=0x202222,
        RAIL=0x121314, SHADE=0x696962, ICON=0xDADADA, HIGHLIGHT=0xF8F9F2, GHOST=0xB1BBC0,
        PRICE=0xDADBD5, SILVER=0xAEAFAB, BRASS=0xC7B786, EXIT=0x292B2A, INK=0x151717,
        KEY_INK=0xC6C9C7, DARK_BAND=0x070809, MUTED=0x9FA29D, FRAME=0x4B5050,
        CHIP=0x060708, CHIP_INK=0xD5D6D2, SELECTED=0x626560, ACTIVE_ICON=0xFFFFFF,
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
    'A': dict(veil=15, cell=255, hover=29, outline=235, ghost=54, shade=7, tab=194,
              filter=31, thumb=232, page=95, rim=62, drag=74, stripe=78, tag=212),
    'C': dict(veil=25, cell=193, hover=41, outline=236, ghost=67, row=249, shade=21,
              tab=75, filter=80, thumb=252, page=146, bar=216, input=220, arrow=240,
              gloss=31, lip=245, rim=101, drag=69, metal=218, reflection=54, scan=10, slot=186),
}

# (FNV font slot, zoom percent). Font 8 is for capitals and digits only.
# Font 5 at 48% fits the 20-character query plus caret before the clear X.
# A uses icon-only filters. Filter / AmmoFilter are the C labels. Page is TPg / SPg.
# P and N are slot price / quantity (trader, stash and deal grids). SpKt = the SPACE chip, DlTot = the total on DEAL!.
FONTS = {
    'A': dict(Logo=(8, 49), Ttl=(1, 64), Esc=(8, 35), TrT=(8, 33), TrR=(2, 46),
              TbBt=(8, 35), TbSt=(8, 35), DealT=(8, 43), SpKt=(8, 21), DlTot=(8, 30),
              DlT=(8, 31), Info=(2, 46), DlSum=(8, 35), DlCap=(2, 48), DlWarn=(8, 29),
              StT=(8, 33), StQt=(2, 46), StQx=(8, 27), Page=(1, 48), TraderLabel=(8, 22),
              P=(8, 20), N=(2, 33)),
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
              tab=DOWN, filter=DOWN, up=r'interface\shared\line\fade_to_top.dds', **ICON_TEX),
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
# The three wells share a bottom edge at y=828. Leave the 10-unit scroll
# gutters outside the cell areas and keep the sidebar hit boxes disjoint.
LAYOUT['A'].update(
    BuyX=630, BuyY=61, BuyW=159, BuyH=35, SellX=792, SellY=61, SellW=159, SellH=35,
    ClearX=954, ClearY=61, ClearW=56, ClearH=35, DealX=630, DealY=100, DealW=380, DealH=40,
    LeaveX=1508, LeaveY=10, LeaveW=118, LeaveH=34,
    SearchX=1326, SearchY=65, SearchW=290, SearchH=28, SearchClearW=26,
    TZoneX=14, TZoneY=100, TZoneW=610, TZoneH=729,
    SZoneX=1016, SZoneY=100, SZoneW=610, SZoneH=729,
    DZoneX=630, DZoneY=144, DZoneW=380, DZoneH=684,
    TGridX=14, TGridY=100, TCell=56, SGridX=1056, SGridY=100, SCell=56,
    DGridX=630, DGridY=144, DCell=76,
    TFiltX=590, SFiltX=1016, FiltY=100, FiltPitch=38, FiltW=34, FiltH=34,
)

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
    return (selected, 'FILTER', 'SELECTED') if background else (selected, 'KEY_INK', 'ACTIVE_ICON')


def classic_layout(L):
    """Non-clickable surfaces and labels anchored to the M7 click layout."""
    bx, by, bw, bh = (L['Buy'+k] for k in 'XYWH')
    sx, cx = L['SellX'], L['ClearX']
    dx, dy, dw, dh = (L['Deal'+k] for k in 'XYWH')
    mid, cy = dx + dw//2, dy + dh//2
    qx, qy, qw = L['SearchX'], L['SearchY'], L['SearchW']
    gx, gy, dc = L['DGridX'], L['DGridY'], L['DCell']
    nonempty = '<visible>' + PAR % '_dn' + '<gt>0</gt></visible>'
    # Ttl is one formatted runtime string, including the merchant's name.
    # Keep it whole, with a distinct title above it and a quiet exit key.
    entries = [
        ('TtlBar', 0, 0, 1640, 54, 'STRIP', 255, 2),
        ('Logo', 32, 14, 'B.A.N.K.', 1, 'WHITE'),
        ('Ttl', 190, 23, '.', 1, 'PAPER'),
        ('Esc', L['LeaveX'] + L['LeaveW']//2, L['LeaveY'] + L['LeaveH']//2 - 9, 'LEAVE', 2, 'PAPER'),
        ('TrT', L['TGridX']+10, by+10, 'SHOWCASE', 1, 'PAPER'),
        ('TrR', L['TGridX']+10*L['TCell']-10, by+11, 'REFRESH STORE', 4, 'DIM'),
        ('StT', L['SGridX']+10, by+10, 'STASH', 1, 'PAPER'),
        ('StQt', qx+10, qy+7, 'SEARCH', 1, 'SearchText'),
        ('StQx', qx+qw-L['SearchClearW']//2, qy+7, 'X', 2, 'PAPER', None, HIDDEN),
        ('TbOn', bx, by+bh-2, bw, 2, 'Accent', 255, 4),
        ('TbBt', bx+bw//2-3, by+bh//2-9, 'BUY', 2, 'WHITE'),
        ('TbSt', sx+bw//2+3, by+bh//2-9, 'SELL', 2, 'WHITE'),
        ('TbBi', bx+bw-37, by+(bh-25)//2, 25, 25, 'WHITE', 255, 5, 'i_cart'),
        ('TbSi', sx+12, by+(bh-25)//2, 25, 25, 'WHITE', 255, 5, 'i_cart'),
        ('TbCi', cx+(L['ClearW']-24)//2, by+(bh-24)//2, 24, 24, 'PAPER', 255, 5, 'i_clear'),
        ('SpK', dx+4, dy+4, 53, 17, 'CHIP_INK', 255, 5),
        ('SpKt', dx+30, dy+7, 'SPACE', 2, 'INK'),
        ('DlHs', mid-74, cy-16, 32, 32, 'WHITE', 255, 5, 'i_deal'),
        ('DealT', mid, cy-11, 'DEAL!', 2, 'WHITE'),
        ('DlCuB', dx+dw-130, dy+9, 1, dh-18, 'BRASS', 125, 5, 'solid', nonempty),
        ('DlCu', dx+dw-119, cy-10, 20, 20, 'WHITE', 255, 5.5, 'i_cur', nonempty),
        ('DlTot', dx+dw-96, cy-8, ' ', 1, 'WHITE', None, nonempty),
        ('DlPl', gx, gy, 5*dc+1, 9*dc+1, 'PANEL', 255, 2),
        ('DlT', mid, gy+(9*dc)//2-8, 'DRAG ITEMS HERE', 2, 'MUTED'),
        ('Info', L['TGridX']+122, 838, 'hover an item', 1, 'DIM', None, '<wrapwidth>445</wrapwidth>'),
        ('DlSum', mid, 833, ' ', 2, 'PAPER', None, nonempty),
        ('DlCap', mid, 855, ' ', 2, 'DIM', None, nonempty),
        ('DlWarn', L['SGridX']+4, 844, ' ', 1, 'WarningText', None, '<wrapwidth>440</wrapwidth>'),
    ]
    for side, prefix in (('T', 'Tr'), ('S', 'St')):
        x, y, size = L[side+'GridX'], L[side+'GridY'], L[side+'Cell']
        entries.extend([
            (prefix+'Pl', x, y, size*10+1, size*13+1, 'PANEL', 255, 2),
            (prefix+'Hd', x, by, size*10+1, y-by-3, 'STRIP', 255, 3),
            (prefix+'F', L[side+'FiltX'], L['FiltY'], L['FiltW'], size*13, 'DARK', 255, 3),
        ])
    return {entry[0]: entry for entry in entries}


def classic_trim(L):
    """Metal header, independent alternating grid rows and a solid gold action bar."""
    yield ('TitleLight', 0, 0, 1640, 53, 'PAPER', 9, 2.5, 'down')
    yield ('BarEdge', 0, 53, 1640, 1, 'BAR', 152, 3)
    yield ('BrandBand', 14, 5, 134, 44, 'TAB', 255, 3)
    yield ('BrandCut', 148, 5, 31, 64, 'TAB', 255, 3, 'cut')
    yield ('BrandLip', 14, 5, 3, 44, 'BRASS', 255, 4)
    yield ('AccountRule', 304, 14, 210, 1, 'BRASS', 92, 3, 'right')
    yield ('ExitFrame', L['LeaveX']-1, L['LeaveY']-1, L['LeaveW']+2, L['LeaveH']+2, 'BAR', 204, 2.8)
    for side, cols, rows in (('T', 10, 13), ('S', 10, 13), ('D', 5, 9)):
        x, y, size = L[side+'GridX'], L[side+'GridY'], L[side+'Cell']
        for row in range(1, rows, 2):
            yield (f'{side}Band{row}', x, y+size*row, cols*size, size, 'DARK_BAND', 'stripe', 2.5)
    for side, name, width in (('T', 'Show', 118), ('S', 'Store', 82)):
        x, y = L[side+'GridX'], L[side+'GridY']
        yield (name+'Band', x, y-35, width, 31, 'TAB', 255, 4)
        yield (name+'Cut', x+width, y-35, 32, 45, 'TAB', 255, 4, 'cut')
        yield (name+'Lip', x, y-35, width, 1, 'PAPER', 59, 4.5)
    edge = L['TGridX'] + 10*L['TCell']
    yield ('RefreshLight', edge-168, L['BuyY']+4, 168, 31, 'PAPER', 15, 3.6, 'left')
    yield ('RefreshRule', edge-136, L['BuyY']+8, 1, 20, 'BAR', 174, 4)
    qx, qy, qw, qh = (L['Search'+k] for k in 'XYWH')
    yield ('QueryRim', qx-1, qy-1, qw+2, qh+2, 'INPUT_RIM', 255, 3.5)
    yield ('QueryLine', qx, qy+qh-1, qw, 1, 'DIM', 107, 4.5)
    # The script moves TbOn. Both selected surfaces follow its x.
    bx, by, bw, bh = (L['Buy'+k] for k in 'XYWH')
    edge = L['SellX'] + L['SellW']
    yield ('TabSheen', bx, by, edge-bx, bh, 'PAPER', 37, 3.5, 'down')
    yield ('TabSilver', sibling('TbOn', 'x'), by, bw, bh-2, 'SILVER', 255, 3.7)
    yield ('TabWash', sibling('TbOn', 'x'), by, bw, bh-2, 'WHITE', 'tab', 4, 'tab')
    yield ('TabLip', bx, by, edge-bx, 1, 'PAPER', 84, 4.2)
    yield ('TabGap', bx+bw, by, L['SellX']-bx-bw, bh, 'BACK', 255, 4.3)
    yield ('TabCut', bx, by, 33, round(bh*16/11), 'BACK', 255, 4.8, 'cut')
    # A mirrored bevel for the right tab. The vanilla cut only faces left.
    for i in range(12):
        yield (f'TabBevel{i}', edge-24+i*2, by+3*i, 24-i*2, min(3, bh-3*i), 'BACK', 255, 4.8)
    yield ('ClearLip', L['ClearX'], by, L['ClearW'], 1, 'PAPER', 74, 4)
    dx, dy, dw, dh = (L['Deal'+k] for k in 'XYWH')
    # Solid normal, hover and empty faces share a fine double edge.
    for name, x, y, w, h, tint in (
        ('DealEdge', dx, dy, dw, 1, 'BRASS'), ('DealFoot', dx, dy+dh-1, dw, 1, 'BUTTON_FOOT'),
        ('DealLeft', dx, dy+1, 1, dh-2, 'BUTTON_SIDE'), ('DealRight', dx+dw-1, dy+1, 1, dh-2, 'BUTTON_SIDE'),
        ('DealInsetTop', dx+1, dy+1, dw-2, 1, 'BACK'), ('DealInsetFoot', dx+1, dy+dh-2, dw-2, 1, 'BACK'),
        ('DealInsetLeft', dx+1, dy+2, 1, dh-4, 'BACK'), ('DealInsetRight', dx+dw-2, dy+2, 1, dh-4, 'BACK')):
        yield (name, x, y, w, h, tint, 227, 4.5)
    yield ('SpaceTip', dx+57, dy+4, 11, 25, 'CHIP_INK', 255, 5, 'cut')
    gx, gy, dc = L['DGridX'], L['DGridY'], L['DCell']
    w, h = 5*dc, 9*dc
    for name, x, y, width, height in (
        ('Top', gx-1, gy-1, w+2, 1), ('Bottom', gx-1, gy+h+1, w+2, 1),
        ('Left', gx-1, gy, 1, h+1), ('Right', gx+w+1, gy, 1, h+1)):
        yield ('Tray'+name, x, y, width, height, 'Accent', 'rim', 4.8)
    yield ('FooterRule', 14, gy+h+5, 1612, 1, 'BAR', 91, 3)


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


DECORATIONS = {'A': tuple(classic_trim(LAYOUT['A'])), 'C': tuple(mojave_trim())}
# M7: decoration INSIDE every item cell (trader, stash and deal grids: rect C<k>, the runtime tile the scripts
# place). Any number of extra image children, any depth, sized from the cell with PAR % '_w' / PAR % '_h' (the
# item's footprint in units; also _ix _iy _iw _ih = the picture's box). The scripts only set the cell's own x y _w
# _h _ix _iy _iw _ih visible and, by name, B (red green blue), I (filename alpha), P / N (string), Sw (visible), and
# never walk a cell's children, so new names are safe - just never B, I, P, N, Sw, Cu, CuB.
# Opaque inset B covers the stock lines, so there is a single unbroken
# outline around the entire footprint even on a multi-cell item. PriceShade
# and CuB are above the item, below the cap and the small price numerals.
W, H = PAR % '_w', PAR % '_h'
SLOT_TRIM = {
    'A': (
        ('ItemRim', 0, 0, W, H, 'FRAME', 255, 0.75),
        ('ItemShade', 1, 1, W+'<sub>2</sub>', H+'<sub>2</sub>', 'CHIP', 77, 1.5, 'up'),
        ('PriceShade', 1, 1, 52, 14, 'CHIP', 'tag', 3.5, 'right'),
    ),
    'C': (),
}
CAPTIONS = {'A': (('TraderLabel', 190, 7, 'TRADER PROFILE', 1, 'BRASS'),), 'C': ()}
TINTS = {
    'A': dict(TbBt=BUY_INK, TbBi=BUY_INK, TbSt=SELL_INK, TbSi=SELL_INK, EscB='EXIT', TbC='TAB'),
    'C': {},
}
for side, _, _ in GRIDS:
    for i in range(6):
        TINTS['A'][f'{side}F{i}'] = filter_ink(side, i, background=True)
        TINTS['A'][f'{side}F{i}i'] = filter_ink(side, i)

ITEM_INK = {'A': sibling('I', 'alpha') + '<mul>0.8</mul><add>51</add>', 'C': 255}
PLACE = {'A': classic_layout(LAYOUT['A']), 'C': {}}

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

    alphas['currency'] = sibling('I', 'alpha') + '<mul>0.7</mul><add>48</add>'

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
    for name, k in (('TbB', 'Buy'), ('TbS', 'Sell'), ('TbC', 'Clear'),
                    ('Deal', 'Deal'), ('EscB', 'Leave'), ('StQ', 'Search')):
        old = next(a for a in BOX if a[0] == name)
        place.setdefault(name, (name, L[k+'X'], L[k+'Y'], L[k+'W'], L[k+'H']) + tuple(old[5:]))
    place.setdefault('TbOn', ('TbOn', L['BuyX'], L['BuyY'] + L['BuyH'] - 4, L['BuyW'], 4, 'Accent', 255, 4))
    out.extend('\t' + box(*place.get(args[0], args)) for args in BOX)
    out.extend('\t' + txt(*place.get(args[0], args)) for args in TXT)

    def trim(*args, **kwargs):
        out.append('\t' + box(*args, **kwargs))

    if style == 'C':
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
    if style == 'A':
        fill = box('B', 1, 1, W+'<sub>2</sub>', H+'<sub>2</sub>', 'CellCat0', 'cell', 1)
        price = (box('CuB', 1, 1, 52, 14, 'CHIP', 111, 4)
                 + box('Cu', 2, 1, 14, 14, 'PAPER', 'currency', 4.6, 'i_cur')
                 + txt('P', 17, 2, '.', 1, 'PRICE', d=5, alpha=skin['item_ink'])
                 + txt('N', W+'<sub>3</sub>', H+'<sub>13</sub>', '.', 4, 'COUNT', d=5, alpha=skin['item_ink']))
    else:
        fill = box('B', 1, 1, W+'<add>-1</add>', H+'<add>-1</add>', 'CellCat0', 'cell', 1)
        price = (box('CuB', 2, 3, 13, 13, 'BACK', 200, 4.5)
                 + box('Cu', 3, 4, 11, 11, 'WHITE', 255, 4.6, 'i_cur')
                 + txt('P', 17, 1, '.', 1, 'PRICE', d=5, alpha=skin['item_ink'])
                 + txt('N', W+'<add>-4</add>', H+'<add>-19</add>', '.', 4, 'COUNT', d=5, alpha=skin['item_ink']))

    def slots(size, count):
        # The initial dimensions must agree with this grid before scripts
        # supply the actual footprint and artwork bounds.
        item = ('<rect name="C%d"><locus>1</locus><x>0</x><y>0</y>'
                f'<_w>{size}</_w><_h>{size}</_h><_ix>4</_ix><_iy>4</_iy>'
                f'<_iw>{size-8}</_iw><_ih>{size-8}</_ih><visible>0</visible><depth>4</depth>'
                + fill + ''.join(box(*args) for args in skin['slot_trim'])
                + box('I', PAR % '_ix', PAR % '_iy', PAR % '_iw', PAR % '_ih', 'ICON', 255, 2)
                + price
                + box('Sw', W+'<div>2</div><sub>14</sub>', H+'<div>2</div><sub>14</sub>', 28, 28,
                      'WHITE', 235, 6, 'i_swap', HIDDEN)
                + '</rect>')
        out.extend('\t\t' + item % k for k in range(count))

    def hover_rim():
        # The same relative expressions work under all three grid parents.
        hx, hy, hw, hh = (sibling('Hv', key) for key in ('x', 'y', 'width', 'height'))
        right = hx + '<add src="sibling(Hv)" trait="width"/><sub>1</sub>'
        bottom = hy + '<add src="sibling(Hv)" trait="height"/><sub>1</sub>'
        for name, x, y, w, h in (('Top', hx, hy, hw, 1), ('Bottom', hx, bottom, hw, 1),
                                 ('Left', hx, hy, 1, hh), ('Right', right, hy, 1, hh)):
            out.append('\t\t' + box('Rim' + name, x, y, w, h, 'Accent', 'outline', 9,
                                    extra='<visible>' + sibling('Hv', 'visible') + '</visible>'))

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
        slots(cs, 80)
        out.append('\t\t' + box('Hv', 0, 0, cs, cs, 'HIGHLIGHT', 'hover', 8, extra=HIDDEN))

        hover_rim()

        # Zero-based page indicator. Pack.gek guarantees _pgn >= 1.
        step = f'<copy>{gh}</copy><div src="parent()" trait="_pgn"/>'
        out.append('\t\t' + box('Rail', gw+4, 0, 5, gh, 'RAIL', 255, 2))
        out.append('\t\t' + box('Thumb', gw+4, step + '<mul src="parent()" trait="_pg"/>', 5, step,
                                'Accent', 'thumb', 3, extra='<visible>' + PAR % '_pgn' + '<gt>1</gt></visible>'))
        out.append('\t\t' + box('Shade', 1, 1, gw-1, gh-1, 'SHADE', 'shade', 2, 'down'))
        out.append('\t</rect>')

        for i, ico in enumerate(FILTER_ICONS):
            y = fy + i*fp
            trim(f'{side}F{i}', fx, y, fw, fh, 'FILTER', 255, 4)
            if style == 'A':
                # GridIn already shows the long name on hover.
                trim(f'{side}Focus{i}', fx, y, fw, fh, 'PAPER', 37, 4.3,
                     extra='<visible>' + sibling(side, '_hf') + f'<eq>{i}</eq></visible>')
                trim(f'{side}F{i}i', fx+(fw-25)//2, y+(fh-25)//2, 25, 25, 'PAPER', 255, 4.7, 'i_'+ico)
            else:
                trim(f'{side}F{i}i', fx+(fw-22)//2, y+fh//2, 22, 22, 'PAPER', 255, 4.7, 'i_'+ico)
                lab = FILTER_NAMES[i]
                out.append('\t' + txt(f'{side}F{i}t', fx+fw//2, y+6, lab, 2, 'PAPER',
                                       'AmmoFilter' if lab == 'AMMO' else 'Filter'))
        # GridIn.gek moves FOn to FiltY + filter * FiltPitch.
        if style == 'A':
            trim(side+'FOn', fx if side == 'T' else fx+fw-2, fy, 2, fh, 'Accent', 240, 5)
            trim(side+'FilterLight', fx, sibling(side+'FOn', 'y'), fw, fh, 'Accent', 'filter', 4.5, 'filter')
            px = gx+55 if side == 'T' else gx+gw-45
            out.append('\t' + txt(side+'Pg', px, gy+gh+17, '1 / 1', 2, 'PAPER', 'Page'))
            trim(side+'PageLeft', px-54, gy+gh+25, 22, 1, 'DIM', 'page', 4, 'left')
            trim(side+'PageRight', px+32, gy+gh+25, 22, 1, 'DIM', 'page', 4, 'right')
        else:
            trim(side + 'FOn', fx, fy, 4, fh, 'Accent', 255, 5)
            out.append('\t' + txt(side+'Pg', gx+280, 830, '1 / 1', 2, 'PAPER', 'Page'))
            trim(side + 'FilterLight', fx+4, sibling(side+'FOn', 'y'), fw-4, fh, 'Accent', 'filter', 5, 'filter')
            trim(side + 'PageLeft', gx+40, 841, 191, 1, 'DIM', 'page', 4, 'left')
            trim(side + 'PageRight', gx+330, 841, 191, 1, 'DIM', 'page', 4, 'right')

    # The deal grid has its own pitch, with the same slot template.
    dc = L['DCell']
    out.append(f'\t<rect name="D"><locus>1</locus><x>{L["DGridX"]}</x><y>{L["DGridY"]}</y><depth>5</depth><_hj>-1</_hj>')
    for i in range(6):
        out.append('\t\t' + box(f'V{i}', i*dc, 0, 1, 9*dc, 'EDGE' if i in (0, 5) else 'LINE', 255, 3))
    for i in range(10):
        out.append('\t\t' + box(f'H{i}', 0, i*dc, 5*dc+1, 1, 'EDGE' if i in (0, 9) else 'LINE', 255, 3))
    slots(dc, 45)
    out.append('\t\t' + box('Hv', 0, 0, dc, dc, 'HIGHLIGHT', 'hover', 8, extra=HIDDEN))
    if style == 'A':
        hover_rim()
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
