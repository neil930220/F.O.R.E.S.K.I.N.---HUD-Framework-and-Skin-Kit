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
        CellCat0=0x1A1C1E, CellCat1=0x18252C, CellCat2=0x2C2C1E, CellCat3=0x0D0F10,
        CellCat4=0x1E2224, CellCat5=0x2B211D, CellCat6=0x241F29, CellCat7=0x20291D, CellCat8=0x31191C,
        Accent=0xE4E4DC, HoverVeil=0xF5F6F0, WarningText=0xFF876B,
        DealNormal=0xE6B85C, DealHover=0xF9D275, DealDisabled=0x25231C,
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
        WHITE=0xF5F5F0, PAPER=0xDDDFDB, DIM=0xAFB1AC, COUNT=0xB8BCBA,
        EDGE=0x373B3C, LINE=0x222527, SHOW_LINE=0x2C3033, SCROLL=0x595E62,
        TRAY_LINE=0x16181A, PANEL=0x121416, TAB=0x343634, DARK=0x090A0B,
        STRIP=0x151718, BACK=0x090A0A, SWITCH=0x1D1F1E, FILTER=0x000000, BAR=0x606259,
        INPUT_RIM=0x454845, RAIL=0x121314, SHADE=0x696962, LOCK=0x0B0C0C, LOCK_HATCH=0x5A5B57, ICON=0xDADADA, HIGHLIGHT=0xF8F9F2,
        GHOST=0xB1BBC0, PRICE=0xDADBD5, BRASS=0xC7B786, EXIT=0x292B2A, INK=0x1A1B1C,
        KEY_INK=0x777D80, DARK_BAND=0x070809, MUTED=0x515659, FRAME=0x3A3E40,
        CHIP=0x060708, SELECTED=0x303435, ACTIVE_ICON=0xFFFFFF, BLACK=0x000000, TRAY=0x080A0B,
        GLASS=0x1A1C1E, ITEM_RIM=0x4C5354, HOVER_FILL=0x605B5C, GRID_LINE=0x232323, AMB_WARM=0x353026, AMB_COOL=0x1E2229, AMB_BASE=0x141415, SLOT_TINT=0x1E1F1F, CAP=0xB8B4A8, TRACK=0x111315, FILT_IDLE_INK=0x5C6064, THUMB=0x484C50, WELL_RIM=0x222528,
        SPACE_IDLE=0x343635, SPACE_INK_IDLE=0x161716, CLR_IDLE=0x1B2329, CLR_IDLE_EDGE=0x252D33, CLR_IDLE_INK=0x5C646A,
        HEAD_RULE=0x26292C, FOOT_RULE=0x24272A, TIP_RIM=0x3E4246, TIP_BG=0x000000, TIP_NAME=0xC8CACA, TIP_GOLD=0xD8D08A, INF_ROW=0x111212, CTX_GAP=0x0A0B0B, CTX_BAR=0x242625, CTX_CELL=0x1B1C1C, CTX_HOT=0x3E0806, CTX_HOT2=0x5A0E0A, CTX_INK=0xB4B6B5, CTX_INK_HOT=0xEADADA, ISP_BG=0x000000, ISP_TITLE=0x191B1B, ISP_NAME=0xD6D8D8, ISP_ICON=0x9A9C9C, ISP_X=0x410C0C, ISP_X_HOT=0x7A1712, ISP_X_INK=0xC8CACA, ISP_PATH=0x6E7272, ISP_STRIPE=0x3C3E40, ISP_EDGE=0x4B4F52, ISP_RULE=0x191B1B, ISP_DESC=0xA8AAAA, AMT_TITLE=0x2B2F33, AMT_TITLE_HI=0x3C4247, AMT_RULE=0x0B0A0D, AMT_BODY=0x151718, AMT_FOOT=0x1C1F22, AMT_FOOT_RULE=0x2C2F31, AMT_TRACK=0x0C0E0F, AMT_TRACK_EDGE=0x2A2D30, AMT_FILL=0xBBA069, AMT_KNOB_RIM=0xB4B8BC, AMT_KNOB=0x60666C, AMT_KNOB_HI=0xA3A7AC, AMT_BTN=0x23272A, AMT_BTN_EDGE=0x3A3E42, AMT_BTN_HOT=0x353B40, AMT_NUM=0x090B0D, AMT_NUM_EDGE=0x24272A, AMT_INK=0xE2E4E4, AMT_DIM=0x8C9093, AMT_CAP=0x8C8478, AMT_OK=0x8E949A, AMT_OK_HI=0xD6DADC, AMT_OK_HOT=0xB4BABF, AMT_OK_EDGE=0xC2C6C9, AMT_OK_INK=0x26282B, INF_ICON=0xA8B0B4, INF_LABEL=0xD2D2D2, INF_NEG=0xB01818, INF_POS=0x6E9A5A, PLATE_OUT=0x080A0A, PLATE_SUR=0x171B1D, PLATE_EDGE=0x111618, PLATE_FILL=0x282C2F, PLATE_HI=0x3C4043, PLATE_HI2=0x32363A, PLATE_LO=0x121717, KEYF_FRAME=0x161816, KEYF_FACE=0x3A3A38, KEYF_HI=0x555855, KEYF_SIDE=0x464643, KEYF_LIP=0x262722, KEYF_INK=0x8C8E89, INF_RULE=0x8A8D8F, INF_INK=0xC8CACA, INF_DIM=0x8A8D8F, INF_BAR=0xC8CACA, INF_BAR_BG=0x15181A, WIN=0x0A0C0D, WIN_EDGE=0x383C40, WELL=0x090A0B, STATUS=0x0D0F10,  # owner fix 18:21x: was 0x484846 (Bald: slightly more bright)
        FILT_NONE=0x111314, FILT_HAS=0x3A3D3F, FILT_SEL=0xB4B8B9, FILT_SEL_INK=0x17191A,  # owner fix 18:10x  # owner fix 18:5x: S.A.C.K.'s SackPlate 26,28,30
        IRON_TOP=0x343739, IRON_MID=0x252829, IRON_BASE=0x161819, IRON_EDGE=0x45494C,
        SILVER_TOP=0xEAECEB, SILVER_MID=0xC2C5C4, SILVER_BASE=0x8C908F, SILVER_EDGE=0xFBFCFC,
        BLUE_TOP=0x243A4A, BLUE_BASE=0x111E28, BLUE_EDGE=0x3A556A, HEADER=0x303435,
        GOLD_TOP=0xFFF5A8, GOLD_BASE=0xB88635, GOLD_EDGE=0xFFFCE0, GOLD_INK=0x1B160C,
        IDLE_TOP=0x1D1D18, IDLE_EDGE=0x34332A, IDLE_INK=0x898472,
        KEY_TOP=0xE2E4E3, KEY_BASE=0xB5B9B8,
    ),
    'C': dict(
        WHITE=0xFFE6A0, PAPER=0xF1DC9B, DIM=0xD2BB7F, COUNT=0xECDFAB,
        EDGE=0x756740, LINE=0x353B24, PANEL=0x12190F, TAB=0x554827, DARK=0x0E140C,
        STRIP=0x272B1C, BACK=0x0A0E08, SWITCH=0x323523, FILTER=0x363A25, BAR=0xCEAA5A,
        INPUT_RIM=0x9E8647, BUTTON_FOOT=0x3B2C12, BUTTON_SIDE=0xB68B3D, INFO=0x313824,
        LANE=0x2A311C, SUMMARY=0x54421B, ROW=0x313922, RAIL=0x090E08, SHADE=0x64652E, LOCK=0x050804, LOCK_HATCH=0x4A4F33,
        ICON=0xCCC4AB, HIGHLIGHT=0xFFD676, GHOST=0xF7B84A, PRICE=0xFFDA74,
        PHOSPHOR=0xEDC962, BRASS=0xBC984D, LIP=0x817544, RECESS=0x070A05, STEEL=0x55563A,
    ),
}

# Unlisted opacities default to 255. The tray rim is base + drag * _dg.
ALPHAS = {
    'A': dict(veil=15, cell=150,  # owner fix 18:28x: was 255; 18:53x glass (Bald: "get the glass look"): 225 -> 200
                # owner fix 18:6x: items are one solid block, no grid lines through them
              hover=29, outline=235, ghost=54, shade=0, thumb=232,
              page=95, rim=150, drag=50, stripe=19, tag=204, tray_line=90),  # rim / tray_line: owner fix 18:2x
    'C': dict(veil=25, cell=193, hover=41, outline=236, ghost=67, row=249, shade=21,
              tab=75, filter=80, thumb=252, page=146, bar=216, input=220, arrow=240,
              gloss=31, lip=245, rim=101, drag=69, metal=218, reflection=54, scan=10, slot=186),
}

# Owner fix 18:53x (Bald: "whole background, mid drag item here, item color bg, except the box, get the glass look"):
# translucent window, grid floor, deal well and item backings over the game world (no blur); boxes, buttons, lines,
# outlines and the tooltip stay opaque.
GLASS_BG, GLASS_FLOOR, GLASS_WELL = 150, 70, 100   # per layer: over Bg the floor reads ~0.70 opaque, the well ~0.75
# Owner fix 18:5x: glass surfaces (name -> colour key or None, alpha), see frame().
GLASS = {
    'A': dict(Bg=('WIN', GLASS_BG),  # owner fix 18:31x: a floating window (235); 18:53x glass 150
              # owner fix 18:53x: no plates under the grids / deal (were 180) - the floor (AmbB) and well carry the glass
              TrPl=(None, 0), StPl=(None, 0), DlPl=(None, 0),
              TtlBar=(None, 235), TrHd=(None, 235), StHd=(None, 235)),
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
ICONS = ('cur', 'swap', 'deal', 'cart', 'clear', 'cat_all', 'cat_wpn', 'cat_ammo', 'cat_gear', 'cat_aid', 'cat_misc',
         'cart_buy', 'cart_sell', 'cut_l', 'cut_r', 'cut_bl', 'cut_br', 'crown_bl', 'crown_br', 'foot_bl', 'foot_br', 'glint_l', 'glint_r', 'clear_wash', 'polish', 'reflect',
         'keycap', 'keycap_wash', 'vignette', 'glow_tl', 'glow_tr', 'slot_up', 'slot_down', 'hatch', 'st_shield', 'st_cnd', 'st_wg', 'st_vw', 'st_dmg', 'st_dps', 'st_fx', 'st_add', 'ctx_info', 'ctx_add', 'ctx_amt', 'ctx_rm', 'ctx_more', 'istripe', 'isp_glass')
ICON_TEX = {'i_' + n: 'FORESKIN\\Addons\\BANK\\icons\\' + n + '.dds' for n in ICONS}
FILTER_ICONS = ('cat_all', 'cat_wpn', 'cat_ammo', 'cat_gear', 'cat_aid', 'cat_misc')
FILTER_NAMES = ('ALL', 'WPN', 'AMMO', 'GEAR', 'AID', 'MISC')
TEXTURES = {
    'A': dict(solid=SOLID, down=DOWN, left=LEFT, right=RIGHT, cut=CUT, buy=BUY, sell=SELL,
              **ICON_TEX),
    'C': dict(solid=SOLID, down=DOWN, left=LEFT, right=RIGHT, cut=CUT, buy=BUY, sell=SELL,
              tab=RIGHT, filter=DOWN, summary=DOWN, **ICON_TEX),
}
TRAITS = ["_st 1", "_on 0", "_disc 0", "_bm 0", "_sm 0", "_tab 0", "_cx 0", "_pin 0", "_mp 0", "_hz 0", "_quit 0", "_tk 0",
          "_fc 0", "_md 3", "_ow 0", "_kq 1", "_ox 0", "_oy 0",
          # M3: drag state (0 idle, 1 pressed, 2 dragging), item, press point, right button, caps
          "_dg 0", "_dj -1", "_dx 0", "_dy 0", "_rq 0", "_pc 0", "_tc 0",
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
    # owner request 2026-12-14 ("add search to trader too"): the trader's SEARCH box (W 0 = none, style C)
    ('TSearchX', 0), ('TSearchY', 0), ('TSearchW', 0), ('TSearchH', 0),
)
LAYOUT = {key: dict(LAYOUT_KEYS) for key in ('A', 'C')}
# The three wells share a bottom edge at y=828. Leave the 10-unit scroll
# gutters outside the cell areas and keep the sidebar hit boxes disjoint.
# Owner fix 18:29x (Bald, EFT critique 5: "nearly touching the screen edges, flatter top bar, flatter / wider
# BUY / SELL"): style A frame 1680 x 872 (was 1640 x 880), cells 58 (was 56), deal cells 78 (was 76), title bar 40
# (was 54), tabs 166 x 30 (were 154 x 35). Height is bound by the 10 x 13 grids at a 16:9 width.
# Owner fix 18:31x (Bald, ChatGPT "direction A: floating window"): the deal column narrower - 5 x 12 cells of 58
# (was 5 x 9 of 78), so the window is 1580 x 868 with a margin round it; tabs 120 / 120 / clear 42 over it.
LAYOUT['A'].update(
    BuyX=650, BuyY=44, BuyW=120, BuyH=30, SellX=773, SellY=44, SellW=120, SellH=30,
    ClearX=898, ClearY=44, ClearW=42, ClearH=30, DealX=650, DealY=78, DealW=290, DealH=54,
    LeaveX=1458, LeaveY=5, LeaveW=118, LeaveH=30,
    SearchX=1276, SearchY=49, SearchW=284, SearchH=21, SearchClearW=26,
    TSearchX=304, TSearchY=49, TSearchW=284, TSearchH=21,   # the stash box mirrored into the SHOWCASE header
    TZoneX=14, TZoneY=78, TZoneW=630, TZoneH=755,
    SZoneX=946, SZoneY=78, SZoneW=630, SZoneH=755,
    DZoneX=650, DZoneY=136, DZoneW=290, DZoneH=465,   # owner fix 18:48x: the 8-row deal grid only (was 696, 12 rows - the hover lit the info panel too)
    TGridX=14, TGridY=78, TCell=58, SGridX=986, SGridY=78, SCell=58,
    DGridX=650, DGridY=136, DCell=58,
    TFiltX=599, SFiltX=948, FiltY=78, FiltPitch=38, FiltW=34, FiltH=34,
)
FRAME = {'A': (1580, 868), 'C': (1640, 880)}
DROWS = {'A': 8, 'C': 9}   # owner fix 18:47x: A 8 (was 12) - the item info panel sits under it   # deal grid rows (5 columns); BANK/D/_dr for DGrid / Drag / Tray
BAR_H = 40   # style A title bar height (owner fix 18:29x, was 54)

HIDDEN = '<visible>0</visible>'
CTX_ROWS, CTX_RH, CTX_RP, CTX_W = 3, 18, 19, 160   # M9 item menu (Ctx.gek: rows 1 unit in, CTX_RP apart)
# M9 amount picker (owner fix 21:5x, Bald's Tarkov split dialog): AMT_W x AMT_H, title bar AMT_TH high, footer from
# AMT_FY; slider track at AMT_SX / AMT_SY, AMT_SW x AMT_SH, knob AMT_KW x AMT_KH. AMT_BTN = the buttons (name, x, y, w,
# h): B0 HALF, B1 ALL, B2 OK, B3 minus, B4 plus, B5 close - Ctx.gek hit-tests the same numbers.
AMT_W, AMT_H, AMT_TH, AMT_FY = 300, 124, 24, 90
AMT_SX, AMT_SY, AMT_SW, AMT_SH, AMT_KW, AMT_KH = 12, 47, 168, 7, 7, 15
AMT_BTN = (('HALF', 12, 101, 44, 16), ('ALL', 60, 101, 44, 16), ('OK', 216, 100, 72, 18),
           ('-', 192, 42, 17, 17), ('+', 248, 42, 17, 17), ('X', 281, 5, 14, 14))
INF_ROWS = 10   # the info panel's stat rows (Info.gek: InfRow.gek stops at this many)
# Owner request 2026-12-14 (Bald's Tarkov inspect crop): the INSPECT window Isp - ISP_W wide, title ISP_TH, the
# path / weight line under it, the picture area at ISP_PY (ISP_PH high, the stripes istripe.dds 1 texel a unit), the
# stat rows from ISP_SY in two columns (ISP_ROWS rows K0.., ISP_CW wide, 18 high at a 21 pitch), the description
# (ISP_DH high) under them. Isp.gek: the same numbers.
ISP_W, ISP_TH, ISP_PY, ISP_PH, ISP_SY, ISP_ROWS, ISP_DH = 480, 20, 40, 230, 278, 16, 70
ISP_CW = (ISP_W - 2 - 3*8) // 2
LOCK_ALPHA = 120   # the dim under the hatch on the grid the deal does not take from
LOCK_HATCH_ALPHA = 90   # the stripes over it
PAR = '<copy src="parent()" trait="%s"/>'
TITLE_SHIFT = 170  # owner fix 18:23x: the header text starts where the brand plate began (x 20)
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
    # owner fix 18:31x: carry weight (Wt.gek); placed in style A's status bar by classic_layout, hidden elsewhere
    ('Wt', 1600, 860, ' ', 4, 'DIM', 'Info', HIDDEN),
)


def sibling(name, trait):
    return f'<copy src="sibling({name})" trait="{trait}"/>'


# Variable colours are triples of (state expression, colour at 0, colour at 1).
# Tick.gek sets BANK/_tab to 0 (buy) or 1 (sell). GridIn.gek writes T/S/_ft.
BUY_INK = (PAR % '_tab', 'INK', 'PAPER')
SELL_INK = (PAR % '_tab', 'PAPER', 'INK')


HAS_DEAL = PAR % '_dn' + '<gt>0</gt>'
DEAL_INK = (HAS_DEAL, 'IDLE_INK', 'GOLD_INK')


def filter_ink(side, index):
    selected = sibling(side, '_ft') + f'<eq>{index}</eq>'
    return selected, 'KEY_INK', 'ACTIVE_ICON'


def filter_ink_a(side, index):
    # owner fix 18:10x: dark icon on the light grey selected button, white otherwise
    selected = sibling(side, '_ft') + f'<eq>{index}</eq>'
    return selected, 'ACTIVE_ICON', 'FILT_SEL_INK'


def mid_y(centre, role):
    """Owner fix 18:2x: y for a style-A text whose visible middle should sit on centre. FNV has no vertical justify;
    measured in game, font 8's capitals / digits have their middle about 0.08 x zoom below the text's y."""
    return round(centre - 0.08 * FONTS['A'][role][1])


def space_plate(L):
    # The base and its gloss share a single inset from the one-unit perimeter.
    return L['DealX']+2, L['DealY']+2, 57, 18   # owner fix 18:34x: inside DEAL!'s 1-unit outline (was +1)


def classic_layout(L):
    """Non-clickable surfaces and labels anchored to the M7 click layout."""
    bx, by, bw, bh = (L['Buy'+k] for k in 'XYWH')
    sx, cx = L['SellX'], L['ClearX']
    dx, dy, dw, dh = (L['Deal'+k] for k in 'XYWH')
    mid, cy = dx + dw//2, dy + dh//2
    qx, qy, qw = L['SearchX'], L['SearchY'], L['SearchW']
    gx, gy, dc = L['DGridX'], L['DGridY'], L['DCell']
    key_x, key_y, key_w, key_h = space_plate(L)
    nonempty = '<visible>' + HAS_DEAL + '</visible>'
    FW, FH = FRAME['A']
    # header titles on their bar's centre line (owner fix 18:24x: by+15 for the 61..97 bar), footer under the grids
    head_y = by + (L['TGridY'] - 3 - by)//2 - 3
    foot = L['TGridY'] + 13*L['TCell'] + 6 + 7   # status bar top + 7 (owner fix 18:31x)
    # Ttl is one formatted runtime string, including the merchant's name.
    # Keep it whole, with a distinct title above it and a quiet exit key.
    entries = [
        ('Bg', 0, 0, FW, FH, 'BACK', GLASS_BG, 1),   # owner fix 18:53x: glass, the world shows through
        ('TtlBar', 0, 0, FW, BAR_H, 'STRIP', 255, 2),
        ('Logo', 32, 14, 'B.A.N.K.', 1, 'WHITE', None, HIDDEN),  # owner fix 18:23x: removed (kept hidden)
        ('Ttl', 190-TITLE_SHIFT, 17, '.', 1, 'PAPER'),
        # owner fix 18:23x: LEAVE on its button's centre line (Bald: "center the leave"; was 6 units high)
        ('Esc', L['LeaveX'] + L['LeaveW']//2, mid_y(L['LeaveY'] + L['LeaveH']/2, 'Esc'), 'LEAVE', 2, 'PAPER'),
        # Owner fix 18:24x (Bald: "center the text, vertically. remove the refresh store"): the header titles and the
        # search text 5 units lower, on their bars' centre line (y 79, measured in the preview); REFRESH STORE hidden.
        ('TrT', L['TGridX']+10, head_y, 'SHOWCASE', 1, 'PAPER'),
        ('TrR', L['TGridX']+10*L['TCell']-10, by+11, 'REFRESH STORE', 4, 'DIM', None, HIDDEN),
        ('StT', L['SGridX']+10, head_y, 'STASH', 1, 'PAPER'),
        ('StQt', qx+10, qy+L['SearchH']//2-2, 'SEARCH', 1, 'SearchText'),
        ('StQx', qx+qw-L['SearchClearW']//2, qy+L['SearchH']//2-2, 'X', 2, 'PAPER', None, HIDDEN),
        # TbOn stays a movable leaf. The faces and ink follow _tab directly.
        ('TbOn', bx, by+bh-1, bw, 1, 'Accent', 0, 4),
        # Owner fix 18:2x: BUY / SELL on the cart icons' centre line (was by+bh//2-9, 7 units high)
        ('TbBt', bx+bw//2-3, mid_y(by+(bh-27)//2+13.5, 'TbBt'), 'BUY', 2, 'WHITE'),
        ('TbSt', sx+bw//2+3, mid_y(by+(bh-27)//2+13.5, 'TbSt'), 'SELL', 2, 'WHITE'),
        ('TbBi', bx+bw-38, by+(bh-27)//2, 27, 27, 'WHITE', 255, 5, 'i_cart_buy'),
        ('TbSi', sx+11, by+(bh-27)//2, 27, 27, 'WHITE', 255, 5, 'i_cart_sell'),
        # owner fix 18:34x: SPACE and the clear key idle (dim) while the deal is empty, like DEAL!
        ('TbCi', cx+(L['ClearW']-24)//2, by+(bh-24)//2, 24, 24, (HAS_DEAL, 'CLR_IDLE_INK', 'PAPER'), 255, 5, 'i_clear'),
        # Owner fix 18:44x (Bald: "and this" - EFT SPACE keycap): one look in every state - a dark frame, a raised
        # 3A3A38 face (keycap chamfer) with a light top edge and left side, a 262722 lip under it, light grey ink.
        ('SpK', key_x+1, key_y+1, key_w-2, key_h-5, 'KEYF_FACE', 255, 5.1, 'i_keycap'),
        ('SpKt', key_x+key_w//2-1, mid_y(key_y+1+(key_h-5)/2, 'SpKt'), 'SPACE', 2, 'KEYF_INK'),
        ('DlHs', mid-72, cy-17, 34, 34, DEAL_INK, 255, 5, 'i_deal'),
        ('DealT', mid-8, mid_y(cy, 'DealT'), 'DEAL!', 2, DEAL_INK),  # owner fix 18:2x: on the handshake's centre line
        ('DlCuB', dx+dw-88, dy+9, 1, dh-18, 'GOLD_INK', 81, 5, 'solid', nonempty),
        ('DlCu', dx+dw-80, cy-10, 20, 20, 'GOLD_INK', 255, 5.5, 'i_cur', nonempty),
        ('DlTot', dx+dw-15, mid_y(cy, 'DlTot'), ' ', 4, 'GOLD_INK', None, nonempty),
        # owner fix 18:2x: opaque, so the stock menu art no longer shows through the empty deal grid
        ('DlPl', gx, gy, 5*dc+1, DROWS['A']*dc+1, 'TRAY', 255, 2),
        ('DlT', mid, gy+(DROWS['A']*dc)//2-8, 'DRAG ITEMS HERE', 2, 'MUTED'),
        # Owner fix 18:31x (Bald, "direction A: floating window"): hover text and warnings in one 24-unit status bar
        # across the window's foot - hover text left, warnings right.
        ('Info', L['TGridX']+10, foot, 'hover an item', 1, 'DIM', None, '<wrapwidth>900</wrapwidth>'),
        # Owner fix 18:15x (Bald: "remove it"): no YOU PAY / caps-after lines under the deal grid; the total is in the
        # DEAL bar. The tiles stay (Tray.gek writes them), always hidden.
        ('DlSum', mid, foot-5, ' ', 2, 'PAPER', None, HIDDEN),
        ('DlCap', mid, foot+17, ' ', 2, 'DIM', None, HIDDEN),
        ('DlWarn', FW-230, foot, ' ', 4, 'WarningText', None, '<wrapwidth>600</wrapwidth>'),
        # the player's carry weight at the status bar's right end (Make.gek on open, Deal.gek after a deal)
        ('Wt', FW-24, foot, ' ', 4, 'DIM', 'Info'),
    ]
    for side, prefix in (('T', 'Tr'), ('S', 'St')):
        x, y, size = L[side+'GridX'], L[side+'GridY'], L[side+'Cell']
        entries.extend([
            (prefix+'Pl', x, y, size*10+1, size*13+1, 'PANEL', 255, 2),
            (prefix+'Hd', x, by, size*10+1, y-by-3, 'BACK', 255, 3),
            (prefix+'F', L[side+'FiltX'], L['FiltY'], L['FiltW'], size*13, 'BLACK', 0, 3),  # owner fix 18:11x: no strip
        ])
    # Slanted art extends half a bevel past the rectangular hit split.
    for name, key in (('TbB', 'Buy'), ('TbS', 'Sell'), ('TbC', 'Clear')):
        # Owner fix 18:16x: the click tiles under the tabs were opaque BACK, black around the slopes; now invisible.
        entries.append((name, *(L[key+k] for k in 'XYWH'), 'BACK', 0, 3))
    return {entry[0]: entry for entry in entries}


def classic_controls(L):
    """AA masks span just the 18 x 35 slope, independent of tab width."""
    y, h, bevel = L['BuyY'], L['BuyH'], 18
    # Centre the five-unit reveal on the gap between the two hit rectangles.
    for key, tag, side in (('Buy', 'Buy', 'l'), ('Sell', 'Sell', 'r')):
        x, w = L[key+'X'], L[key+'W']
        if key == 'Sell':
            w += bevel//2
        def metal(part):
            light, dark = 'SILVER_'+part, 'IRON_'+part
            return (PAR % '_tab', light, dark) if key == 'Buy' else (PAR % '_tab', dark, light)

        half = h//2
        wedge = x if side == 'l' else x+w-bevel
        # Owner fix 18:16x (Bald: "remove these black stuff"): the slope was the face with a BACK-coloured cut_l / cut_r
        # painted over it, a black triangle on the glass. Now the faces cover only the flat part and the slope is
        # drawn in the face colour through the opposite mask (cut_br / cut_bl), so nothing black is left.
        flat_x = x+bevel if side == 'l' else x
        yield (tag+'Face', flat_x, y, w-bevel, h, metal('MID'), 255, 3.2)
        yield (tag+'Crown', flat_x, y, w-bevel, half, metal('TOP'), 255, 3.4, 'i_polish')
        yield (tag+'Foot', flat_x, y+half, w-bevel, h-half, metal('BASE'), 255, 3.4, 'i_reflect')
        mask = 'br' if side == 'l' else 'bl'
        yield (tag+'Cut', wedge, y, bevel, h, metal('MID'), 255, 3.2, 'i_cut_'+mask)
        # Owner fix 18:22x (Bald: "why blue one dont have this color issue"): the slope also gets the face's top
        # polish and bottom reflection, each through the slope mask (crown_ / foot_ = cut mask x polish / reflect),
        # as the clear key's tip has its own wash (clear_wash). Before, the slope was the flat MID colour only.
        yield (tag+'CutCrown', wedge, y, bevel, half, metal('TOP'), 255, 3.4, 'i_crown_'+mask)
        yield (tag+'CutFoot', wedge, y+half, bevel, h-half, metal('BASE'), 255, 3.4, 'i_foot_'+mask)
        yield (tag+'Bevel', wedge, y, bevel, h, metal('EDGE'), 183, 3.7, 'i_glint_'+side)
        yield (tag+'Lip', x+bevel if side == 'l' else x, y, w-bevel, 1, metal('EDGE'), 255, 3.8)

    # Reuse the SELL cut as the leading edge of the blue clear key.
    start, end = L['ClearX']-bevel//2, L['ClearX']+L['ClearW']
    flat = start+bevel
    # Owner fix 18:25x (Bald: "hover didnt fit the shape, its just block"): the hover veil of BUY / SELL / clear in
    # the tab's own shape - its flat part plus its slope through the same mask as the face (zones 1 / 2 / 8 in _hz,
    # BANK/_hsh 1 tells Tick.gek to leave the rectangular Hov off for them).
    def veil(name, zone, fx, fw, cx, mask):
        vis = f'<visible><copy src="parent()" trait="_hz"/><eq>{zone}</eq></visible>'
        yield (name, fx, y, fw, h, 'HoverVeil', 'veil', 20, 'solid', vis)
        yield (name+'Cut', cx, y, bevel, h, 'HoverVeil', 'veil', 20, mask, vis)
    bx, bw = L['BuyX'], L['BuyW']
    sx, sw = L['SellX'], L['SellW'] + bevel//2
    yield from veil('HovBuy', 1, bx+bevel, bw-bevel, bx, 'i_cut_br')
    yield from veil('HovSell', 2, sx, sw-bevel, sx+sw-bevel, 'i_cut_bl')
    yield from veil('HovClear', 8, flat, end-flat, start, 'i_cut_r')
    yield ('ClearTip', start, y, bevel, h, (HAS_DEAL, 'CLR_IDLE', 'BLUE_BASE'), 255, 4, 'i_cut_r')
    yield ('ClearFace', flat, y, end-flat, h, (HAS_DEAL, 'CLR_IDLE', 'BLUE_BASE'), 255, 4)
    yield ('ClearTipWash', start, y, bevel, h, (HAS_DEAL, 'CLR_IDLE', 'BLUE_TOP'), 255, 4.1, 'i_clear_wash')
    yield ('ClearWash', flat, y, end-flat, h, (HAS_DEAL, 'CLR_IDLE', 'BLUE_TOP'), 255, 4.1, 'i_polish')
    yield ('ClearLip', start, y, end-start, 1, (HAS_DEAL, 'CLR_IDLE_EDGE', 'BLUE_EDGE'), 255, 4.2)
    yield ('ClearBevel', start+1, y, bevel, h, (HAS_DEAL, 'CLR_IDLE_EDGE', 'BLUE_EDGE'), 184, 4.2, 'i_glint_r')

    x, y, w, h = (L['Deal'+k] for k in 'XYWH')
    # Deal / DealHot / DealOff supply the centre stop. Empty covers hover.
    top = (HAS_DEAL, 'IDLE_TOP', 'GOLD_TOP')
    bottom = (HAS_DEAL, 'DealDisabled', 'GOLD_BASE')
    edge = (HAS_DEAL, 'IDLE_EDGE', 'GOLD_EDGE')
    yield ('DealLight', x, y, w, h//2, top, 255, 3.8, 'i_polish')
    yield ('DealBase', x, y+h//2, w, h-h//2, bottom, 255, 3.8, 'i_reflect')
    for name, left, up, width, height in (
        ('Top', x, y, w, 1), ('Foot', x, y+h-1, w, 1),
        ('Left', x, y+1, 1, h-2), ('Right', x+w-1, y+1, 1, h-2)):
        yield ('DealInset'+name, left, up, width, height, edge, 255, 4.5)
    # owner fix 18:44x: the keycap's frame, lip and edges (SpK is its face); SpaceShine off
    kx, ky, kw, kh = space_plate(L)
    yield ('SpaceShine', kx, ky, kw, kh, 'KEYF_FACE', 0, 5.2, 'i_keycap_wash')
    yield ('SpFrame', kx, ky, kw, kh, 'KEYF_FRAME', 255, 4.9)
    yield ('SpLip', kx+1, ky+3, kw-2, kh-4, 'KEYF_LIP', 255, 5.0)
    yield ('SpHi', kx+1, ky+1, kw-6, 1, 'KEYF_HI', 255, 5.2)
    yield ('SpSide', kx+1, ky+2, 1, kh-7, 'KEYF_SIDE', 255, 5.2)


def plate(name, x, y, w, h, d=3.1, inset=3):
    # Owner fix 18:43x (Bald: "make a box, like last image" - the EFT STASH header): a raised plate in a dark frame -
    # 1-unit near-black outline, a dark surround, then the inner box with a 2-step light top bevel, a flat slate
    # fill, dark sides and a dark foot. Measured from his reference: 8,10,10 / 23,27,29 / 60,64,67 / 40,44,47 / 18,23,23.
    yield (name+'Sur', x, y, w, h, 'PLATE_SUR', 255, d)
    for side, ex, ey, ew, eh in (('T', x, y, w, 1), ('B', x, y+h-1, w, 1), ('L', x, y, 1, h), ('R', x+w-1, y, 1, h)):
        yield (name+'Out'+side, ex, ey, ew, eh, 'PLATE_OUT', 255, d+0.05)
    ix, iy, iw, ih = x+inset, y+inset, w-2*inset, h-2*inset
    yield (name+'Fill', ix, iy, iw, ih, 'PLATE_FILL', 255, d+0.1)
    yield (name+'Hi', ix, iy, iw, 1, 'PLATE_HI', 255, d+0.2)
    yield (name+'Hi2', ix, iy+1, iw, 1, 'PLATE_HI2', 255, d+0.2)
    yield (name+'Lo', ix, iy+ih-1, iw, 1, 'PLATE_LO', 255, d+0.2)
    yield (name+'EdL', ix, iy+2, 1, ih-3, 'PLATE_EDGE', 255, d+0.2)
    yield (name+'EdR', ix+iw-1, iy+2, 1, ih-3, 'PLATE_EDGE', 255, d+0.2)


def classic_trim(L):
    """Keep the empty tray quiet and let the controls carry the contrast."""
    FW = FRAME['A'][0]
    yield ('TitleLight', 0, 0, FW, BAR_H-1, 'PAPER', 9, 2.5, 'down')
    yield ('BarEdge', 0, BAR_H-1, FW, 1, 'HEAD_RULE', 255, 3)  # owner fix 18:34x
    # Owner fix 18:23x (Bald: "remove the B.A.N.K"): no brand plate (BrandBand / Cut / Bevel / Top / Lip) and no
    # logo text; the trader caption, title and its rule moved left by TITLE_SHIFT into the free place.
    yield ('AccountRule', 304-TITLE_SHIFT, 12, 210, 1, 'BRASS', 0, 3, 'right')  # owner fix 18:46x (Bald: "remove the line")
    yield ('ExitFrame', L['LeaveX']-1, L['LeaveY']-1, L['LeaveW']+2, L['LeaveH']+2, 'BAR', 204, 2.8)
    for side, name in (('T', 'Show'), ('S', 'Store')):
        x, y, size = L[side+'GridX'], L[side+'GridY'], L[side+'Cell']
        for row in range(1, 13, 2):
            yield (f'{side}Band{row}', x, y+size*row, 10*size, size, 'DARK_BAND', 'stripe', 2.5)
        top = L['BuyY']
        # owner fix 18:43x: the SHOWCASE / STASH header is a boxed plate (was a HEADER gradient band and a lip)
        yield from plate(name+'Hd', x, top, 10*size+1, y-top-3)
    edge = L['TGridX'] + 10*L['TCell']
    yield ('RefreshRule', edge-136, L['BuyY']+8, 1, 20, 'BAR', 0, 4)  # owner fix 18:24x: with REFRESH STORE
    qx, qy, qw, qh = (L['Search'+k] for k in 'XYWH')
    yield ('QueryRim', qx-1, qy-1, qw+2, qh+2, 'INPUT_RIM', 255, 3.5)
    yield ('QueryLine', qx, qy+qh-1, qw, 1, 'DIM', 107, 4.5)
    yield from classic_controls(L)
    gx, gy, dc = L['DGridX'], L['DGridY'], L['DCell']
    w, h = 5*dc, DROWS['A']*dc
    # owner fix 18:2x: a clearly visible 2-unit border instead of the near-black 1-unit rim
    for name, x, y, width, height in (
        ('Top', gx-1, gy-1, w+3, 1), ('Bottom', gx-1, gy+h+1, w+3, 1),
        ('Left', gx-1, gy, 1, h+1), ('Right', gx+w+1, gy, 1, h+1)):
        # owner fix 18:34x (Bald: "tone down the DRAG ITEMS HERE border"): WELL_RIM 34,37,40, not the bright accent
        yield ('Tray'+name, x, y, width, height, 'WELL_RIM', 255, 4.8)
    # Owner fix 18:31x (Bald, ChatGPT "direction A: floating window"): a 1-unit WIN_EDGE outline round the window, a
    # soft shadow outside it, a 24-unit status bar across its foot, and the deal grid an empty dark well (WELL, a
    # faint inner shadow) whose lines and light only show once something is in the deal (DlWell hides them).
    FH = FRAME['A'][1]
    for name, ex, ey, ew, eh in (('Top', 0, 0, FW, 1), ('Bottom', 0, FH-1, FW, 1),
                                 ('Left', 0, 1, 1, FH-2), ('Right', FW-1, 1, 1, FH-2)):
        yield ('WinEdge'+name, ex, ey, ew, eh, 'WIN_EDGE', 255, 6)
    for i, (k, a) in enumerate(((3, 34), (6, 22), (10, 12))):  # owner fix 18:34x: softer (was 2/70 5/38 9/18)
        yield (f'WinShadow{i}', -k, -k+2, FW+2*k, FH+2*k, 'BLACK', a, 0.5)
    sy = L['TGridY'] + 13*L['TCell'] + 6
    # owner fix 18:43x: the status bar is the same boxed plate (was a flat STATUS strip and a rule)
    yield from plate('Status', 14, sy, FW-28, 24)
    dn0 = '<visible>' + PAR % '_dn' + '<eq>0</eq></visible>'
    # owner fix 18:45x: above the deal grid's lines (D 5 + LINE_D 5.4) and slot light (5 + 5.3) since 18:40x / 18:42x
    yield ('DlWell', gx, gy, w+1, h+1, 'WELL', GLASS_WELL, 10.45, 'solid', dn0)
    yield ('DlWellShade', gx, gy, w+1, 18, 'BLACK', 120, 10.5, 'down', dn0)
    yield ('DlWellShadeL', gx, gy, 12, h+1, 'BLACK', 90, 10.5, 'right', dn0)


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
# B.A.N.K. 1.1.4: the weapon-mod mark, bottom left, the same tile as Grid.gek's runtime slots (1.1.2 put it only there, and the
# game builds the grids from these frames: no mark was ever shown). Page.gek / ModMark.gek set its filename (mods_1..3.dds or
# none.dds); hidden like the count when the bottom of the item is cut off by the view. tools/bank/check_frame.py compares the two.
MARK = ('<image name="Mm"><filename>FORESKIN\\Prompt\\none.dds</filename><alpha>255</alpha><x>3</x>'
        '<y><copy src="parent()" trait="_h"/><add>-11</add></y><width>32</width><height>8</height><zoom>-1</zoom><depth>4</depth></image>')
CAP_X, CAP_Y = 6, 5   # owner fix 18:34x: 1 more unit from the cell's top / left (was 5, 4)
# Owner fix 18:1x: the price text's middle lines up with the coin's middle (measured in game at CAP_Y+1: the
# font-8 digits' middle sat ~4.7 units above the coin glyph's middle), price and coin shadows removed - keep this.
PRICE_X, PRICE_Y = CAP_X+15, CAP_Y+6
PRICE_PLATE = (1, 1, 54, 18)
SLOT_TRIM = {
    'A': (
        # Owner fix 18:8x: a 2-unit outline round the item's whole footprint in S.A.C.K.'s SackBorder 72,72,70
        # (Bald: "lightly thicc line around the item's block, like S.A.C.K"); B is inset 2 so it shows. Keep it.
        # Owner fix 18:19x (Bald: "the thick line should be solid"), 18:20x ("make it thin as the others, but keep the
        # colour"): the outline is four 1-unit strips in ITEM_RIM on the grid lines round the footprint (right and
        # bottom at W / H, where the neighbour's left / top is, so two items share one line), above the thin lines
        # (cell 4 + 1.6 > LINE_D 5.5), below the picture. B is inset 1.
        # Owner fix 18:40x (Bald: "#5b565d, thicc a bit too"): 1.34 units = 2 px (was 1).
        ('ItemRimT', 0, 0, W+'<add>1.34</add>', 1.34, 'ITEM_RIM', 255, 1.6),
        ('ItemRimB', 0, H, W+'<add>1.34</add>', 1.34, 'ITEM_RIM', 255, 1.6),
        ('ItemRimL', 0, 0, 1.34, H+'<add>1.34</add>', 'ITEM_RIM', 255, 1.6),
        ('ItemRimR', W, 0, 1.34, H+'<add>1.34</add>', 'ITEM_RIM', 255, 1.6),
        # Owner fix 18:4x: no ItemShade vignette - Bald: "remove the shadow" (dark edges around every item).
        # Owner fix 18:3x: no dark price plate (PriceShade / CuB) and no black count shadow - Bald: "black shadow is
        # still there". The price and the count sit straight on the item. Keep them out.
    ),
    'C': (),
}
CAPTIONS = {'A': (('TraderLabel', 190-TITLE_SHIFT, 5, 'TRADER PROFILE', 1, 'BRASS'),), 'C': ()}
TINTS = {
    'A': dict(TbBt=BUY_INK, TbBi=BUY_INK, TbSt=SELL_INK, TbSi=SELL_INK, EscB='EXIT'),
    'C': {},
}
for side, _, _ in GRIDS:
    for i in range(6):
        TINTS['A'][f'{side}F{i}i'] = filter_ink_a(side, i)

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
        alpha = a if isinstance(a, str) and a.startswith('<') else alphas[a] if isinstance(a, str) else a
        return (f'<image name="{n}"><filename>{textures[tex]}</filename>{colour}'
                f'<alpha>{alpha}</alpha><x>{x}</x><y>{y}</y><width>{w}</width><height>{h}</height>'
                f'<zoom>-1</zoom><depth>{d}</depth>{extra}</image>')

    def txt(n, x, y, s, j, c, role=None, extra='', d=30, alpha=255):
        font, z = skin['fonts'][role or n]
        return (f'<text name="{n}"><string>{s}</string><font>{font}</font><justify>{j}</justify>'
                f'<systemcolor>0</systemcolor>{extra}{rgb(n, c)}<alpha>{alpha}</alpha><x>{x}</x><y>{y}</y>'
                f'<zoom>{z}</zoom><depth>{d}</depth></text>')

    out = [f'<!-- B.A.N.K. {style} / {STYLE_NAMES[style]} (tools/bank/gen_frame.py). Static BarterMenu include. -->',
           '<rect name="BANK"><locus>1</locus><visible>0</visible><x>0</x><y>0</y><width>%d</width><height>%d</height>' % FRAME[style] +
           '<depth>150</depth>']
    for trait in TRAITS:
        k, v = trait.split()
        out.append(f'\t<{k}>{v}</{k}>')
    # Owner fix 18:25x: 1 = this frame has its own shaped hovers for BUY / SELL / clear (Tick.gek leaves Hov off)
    out.append(f'\t<_hsh>{1 if style == "A" else 0}</_hsh>')
    place = dict(skin['place'])
    L = LAYOUT[style]
    # the click areas' own tiles from the layout (M7)
    for name, k in (('TbB', 'Buy'), ('TbS', 'Sell'), ('TbC', 'Clear'),
                    ('Deal', 'Deal'), ('EscB', 'Leave'), ('StQ', 'Search')):
        old = next(a for a in BOX if a[0] == name)
        place.setdefault(name, (name, L[k+'X'], L[k+'Y'], L[k+'W'], L[k+'H']) + tuple(old[5:]))
    place.setdefault('TbOn', ('TbOn', L['BuyX'], L['BuyY'] + L['BuyH'] - 4, L['BuyW'], 4, 'Accent', 255, 4))
    def glassy(args):
        # Owner fix 18:5x: glass like S.A.C.K. (Bald: "make the bg glass like sack"). S.A.C.K. has no real blur:
        # a plate 26,28,30 at alpha 150 over the game, cells at 180, strips at 235, buttons opaque. Here the frame
        # background is that plate, the panels under the grids take the cell's 180 (together 0.88 opaque, as in
        # S.A.C.K.), the header strips 235. Item cells stay opaque (owner fix 18:6x). Stock BarterMenu art: Make.gek.
        g = GLASS.get(style, {}).get(args[0])
        if not g:
            return args
        colour, alpha = g
        return args[:5] + (colour or args[5], alpha) + args[7:]
    out.extend('\t' + box(*glassy(place.get(args[0], args))) for args in BOX)
    out.extend('\t' + txt(*place.get(args[0], args)) for args in TXT)
    if L['TSearchW'] > 0:
        # owner request 2026-12-14 ("add search to trader too"): TrQ / TrQt / TrQx copy the stash's StQ / StQt / StQx
        # (Search.gek writes either by side), with its rim and underline
        tx, ty, tw, th = (L['TSearch'+k] for k in 'XYWH')
        dx, dy = tx - L['SearchX'], ty - L['SearchY']
        q = place['StQ']
        out.append('\t' + box('TrQ', tx, ty, tw, th, *q[5:]))
        for args in TXT:
            if args[0] in ('StQt', 'StQx'):
                a = list(place.get(args[0], args))
                a += [None] * (7 - len(a))
                a[6] = a[6] or a[0]   # the stash text's font role
                a[0], a[1], a[2] = 'Tr' + a[0][2:], a[1] + dx, a[2] + dy
                out.append('\t' + txt(*a))
        for d in skin['decorations']:
            if d[0] in ('QueryRim', 'QueryLine'):
                out.append('\t' + box('Tr' + d[0], d[1] + dx, d[2] + dy, *d[3:]))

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

    # Owner fix 18:7x: the grid lines show inside a multi-cell item, like EFT (Bald: "need to got line instead of
    # one big block"). Style A draws them above the item backing (cell 4 + B 1) and below its picture (cell 4 + I 2).
    LINE_D = 5.5 if style == 'A' else 3
    # Owner fix 18:28x (Bald, EFT reference: inner lines of a big item should be almost gone, only the outline
    # stays): style A draws the lines under the item backing (cell 4 + B 1 = 5) again, and B is alpha 'cell' 225,
    # so a line shows through an item by ~3 levels only and the item reads as one card. Empty cells keep the lines.
    if style == 'A':
        LINE_D = 4.5
        # Owner fix 18:42x (Bald: "is the grid line transparent? it follow the bg color"): under B (alpha 225) the
        # line took the item's colour. Now solid #232323 everywhere: above B (5) and the slot light (5.3), below
        # the item outline (5.6), the picture (6) and the price. Supersedes 18:28x - Bald wants each slot visible.
        LINE_D = 5.4
    # Owner fix 18:39x (Bald picked "light at top" and gave the Tarkov colours: slot top #1E1F1F, bottom #141415,
    # item border #414344, grid line #232323): no big ambient light any more (AMB_A 0), opaque #141415 floor, each
    # slot a #1E1F1F tile fading linearly from alpha 255 at its top to 0 at its bottom.
    AMB_A = 0
    SLOT_TEX = 'slot_down'
    SLOT_LIGHT = 11   # owner fix 18:40x: 20 + 11/255 * 235 = 30 (#141415 -> #1E1F1F)
    LINE_LIGHT = 34   # owner fix 18:9x: alpha of the white thin lines (style A)
    # Owner fix 18:26x (Bald: "make inner line thinner ... grid line"): the inner grid lines of style A are 2/3 unit,
    # 1 px at 1440p; the grid edges and the item outline stay 1 unit.
    LW = 1.34 if style == 'A' else 1   # owner fix 18:40x (Bald: grid line "not display, thicc a bit"): 2 px (was 0.66)
    # Page.gek sets B's category colour and I's filename/alpha. Both are leaves.
    if style == 'A':
        fill = box('B', 1, 1, W+'<sub>1</sub>', H+'<sub>1</sub>', 'CellCat0', 'cell', 1)  # owner fix 18:8x, 18:20x
        # Mirror the live strings after P/N exist. Lower depth puts the
        # offset copies behind their source even as a footprint resizes.
        nx, ny = W+'<sub>3</sub>', H+'<sub>14</sub>'
        ink = skin['item_ink']
        price = (box('Cu', CAP_X, CAP_Y, 14, 14, 'CAP', 'currency', 4.6, 'i_cur')  # owner fix 18:28x: warm dim cap
                 + txt('P', PRICE_X, PRICE_Y, '.', 1, 'PRICE', d=5, alpha=ink)
                 # Owner fix 18:35x (Bald: "price text black border"): four black copies of P's live string,
                 # 1 unit left / right / up / down, under it - a thin outline, no plate.
                 + ''.join(txt(f'PO{k}', PRICE_X+dx, PRICE_Y+dy, sibling('P', 'string'), 1, 'BLACK', 'P',
                               '<visible>' + sibling('P', 'visible') + '</visible>', d=4.9, alpha=ink)
                           for k, (dx, dy) in enumerate(((-1, 0), (1, 0), (0, -1), (0, 1))))
                 + txt('N', nx, ny, '.', 4, 'COUNT', d=5, alpha=ink))
    else:
        fill = box('B', 1, 1, W+'<add>-1</add>', H+'<add>-1</add>', 'CellCat0', 'cell', 1)
        price = (box('CuB', 2, 3, 13, 13, 'BACK', 200, 4.5)
                 + box('Cu', 3, 4, 11, 11, 'WHITE', 255, 4.6, 'i_cur')
                 + txt('P', 17, 1, '.', 1, 'PRICE', d=5, alpha=skin['item_ink'])
                 + txt('N', W+'<add>-4</add>', H+'<add>-19</add>', '.', 4, 'COUNT', d=5, alpha=skin['item_ink']))

    def clip_y(top, gh):
        # owner request 2026-12-13 (Bald: "can it be a smooth real scroll?"): content at `top` units below the
        # view's first row moves up by the grid's _fo (the part of a row scrolled past) and is cut to 0 .. gh
        return f'{top}<sub src="parent()" trait="_fo"/><max>0</max><min>{gh}</min>'

    def clip_h(bottom, gh):
        return f'{bottom}<sub src="parent()" trait="_fo"/><max>0</max><min>{gh}</min><sub src="me()" trait="y"/>'

    def slot_light(cols, rows, cs, scroll=False):
        # Owner fix 18:40x (Bald: "make all item slot got the light at top 漸層, each slot, not whole item"): every
        # 1 x 1 cell, empty or under an item, gets a white light-at-top tile (slot_down: texture alpha 255 at its
        # top -> 0 at its bottom, tile alpha SLOT_LIGHT). Above the item backing B (cell 4 + 1 = 5), below the
        # outline (5.6), the picture (6) and the price. It starts LW past the cell's top / left grid line, so the
        # lines (LINE_D 4.5, under the items) keep #232323 and the lines inside an item stay hidden. Over the
        # #141415 floor an empty cell reads #1E1F1F at the top, #141415 at the bottom. Static: rows scroll whole.
        # Smooth scroll: a 14th row, every tile moved by _fo and cut to the view (clip_y / clip_h).
        for rr in range(rows + (1 if scroll else 0)):
            for cc in range(cols):
                if scroll:
                    y, h = clip_y(f'<copy>{rr*cs+LW}</copy>', rows*cs), clip_h(f'<copy>{rr*cs+cs}</copy>', rows*cs)
                else:
                    y, h = rr*cs+LW, cs-LW
                out.append('\t\t' + box(f'Sl{cc}_{rr}', cc*cs+LW, y, cs-LW, h, 'WHITE', SLOT_LIGHT, 5.3,
                                          tex='i_' + SLOT_TEX))

    def ambient(w, h, base=True):
        # Owner fix 18:37x (Bald: "did you add this yet?" - in game it was only ~9 levels from top to bottom, the
        # items cover the corners): an opaque #121314 floor under the stash / showcase grids (not the deal well),
        # and wider, stronger glows (icons_src/glow_*.png, radial): empty cells read TL ~46,42,34 / TR ~28,32,38 /
        # bottom ~18,19,20 like the Tarkov stash.
        if base:
            out.append('\t\t' + box('AmbB', 0, 0, w, h, 'AMB_BASE', GLASS_FLOOR, 0.1))
        if not AMB_A:
            return
        # Owner fix 18:27x (Bald, EFT reference "light gradient at empty slot"): a warm light from the upper left
        # and a cool one from the upper right over the grid, under the cells (cell 4) and lines (5.5).
        out.append('\t\t' + box('AmbW', 0, 0, w, h, 'AMB_WARM', AMB_A, 0.2, tex='i_glow_tl'))
        out.append('\t\t' + box('AmbC', 0, 0, w, h, 'AMB_COOL', AMB_A, 0.3, tex='i_glow_tr'))

    def pic_crop():
        # Smooth scroll (Bald: "so it real cant be done? cover by mask?"): the picture is cropped, not hidden, at the
        # view's edges. An image at a fixed zoom shows its texture at filewidth x zoom / 100 units and cuts it to its
        # width / height; cropy moves the texture up (the cut-off top). zoom fits the texture into _iw x _ih keeping
        # its shape (centred); _py = the whole picture's top in the cut cell (it goes up by the cell's _sh). The
        # texture size comes from a hidden child with the same file (filewidth / fileheight, the way VUI+'s crop
        # prefab reads it).
        P = lambda t: f'<copy src="parent()" trait="{t}"/>'
        fw, fh = '<copy src="child(Fd)" trait="filewidth"/>', '<copy src="child(Fd)" trait="fileheight"/>'
        return ('<image name="I"><filename>' + textures['solid'] + '</filename><systemcolor>0</systemcolor>'
                + rgb('I', 'ICON')
                + '<_fw>' + fw + '<max>1</max></_fw><_fh>' + fh + '<max>1</max></_fh>'
                + '<zoom>' + P('_iw') + '<div src="me()" trait="_fw"/><min>' + P('_ih')
                + '<div src="me()" trait="_fh"/></min><mul>100</mul></zoom>'
                + '<_dw><copy src="me()" trait="_fw"/><mul src="me()" trait="zoom"/><div>100</div></_dw>'
                + '<_dh><copy src="me()" trait="_fh"/><mul src="me()" trait="zoom"/><div>100</div></_dh>'
                + '<_py>' + P('_ih') + '<sub src="me()" trait="_dh"/><div>2</div><add src="parent()" trait="_iy"/>'
                + '<sub src="parent()" trait="_sh"/></_py>'
                + '<x>' + P('_iw') + '<sub src="me()" trait="_dw"/><div>2</div><add src="parent()" trait="_ix"/></x>'
                + '<y><copy src="me()" trait="_py"/><max>0</max></y>'
                + '<cropy><copy src="me()" trait="y"/><sub src="me()" trait="_py"/></cropy>'
                + '<width><copy src="me()" trait="_dw"/></width>'
                + '<height><copy src="me()" trait="_py"/><add src="me()" trait="_dh"/><min src="parent()" trait="_h"/>'
                + '<sub src="me()" trait="y"/><max>0</max></height>'
                + '<alpha>255</alpha><depth>2</depth>'
                + '<image name="Fd"><filename><copy src="parent()" trait="filename"/></filename><alpha>0</alpha>'
                + '<width>0</width><height>0</height></image></image>')

    def slots(size, count, showcase=False, scroll=False):
        def slot_box(name, x, y, w, h, colour, *rest):
            if showcase and name == 'ItemRim' and colour != 'ITEM_RIM':
                colour = 'SHOW_LINE'
            return box(name, x, y, w, h, colour, *rest)

        # The initial dimensions must agree with this grid before scripts
        # supply the actual footprint and artwork bounds.
        if scroll:
            # Smooth scroll: Page.gek sets _cy (the item's top, units below the view's first row _pg, negative when
            # it starts above) and _ch (its full height); y, _h and the cut flags follow the grid's _fo here.
            gh = 13*size
            geo = (f'<_cy>0</_cy><_ch>{size}</_ch><x>0</x>'
                   f'<y>{clip_y(chr(60) + "copy src=\"me()\" trait=\"_cy\"/>", gh)}</y><_w>{size}</_w>'
                   f'<_h>{clip_h(chr(60) + "copy src=\"me()\" trait=\"_cy\"/><add src=\"me()\" trait=\"_ch\"/>", gh)}</_h>'
                   '<_ct><copy src="me()" trait="_cy"/><sub src="parent()" trait="_fo"/><lt>0</lt></_ct>'
                   f'<_cb><copy src="me()" trait="_cy"/><add src="me()" trait="_ch"/><sub src="parent()" trait="_fo"/><gt>{gh}</gt></_cb>'
                   # _sh: how much of the item's top is cut off (the picture moves up by it)
                   '<_sh><copy src="me()" trait="y"/><sub src="me()" trait="_cy"/><add src="parent()" trait="_fo"/></_sh>')
        else:
            geo = f'<x>0</x><y>0</y><_w>{size}</_w><_h>{size}</_h><_ct>0</_ct><_cb>0</_cb>'
        item = ('<rect name="C%d"><locus>1</locus>' + geo
                + f'<_ix>4</_ix><_iy>4</_iy><_iw>{size-8}</_iw><_ih>{size-8}</_ih>'
                # smooth scroll: Page.gek sets _on; a slot wholly outside the view (_h 0) hides itself
                + ('<_vt><copy src="me()" trait="_h"/><gte>20</gte><sub src="me()" trait="_ct"/><gt>0</gt></_vt>'
                   '<_vb><copy src="me()" trait="_h"/><gte>20</gte><sub src="me()" trait="_cb"/><gt>0</gt></_vb>'
                   if scroll else '')
                + ('<_on>0</_on><visible><copy src="me()" trait="_h"/><gt>0</gt><mul src="me()" trait="_on"/></visible>'
                   if scroll else '<visible>0</visible>')
                + '<depth>4</depth>'
                + fill + ''.join(slot_box(*args) for args in skin['slot_trim'])
                + (pic_crop() if scroll else box('I', PAR % '_ix', PAR % '_iy', PAR % '_iw', PAR % '_ih', 'ICON', 255, 2))
                + price
                + box('Sw', W+'<div>2</div><sub>14</sub>', H+'<div>2</div><sub>14</sub>', 28, 28,
                      'WHITE', 235, 6, 'i_swap', HIDDEN)
                + MARK
                + '</rect>')
        # M8: an item cut by the view's top edge (_ct) hides its price, by the bottom edge (_cb) its count, by either
        # its picture and swap mark (Page.gek sets both).
        cut = lambda e: f'<visible><copy src="parent()" trait="{e}"/><eq>0</eq></visible>'
        if scroll:
            # owner fix 18:52x (Bald's crop "when scrolling": price caps of the row coming in showed under the grid):
            # the price / count also need room - a cut cell under 20 units high shows neither (_vt / _vb)
            cut = lambda e: f'<visible><copy src="parent()" trait="{"_vt" if e == "_ct" else "_vb"}"/></visible>'
        both = '<visible><copy src="parent()" trait="_ct"/><add src="parent()" trait="_cb"/><eq>0</eq></visible>'
        for tag, vis in (('image name="I"', both), ('image name="Cu"', cut('_ct')), ('image name="CuB"', cut('_ct')),
                         ('text name="P"', cut('_ct')), ('text name="N"', cut('_cb')), ('image name="Mm"', cut('_cb'))):
            if scroll and tag == 'image name="I"':
                continue   # the cropped picture cuts itself
            if ('<' + tag + '>') in item:
                item = item.replace('<' + tag + '>', '<' + tag + '>' + vis, 1)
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
                   '<_pgn>1</_pgn><_sc>0</_sc><_tg>0</_tg><_fo>0</_fo><_hy>0</_hy><_hh>0</_hh>'
                   '<_ft>0</_ft><_hj>-1</_hj><_cnt>0</_cnt><_hf>-1</_hf>'
                   '<_h0>1</_h0><_h1>1</_h1><_h2>1</_h2><_h3>1</_h3><_h4>1</_h4><_h5>1</_h5><_rows>0</_rows>'
                   '<_tab><copy src="parent()" trait="_tab"/></_tab>')  # BANK's tab, for the Lock cover
        showcase = style == 'A' and side == 'T'
        if style == 'A':
            ambient(gw, gh)
            slot_light(10, 13, cs, scroll=True)
        # Keep the trader lines quieter than a solid stroke on empty cells.
        inner = ('SHOW_LINE', 146) if showcase else ('LINE', 255)
        if style == 'A':
            # Owner fix 18:9x (Bald: "the thin line need to has color"): the thin lines are white at a low alpha, so
            # over an item they are a lighter shade of its category tint and over an empty cell a light grey.
            inner = ('GRID_LINE', 255)   # owner fix 18:39x: #232323 (was white at alpha 34)
        for i in range(11):
            tint, opacity = ('EDGE', 255) if i in (0, 10) else inner
            out.append('\t\t' + box(f'V{i}', i*cs, 0, 1 if i in (0, 10) else LW, gh, tint, opacity, LINE_D))
        for i in (0, 13):
            out.append('\t\t' + box(f'H{i}', 0, i*cs, gw+1, 1, 'EDGE', 255, LINE_D))
        # Smooth scroll: the inner row lines move up by _fo (the 13th sits on the bottom edge at rest, hidden)
        for i in range(1, 14):
            out.append('\t\t' + box(f'H{i}m', 0, f'<copy>{i*cs}</copy><sub src="parent()" trait="_fo"/>', gw+1, LW,
                                      *inner, LINE_D,
                                      extra=f'<visible><copy src="me()" trait="y"/><lt>{gh-LW}</lt></visible>'))
        slots(cs, 140, showcase, scroll=True)  # 14 rows (13 and the one coming in) of single cells
        # GridIn sets the hovered item's _hy / _hh (like a cell's _cy / _ch); the frame follows the scroll
        # Owner fix 2026-12-15 12:30Z (Bald: "hover will change to sack style but color is a fixed #605b5c not a
        # transparent stuff that mix with og bg"): style A's hover is S.A.C.K.'s - an opaque HOVER_FILL block over the
        # item's backing B (grid 5 + C 4 + B 1 = 5 in this rect), under the slot light (5.3), the lines (5.4), the outline
        # (5.6) and the picture / price / count (6+); no frame (hover_rim). Was HIGHLIGHT at alpha 'hover' over the picture.
        # Owner fix 2026-12-15 13:17Z (Bald "要" to: the hover covers the grid lines, like S.A.C.K.): 5.1 -> 5.45, over
        # the slot light (5.3) and lines (5.4), still under the item outline (5.6) and the picture / price / count (6+).
        hv_col, hv_a, hv_d = ('HOVER_FILL', 255, 5.45) if style == 'A' else ('HIGHLIGHT', 'hover', 8)
        out.append('\t\t' + box('Hv', 0, clip_y(PAR % '_hy', gh), cs,
                                  clip_h(PAR % '_hy' + '<add src="parent()" trait="_hh"/>', gh),
                                  hv_col, hv_a, hv_d, extra=HIDDEN))

        if style != 'A':
            hover_rim()

        # M8: _pgn = rows / 13 (Pack.gek, at least 1): the thumb is 13 / rows of the grid high, at _pg / rows.
        step = f'<copy>{gh}</copy><div src="parent()" trait="_pgn"/>'
        if style == 'A':
            # Owner fix 18:17x (Bald: "put the scroll bar inside the inv, of the side close to right and left"): the
            # thumb sits inside the grid along its outer edge (trader: left, stash: right), 3 units in, 4 wide, above
            # the item cells. No track (18:16x); shown only with more than one page.
            thumb_x = 3 if fx > gx else gw-7
            out.append('\t\t' + box('Rail', thumb_x, 0, 4, gh, 'RAIL', 0, 2))
            # owner fix 18:34x: dimmer, 3 wide (was FILT_SEL, 4)
            out.append('\t\t' + box('Thumb', thumb_x, step + '<mul src="parent()" trait="_sc"/><div>13</div>', 3, step,
                                    'THUMB', 255, 7, extra='<visible>' + PAR % '_pgn' + '<gt>1</gt></visible>'))
        else:
            out.append('\t\t' + box('Rail', gw+4, 0, 5, gh, 'RAIL', 255, 2))
            out.append('\t\t' + box('Thumb', gw+4, step + '<mul src="parent()" trait="_sc"/><div>13</div>', 5, step,
                                    'Accent', 'thumb', 3, extra='<visible>' + PAR % '_pgn' + '<gt>1</gt></visible>'))
        out.append('\t\t' + box('Shade', 1, 1, gw-1, gh-1, 'SHADE', 'shade', 2, 'down'))
        # Owner fix 20:5x (Bald, a Tarkov crop: "when buy or sell, other side cover with this, same stuff of the sack
        # unsearch stuff, but 2 times the line"): the grid the deal does not take from is dimmed and hatched - BUY
        # (_tab 0) covers the stash, SELL (_tab 1) the showcase. Fixed to the grid window (no scroll), above the items,
        # lines, thumb and hover frame (depth 9.5 / 9.6), below the tooltip and the info panel (other rects). The
        # hover / info still work: these tiles take no mouse. tools/bank/make_hatch.py makes the stripes.
        lock = PAR % '_tab' + ('<eq>0</eq>' if side == 'S' else '<eq>1</eq>')
        out.append('\t\t' + box('Lock', 1, 1, gw-1, gh-1, 'LOCK', LOCK_ALPHA, 9.5, extra=f'<visible>{lock}</visible>'))
        out.append('\t\t' + box('LockH', 1, 1, gw-1, gh-1, 'LOCK_HATCH', LOCK_HATCH_ALPHA, 9.6, 'i_hatch',
                                  extra=f'<visible>{lock}</visible>'))
        out.append('\t</rect>')

        # Owner fix 18:11x: no strip behind the filter columns. Owner fix 18:12x (Bald: "a block, and the upper side
        # that face the middle, the corner is gone"): each button is a block with ONE chamfered corner, the top corner
        # on the side facing the screen's middle (trader column: top right, stash column: top left). Drawn as three
        # tiles: <name> = top strip (its y is the button's y), <name>Low = the rest, <name>Cut = the corner triangle.
        CHAMFER = 10
        mid_right = fx > gx

        def trap(name, x, y, w, h, colour, alpha, depth, extra='', yv=None):
            yy = yv if yv is not None else y
            low = sibling(name, 'y') + f'<add>{CHAMFER}</add>'
            top_x, cut_x, cut = (x, x+w-CHAMFER, 'i_cut_bl') if mid_right else (x+CHAMFER, x, 'i_cut_br')
            trim(name, top_x, y, w-CHAMFER, CHAMFER, colour, alpha, depth, extra=extra)
            trim(name+'Low', x, low, w, h-CHAMFER, colour, alpha, depth, extra=extra)
            trim(name+'Cut', cut_x, yy, CHAMFER, CHAMFER, colour, alpha, depth, cut, extra=extra)

        for i, ico in enumerate(FILTER_ICONS):
            y = fy + i*fp
            if style == 'A':
                # Owner fix 18:10x (Bald: "what dont have is dark, have but not chose is not so dark grey, chose is
                # light grey"): F = dark, FHas (Pack.gek sets the grid's _h<i>) = mid grey, FOn = light grey.
                # Owner fix 18:12x: one chamfered top corner, facing the middle (trap() above).
                vis = '<visible>' + sibling(side, f'_h{i}') + '</visible>'
                trap(f'{side}F{i}', fx, y, fw, fh, 'FILT_NONE', 255, 4)
                trap(f'{side}F{i}Has', fx, y, fw, fh, 'FILT_HAS', 255, 4.1, vis)
            else:
                trim(f'{side}F{i}', fx, y, fw, fh, 'FILTER', 255, 4)
            if style == 'A':
                # GridIn already shows the long name on hover.
                trim(f'{side}Focus{i}', fx, y, fw, fh, 'PAPER', 13, 4.3,
                     extra='<visible>' + sibling(side, '_hf') + f'<eq>{i}</eq></visible>')
                trim(f'{side}F{i}i', fx+(fw-25)//2, y+(fh-25)//2, 25, 25, 'PAPER',
                     sibling(side, f'_h{i}') + '<mul>175</mul><add>80</add>', 4.7, 'i_'+ico)
            else:
                trim(f'{side}F{i}i', fx+(fw-22)//2, y+fh//2, 22, 22, 'PAPER', 255, 4.7, 'i_'+ico)
                lab = FILTER_NAMES[i]
                out.append('\t' + txt(f'{side}F{i}t', fx+fw//2, y+6, lab, 2, 'PAPER',
                                       'AmmoFilter' if lab == 'AMMO' else 'Filter'))
        # GridIn.gek moves FOn to FiltY + filter * FiltPitch.
        if style == 'A':
            # Owner fix 18:11x: the selected button reaches its grid (widened toward it, not moved) with a soft dark
            # shadow where they meet. GridIn.gek moves FOn's y; the rest copies it. Click areas stay the layout's.
            fon_y = sibling(side+'FOn', 'y')
            if mid_right:
                edge = gx + gw + 1
                trap(side+'FOn', edge, fy, fx+fw-edge, fh, 'FILT_SEL', 255, 4.2, yv=fon_y)
                trim(side+'FOnShade', edge, fon_y, 10, fh, 'BLACK', 95, 4.25, 'right')
            else:
                edge = gx
                trap(side+'FOn', fx, fy, edge-fx, fh, 'FILT_SEL', 255, 4.2, yv=fon_y)
                trim(side+'FOnShade', edge-10, fon_y, 10, fh, 'BLACK', 95, 4.25, 'left')
            px = gx+55 if side == 'T' else gx+gw-45
            # M8: the grids scroll, no page label (the tiles stay for Page.gek, hidden)
            out.append('\t' + txt(side+'Pg', px, gy+gh+17, '1 / 1', 2, 'PAPER', 'Page', HIDDEN))
            trim(side+'PageLeft', px-54, gy+gh+25, 22, 1, 'DIM', 'page', 4, 'left', extra=HIDDEN)
            trim(side+'PageRight', px+32, gy+gh+25, 22, 1, 'DIM', 'page', 4, 'right', extra=HIDDEN)
        else:
            trim(side + 'FOn', fx, fy, 4, fh, 'Accent', 255, 5)
            out.append('\t' + txt(side+'Pg', gx+280, 830, '1 / 1', 2, 'PAPER', 'Page', HIDDEN))
            trim(side + 'FilterLight', fx+4, sibling(side+'FOn', 'y'), fw-4, fh, 'Accent', 'filter', 5, 'filter')
            trim(side + 'PageLeft', gx+40, 841, 191, 1, 'DIM', 'page', 4, 'left', extra=HIDDEN)
            trim(side + 'PageRight', gx+330, 841, 191, 1, 'DIM', 'page', 4, 'right', extra=HIDDEN)

    # The deal grid has its own pitch, with the same slot template.
    dc = L['DCell']
    DR = DROWS[style]
    out.append(f'\t<rect name="D"><locus>1</locus><x>{L["DGridX"]}</x><y>{L["DGridY"]}</y><depth>5</depth><_hj>-1</_hj><_dr>{DR}</_dr>')
    if style == 'A':
        ambient(5*dc+1, DR*dc, base=False)
        slot_light(5, DR, dc)
    grid_alpha = alphas.get('tray_line', 255)
    grid_tint = 'TRAY_LINE' if style == 'A' else 'LINE'
    if style == 'A':
        grid_tint, grid_alpha = 'GRID_LINE', 255  # owner fix 18:39x (was white, alpha LINE_LIGHT)
    for i in range(6):
        out.append('\t\t' + box(f'V{i}', i*dc, 0, 1 if i in (0, 5) else LW, DR*dc, 'EDGE' if i in (0, 5) else grid_tint, grid_alpha, LINE_D))
    for i in range(DR+1):
        out.append('\t\t' + box(f'H{i}', 0, i*dc, 5*dc+1, 1 if i in (0, DR) else LW, 'EDGE' if i in (0, DR) else grid_tint, grid_alpha, LINE_D))
    slots(dc, 5*DR)
    # owner fix 2026-12-15 12:30Z: the deal grid's drop mark the same opaque HOVER_FILL block under the picture, no frame
    if style == 'A':
        out.append('\t\t' + box('Hv', 0, 0, dc, dc, 'HOVER_FILL', 255, 5.45, extra=HIDDEN))  # 13:17Z: over the lines too
    else:
        out.append('\t\t' + box('Hv', 0, 0, dc, dc, 'HIGHLIGHT', 'hover', 8, extra=HIDDEN))
    out.append('\t</rect>')
    out.append('\t<rect name="Gh"><locus>1</locus><x>0</x><y>0</y><_w>56</_w><_h>56</_h><visible>0</visible><depth>75</depth>'
               + box('B', 0, 0, PAR % '_w', PAR % '_h', 'GHOST', 'ghost', 1)
               + box('I', 4, 4, PAR % '_w' + '<add>-8</add>', PAR % '_h' + '<add>-8</add>', None, 210, 2) + '</rect>')

    if style == 'A':
        # Owner fix 18:47x (Bald: "need to display info, middle bottom"): the hovered item's stats under the deal grid,
        # in the stock item-info look - a box per stat with a rule on its top and right, label left, value right.
        # Info.gek fills the strings and stacks the visible rows (R1 two boxes, R2 CND bar + class / ammo, R3 V/W,
        # WG, VAL, E effects); Inf is hidden while nothing is hovered.
        # owner fix 18:50x (Bald: "整塊外面套一個大方框"): one SHOWCASE plate round the whole panel (the well), the
        # stats back to thin top / right rules, inset 8 units inside the plate
        PW = 5*L['DCell']
        wy = L['DGridY'] + DROWS['A']*L['DCell'] + 5
        wh = FRAME['A'][1] - 36 - wy
        ix, iy = L['DGridX'] + 8, wy + 9
        IW, BH = PW - 16, 28

        # Owner fix 2026-12-14 (Bald, a Tarkov crop: "i need to make info look like this"): one column of stat rows,
        # each a flat dark bar (Tarkov #111212, a gap between bars) with a small grey glyph, the name in capitals
        # left and the value right (red when it lowers something, a soft green when it raises it). A fixed pool of
        # INF_ROWS rows K0..; Info.gek / InfRow.gek fill them from the top (glyph filename, name, value, tone) and
        # hide the rest - weapons DAMAGE DPS CONDITION AMMO, armour DAMAGE RESIST / THRESHOLD CONDITION ARMOR CLASS,
        # aid ADDICTION, every item WEIGHT VALUE VALUE / WEIGHT, then one row per effect of the stack.
        RH, RP = 18, 21
        rows = []
        for k in range(INF_ROWS):
            rows.append(f'<rect name="K{k}"><locus>1</locus><x>0</x><y>{k*RP}</y><visible>0</visible>'
                        + box('B', 0, 0, IW, RH, 'INF_ROW', 255, 1)
                        + box('Ic', 5, 3, 12, 12, 'INF_ICON', 255, 2, 'i_st_fx')
                        + txt('L', 23, mid_y(RH/2+1, 'Info'), ' ', 1, 'INF_LABEL', 'Info', d=3)
                        + txt('V', IW-6, mid_y(RH/2+1, 'Info'), ' ', 4, 'INF_INK', 'Info', d=3) + '</rect>')
        CW = 0
        parts = ''.join(rows)
        # Owner fix 18:48x (Bald's crop: the area under the grid looked empty): an opaque well like the deal well
        # under the panel, and a dim hint while nothing is hovered (Tick.gek hides InfHint when Inf shows).
        out.append('\t' + ''.join(box(*t) for t in plate('InfWell', L['DGridX'], wy, PW+1, wh, d=10.45)))
        out.append(f'\t<rect name="InfHint"><locus>1</locus><x>{ix}</x><y>{wy}</y><depth>11</depth>'
                   + txt('HT', IW//2, mid_y(wh/2, 'Info'), 'HOVER AN ITEM FOR DETAILS', 2, 'INF_DIM', 'Info', d=1)
                   + '</rect>')
        out.append(f'\t<rect name="Inf"><locus>1</locus><x>{ix}</x><y>{iy}</y><_w>{IW}</_w><_cw>{CW}</_cw>'
                   f'<visible>0</visible><depth>12</depth>{parts}</rect>')

        # Owner fix 18:32x (Bald: "when hover a item, display this at the mouse", EFT tooltip): name over the cap
        # glyph and unit price in gold, on a black plate with a WIN_EDGE rim, as wide as the longer line. GridIn /
        # Drag write TipN / TipP and show it on a hovered item; Tick.gek moves it with the cursor (_w, _h for flips).
        w = '<copy src="child(TipP)" trait="width"/><add>17</add><max src="child(TipN)" trait="width"/><add>19</add>'
        out.append(f'\t<rect name="Tip"><locus>1</locus><x>0</x><y>0</y><_w>{w}</_w><_h>36</_h>'
                   '<visible>0</visible><depth>70</depth>'
                   + box('TipBg', 0, 0, PAR % '_w', PAR % '_h', 'TIP_BG', 255, 1)  # owner fix 18:41x: opaque - in game the prices under it showed through at 235
                   + box('TipRimT', 0, 0, PAR % '_w', 1, 'TIP_RIM', 255, 2)
                   + box('TipRimB', 0, PAR % '_h' + '<sub>1</sub>', PAR % '_w', 1, 'TIP_RIM', 255, 2)
                   + box('TipRimL', 0, 0, 1, PAR % '_h', 'TIP_RIM', 255, 2)
                   + box('TipRimR', PAR % '_w' + '<sub>1</sub>', 0, 1, PAR % '_h', 'TIP_RIM', 255, 2)
                   + txt('TipN', 8, 4, ' ', 1, 'TIP_NAME', 'Info', '<wrapwidth>320</wrapwidth>', d=3)
                   + box('TipCu', 8, 21, 11, 11, 'TIP_GOLD', 255, 3, 'i_cur')
                   + txt('TipP', 25, 24,  # owner fix 18:33x (Bald: "align the num"): digits were ~7 units above the cap
                        ' ', 1, 'TIP_GOLD', 'Info', d=3) + '</rect>')

        # M9 (2026-12-14, Bald picked the right-click actions): the item menu Ctx and the amount picker Amt, above
        # everything (depth 80). Owner fix 21:4x (Bald, a Tarkov crop: "use this desgin"): no outer box - a dark
        # backing (CTX_GAP) shows as a 1-unit gap round full-width bars (CTX_BAR); each bar has a glyph cell on the
        # left, the name in caps, a ">" when it opens something; the hovered bar is dark red (CTX_HOT) with brighter
        # text (TH). Ctx.gek fills / moves them (rows CTX_RH high at a CTX_RP pitch, 1 unit in).
        def popup(name, w, h, inner):
            return (f'\t<rect name="{name}"><locus>1</locus><x>0</x><y>0</y><_w>{w}</_w><_h>{h}</_h>'
                    '<visible>0</visible><depth>80</depth>'
                    + box(name+'Bg', 0, 0, PAR % '_w', PAR % '_h', 'CTX_GAP', 235, 1) + inner + '</rect>')
        bw = CTX_W - 2
        rows = ''.join(f'<rect name="R{i}"><locus>1</locus><x>1</x><y>{1 + i*CTX_RP}</y><depth>2</depth><visible>0</visible>'
                       + box('B', 0, 0, bw, CTX_RH, 'CTX_BAR', 235, 1)
                       + box('Cell', 0, 0, CTX_RH, CTX_RH, 'CTX_CELL', 235, 1.2)
                       + box('H', 0, 0, bw, CTX_RH, 'CTX_HOT', 255, 1.5, extra=HIDDEN)
                       + box('Ic', 4, 4, CTX_RH-8, CTX_RH-8, 'CTX_INK', 255, 2, 'i_ctx_info')
                       + txt('T', CTX_RH+6, mid_y(CTX_RH/2+1, 'Info'), ' ', 1, 'CTX_INK', 'Info', d=2)
                       + txt('TH', CTX_RH+6, mid_y(CTX_RH/2+1, 'Info'), ' ', 1, 'CTX_INK_HOT', 'Info',
                             '<visible>' + sibling('H', 'visible') + '</visible>', d=2.5)
                       + box('Gt', bw-13, 5, 8, 8, 'CTX_INK', 255, 2.6, 'i_ctx_more', extra=HIDDEN)
                       + '</rect>'
                       for i in range(CTX_ROWS))
        out.append(popup('Ctx', CTX_W, 1 + CTX_ROWS*CTX_RP, rows))
        # Amt (owner fix 21:5x, Bald: "use this" - a Tarkov split dialog): a title bar (the name in caps, a square X),
        # a body with a slider (dark track, tan fill up to a metal knob), - / the amount / + / "/ most", a cap and the
        # price under the slider, and a footer with HALF / ALL left and a light metal OK right. Sub-rects sit at depth
        # 2 (owner fix 21:5x: a sub-rect without a depth put its bars level with the backing). Ctx.gek writes every
        # string (a numeric XML string showed nothing) and moves the fill / knob.
        aw = AMT_W - 2
        def abtn(i, lab, x, y, w, h):
            ok, sym = lab == 'OK', lab in ('-', '+')
            face, edge, hot = ('AMT_OK', 'AMT_OK_EDGE', 'AMT_OK_HOT') if ok else ('AMT_BTN', 'AMT_BTN_EDGE', 'AMT_BTN_HOT')
            r = (f'<rect name="B{i}"><locus>1</locus><x>{x}</x><y>{y}</y><depth>2</depth>'
                 + box('E', 0, 0, w, h, edge, 255, 1)
                 + box('F', 1, 1, w-2, h-2, face, 255, 1.1)
                 + box('H', 1, 1, w-2, h-2, hot, 255, 1.2, extra=HIDDEN)
                 + (box('G', 1, 1, w-2, (h-2)*3//4, 'AMT_OK_HI', 255, 1.3, 'down') if ok else ''))
            if sym:
                r += box('S1', w//2 - 4, h//2 - 1, 8, 2, 'AMT_INK', 255, 2)
                if lab == '+':
                    r += box('S2', w//2 - 1, h//2 - 4, 2, 8, 'AMT_INK', 255, 2)
            else:
                r += txt('T', w//2, mid_y(h/2, 'Info'), lab, 2, 'AMT_OK_INK' if ok else 'AMT_INK', 'Info', d=2)
            return r + '</rect>'
        btns = ''.join(abtn(i, *b) for i, b in enumerate(AMT_BTN))
        nx = AMT_BTN[3][1] + AMT_BTN[3][3] + 3          # the amount box between - and +
        nw = AMT_BTN[4][1] - 3 - nx
        ny, nh = AMT_BTN[3][2], AMT_BTN[3][4]
        knob = (f'<rect name="Kn"><locus>1</locus><x>{AMT_SX}</x><y>{AMT_SY + AMT_SH//2 - AMT_KH//2}</y><depth>2</depth>'
                + box('R', 0, 0, AMT_KW, AMT_KH, 'AMT_KNOB_RIM', 255, 1)
                + box('F', 1, 1, AMT_KW-2, AMT_KH-2, 'AMT_KNOB', 255, 1.1)
                + box('G', 1, 1, AMT_KW-2, (AMT_KH-2)//2, 'AMT_KNOB_HI', 255, 1.2, 'down') + '</rect>')
        out.append(popup('Amt', AMT_W, AMT_H,
                         box('TB', 1, 1, aw, AMT_TH - 1, 'AMT_TITLE', 255, 1.1)
                         + box('TG', 1, 1, aw, AMT_TH - 1, 'AMT_TITLE_HI', 160, 1.15, 'down')
                         + box('TR', 1, AMT_TH, aw, 1, 'AMT_RULE', 255, 1.1)
                         + txt('N', 10, mid_y(AMT_TH/2 + 1, 'Info'), ' ', 1, 'AMT_INK', 'Info', f'<wrapwidth>{aw - 40}</wrapwidth>', d=3)
                         + box('BD', 1, AMT_TH + 1, aw, AMT_FY - AMT_TH - 2, 'AMT_BODY', 255, 1.1)
                         + box('FR', 1, AMT_FY - 1, aw, 1, 'AMT_FOOT_RULE', 255, 1.1)
                         + box('FT', 1, AMT_FY, aw, AMT_H - AMT_FY - 1, 'AMT_FOOT', 255, 1.1)
                         + box('SE', AMT_SX - 1, AMT_SY - 1, AMT_SW + 2, AMT_SH + 2, 'AMT_TRACK_EDGE', 255, 1.2)
                         + box('ST', AMT_SX, AMT_SY, AMT_SW, AMT_SH, 'AMT_TRACK', 255, 1.3)
                         + box('Fl', AMT_SX, AMT_SY, AMT_SW, AMT_SH, 'AMT_FILL', 255, 1.4)
                         + box('QE', nx, ny, nw, nh, 'AMT_NUM_EDGE', 255, 1.2)
                         + box('QB', nx + 1, ny + 1, nw - 2, nh - 2, 'AMT_NUM', 255, 1.3)
                         + txt('Q', nx + nw//2, mid_y(ny + nh/2, 'Info'), ' ', 2, 'AMT_INK', 'Info', d=3)
                         + txt('M', AMT_BTN[4][1] + AMT_BTN[4][3] + 4, mid_y(ny + nh/2, 'Info'), ' ', 1, 'AMT_DIM', 'Info', d=3)
                         + box('Cu', AMT_SX, AMT_SY + 17, 10, 10, 'AMT_CAP', 255, 3, 'i_cur')
                         + txt('P', AMT_SX + 14, mid_y(AMT_SY + 22, 'Info'), ' ', 1, 'AMT_DIM', 'Info', d=3)
                         + knob + btns))
        # Owner request 2026-12-14 (Bald's Tarkov inspect crop, "a inpsect window, dragble"): INSPECT (Ctx.gek) opens
        # the window Isp (Isp.gek: one at a time, dragged by its title, X / Esc / a tab switch / DEAL close it). Title
        # bar: a glass glyph, the name, a dark red X (the rect Cls: a child named "X" hid the window's x trait - paths ignore case); the path ("Apparel > Headgear") and the weight; the S.A.C.K.
        # picture centred on dark stripes (never stretched: Isp.gek keeps its cells' shape); the info rows in two
        # columns (InfRow.gek panel 1); a description when the item has one. Isp.gek sets _h, the rows' places, the
        # picture's place / size and every string. Depth 66 (owner fix 22:4x): above the grids (5) and their hover, under
        # the tooltip (70, only shown while the cursor is outside the window), the drag ghost (75) and the item menu (80).
        iw = ISP_W - 2
        irows = ''.join(f'<rect name="K{k}"><locus>1</locus><x>8</x><y>{ISP_SY}</y><visible>0</visible>'
                        + box('B', 0, 0, ISP_CW, 18, 'INF_ROW', 255, 1)
                        + box('Ic', 5, 3, 12, 12, 'INF_ICON', 255, 2, 'i_st_fx')
                        + txt('L', 23, mid_y(10, 'Info'), ' ', 1, 'INF_LABEL', 'Info', d=3)
                        + txt('V', ISP_CW-6, mid_y(10, 'Info'), ' ', 4, 'INF_INK', 'Info', d=3) + '</rect>'
                        for k in range(ISP_ROWS))
        out.append(f'\t<rect name="Isp"><locus>1</locus><x>0</x><y>0</y><_w>{ISP_W}</_w><_h>{ISP_SY + 100}</_h>'
                   '<visible>0</visible><depth>66</depth>'
                   # the 3D model's camera cut (Isp3d.gek -> FORESKIN.dll FORESKIN:BankIspPort): on, the picture area
                   # 0..1 of the screen from the bottom left, the DLL's answer, the overlay reference's form id (high / low)
                   '<_vp>0</_vp><_vl>0</_vl><_vr>1</_vr><_vt>1</_vt><_vb>0</_vb><_vok>0</_vok><_rfh>0</_rfh><_rfl>0</_rfl>'
                   + box('Bg', 0, 0, PAR % '_w', PAR % '_h', 'ISP_BG', 250, 1)
                   + box('Rim', 0, 0, PAR % '_w', 1, 'ISP_RULE', 255, 1.1)
                   + box('TB', 1, 1, iw, ISP_TH - 1, 'ISP_TITLE', 255, 1.1)
                   + box('Gl', 5, 4, 12, 12, 'ISP_ICON', 255, 2, 'i_isp_glass')
                   + txt('N', 22, mid_y(ISP_TH/2 + 1, 'Info'), ' ', 1, 'ISP_NAME', 'Info', f'<wrapwidth>{iw - 50}</wrapwidth>', d=3)
                   + f'<rect name="Cls"><locus>1</locus><x>{ISP_W - 19}</x><y>2</y><depth>2</depth>'
                   + box('F', 0, 0, 16, 16, 'ISP_X', 255, 1)
                   + box('H', 0, 0, 16, 16, 'ISP_X_HOT', 255, 1.2, extra=HIDDEN)
                   + txt('T', 8, mid_y(8, 'Info'), 'X', 2, 'ISP_X_INK', 'Info', d=2) + '</rect>'
                   + txt('Pa', 6, mid_y(ISP_TH + 10, 'Info'), ' ', 1, 'ISP_PATH', 'Info', d=3)
                   + box('WgI', ISP_W - 70, ISP_TH + 4, 11, 11, 'ISP_ICON', 255, 2, 'i_st_wg')
                   + txt('Wg', ISP_W - 6, mid_y(ISP_TH + 10, 'Info'), ' ', 4, 'ISP_NAME', 'Info', d=3)
                   + box('PB', 1, ISP_PY, iw, ISP_PH, 'ISP_BG', 255, 1.1)
                   + box('PS', 1, ISP_PY, iw, ISP_PH, 'ISP_STRIPE', 255, 1.2, 'i_istripe')
                   + box('PR', 1, ISP_PY + ISP_PH, iw, 1, 'ISP_RULE', 255, 1.3)
                   + box('I', 0, 0, 64, 64, None, 255, 4)
                   + f'<rect name="Rows"><locus>1</locus><x>0</x><y>0</y><depth>2</depth>{irows}</rect>'
                   + box('DR', 1, ISP_SY, iw, 1, 'ISP_RULE', 255, 1.3, extra=HIDDEN)
                   # owner fix 22:2x (Bald: "the whole window got border line"): a 1-unit light grey rim on top
                   + box('E1', 0, 0, PAR % '_w', 1, 'ISP_EDGE', 255, 6)
                   + box('E2', 0, PAR % '_h' + '<add>-1</add>', PAR % '_w', 1, 'ISP_EDGE', 255, 6)
                   + box('E3', 0, 0, 1, PAR % '_h', 'ISP_EDGE', 255, 6)
                   + box('E4', PAR % '_w' + '<add>-1</add>', 0, 1, PAR % '_h', 'ISP_EDGE', 255, 6)
                   + txt('D', 8, ISP_SY, ' ', 1, 'ISP_DESC', 'Info', f'<wrapwidth>{iw - 16}</wrapwidth>' + HIDDEN, d=3)
                   + '</rect>')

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


def build_icons(folder):
    """Convert the full texture manifest, including masks unknown to make_icons.NAMES."""
    import make_icons
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in ICONS:
        src = make_icons.SRC / (name + '.png')
        w, h, alpha = make_icons.read_png(src)
        if (w, h) != (64, 64):
            raise ValueError(f'{src}: expected 64 x 64')
        make_icons.write_dds(folder / (name + '.dds'), alpha)


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['--icons']:
        if len(sys.argv) != 3:
            sys.exit('usage: python3 gen_frame.py --icons DDS_DIRECTORY')
        build_icons(sys.argv[2])
        print('ok - DDS textures:', len(ICONS))
        sys.exit(0)
    if len(sys.argv) > 1:
        build_flat(sys.argv[1])
    else:
        build(Path(__file__).resolve().parents[2] / 'bank')
    print('ok - styles', ', '.join(STYLES), '- active', ACTIVE)
