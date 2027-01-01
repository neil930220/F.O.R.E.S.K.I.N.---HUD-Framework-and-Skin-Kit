O.V.U.M. - On-screen Vault-Tec User Menu, 1.0.0
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Your O.V.U.M. needs F.O.R.E.S.K.I.N. - nothing will happen without it.

A full screen menu in the style of Escape from Tarkov, in place of the Pip-Boy. The world does not pause.

KEYS
----
- Tap the Pip-Boy key: open / close. Esc closes too. Hold the Pip-Boy key: the light.
- Mouse: click, drag, right click for more actions, wheel to scroll.
- STOCK PIP-BOY (bottom right) opens the game's own Pip-Boy.

PAGES
-----
- OVERALL   your character in 3D, level, statistics; RECORDS and REPUTATION
- GEAR      worn gear, ammo, aid, the inventory grid, the selected item. Drag to equip or onto a QUICK USE field
            (key 2 is the game's ammo key and takes nothing). Right click: EQUIP / UNEQUIP, USE, LOAD (ammo), REPAIR, MODS,
            DROP, INSPECT
            A weapon with weapon mods has a small wrench mark in the bottom left of its cell, one dot per mod, and a "+"
            after its name.
- HEALTH    the body, Stimpak, Doctor's Bag, RadAway, Rad-X, needs, active effects
- SKILLS    skills, perks, S.P.E.C.I.A.L., and where the points come from
- MAP       world and local map, quest targets, fast travel
- TASKS     quests, objectives, TRACK
- DATA      notes and holotapes, challenges, radio

TREATING A LIMB
---------------
Click a limb on the body (or its row), then the treatment. Click the limb again to let it go.
- Hardcore: a Doctor's Bag mends the picked limb. Without Hardcore the game's bag mends all limbs, and the picked
  limb gets the Stimpak. This is the game's own rule.
- With Aid Addon: its own rules (an hour passes, not in combat). O.V.U.M. closes and answers its limb
  question for you.
- No limb picked: as usual.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.5 or newer and its requirements (xNVSE, JIP LN NVSE, JohnnyGuitar NVSE, UIO)
- ShowOff xNVSE
- Fallout: New Vegas 1.4.0.525 (Steam or GOG)
- Optional: S.P.E.R.M. (the free picture tool, see the S.A.C.K. page). Run it once on your load order. Without it
  items show their Pip-Boy pictures, one cell each.

INSTALL
-------
Install with your mod manager, start the game, load a save, press the Pip-Boy key.

SETTINGS
--------
In the game: F.O.R.E.S.K.I.N.'s editor (F11), Options.
In the file Data\Config\FORESKIN\Addons\OVUM\addon.ini, every line is explained there. The usual ones:
- Enabled=1         0 = the game's Pip-Boy as always
- HoldMs=500        how long to hold the key for the light
- SoundVolume=70    O.V.U.M.'s own sounds, 0 = off
- NarrowScreens=0   1 = also on 16:10 and 4:3 (the sides are cut)

GOOD TO KNOW
------------
- Mouse and keyboard only, no gamepad.
- Made for 16:9 and wider.
- O.V.U.M.'s own words are English; item, quest and perk names are in your game's language.
- A mod that takes the number keys takes them from QUICK USE too.

OTHER MODS
----------
- Pip-Boy mods can stay installed; you see them in the stock Pip-Boy.
- Stewie's Tweaks: its Pip-Boy hotkeys open O.V.U.M. on the matching page.
- S.A.C.K. and B.A.N.K. are not needed.

BUG REPORTS
-----------
Please add Data\Config\FORESKIN\FORESKIN.log (Mod Organizer: in the overwrite folder) and OVUM_dll.log from the
game folder.

CHANGES
-------
1.0.0 - First release.

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt). The interface sounds may be used inside mods, not passed on
as a sound pack of their own.

CREDITS
-------
Inspired by the character screens of Escape from Tarkov (Battlestate Games). Not affiliated; no assets from that game.
Made with AI tools: code with Claude, interface art with ChatGPT and Google Gemini, sounds with ElevenLabs.
