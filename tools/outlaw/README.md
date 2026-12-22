# tools/outlaw - how the Outlaw skin is made

`outlaw/` is the mod as it ships. Its pictures, fonts and `skin.ini` come out of the scripts here; the six .gek scripts in
`outlaw/NVSE/user_defined_functions/FORESKIN_Outlaw`, the readme and the licences are written by hand.

**Once the skin has been arranged in game, `skin.ini` is the original.** Then do not run `make_skin.py` over it: write into
another folder and take over the lines you want.

    pip install skia-python numpy scipy pillow fonttools quicktex          (skia needs libegl1 and libgl1)
    python tools/outlaw/art.py outlaw [box cores bars map cards prompt place sneak misc]
    OUTLAW_FONTS=<folder with the .ttf> python tools/outlaw/fonts.py outlaw/textures/fonts
    python tools/outlaw/make_skin.py outlaw

| Script | What |
|---|---|
| `layout.py` | every place and size in skin pixels |
| `ink.py`, `icons.py`, `art.py`, `dds.py` | worn ink and paint, the little pictures (own SVG paths), all textures, DXT5 / sprite sheets |
| `fonts.py` | .ttf -> the game's .fnt / .tex. Ysabeau 600 and its italic, Libre Baskerville 500 / 600, Monsieur La Doulaise, Rokkitt 800 (Fontsource, latin) |
| `skinfile.py`, `make_skin.py` | `skin.ini` |
| `standin.py` | a made-up world map for tests and previews (`python standin.py <folder>`) |
| `scenes.py`, `test_skin.py`, `test_script.py` | the situations; every value of every option built once; the skin's scripts |
| `pictures.py`, `film.py` | preview pictures and the film, over the desert of `tools/crt/backdrop.py day|night <png> 150` - not the game |

## The live parts (channels)
- `Tick.gek` every 2nd frame: moves the map. It calls `Scan.gek` (world, its picture, the marks), `Lines.gek` (every 5th time), `Slow.gek` (every 15th).
- **OutPaid** caps that came or went, **OutPay** its sign. **OutMate** kind of companion (0 none, 1 person, 2 animal, 3 machine), **OutMateHP** health, **OutMateStr** fatigue.
- **OutKind** = 1 the weapon is a pistol + 2 the place's name is printed + 4 the key's name is longer than a letter.
- **OutLines** digits to the base of 4: map kind, then the extra lines of 5 objectives, quest name, 4 messages, name of what you look at.
- They are the skin's own (`outlaw/menus/prefabs/FORESKIN_Outlaw/Channels.xml`, put on the HUD by UIO), because C.O.N.D.O.M. writes to FORESKIN's
  Var0 .. Var7 with any skin. Without the scripts bars, box, messages, place and quest still work; the map is
  a disc with you in it, no companion, no money line.
