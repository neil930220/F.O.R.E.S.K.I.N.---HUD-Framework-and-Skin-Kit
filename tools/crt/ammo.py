"""Writes the skin's ammo.ini: which row of cartridges stands for which ammo.

    python ammo.py <mod folder>        -> config/FORESKIN/Skins/CRT/ammo.ini
    python ammo.py <mod folder> --test    the same names through S.A.C.K.'s own table (tools/item_icons/cartridge.py)

[Ids] the game's own ammo by EditorID (list: S.A.C.K.'s items.ini, calibre and load: cartridge.py), [Names] words for everything a
mod adds, first line that fits wins, [Loads] the kind of load. The script behind it is FORESKIN_CRT/Ammo.gek."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', 'item_icons'))
sys.path.insert(0, os.path.join(HERE, '..', 'weapon_icons'))
import cartridge

SPECIAL = [
    ('flamer|fuel|napalm', 'fuel'), ('electron charge|electroncharge|charge pack', 'cells_ecp'), ('microfusion|micro fusion|microbreeder|micro breeder|fusion c', 'cells_mf'),
    ('alien', 'cells_alien'), ('energy cell|energycell|power cell|powercell|battery|capacitor|plasma cart', 'cells_ec'), ('mini nuke|mini-nuke|mininuke|fatman|fat man|tiny tot', 'mininuke'),
    ('missile', 'missile'), ('rocket|rpg|warhead', 'rocket'), ('spike', 'spike'), ('nail', 'nail'), ('dart|syringe|spit', 'dart'), ('flare', 'flare'), ('arrow|crossbow', 'bolt'),
    ('camera|film', 'film'), ('ammobb| bb|pellet', 'bb'),
]
# words -> row. The order matters: the longer number first (.45-70 before .45, 25mm before 5mm)
NAMES = SPECIAL + [
    ('7.62x25|762x25|tokarev', '762x25'), ('9x25', '9x25'), ('9x18|makarov', '9x18'), ('20x102|20mm|20 mm', '20x102'), ('25mm|25 mm', '25mm'), ('40mm|40 mm', '40mm'), ('410ga|410 ga|.410|410 bore|410bore', '410ga'),
    ('12.7x42|127x42', '127x42'), ('12.7x55|127x55', '127x55'), ('12.7x99|127x99|12.7x108|127x108|50bmg|50 bmg|50mg|50 mg|50cal|50 cal', '50mg'), ('12.7|127mm', '127mm'),
    ('7.62x39|762x39', '762x39'), ('7.62x54|762x54|762r', '762x54r'), ('7.62x51|762x51|7.62mm|7.62 mm|ammo762', '308'), ('7.65|ammo765', '32acp'),
    ('5.45|545x39', '545x39'), ('5.56|556mm|ammo556|.223|ammo223', '556'), ('5.7x28|57x28', '57x28'), ('4.6x30|46x30', '46x30'), ('grendel|grendal|6.5|65x', '65grendel'), ('6.8|68spc', '68spc'),
    ('7.5x55|75x55', '75x55'), ('7.92|8x57|8mm', '8x57'), ('9x39', '9x39'), ('9x19', '9mm'), ('14mm|14 mm', '14mm'),
    ('300win|300 win|.300 mag', '300win'), ('.300|300blk|300 blk|blackout', '300blk'), ('30-06|3006', '3006'), ('30-30|3030', '3030'), ('30 carb|30carb', '30carbine'),
    ('.303|303brit|ammo303', '303brit'), ('.308|ammo308', '308'), ('.338|ammo338', '338lapua'), ('.357|ammo357', '357'), ('.375|ammo375|375hh', '375hh'), ('.380|ammo380', '380acp'),
    ('.38|ammo38', '38spl'), ('.32 s|32sw', '32sw'), ('.32|ammo32', '32acp'), ('22-250|22250', '22250'), ('.22|22lr|22 lr', '22lr'), ('40-70|4070', '4070'), ('.408|ammo408', '408chey'),
    ('.40|40sw|40 s&w', '40sw'), ('.416|ammo416', '416barrett'), ('.444|ammo444', '444marlin'), ('.44 sp|44spec|44 spec', '44spl'), ('.44|ammo44', '44mag'), ('45-70|4570', '4570'),
    ('.454|ammo454', '454casull'), ('.455|ammo455', '455webley'), ('.458|ammo458', '458socom'), ('.460|ammo460', '460rowland'), ('.45 colt|45lc|.45 lc|45colt|long colt|longcolt', '45lc'),
    ('.45|ammo45|45 auto|45acp', '45auto'), ('50-70|5070', '5070'), ('.50 ae|50ae|action express|.50 action', '50ae'), ('.500|500sw|500 s', '500sw'), ('.50|ammo50', '50mg'),
    ('10mm|10 mm', '10mm'), ('9mm|9 mm', '9mm'), ('5mm|5 mm', '5mm'), ('12 ga|12ga|12-ga|10 ga|10ga|shotgun shell|shotshell', '12ga'), ('20 ga|20ga|20-ga|28 ga|28ga', '20ga'), ('grenade', '40mm'),
]
LOADS = [
    ('armor pierc|armour pierc|armorpierc|(ap| ap |, ap| ap)|ap+', 'ap'), ('hollow point|hollowpoint|jhp|jhc|(hp| hp ', 'hp'), ('soft point|softpoint|jsp|jfp|jfn|swc|hcfn|lead', 'sp'),
    ('surplus|bulk', 'surplus'), ('incendiary|(inc', 'incendiary'), ('explosive', 'explosive'), ('dragon', 'dragon'), ('flechette', 'flechette'), ('pulse', 'pulse'), ('plasma', 'plasma'),
    ('slug', 'slug'), ('coin', 'coin'), ('bean', 'bean'), ('magnum|40buck|30buck', 'magnum'),
]
# the kind of load as the small word beside the digits: the pictures ammo/load_<n>.dds, 0 = nothing
TAGS = ['', 'AP', 'HP', 'SP', 'SURPLUS', 'BULK', 'INC', 'HE', 'DRAGON', 'FLECH', 'PULSE', 'PLASMA', 'SLUG', 'COIN', 'BEAN', 'MAGNUM', 'MATCH', 'OVER', 'MAX', 'JUNK', 'HAND', 'HOME',
        'SUB', 'TRACER', 'HV', '+P', 'SWC', 'OPT', 'BUCK', 'SUPER', 'PLINK', 'FMJ']                   # (a flip-book has 32 frames at most)
TAGMAP = [
    ('armor pierc|armour pierc|armorpierc|(ap| ap |, ap|ap+|sabot', 'AP'), ('hollow point|hollowpoint|jhp|jhc|(hp| hp ', 'HP'), ('swc|wadcutter', 'SWC'),
    ('soft point|softpoint|jsp|jfp|jfn|hcfn|cowboy|(sp)', 'SP'), ('surplus', 'SURPLUS'), ('bulk', 'BULK'), ('over charge|overcharge|over-charge', 'OVER'), ('max charge|maxcharge|max-charge', 'MAX'),
    ('optimi', 'OPT'), ('incendiary|(inc|, inc', 'INC'), ('tracer', 'TRACER'), ('explosive|(he)|, he |rockethe ', 'HE'), ('dragon', 'DRAGON'), ('flechette', 'FLECH'), ('pulse', 'PULSE'),
    ('grenade plasma|grenadeplasma|(plasma|, plasma', 'PLASMA'), ('slug', 'SLUG'), ('coin', 'COIN'), ('bean', 'BEAN'), ('gamagnum|ga magnum|(magnum|, magnum|buck mag', 'MAGNUM'), ('match', 'MATCH'),
    ('junk', 'JUNK'), ('homemade|home made|home-made', 'HOME'), ('hand load|handload|hand-load', 'HAND'), ('subsonic|sub-sonic', 'SUB'), ('high velocity|highvelocity|(hv|, hv', 'HV'),
    ('+p|ammo9mmp ', '+P'), ('buck', 'BUCK'), ('super', 'SUPER'), ('plinking', 'PLINK'), ('fmj|full metal', 'FMJ'),
]
IDS = {'ammocompanion': None, 'ammomesmetronpowercell': 'cells_ec', 'ammolakelurk': None, 'ammomirelurkking': None, 'ammonvdlc04eyebotheal': None, 'ammoantspit': None, 'ammocentaurspit': None}


def rows(mod):
    d = os.path.join(mod, 'textures', 'FORESKIN', 'Skins', 'CRT', 'ammo', 'row')
    return {f[:-6] for f in os.listdir(d) if f.endswith('_a.dds')}


def by_name(text, have):
    """what Ammo.gek does with a name"""
    t = ' ' + text.lower() + ' '
    for pat, row in NAMES:
        if any(p in t for p in pat.split('|')):
            break
    else:
        return None
    for pat, load in LOADS:
        if any(p in t for p in pat.split('|')) and row + '-' + load in have:
            return row + '-' + load
    return row


def tag(edid, name):
    """what Label.gek does: the number of the word"""
    t = (' ' + name + ' ' + edid + ' ').lower()
    for pat, w in TAGMAP:
        if any(p in t for p in pat.split('|')):
            return TAGS.index(w)
    return 0


def label(name):
    """what Label.gek writes on the paper"""
    s = name.upper()
    for c in '(,':
        i = s.find(c)
        if i > 1:
            s = s[:i]
    if len(s) > 16:
        i = s.rfind(' ', 4, 17)
        s = s[:i if i >= 4 else 16]
    return s.rstrip(' ')


def ids(have):
    """EditorID -> row for the game's own ammo"""
    out = []
    for ln in open(os.path.join(REPO, 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'items.ini'), encoding='latin-1'):
        m = re.match(r'(Ammo\w+)=', ln)
        if not m:
            continue
        e = m.group(1)
        if e.lower() in IDS:
            row = IDS[e.lower()]
        else:
            c = cartridge.calibre(dict(type='AMMO', edid=e, name=''))
            if c:
                row = c[0] + ('-' + c[1] if c[1] and c[0] + '-' + c[1] in have else '')
            else:
                row = by_name(e, have)
        if row:
            out.append((e, row))
    return out


HEAD = """; Skin CRT: which row of cartridges stands in the window for which ammo.
; The rows: textures\\FORESKIN\\Skins\\CRT\\ammo\\row\\<row>_a.dds (15 rounds, 26 pixels each, for magazines up to 15) and <row>_b.dds
; (30 rounds, 13 pixels each), both 392 x 72. Also: cells_ec cells_mf cells_ecp cells_alien (power cells) and fuel (a glass tube).
; An own picture: put it there under a new name and name it here. Read again at every change of ammo - no restart needed.
"""


def write(mod):
    have = rows(mod)
    p = os.path.join(mod, 'config', 'FORESKIN', 'Skins', 'CRT', 'ammo.ini')
    L = [HEAD, '; 1. By EditorID (the game\'s own ammo).', '[Ids]']
    L += ['%s=%s' % x for x in ids(have)]
    L += ['', '; 2. Everything else by words in its name or EditorID: word|word>row, small letters. The first line that fits wins.', '[Names]']
    L += ['%02d=%s>%s' % (i + 1, a, b) for i, (a, b) in enumerate(NAMES)]
    L += ['', '; 3. The load, for ammo found by its name: the first one that has a picture (<row>-<load>).', '[Loads]']
    L += ['%02d=%s>%s' % (i + 1, a, b) for i, (a, b) in enumerate(LOADS)]
    L += ['', '; 4. The small word beside the digits, for all ammo: word|word>number of the picture ammo\\load_<number>.dds. The first line that fits wins.',
          ';    ' + ' '.join('%d %s' % x for x in enumerate(TAGS) if x[1]),
          ';    None of them: what stands in brackets behind the name, when it has 7 letters or less.', '[Tags]']
    L += ['%02d=%s>%d' % (i + 1, a, TAGS.index(b)) for i, (a, b) in enumerate(TAGMAP)]
    with open(p, 'w', newline='\r\n', encoding='cp1252') as f:
        f.write('\n'.join(L) + '\n')
    for _, r in ids(have) + NAMES:
        assert r in have or r == 'fuel' or r.startswith('cells_'), r
    print('ammo.ini: %d ids, %d names, %d loads, %d tags' % (len(ids(have)), len(NAMES), len(LOADS), len(TAGMAP)))


TEST = """5.45x39mm (7N10, AP);5.7x28mm (FMJ);7.62x54R (FMJ);.338 Lapua Magnum;.40 S&W (JFP);.500 S&W Magnum;.30-30 (FN);.50-70 Gov't;10mm Auto;10mm Round, Hollow Point;9mm Round, +P
12 Gauge Shotgun Shell;12 Ga. (4/0 buck magnum);20 ga. Shell, Slug;5mm Round, Armor Piercing;5mm (JHP);.45-70 Gov't, SWC;12.7mm Round, Hollow Point;.50 MG, Incendiary;.50 Action Express;4.6x30mm
9x18mm Makarov;7.62x25mm Tokarev;7.62x51mm NATO (AP);6.5mm Grendel;6.8mm SPC;7.5x55mm Swiss;8x57mm Mauser;.22 LR Round;.22-250 Remington;.223 Remington;.300 AAC Blackout;.300 Win Mag;.303 British
.308 Winchester (JSP);.32 ACP;.32 S&W;.32 Caliber Round;.357 Magnum Round;.375 H&H Magnum;.38 Special Round;.380 ACP;.40-70 Sharps;.408 CheyTac;.410 Bore;.416 Barrett;.44 Magnum, SWC;.44 Special
.444 Marlin;.45 ACP (FMJ);.45 Auto, Super;.45 Colt;.454 Casull;.455 Webley;.458 SOCOM;.460 Rowland;14mm (AP);20x102mm;12.7x42mm;12.7x55mm;9x25mm Dillon;9x39mm (SP-6);25mm Grenade, Plasma
40mm Grenade, Incendiary;5.56mm Round;5.56mm, Surplus;5.56x45mm (AP);.30-06 Springfield;.30 Carbine"""


def test(mod):
    have = rows(mod)
    bad = 0
    for n in re.split('[;\n]', TEST):
        c = cartridge.calibre(dict(type='AMMO', edid='', name=n))
        if c and c[0].startswith('g_'):
            continue                                       # (a calibre it only guesses the size of)
        want = c and c[0] + ('-' + c[1] if c[1] and c[0] + '-' + c[1] in have else '')
        got = by_name(n, have)
        if want != got:
            bad += 1
            print('%-32s cartridge.py %-16s here %s' % (n, want, got))
    print('%d names differ' % bad)


if __name__ == '__main__':
    write(sys.argv[1])
    if '--test' in sys.argv:
        test(sys.argv[1])
