J.E.R.K. 1.0.0 - the hand-charged flashlight, by ImBald
=====================================================================================================

Light: On
J.E.R.K.: Off

If that is what you want, there is a switch for it (below). Otherwise: your Pip-Boy light runs on a battery now, and you
charge it by hand.

HOW IT WORKS
------------
- The light drains the battery while it is on. As it runs low the light reaches less far, gets darker, flickers and in the
  end goes out. Charge it and it comes back.
- Hold U to charge: your weapon goes away, the generator is in the right hand and the battery in the left one, with a
  cable between them. Let go and you read the meter, put it away and get your weapon back. Tap U to only read the meter.
- Two devices: Kinetic (shake it) and Squeeze (squeeze it).
- The Squeeze is a small hand dynamo: a rack on the lever turns a pinion, a ratchet and two pairs of brass gears drive the
  magnet wheel between two coils, about 11 turns for a full squeeze. It runs on a little after you let go.
- An attack, a menu, a hit, getting into a chair and the like stop the charging at once.
- In third person, in power armor, in water or on a chair it charges without anything in the hands.

J.E.R.K.: On / J.E.R.K.: Off
----------------------------
The switch for the whole mod: in the Mod Configuration Menu, or Enabled=1 / Enabled=0 under [Main] in JERK.ini.
J.E.R.K.: Off - the flashlight is the one of the plain game: full brightness, no battery, the key does nothing. The values of
VegasShaders are put back, and a weapon that was away for charging comes out again. The charge is kept.
J.E.R.K.: On - goes on from that charge.

SETTINGS
--------
- In the game: Esc - Mod Configuration - J.E.R.K. Changes work at once and are written to JERK.ini. This page needs MCM
  Extender 1.6.3 or newer (and with it The Mod Configuration Menu). There is no esp.
- Without it: Data\Config\JERK\JERK.ini, read when a save is loaded. Every setting is explained in there, also those that are
  not on the page (the stages of the light, the flicker).

REQUIREMENTS
------------
- xNVSE 6.4.9 or newer, JIP LN NVSE 57.30, JohnnyGuitar NVSE 5.28 or newer
- kNVSE, for the hands. Without it the key still charges the light, but nothing is in your hands.
- the base game is enough: no DLC, no TTW and no F.O.R.E.S.K.I.N. needed
- optional: VegasShaders or New Vegas Reloaded with its flashlight on. Without it the light flickers and goes out, but does
  not get weaker before that.
- optional: MCM Extender, for the settings page

ADDING, UPDATING, REMOVING
--------------------------
- Install it with your mod manager, at any time, also into a running save. A save that has never seen it starts with a full
  battery (StartCharge in JERK.ini).
- Removing: set J.E.R.K.: Off, go back into the game for a moment, save, uninstall. Four small numbers stay in the save (JIP
  LN variables whose names begin with _JERK); nothing reads them without the mod.

SOMETHING WRONG?
----------------
Set Debug=1 under [Debug] in JERK.ini and load a save. Data\Config\JERK\JERK.log (Mod Organizer: overwrite\config\JERK\)
then says the version, whether it is J.E.R.K.: On or J.E.R.K.: Off, what it found of the shaders, and which device is used.
