S.P.E.R.M. - Static Prop & Equipment Render Module
A tool for S.A.C.K. (the F.O.R.E.S.K.I.N. loot grid), by ImBald
=====================================================================================================

S.A.C.K. comes with pictures for every item of Fallout: New Vegas and its DLC. S.P.E.R.M. draws them for YOUR game:
every item of every mod you have (and TTW), from each item's own model and textures, as your game shows them - and
works out how many cells each item takes in the grid.

USE
---
1. Unpack this folder anywhere (inside your Mod Organizer 2 folder is easiest).
2. Double-click SPERM.bat. It finds Mod Organizer 2 (and your active profile) or the game by itself; if it finds
   more than one, it asks which.
3. Wait. A few thousand pictures take some minutes, using all cores but one. You can close it any time: run it
   again and it goes on where it stopped.
4. Mod Organizer 2: press F5, tick the new mod "S.A.C.K. Local Icons" and place it below S.A.C.K.
   Vortex / manual install: the files go straight into your Data folder.
Run it again after you add or change mods: it only draws what is new or changed.

Options (after SPERM.bat, e.g. SPERM.bat --mo2 "C:\Modding\MO2"):
  --mo2 FOLDER       the Mod Organizer 2 folder (where ModOrganizer.ini is)   --profile NAME   another profile
  --data FOLDER      the game's Data folder (Vortex, manual install)          --plugins FILE   another plugins.txt
  --out FOLDER       write somewhere else                                     --jobs N         how many processes
  --redo             draw everything again

WHAT IS IN HERE
---------------
- python\  the official embeddable Python 3.12 from python.org (python.exe as signed by the Python Software
  Foundation) with numpy and Pillow. Nothing is installed on your PC; delete the folder and it is gone.
- app\     the tool itself, plain Python - read it if you like.

The pictures are made from your mods' own files: they are for your own game. Do not upload them.

Problems: _sperm_failed.txt (in the output folder) lists the models that could not be drawn - those items show
their Pip-Boy icon in S.A.C.K.
