# tools/crt - how the CRT skin is made

`crt/` is the mod as it ships. Its pictures and its `skin.ini` / `ammo.ini` come out of the scripts here; the three small
.gek scripts in `crt/NVSE/user_defined_functions/FORESKIN_CRT` and the readme are written by hand.

**Once the skin has been arranged in game, `skin.ini` is the original.** Then do not run `make_skin.py` over it: write
into another folder and take over the lines you want.

Everything from nothing: `sh tools/crt/build.sh <work folder>` (what it needs is at its top). One picture: the script
that draws it, then `export.py <work folder> crt <group>`.

| Script | What |
|---|---|
| `layout.py` | every place and size in skin pixels, for the picture makers and for `make_skin.py` |
| `cases.py`, `bl.py`, `pcb.py` | the hardware, modelled and rendered in Blender (bpy, Cycles on the CPU) |
| `scan.py`, `heart.py`, `sdf.py` | the chest X-ray, the lungs, the heart |
| `face.py` | the faces: a soft 3D head squeezed into chunky pixels, 64 pictures each (4 states of health x 16 looks) |
| `rounds.py` | the rows of cartridges, drawn with S.P.E.R.M.'s own cartridges (`tools/item_icons/cartridge.py`) |
| `phosphor.py`, `screens.py` | digits, pulse, static, little figure, words for the load (white + alpha: the skin colours them), the glass |
| `paper.py` | print-out, clipboard sheet, telegram, stamps, pencil, compass strip, punched tape, labels |
| `fonts.py` | .ttf -> the game's .fnt / .tex, capitals as high as Bender's |
| `export.py` | cut, reduced, shadowed -> DXT5 .dds and sprite sheets |
| `make_skin.py`, `ammo.py` | `skin.ini`, the face.ini files; `ammo.ini` |
| `test_skin.py`, `test_script.py` | every value of every option built once; the skin's scripts in about 30 situations + all ammo |
| `backdrop.py`, `preview.py`, `film.py` | preview pictures and the film (a rendered desert behind the HUD - not the game) |

The tests and previews use `tools/hudsim` (FORESKIN's own scripts, run outside the game).

## The live parts
- The channels are the skin's own: `crt/menus/prefabs/FORESKIN_CRT/Channels.xml`, put on the HUD by UIO
  (`crt/uio/public/FORESKIN_CRT.txt`), so no addon can write into them.
- `Tick.gek` (every 2nd frame) packs into **CrtFace** = 100 + face picture + (beat 0..9 + sweep 0..1) / 10.
- `Ammo.gek` + `Label.gek` (only when ammo or magazine change): **CrtPic** the picture of the row, **CrtRounds** how many rounds
  the whole row stands for, **CrtRow** = kind + letters / 100 + (load + 0.5) / 10000. The words on the label go straight
  into the texts AmmoName / AmmoNameM / AmmoNameL.
- Without the scripts the skin still works (face by health, plain rounds).
- The sheet on the clipboard: letters decide how many lines an objective gets (`LINES` in make_skin.py: 38 / 74 / 110 /
  146, measured with 20000 made-up tasks). About 1 in 10 of the longer ones really takes a line more or less: it then
  stands half a line off, and the slash through a done one still fits.

## Limits met
- `Frames=` takes 2 to 32. A sheet: at most 2048 a side and 500 000 pixels.
- The XML of one widget stays under 15 000 letters (longest here: 10 400).
