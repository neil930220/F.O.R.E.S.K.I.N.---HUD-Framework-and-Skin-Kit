# tools/hudsim - a skin without the game

Runs FORESKIN's **own** .gek scripts (Loader, widgets, per-frame scripts) in Python on a made-up HUD, keeps the tiles and
their live formulas, and draws them. For looking at a skin in any state, for tests, for preview pictures.

```python
from shot import Stage
st = Stage(['crt', 'core'], 'CRT', user={'Clock': '12h'})     # skin's mod first, then core; options
st.ammo('Ammo556mm', '5.56mm Round')
st.state(HPCur=80, HPMax=200, AmmoClip=21, WpnClipSize=30)    # channels (Channels.xml)
st.markers([(20, 0, 1, 18, 60, 0)])                           # compass: bearing, hostile, quest, picture, metres, kind
st.settle(); st.draw().save('x.png')
print(st.s.log, st.s.errors, st.s.missing)                    # what FORESKIN.log would say, script errors, pictures not found
```

`python shot.py <repo> <skin mod> <skin> <state.json> <out.png>` does the same from the shell. Needs numpy and pillow.

| File | What |
|---|---|
| `gek.py` | .gek -> Python |
| `sim.py` | the tile tree with its formulas, inis, AuxVars, strings, arrays, the clock, events, what `uio/public/*.txt` of every mod puts on the HUD (channels); the commands the scripts call |
| `draw.py` | tiles -> picture: DXT .dds, crop, zoom, clip, rotation, .fnt / .tex text |
| `shot.py` | `Stage`: a skin in a state |

## What it does not tell you
- It is not xNVSE's compiler: a script that runs here can still fail there. `tools/lint/gek_lint.py` knows the known traps.
- Text height above the line is an estimate (`TEXT_TOP` in draw.py), the game's own fonts are not here.
- Add-ons are loaded when their folders are in the list: `Stage(['eft', 'boner', 'core'], 'EFT')`. Their own per-frame scripts (S.A.C.K., B.A.N.K.) are not part of this.
- DataStart.gek is not run: the channels say what `Stage.state()` puts in, except what DxUse.gek starts.
- `MarkerTick.gek` needs the world: `Stage.markers()` writes the compass markers instead.
- Frame time, memory, load time.

`python tools/hudsim/test_need.py .` checks what runs only when a skin asks for it (Need.gek, Widget=Map, Lines.<Widget>, AmmoPic) with small skins made on the spot.
`python tools/hudsim/test_body.py .` checks the hit flash and the heal glow (DxBody.gek): not for the HP that a chem, clothes or a level bring and take away.
`python tools/hudsim/test_water.py .` checks the rads and water beside "Drink" (DxDrink.gek): the channels from the words in the game's prompt, and the lines of EFT, CRT and Outlaw on the screen, with planted faults. A folder as second argument gets the pictures.
`python tools/hudsim/test_shield.py .` checks HideStock=EnemyShield (StockHide.gek): the game's shield is away in EFT and there in every other skin, after switches, loads and hits, with planted faults.
`python tools/hudsim/test_marks.py .` checks the marks of the compass (CompMark.gek): built and registered in every skin, a line in the log when not, with planted faults. A second folder (an older version of the repo): every tile must be the same.
