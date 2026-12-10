B.O.N.E.R. - Biometric Overlay: Needs, Effects & Radiation, 0.1 (in development, not released)
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Needs F.O.R.E.S.K.I.N. 1.5.0 or newer (the limb hit / heal channels and the active-effect channels are new there).

A body health panel in the style of Escape From Tarkov:
- a figure whose six parts fill up with their condition, amber then red as they drop (or only red when crippled -
  the "Hurt parts" option), and blink when crippled.
- the part that is hit flashes white and jolts; a part that heals refills with a green pulse.
- the panel's frame flashes red and the panel shakes when you take a hit.
- a status ring of what is on you: chems with the time left, addiction, withdrawal, poison, Well Rested, Stimpak
  healing, hardcore stages ... (FORESKIN's Config\FORESKIN\Effects.ini says which picture each one gets).
- the hardcore needs (stage and game hours to the next stage), rad sickness, over-encumbered and AP lost.
- shown always, only while hurt, or only in combat (any hit shows it for a few seconds); hidden in power armour.
Options on the in-game editor's Options page (Shift + F11): Show, Figure, Colours, Hurt parts, Shake, Flash,
Green pulse, Frame, Plate, Ring, Ring slots, Needs row.

STATUS
------
Dev build. The figure pictures and the small icons are still placeholders (boner_placeholder/ in the source, never
shipped); textures\FORESKIN\Addons\BONER\ gets the real ones:
  figure\<EFT|VaultBoy|Anatomy>\limb_<head|torso|larm|rarm|lleg|rleg>.dds and limb_line.dds (one shared canvas)
  ico_rad / ico_water / ico_food / ico_sleep / ico_weight / ico_ap .dds
