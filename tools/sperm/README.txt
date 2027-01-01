S.P.E.R.M. - Static Prop & Equipment Render Module  1.5
by ImBald
=====================================================================================================

Draws pictures from YOUR load order - every mod you have, TTW included - from each item's own model and textures:
- item pictures for S.A.C.K. and B.A.N.K. (and how many grid cells each item takes) - they ship no pictures of
  their own: without S.P.E.R.M. every item shows its Pip-Boy picture
- F.O.R.E.S.K.I.N. weapon icons: the white silhouette (Source=WpnIcon) and the detailed black-and-white
  picture (Source=WpnIconDetail), both sides. New in 1.1; you do not need S.A.C.K. for these.

HOW TO USE
----------
1. Unpack this folder anywhere.
2. Open PowerShell in the unpacked SPERM folder and type:

     .\SPERM.bat --mo2 "E:\fallout_nuclear_sunset\game"

   Replace the path with your MO2 folder (the one with ModOrganizer.ini in it).
3. Wait until it says Done. You can close it any time: run it again and it goes on where it stopped.
4. In MO2, press F5 and tick the new mods:
     "S.P.E.R.M. Item Pictures"       anywhere below F.O.R.E.S.K.I.N.
     (S.P.E.R.M. 1.2 made "S.A.C.K. Local Icons": its pictures are taken over the first time and drawn again
     once - then untick the old mod)
     "FORESKIN Local Weapon Icons"    below F.O.R.E.S.K.I.N. (and its TTW Weapon Icons)

Run it again after you add or change mods: it only draws what is new or changed - a new model or new textures.
(Pictures made by 1.3 or older do not know their textures yet: after a retexture run it once with --redo.)

Only one kind:
     .\SPERM.bat --mo2 "E:\fallout_nuclear_sunset\game" --what weapons     only the F.O.R.E.S.K.I.N. weapon icons
     .\SPERM.bat --mo2 "E:\fallout_nuclear_sunset\game" --what items       only the item pictures

Vortex / manual install - use the game's Data folder instead of --mo2 (the files go straight into Data):
     .\SPERM.bat --data "C:\Games\Fallout New Vegas\Data"
The weapon icons then replace F.O.R.E.S.K.I.N.'s own files in Data: install F.O.R.E.S.K.I.N. again to go back, or
leave them alone with --what items.

More options (after the command above):
  --profile NAME     another MO2 profile (default: the one MO2 has selected)
  --plugins FILE     another plugins.txt (with --data)
  --out FOLDER       write somewhere else
  --jobs N           how many processes (default: all cores but one, half of that at quality 336)
  --redo             draw everything again
  --quality N        the quality of the item pictures without being asked: 84, 168 or 336 (see ITEM PICTURE QUALITY)

  --sizes FILE       your own item sizes (default: sizes_local.ini next to SPERM.bat)

ITEM PICTURE QUALITY
--------------------
S.P.E.R.M. asks how many pixels a grid cell gets. Type a number, or only Enter for the same as last time (168 the
first time):
     84    the smallest files; blurred in the INSPECT window
     168   sharp in the INSPECT window at 1440p; 5 x the disk space of 84
     336   for 4K; 21 x the disk space of 84, the slowest and needs the most memory
Another quality draws every item picture again, so close the game first. How many cells an item takes does not change,
and the weapon icons have one quality only.

ITEM SIZES
----------
An item's cells come from its model, scaled so that a Nuka-Cola is 1 x 2, a 10mm pistol 2 x 1, a hunting rifle
6 x 1 and an anti-materiel rifle 7 x 2 (at most 7 x 4). Ammo is one cell, drawn as one cartridge of its calibre.
To change an item, make sizes_local.ini next to SPERM.bat (S.P.E.R.M. never writes it) and run SPERM again:
     [Size]
     WeapLaserRifle=5x2          (EditorID = cells across x down)
     [SizeByName]
     Teddy Bear=1x1              (every item with this name)
app\sizes.ini has the defaults and explains the rest.
Weapons face left; one that comes out the wrong way: [Flip] EditorID=1 in sizes_local.ini.
Keys, notes, holotapes and caravan cards that have no model get a made-up picture; their look: [Generic] in
sizes_local.ini (see app\sizes.ini), none = no picture. One item without a picture: [Model] EditorID=none.

CaliberX and CaliberZL have dedicated inventory icon styles. Shared calibres use the same style in both mods.
Other mods still use automatic matching. Special items such as cells and rockets keep their own models.

Ammo calibres: cartridges_local.ini next to SPERM.bat (never written) - [Map] EditorID=calibre or none (keep the
game model), [MapByName] name=calibre, [Calibre] your own sizes / colours. app\cartridges.ini explains it.

Short names on the tiles: shortnames_local.ini next to SPERM.bat (never written) - [Short] EditorID=text,
[ShortByName] Item Name=text.
A line of these files that cannot be used is named when S.P.E.R.M. starts.

Without --mo2 / --data it looks for MO2 in the SPERM folder and the folders above it, and in MO2's global
instances; if that finds nothing, give the folder as shown above.

WHAT IS IN HERE
---------------
- python\  the official embeddable Python 3.12 from python.org (python.exe as signed by the Python Software
  Foundation) with numpy and Pillow. Nothing is installed on your PC; delete the folder and it is gone.
- app\     the tool itself, plain Python - read it if you like.

The pictures are made from your own game files: they are for your own game. Do not upload them.

PROBLEMS
--------
- "plugin not found" / "plugin not read": the items of that plugin are left out.
- "One of the processes was ended from outside": mostly the memory was full. Start it again with --jobs 2.
- _sperm_failed.txt (in the output folder) lists the models that could not be drawn - those items show their
  Pip-Boy icon in S.A.C.K. / B.A.N.K.
- _sperm_failed_weapons.txt does the same for weapons - those show F.O.R.E.S.K.I.N.'s picture for their weapon type.
- A mod weapon whose model is built in an unusual way can come out turned or with a stray part.

CHANGES
-------
1.5  Item pictures at twice the resolution (168 instead of 84 pixels a cell): sharp in the INSPECT window too. Every
     picture is drawn again once, and they take about five times the disk space. S.P.E.R.M. asks for the quality before
     it starts: 84, 168 or 336; --quality N chooses it without the question.
1.4  Really goes on where it stopped: what is drawn is kept every ten seconds, with Ctrl+C and when a process dies (it
     waited for ever then). New textures make a picture again. One odd plugin, model or ini line no longer ends the
     whole run, and what is left out is said. Works with MO2 profiles, folders and plugins with names
     that are not English, and with plugins in MO2's Overwrite. Needs much less memory. An item without a picture
     shows its Pip-Boy picture, not an empty tile. Icons for unarmed weapons that have only a world model, and for
     weapons a later plugin renames. Love Tap, Plunkett's Valid Points, the Holotag Fist and the Dog Tag Fist are no
     longer nearly blank and 7 x 2 cells large. shortnames_local.ini.
1.3  Item pictures go to a folder of their own (Config\FORESKIN\SPERM\items.ini, Textures\FORESKIN\SPERM\), in
     the mod "S.P.E.R.M. Item Pictures": S.A.C.K. and B.A.N.K. both read it. The 1.2 output is taken over once.
     See-through parts (bottles, bags, framed posters) are drawn see-through, not cut. Reads models with broken
     headers; models it cannot read are listed in _sperm_failed.txt and tried again next run. Pictures also
     under an item's older EditorID.
1.2  New item sizes (fitted to reference items, up to 7 x 4; your own in sizes_local.ini). Ammo: one cartridge of
     its calibre (metal look; soft point, tracer, surplus, junk shown), mod calibres too (from the name), your own in
     cartridges_local.ini. Weapons face left. Armour at most 4 x 3. Pictures drawn at an old size are drawn again.
     Made-up pictures for keys, notes, holotapes and caravan cards without a model.
1.1  F.O.R.E.S.K.I.N. weapon icons for every weapon of your load order; --what to pick one kind.
1.0  S.A.C.K. item pictures.
