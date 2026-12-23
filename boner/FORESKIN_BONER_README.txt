B.O.N.E.R. - Biometric Overlay: Needs, Effects & Radiation, 1.0.1
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Needs F.O.R.E.S.K.I.N. 1.4.0 or newer (the limb hit / heal channels and the active-effect channels are new there).

A body health panel in the style of Escape From Tarkov:
- a figure whose six parts fill up with their condition, amber then red as they drop (or only red when crippled -
  the "Hurt parts" option), and blink when crippled.
- the part that is hit flashes white and jolts; a part that heals refills with a green pulse.
- the panel shakes when you take a hit.
- a column of what is on you, each with a bar that runs down with the time left: chems, addiction, withdrawal,
  poison, Well Rested, Stimpak healing, hardcore stages ...
  (FORESKIN's Config\FORESKIN\Effects.ini says which picture each one gets).
- optional tiles at the top of the column: water, food and sleep (hardcore) and rad sickness.
- shown always, only while hurt, or only in combat (any hit shows it for a few seconds); hidden in power armour.
Options on the in-game editor's Options page (Shift + F11): Show, Figure, Colours, Hurt parts, Shake on hits,
Flash, Green pulse, Active effects column, Effect slots, Water / food / sleep / rad tiles, Effect icons, Effect icon
frame, Figure size, Effect icon size.

FIGURES
-------
Three figures come with it: EFT, UMP45 and VaultBoy (Options page > Figure, restart after a change).
Your own figure: a folder textures\FORESKIN\Addons\BONER\figure\<Name>\ with limb_<head|torso|larm|rarm|lleg|rleg>.dds
and limb_line.dds (one shared canvas), plus config\FORESKIN\Addons\BONER\figure\<Name>\figure.ini ([FillBox] per part,
see the EFT one). The effect pictures are FORESKIN's (textures\FORESKIN\Effects, Config\FORESKIN\Effects.ini).

CHANGES
-------
1.0.1 (not released)
- Fixed: with the icon frame Tile the water tile was missing.
- Fixed: the torso, the left arm and the left leg of the figure were up to half a pixel out of place.
- With F.O.R.E.S.K.I.N. 1.4.3 withdrawal, hunger, thirst, sleep and radiation sickness show in the effect column.
