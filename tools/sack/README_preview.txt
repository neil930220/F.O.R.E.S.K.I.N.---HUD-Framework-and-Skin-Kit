S.A.C.K. offline preview
========================

Draws the S.A.C.K. loot window the way the game does, to a PNG, without starting the game: the box is built from
the real .gek scripts (Build.gek, BuildBox.gek, BuildGrid.gek, BuildMark.gek, PopCtx / PopAmt / PopIsp.gek), with
the real fonts, the game's textures and S.P.E.R.M. item pictures, on a 2560 x 1440 screen, at the place and size
from addon.ini [SackFrame].

Needs: python3 with Pillow and numpy.

In this folder (the hand-off folder)
  python3 preview.py .                       render_sack.png (the screen) + render_sack_all.png (every state)
  python3 preview.py . --watch               draws again whenever a gek/*.gek, a textures/*.dds or addon.ini
                                             changes, and opens the pictures in imv (it reloads them)
  python3 preview.py . --state searching --hover 3 --crop 0,-30,400,120 --zoom 4
                                             one state, plus a zoomed cut-out (units from the grid's top left,
                                             1 unit = 1.5 px at 1440)

In the repo (Bald's PC, reads his dev addon.ini and the game)
  python3 tools/sack/preview.py              writes to HSF_dev_attic/incoming/sack-preview/
  python3 tools/sack/preview.py --export DIR makes a hand-off folder like this one

Options
  --state found | unsearched | searching | empty
  --hover N          select / hover item N (0 = the biggest item, -1 = none)
  --menu ctx         the right-click menu (TAKE / TAKE AMOUNT / INSPECT)
  --menu amount      the TAKE AMOUNT dialog
  --inspect          the INSPECT window (the flat picture; the 3D model is not drawn here)
  --mode key | mouse the key line under the grid
  --stolen           taking is stealing (red title)
  --title NAME       the container's name
  --bright           a sunny test scene behind it instead of the blurred game picture
  --no-sheet         only render_sack.png

What to change
  Colours: addon.ini [Palette] (SackHead, SackHeadLight, SackHeadGrip, SackHeadButton, SackOutline, SackGrid,
  SackHint ...). Layout: gek/Build.gek (header texts, footer), gek/BuildBox.gek (header bar, outline),
  gek/BuildGrid.gek (cells, lines, hatching), gek/BuildMark.gek (hover, search mark). The .gek files are the real
  scripts: keep their rules (no ; { } inside strings, negative numbers as (0 - n), every inject under 15000 bytes).

Accuracy (checked against an in-game shot of an empty Metal Box, 2560 x 1440, 2026-12-15)
  box, grid and lines: same pixels (0 - 1 px); flat colours: equal (header 32,34,34, outline 76,83,84, cells
  19,19,19); texts: 0 - 2 px; text widths within 1 % (the long mouse-mode key line 604 px vs 609 px).
  Not drawn: the 3D model in INSPECT, the turning search ring, sounds.

The item pictures in preview_assets/ come from S.P.E.R.M., made from Bald's own game files: for previewing only,
do not share them.
