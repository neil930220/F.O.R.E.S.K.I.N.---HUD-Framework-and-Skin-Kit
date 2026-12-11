# B.O.N.E.R. figures: how to make one

A figure is two folders with the same name, `<Name>` (no spaces):
- `boner/textures/FORESKIN/Addons/BONER/figure/<Name>/`: `limb_head.dds`, `limb_torso.dds`, `limb_larm.dds`,
  `limb_rarm.dds`, `limb_lleg.dds`, `limb_rleg.dds`, `limb_line.dds`
- `boner/config/FORESKIN/Addons/BONER/figure/<Name>/figure.ini`: `[FillBox]` per part

The game's Options page then lists `<Name>` under Figure (restart after picking it). `tools/limb/cut_outline.py` makes
both folders from your art.

## Way 1: one picture
White line art on pure black, the six parts drawn apart with black gaps between them. Hair may touch the shoulders,
because the tool splits head and torso. Arms and legs must not touch anything.

    python3 tools/limb/cut_outline.py my_figure.png --install <Name> --preview preview.png --ora parts.ora

`--ora` also saves the parts as layers. Open that file in GIMP or Krita to move, turn or fix a part, then use way 2.

## Way 2: layers (no cutting, you put the parts together)
One layer per part, all on the same canvas, each layer transparent around its part (or the part on black). Parts may
overlap. Name the layers:

| part | layer name (any case; spaces / _ / - are ignored) |
|---|---|
| head (with the hair) | `head` |
| torso (with the skirt) | `torso`, `body`, `chest` |
| the wearer's LEFT arm = the picture's RIGHT | `larm`, `left arm`, `arm_l` |
| the wearer's RIGHT arm = the picture's LEFT | `rarm`, `right arm`, `arm_r` |
| the wearer's LEFT leg = the picture's RIGHT | `lleg`, `left leg`, `leg_l` |
| the wearer's RIGHT leg = the picture's LEFT | `rleg`, `right leg`, `leg_r` |

Other layers (a background, a sketch) are ignored. Hidden layers are ignored in `.ora`.

How to save it:
- **GIMP:** File > Export As > `name.ora` (OpenRaster).
- **Krita:** File > Save As > OpenRaster (`.ora`). A `.kra` file does not work, because Krita keeps its layers in its own format.
- **Photoshop:** `.psd`. This needs `pip install psd-tools`.
- **Any program:** a folder with six PNGs named like the layers (`head.png`, `left arm.png` ...).

Then:

    python3 tools/limb/cut_outline.py parts.ora --install <Name> --preview preview.png

The tool works out FillBox (where each part's fill rises) from the drawing itself.

## Way 3: an EFT-like picture whose parts touch
Use this when the parts touch and only bright white lines divide them, as in `figure_flatchest.jpg` (OperatorEFT).
Write a seeds file that marks where each part is (see `figure_flatchest.seeds`), then check the colour review:

    python3 tools/limb/cut_outline.py pic.jpg --seeds pic.seeds --review review.png --install <Name> --preview preview.png

## Vault Boy (2026-12-11)
The owner's own picture (img/vb.jpeg = tools/limb/figure_vaultboy.jpg), way 3 with figure_vaultboy.seeds. Changes to
way 3 for it: a seed inside a closed area now names that whole area (the chest panels, the hair, the arms are closed by
lines), "above" reaches every area, and the white lines go to the part beside them by growing (not the nearest part
in a straight line - the neck took the shoulder outline). Flaw left: a few pixels of the collar line left of the neck
belong to the head. Layers: img/vaultboy_parts.ora. Dev-only: package.py keeps figure/VaultBoy out of a release zip.
(OperatorEFT was cut before these changes; cutting it again may differ a little.)
