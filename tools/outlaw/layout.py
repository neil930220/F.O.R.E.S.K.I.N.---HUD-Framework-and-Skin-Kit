"""Measures of the Outlaw skin, in pixels on a screen 1440 high. Pictures and skin.ini are both made from them."""
EDGE = 73                              # the margin of the whole HUD

# ---- bottom left: weapon box, three rows, companion box
BOX, BOXP = 140, 148                   # the box, its picture with 4 px of shadow all round
MATE, MATEP = 88, 96
ROW = 52                               # from row to row
CORE = 52                              # picture of the ring round a core, 52 x 52
BAR = (188, 28)                        # the frame; 4 px of shadow round 180 x 20
FILL = (8, 8, 180, 20)                 # the leather inside the frame: left, top, right, bottom
CX = 178                               # middle of the cores, from the left of the weapon box
BX = 192                               # left end of the bars
MCX, MBX = 126, 140                    # the same for the companion

# ---- top left: the map
MAPR = 138                             # radius of the picture
MAPC = (212, 212)                      # its middle
MAPP = 308                             # ring picture with the arrow and the points

# ---- left: cards
CARD_Y, CARD_STEP, TILE = 446, 92, 76

# ---- right: brush and tracker
BRUSH = (700, 300)
TRACK_Y = 392
