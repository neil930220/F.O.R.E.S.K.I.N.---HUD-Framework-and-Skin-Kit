#!/usr/bin/env python3
"""Build the two Nexus zips from the repo (never from the game's dev folders).

    python3 tools/package.py 1.0.1 [out folder]   ->  release/FORESKIN-1.0.1.zip, release/FORESKIN-EFT-<its version>.zip,
                                                   release/FORESKIN-TTW-Weapon-Icons-1.0.1.zip

FORESKIN-<v>.zip is a FOMOD installer (MO2 / Vortex ask one question):
  00 Core/   everything except the HUD file - always installed
  01 HUD/    menus/main/hud_main_menu.xml - only with "Full F.O.R.E.S.K.I.N."; "Circumcised" leaves it out, so the
             player's own HUD (the game's, VUI+'s, another HUD mod's) stays and FORESKIN runs in overlay mode:
             no skin, only the addons on top of that HUD. In the repo the file stays in core/ (dev mod = full).

The zip roots are the contents of core/, eft/, ttw/ and the addon folders (what MO2 installs as a mod).
The EFT, CRT and Outlaw skins (eft/, crt/, outlaw/) have versions of their own ([Skin] Version= in skin.ini) -> release/FORESKIN-<skin>-<version>.zip.
Addons (boner/, shaft/, sack/, bank/) -> release/FORESKIN-<addon folder name, _ as ->-<its own version>.zip,
e.g. FORESKIN-SHAFT-2.0.zip. The version is [Addon] Version= of its addon.ini (B.A.N.K.: [BANK] Version= of bank.ini).
O.V.U.M. is packed on its own: python3 tools/package.py ovum [out folder] -> FORESKIN-OVUM-<its version>.zip.
The old S.H.A.F.T. figure folders (shaft_operator/ ...) are not packed since S.H.A.F.T. 2.0 (six figures in shaft/).
"""
import os, re, subprocess, sys, zipfile, fnmatch

# files in a mod folder that stay out of its zip (paths relative to the folder): work pictures no widget uses any more
EXCLUDE = {
    # EFT skin: the posture figures' sheets are wider than the 2048 FlipSheet.gek takes (reading one costs half a second), so the
    # game draws the single pictures: 35 MB nobody reads (review 2026-12-23)
    'eft': ['textures/FORESKIN/Skins/EFT/shaft/figure/*/*_sheet.dds', 'config/FORESKIN/Sheets/FORESKIN/Skins/EFT/shaft/*'],
    'condom': ['textures/FORESKIN/Addons/CONDOM/limb_*_[0-9]*.dds', 'textures/FORESKIN/Addons/CONDOM/ordbox*.dds',
               'textures/FORESKIN/Addons/CONDOM/dither*.dds', 'textures/FORESKIN/Addons/CONDOM/frame_r_*.dds',
               'textures/FORESKIN/Addons/CONDOM/*_nt*.dds', 'textures/FORESKIN/Addons/CONDOM/hatch_[0-9].dds',
               'textures/FORESKIN/Addons/CONDOM/loadbox.dds', 'textures/FORESKIN/Addons/CONDOM/loadbox_glow.dds',
               'textures/FORESKIN/Addons/CONDOM/logo_condom.dds', 'textures/FORESKIN/Addons/CONDOM/crack_[0-9].dds',
               'textures/FORESKIN/Addons/CONDOM/scan_r.dds', 'sound/fx/CONDOM/boot.wav', 'sound/fx/CONDOM/shutdown.wav'],
    # B.O.N.E.R.: the Vault Boy figure ships since 1.0 (owner 2026-12-12)
    # S.A.C.K.: no premade item pictures since 1.1 (owner 2026-12-15) - S.P.E.R.M. draws them into its own folder
    # (config/FORESKIN/SPERM, textures/FORESKIN/SPERM); the repo keeps them for the tools only. sizes / cartridges.ini
    # are S.P.E.R.M.'s inputs (tools/sperm/build.py), never read in game
    'sack': ['config/FORESKIN/Addons/SACK/items.ini', 'textures/FORESKIN/Addons/SACK/Items/*',
             'config/FORESKIN/Addons/SACK/sizes.ini', 'config/FORESKIN/Addons/SACK/cartridges.ini'],
    # B.A.N.K.: only the active style ships (Frame.xml + style.ini = style A, EFT Classic); the per-style copies
    # Frame_<X>.xml / Style_<X>.ini are gen_frame.py's (style C on hold, owner 2026-12-15)
    'bank': ['menus/prefabs/BANK/Frame_*.xml', 'Config/FORESKIN/Addons/BANK/Style_*.ini'],
    # O.V.U.M. (own zip: python3 tools/package.py ovum): pictures no script and no OVUM.dll names any more (checked 2027-01-01
    # against the names built at run time too: karma_<n>, fx_gear_/fx_perk_<n>, level\<n>, figure\<name>\limb_/hurt_), and
    # Bald's Skeleton figure (kept out until he decides; git-excluded, but it is in the working folder)
    'ovum': ['textures/FORESKIN/Addons/OVUM/figure/Skeleton/*'] + ['textures/FORESKIN/Addons/OVUM/%s.dds' % n for n in (
        'badge_exp', 'bank/ctx_amt', 'bank/ctx_more', 'blade_cellL_white', 'blade_cell_white', 'blade_lead', 'blade_lead_on',
        'blade_lead_white', 'blade_tab', 'blade_tab_on', 'blade_tab_white', 'ch_again', 'emb_level', 'gear_cat_aid',
        'gear_cat_all', 'gear_cat_ammo', 'gear_cat_apparel', 'gear_cat_misc', 'gear_cat_weapon', 'gear_figure',
        'gear_filter', 'gear_filter_on', 'gear_filter_rail', 'gear_grid', 'gear_ico_all', 'gear_ico_ammo', 'gear_ico_caps', 'gear_ico_tools',
        'gear_items', 'gear_long_slot', 'gear_slot', 'gear_stock', 'grad_b', 'grad_tr', 'health_pulse', 'mp_graticule',
        'nav_orbit', 'pane_light', 'sk_atlas', 'sk_ticks')],
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def pack(src, out):
    skip = EXCLUDE.get(os.path.basename(os.path.normpath(src)), [])
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, dirs, files in os.walk(src):
            dirs.sort()
            rel = os.path.relpath(d, src)
            # (a folder with nothing in it is left out: the sandbox cannot delete emptied folders)
            kept = lambda dd: any(not any(fnmatch.fnmatch(os.path.relpath(os.path.join(r, f), src).replace(os.sep, '/'), pat)
                                          for pat in skip) for r, _, fs in os.walk(dd) for f in fs)
            if rel != '.' and kept(d):
                z.write(d, rel + '/')
            for f in sorted(files):
                p = os.path.join(d, f)
                rp = os.path.relpath(p, src).replace(os.sep, '/')
                if any(fnmatch.fnmatch(rp, pat) for pat in skip):
                    continue
                z.write(p, rp)
    print(out, os.path.getsize(out), 'bytes')

def pack_plain(src, out):
    """pack() with fixed entry attributes: folders drwxr-xr-x, files -rw-r--r--, so that a plain unzip on Linux makes
    folders it can enter (J.E.R.K. 1.0.0 / FORESKIN 1.4.5: entries without a type and 0600, folders unreadable). Every
    folder gets its own entry, sorted, the same letter case as the repo (config/, textures/, sound/, NVSE/plugins)."""
    import time
    skip = EXCLUDE.get(os.path.basename(os.path.normpath(src)), [])
    when = time.localtime()[:6]
    files = []
    for d, dirs, fs in os.walk(src):
        dirs.sort()
        for f in sorted(fs):
            rp = os.path.relpath(os.path.join(d, f), src).replace(os.sep, '/')
            if not any(fnmatch.fnmatch(rp, pat) for pat in skip):
                files.append(rp)
    folders = sorted({'/'.join(rp.split('/')[:i]) + '/' for rp in files for i in range(1, rp.count('/') + 1)})
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(folders + files):
            zi = zipfile.ZipInfo(name, when)
            zi.create_system = 3
            if name.endswith('/'):
                zi.external_attr = (0o40755 << 16) | 0x10
                z.writestr(zi, b'')
            else:
                zi.external_attr = 0o100644 << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                with open(os.path.join(src, name), 'rb') as fh:
                    z.writestr(zi, fh.read())
    print(out, os.path.getsize(out), 'bytes,', len(files), 'files,', len(folders), 'folders')

HUD = 'menus/main/hud_main_menu.xml'
FOMOD_INFO = """<?xml version="1.0" encoding="UTF-8"?>
<fomod>
  <Name>F.O.R.E.S.K.I.N.</Name>
  <Author>ImBald</Author>
  <Version>%s</Version>
  <Description>Fallout Overlay Rendering Engine &amp; Skin Kit, INI-Native</Description>
</fomod>
"""
FOMOD_CONFIG = """<?xml version="1.0" encoding="UTF-8"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://qconsulting.ca/fo3/ModConfig5.0.xsd">
  <moduleName>F.O.R.E.S.K.I.N.</moduleName>
  <requiredInstallFiles>
    <folder source="00 Core" destination="" priority="0"/>
  </requiredInstallFiles>
  <installSteps order="Explicit">
    <installStep name="HUD">
      <optionalFileGroups order="Explicit">
        <group name="How do you wear it?" type="SelectExactlyOne">
          <plugins order="Explicit">
            <plugin name="Full F.O.R.E.S.K.I.N.">
              <description>FORESKIN draws the whole HUD: pick a skin (Vanilla comes with it, others are their own downloads) and move everything in the editor. Replaces menus\\main\\hud_main_menu.xml - load it after other mods that ship that file.</description>
              <files>
                <folder source="01 HUD" destination="" priority="0"/>
              </files>
              <typeDescriptor>
                <type name="Recommended"/>
              </typeDescriptor>
            </plugin>
            <plugin name="Circumcised (addons only - keep your HUD)">
              <description>Without the HUD file. Your current HUD stays as it is (the game's, Vanilla UI Plus's or another HUD mod's) and FORESKIN only puts the addons you install on top of it, for example S.H.A.F.T. No skins. Needs UIO. No conflict with any HUD mod, no load order to think about.</description>
              <conditionFlags>
                <flag name="circumcised">On</flag>
              </conditionFlags>
              <typeDescriptor>
                <type name="Optional"/>
              </typeDescriptor>
            </plugin>
          </plugins>
        </group>
      </optionalFileGroups>
    </installStep>
  </installSteps>
</config>
"""

def pack_fomod(src, out, version):
    """core/ as a FOMOD: the HUD file in its own folder, the rest always installed."""
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('fomod/info.xml', (FOMOD_INFO % version).replace('\n', '\r\n'))
        z.writestr('fomod/ModuleConfig.xml', FOMOD_CONFIG.replace('\n', '\r\n'))
        n = 0
        for d, dirs, files in os.walk(src):
            dirs.sort()
            for f in sorted(files):
                p = os.path.join(d, f)
                rel = os.path.relpath(p, src).replace(os.sep, '/')
                if rel.lower() == HUD:
                    z.write(p, '01 HUD/' + rel); n += 1
                else:
                    z.write(p, '00 Core/' + rel)
        if n != 1:
            sys.exit('pack_fomod: %s not found in %s' % (HUD, src))
    print(out, os.path.getsize(out), 'bytes (FOMOD)')

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
if sys.argv[1] == 'ovum':
    # O.V.U.M. alone, its own page: release/FORESKIN-OVUM-<[Addon] Version= of its addon.ini>.zip
    REL = sys.argv[2] if len(sys.argv) == 3 else os.path.join(ROOT, 'release')
    os.makedirs(REL, exist_ok=True)
    sv = '?'
    for line in open(os.path.join(ROOT, 'ovum', 'config', 'FORESKIN', 'Addons', 'OVUM', 'addon.ini'), encoding='latin-1'):
        if line.startswith('Version='):
            sv = line.split('=', 1)[1].strip()
    pack_plain(os.path.join(ROOT, 'ovum'), os.path.join(REL, 'FORESKIN-OVUM-%s.zip' % sv))
    sys.exit(0)
v = sys.argv[1]

def ini_version(path):
    for line in open(path, encoding='latin-1'):
        if line.startswith('Version='):
            return line.split('=', 1)[1].strip()
    return '?'

# the versions inside have to be the one on the zip (review 2026-12-23: package.py 1.4.3 made an EFT 1.4.3 with 1.4.2 inside)
said = {'editor/src/main.cpp HSF_EDITOR_VERSION': re.search(r'HSF_EDITOR_VERSION\s+"([^"]+)"', open(os.path.join(ROOT, 'editor/src/main.cpp'), encoding='utf-8').read()).group(1),
        'core/FORESKIN_README.txt line 1': open(os.path.join(ROOT, 'core/FORESKIN_README.txt'), encoding='utf-8').readline().split()[-1]}
wrong = ['%s says %s' % x for x in said.items() if x[1] != v]
if wrong:
    sys.exit('package.py %s, but %s' % (v, ', '.join(wrong)))
# no zip with a script the lint complains about
if subprocess.call([sys.executable, os.path.join(ROOT, 'tools', 'lint', 'gek_lint.py')]):
    sys.exit('the lint found something: no zips made')
REL = sys.argv[2] if len(sys.argv) == 3 else os.path.join(ROOT, 'release')
os.makedirs(REL, exist_ok=True)
pack_fomod(os.path.join(ROOT, 'core'), os.path.join(REL, 'FORESKIN-%s.zip' % v), v)
# the EFT skin has its own version, like the other skins
pack(os.path.join(ROOT, 'eft'), os.path.join(REL, 'FORESKIN-EFT-%s.zip' % ini_version(os.path.join(ROOT, 'eft/config/FORESKIN/Skins/EFT/skin.ini'))))
if os.path.isdir(os.path.join(ROOT, 'ttw')): pack(os.path.join(ROOT, 'ttw'), os.path.join(REL, 'FORESKIN-TTW-Weapon-Icons-%s.zip' % v))
# a skin with its own version ([Skin] Version= in its skin.ini)
for mod, skin in (('crt', 'CRT'), ('outlaw', 'Outlaw')):
    if not os.path.isdir(os.path.join(ROOT, mod)):
        continue
    sv = ini_version(os.path.join(ROOT, mod, 'config', 'FORESKIN', 'Skins', skin, 'skin.ini'))
    pack(os.path.join(ROOT, mod), os.path.join(REL, 'FORESKIN-%s-%s.zip' % (skin, sv)))
# an addon has its own page and its own version ([Addon] Version= in its addon.ini)
for mod in ('boner', 'shaft', 'sack', 'bank'):
    base = os.path.join(ROOT, mod, 'config', 'FORESKIN', 'Addons')
    if not os.path.isdir(base):
        base = os.path.join(ROOT, mod, 'Config', 'FORESKIN', 'Addons')
    if not os.path.isdir(base):
        continue
    for name in sorted(os.listdir(base)):
        ini = os.path.join(base, name, 'addon.ini')
        if not os.path.isfile(ini):
            ini = os.path.join(base, name, name.lower() + '.ini')
        if not os.path.isfile(ini):
            continue
        sv = '?'
        for line in open(ini):
            if line.startswith('Version='):
                sv = line.split('=', 1)[1].strip()
        pack(os.path.join(ROOT, mod), os.path.join(REL, 'FORESKIN-%s-%s.zip' % (name.replace('_', '-'), sv)))
