"""Where everything sits, in skin pixels (BaseHeight 1440). Shared by the picture makers and by make_skin.py, so a
number is written once: the hardware is modelled at these places and skin.ini puts the live parts on them."""

# ---- vitals tower, bottom left: canvas 356 x 520 (10 px of room for the shadow on every side)
TOWER = (356, 520)
T_FACE = (58, 10, 236, 192)          # the small square monitor
T_FACE_SCR = (80, 25, 214, 159)      # its opening, 134 x 134
T_CHEST = (56, 196, 346, 508)        # the chest monitor
T_CHEST_SCR = (76, 213, 326, 445)    # its opening, 250 x 232
T_LCD = (74, 457, 238, 493)          # the read-out strip under it
T_PCB = (10, 40, 62, 508)            # the board on the left
T_LED = (22, 100, 48, 496)           # the LED bar on it
LED_N, LED_P = 20, 19.4              # segments, pitch
T_LAMP = (35, 74, 13)                # rad lamp: middle, radius
T_RACK = (240, 34, 346, 190)         # the three tubes on the right
VIALS = (264, 293, 322)              # their middles
VIAL = (18, 58, 156)                 # width, top and bottom of the glass

# ---- ammo module, bottom right: canvas 452 x 196
AMMO = (452, 196)
A_BOX = (10, 12, 442, 186)
A_WIN = (27, 28, 425, 104)           # the window with the rounds, 398 x 76
A_ROW = (31, 31, 421, 101)           # the row itself, 390 x 70 = 15 x 26 = 30 x 13 = 10 x 39
A_DIG = (32, 119, 218, 173)          # the tube with the digits
A_CLIP = (36, 123, 32, 46, 33)       # clip digits: x, y, width, height, pitch (3)
A_RES = (145, 145, 16, 24, 17)       # reserve digits (4)
A_TAG = (225, 111, 351, 135)         # the paper label: ammo name (16 typed letters are 111 wide)
A_GLY = (237, 144, 339, 178)         # the small screen with the weapon
A_VU = (357, 116, 423, 176)          # the condition meter's face
A_PIV = (390, 166)                   # its needle turns here
VU_SWING = 46                        # degrees to each side

# ---- the small box for weapons without ammo: canvas 220 x 100
MELEE = (220, 100)
M_BOX = (10, 10, 210, 90)
M_GLY = (24, 24, 126, 76)
M_VU = (138, 20, 204, 80)
M_PIV = (171, 70)

# ---- clock, top right: canvas 324 x 140
CLOCK = (324, 140)
C_BOX = (10, 10, 314, 130)
C_WIN = (26, 24, 230, 80)            # the tube with the time
C_DIG = (32, 28, 40, 48, 43)         # digits: x, y, width, height, pitch (2 + colon + 2)
C_COLON = 16                         # room of the colon
C_CAL = (244, 18, 302, 84)           # the tear-off calendar
C_DAYS = (22, 94, 302, 118)          # seven day lamps, 40 px each

# ---- printer and its paper, top left. The printer hangs from the screen's top edge: canvas 464 x 66
PRN = (464, 66)
NTF = (420, 54)                      # one page of the print-out
NTF_X, NTF_Y = 22, 38                # the first page in the printer's canvas
NTF_END = 20                         # height of the torn end

# ---- clipboard, right side: canvas 436 wide = head + ruled sheet, as much of it as is needed + foot
CLIP_W = 436
CLIP_HEAD, CLIP_FOOT = 104, 40
CLIP_LINE = 16                       # the ruling: one typed line (Size 13.25)
CLIP_LINES = 30                      # 5 objectives of up to 5 lines, a blank one after each
CLIP_LAP = 12                        # the sheet goes on under the foot for so long, the foot fades in over it
CLIP_ROWS = 5
CLIP_BOARD = (8, 22, 428)            # left, top, right of the board
CLIP_PAPER = (20, 36, 416)           # left, top, right of the sheet

# ---- compass, top middle: canvas 640 x 92
CMP = (640, 92)
CMP_WIN = (48, 17, 592, 71)          # the paper that shows, 544 x 54
CMP_FOV = 120

# ---- polygraph (sneaking), bottom middle: canvas 500 x 86
SNK = (500, 86)
SNK_WIN = (46, 16, 454, 68)          # 408 x 52
SNK_TR = (288, 48)                   # one picture of the trace, at the window's right end

# ---- punched tape (XP): canvas 480 x 54
XPT = (480, 54)
XP_TAPE = (10, 8, 470, 42)
XP_LEAD = 52                         # blank leader at each end
XP_PITCH = 4.7                       # 376 px = 80 columns

# ---- enemy strip: canvas 156 x 26
ENM = (156, 26)
ENM_BOX = (4, 4, 152, 22)
ENM_LED = (10, 9, 8, 8, 9.8, 14)     # x, y, width, height, pitch, count

# ---- telegram (quest done / failed): canvas 760 x 128
BNR = (760, 128)
BNR_P = (10, 8, 750, 112)
STAMP = (236, 92)

# ---- a pharmacy label (chems and other effects), right of the vitals tower, one above the other: canvas 228 x 44
RX = (228, 44)
RX_P = (8, 6, 220, 36)               # the label itself, 212 x 30
RX_AT = (346, 472)                   # canvas of the lowest one in the tower's canvas
RX_STEP = 33
RX_NAME, RX_TIME = 40, 166           # the name begins, the coupon with the time begins (in the canvas)
RX_MAX = 6
