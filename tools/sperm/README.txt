S.P.E.R.M. - Static Prop & Equipment Render Module  1.1
A tool for S.A.C.K. (the F.O.R.E.S.K.I.N. loot grid) and F.O.R.E.S.K.I.N.'s weapon icon, by ImBald
=====================================================================================================

S.A.C.K. comes with pictures for every item of Fallout: New Vegas and its DLC. S.P.E.R.M. draws them for YOUR game:
every item of every mod you have (and TTW), from each item's own model and textures, as your game shows them - and
works out how many cells each item takes in the grid.

New in 1.1 - weapon icons: F.O.R.E.S.K.I.N. comes with weapon icons for Fallout: New Vegas and its DLC. S.P.E.R.M.
now draws them for every weapon YOU have - mod weapons, TTW, and weapon replacers (a replaced model gets a new
picture) - both kinds: the white silhouette (Source=WpnIcon) and the detailed black-and-white picture
(Source=WpnIconDetail), both sides. You do not need S.A.C.K. for this.

USE
---
1. Unpack this folder anywhere (inside your Mod Organizer 2 folder is easiest).
2. Double-click SPERM.bat. It finds Mod Organizer 2 (and your active profile) or the game by itself; if it finds
   more than one, it asks which.
3. Wait. A few thousand pictures take some minutes, using all cores but one. You can close it any time: run it
   again and it goes on where it stopped.
4. Mod Organizer 2: press F5 and tick the new mods:
     "S.A.C.K. Local Icons"           below S.A.C.K.
     "FORESKIN Local Weapon Icons"    below F.O.R.E.S.K.I.N. (and its TTW Weapon Icons)
   Vortex / manual install: the files go straight into your Data folder.
Run it again after you add or change mods: it only draws what is new or changed.

Options (after SPERM.bat, e.g. SPERM.bat --mo2 "C:\Modding\MO2"):
  --mo2 FOLDER       the Mod Organizer 2 folder (where ModOrganizer.ini is)   --profile NAME   another profile
  --data FOLDER      the game's Data folder (Vortex, manual install)          --plugins FILE   another plugins.txt
  --out FOLDER       write somewhere else                                     --jobs N         how many processes
  --redo             draw everything again
  --what items       only the S.A.C.K. item pictures     --what weapons   only the F.O.R.E.S.K.I.N. weapon icons

WHAT IS IN HERE
---------------
- python\  the official embeddable Python 3.12 from python.org (python.exe as signed by the Python Software
  Foundation) with numpy and Pillow. Nothing is installed on your PC; delete the folder and it is gone.
- app\     the tool itself, plain Python - read it if you like.

The pictures are made from your mods' own files: they are for your own game. Do not upload them.

Problems: _sperm_failed.txt (in the output folder) lists the models that could not be drawn - those items show
their Pip-Boy icon in S.A.C.K. _sperm_failed_weapons.txt does the same for weapons - those show FORESKIN's picture
for their weapon type. A mod weapon whose model is built in an unusual way can come out turned or with a stray part;
FORESKIN then still shows it, just not perfectly.

CHANGES
1.1  F.O.R.E.S.K.I.N. weapon icons for every weapon of your load order (--what to pick one kind).
1.0  S.A.C.K. item pictures.
