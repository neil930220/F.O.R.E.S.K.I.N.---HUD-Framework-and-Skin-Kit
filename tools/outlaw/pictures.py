"""Preview pictures of the skin: FORESKIN's own scripts and the skin's build it in the simulator (tools/hudsim), the desert of
tools/crt/backdrop.py is behind it. Not screenshots of the game, and the map on them is standin.py's made-up one (the game's own cannot
be in this repository).

    python pictures.py <repo> <stand-in map folder> <folder with day.png, night.png> <out dir> [day night sheet_a sheet_b]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import scenes as sc
from scenes import P, T, cards, effects, look, place, quest, stage, weapon

sys.path.append(os.path.join(HERE, '..', 'crt'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from preview import SX, SY, ZOOM, view

FONTS = os.environ.get('OUTLAW_FONTS', '/tmp/rdr/fonts/ttf')
BOARD = (86, 80, 68)
FLAT = np.full((SY, SX, 3), BOARD, np.uint8)
CORNER, MAP, PANEL, BANNER, KEYS, EYE = (40, 1010, 650, 1390), (40, 40, 390, 380), (1880, 40, 2560, 340), (860, 200, 1700, 440), (1980, 1160, 2560, 1390), (1180, 1200, 1380, 1400)


def backdrop(path):
    """the render at the screen's size (some more all round, to look about), with a little grain"""
    im = Image.open(path).convert('RGB')
    h = round(SY * ZOOM)
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    a = np.asarray(im).astype(np.int16)
    g = np.random.default_rng(1).integers(-5, 6, (h // 2 + 1, im.width // 2 + 1), dtype=np.int16).repeat(2, 0).repeat(2, 1)[:h, :im.width]
    return (a + g[..., None]).clip(0, 255).astype(np.uint8)


class Sheet:
    def __init__(self, h):
        self.im, self.y, self.x, self.h = Image.new('RGB', (SX, h), BOARD), 10, 40, 0

    def text(self, x, y, s, size, col, font, anchor='ls'):
        ImageDraw.Draw(self.im).text((x, y), s, font=ImageFont.truetype(os.path.join(FONTS, font), size), fill=col, anchor=anchor)

    def head(self, s, sub=''):
        self.row()
        self.y += 14
        self.text(40, self.y + 38, s.upper(), 38, (244, 240, 230), 'rokkitt-latin-800-normal.ttf')
        self.text(SX - 40, self.y + 36, sub, 25, (226, 196, 138), 'ysabeau-latin-600-italic.ttf', 'rs')
        ImageDraw.Draw(self.im).line((40, self.y + 50, SX - 40, self.y + 50), fill=(150, 142, 124), width=2)
        self.y += 62

    def row(self):
        self.y += self.h
        self.x, self.h = 40, 0

    def put(self, st, box, note='', gap=16, zoom=1.0):
        st.settle()
        s = st.s
        im = st.draw(FLAT).crop(box)
        if zoom != 1:
            im = im.resize((round(im.width * zoom), round(im.height * zoom)), Image.LANCZOS)
        if self.x + im.width > SX:
            self.row()
        self.im.paste(im, (self.x, self.y))
        if note:
            self.text(self.x + im.width / 2, self.y + im.height + 24, note, 24, (222, 214, 194), 'ysabeau-latin-600-normal.ttf', 'ms')
        self.x += im.width + gap
        self.h = max(self.h, im.height + (36 if note else 6))
        bad = s.errors + sorted(s.missing)
        if bad:
            print(note, bad)


def sheet_a(repo, stand):
    sh = Sheet(2600)
    new = lambda **u: stage(repo, stand, u)
    sh.head('Cores and weapon', 'heart: HP, its ring the six limbs   eye: AP, its ring the way to the next level   top: needs, rads or breath')
    q = new()
    weapon(q, 'WeapNV357Revolver', 3, 6, 6, 125)
    q.state(HPCur=170, APCur=66, XPRatio=.4, HcIsActive=1, HcWaterLeft=62, HcFoodLeft=84, HcSleepLeft=91)
    q.s.mates = [T('person', 0, 0, name='Boone', hp=.8, fatigue=.95)]
    sh.put(q, CORNER, 'hardcore, a companion')
    q = new()
    weapon(q, 'WeapLaserRifle', 5, 20, 24, 1240, .9)
    q.state(HPCur=130, XPRatio=.7, RadValue=430, RadRate=2.4, RadRecent=0, LimbLArm=0, LimbRLeg=.5, ArmorHasCnd=1, ArmorCndRatio=.4, LoadRatio=1.05, Blink=0,
            **effects((P + 'prompt_item.dds', 1, .3), (P + 'prompt_item.dds', 0, .8)))
    sh.put(q, CORNER, 'rads, an arm gone, worn armour, too much to carry')
    q = new()
    weapon(q, 'WeapNVMachete', 1, 0, 0, 0, .55)
    q.s.mates = [T('person', 0, 0, name='Rex', creature=0, hp=.22, fatigue=.5)]
    q.state(HPCur=99, BreathIsActive=1, BreathRatio=.35, BreathSec=7)
    sh.put(q, CORNER, 'under water, Rex is badly off')
    q = new(Numbers='1', MateName='1', Money='Caps')
    weapon(q, 'WeapNVServiceRifle', 5, 3, 20, 164, .2, 'AP')
    q.s.mates = [T('person', 0, 0, name='ED-E', creature=6)]
    q.settle()
    q.s.caps = 250
    q.state(HPCur=44, APCur=31, HcIsActive=1, HcWaterLeft=62, HcFoodLeft=15, HcSleepLeft=80, XPIsActive=1)
    q.stock(XPGain='50')
    sh.put(q, CORNER, 'numbers on, caps instead of $')
    sh.head('The round map', 'the picture of the world map, live, with quest target, people your Perception notices, doors and places you know')
    for u, k, inside, note in (({}, {}, 0, 'outside (stand-in picture)'), ({}, dict(StInCombat=1), 0, 'in a fight'), (dict(MapTurn='Turning', MapZoom='17'), dict(PlayerHeading=70), 0, 'turns with you, zoom 17'), (dict(MapShow='Radar'), {}, 0, 'radar, and in buildings')):
        q = new(**u)
        q.s.things, q.s.quest = sc.around(), 1
        if k.get('StInCombat'):
            for t in q.s.things:
                t.hostile = int(t.who == 'person')
        q.state(**k)
        sh.put(q, MAP, note)
    q = new()
    q.state(**cards(('Saving', '', 1, 1), ('Followers of the Apocalypse: Liked', 'Reputation', 6, 7), ("Lucky's Exceptionally Long Named Hunting Revolver x2", 'Added', 3, 3, P + 'prompt_item.dds'), ('Left arm crippled', '', 2, 2)))
    sh.put(q, (50, 436, 740, 820), 'messages')
    sh.head('Time and place', 'names outside are written, buildings and names like Vault 22 are printed')
    for n, a, k, u in (('Goodsprings', 'Mojave Wasteland', {}, {}), ('The Prospector Saloon', '', dict(StInCombat=1), {}), ('HELIOS One', 'Mojave Wasteland', dict(ClkHour=16), dict(Clock='24h'))):
        q = new(**u)
        q.state(ClkDate='19 OCT 2281', **place(n, a))
        q.state(**k)
        sh.put(q, PANEL, gap=150)
    sh.head('Quest')
    q = new()
    q.state(**quest('Back in the Saddle', 'Follow Sunny Smiles to the campfire south of the water tower and wait until she is ready', 'Clear the geckos from the well', ('Talk to Sunny in the saloon', 1)))
    sh.put(q, (1880, 390, 2560, 640), gap=30)
    for kind, a, b in ((1, 'Quest completed', 'GHOST TOWN GUNFIGHT'), (2, 'Quest failed', 'COME FLY WITH ME')):
        q = new()
        q.state(NtfBOn=1, NtfBAge=1, NtfBKind=kind, NtfBTitle=a, NtfBName=b, NtfBNameUp=b)
        sh.put(q, BANNER)
    sh.row()
    return sh.im.crop((0, 0, SX, sh.y + 20))


def sheet_b(repo, stand):
    sh = Sheet(2400)
    new = lambda **u: stage(repo, stand, u)
    sh.head('What you look at', 'key, action, name, and what there is to know')
    for k in (look('Take', 'Business Card', TgtIsItem=1, TgtValue=2, TgtWeight=.1, TgtCount=3), look('Unlock', 'Ammunition Box', TgtLocked=1, TgtLockLevel=50, TgtLockText='Average', TgtSteal=1), look('Open', 'Safe', key='Enter)', TgtLocked=1, TgtLockLevel=255),
              look('Talk', 'Doc Mitchell')):
        q = new()
        q.state(**k)
        sh.put(q, KEYS)
    q = new(PromptAt='Thing')
    q.state(**look('Open', 'Ammunition Box', TgtLocked=1, TgtLockLevel=50, TgtLockText='Average', TgtCanUnlock=1))
    sh.put(q, (1040, 680, 1520, 900), 'option: at the thing itself')
    for i, w in enumerate(('HIDDEN', 'DETECTED', 'CAUTION', 'DANGER')):
        q = new()
        q.state(StIsSneaking=1, SneakLevel=i, SneakMeter=i)
        q.stock(SneakText=w)
        sh.put(q, EYE)
    q = new()
    q.state(XPLevelUpActive=1)
    q.stock(XPLevelUp='Welcome to', XPLevel='12')
    sh.put(q, BANNER, 'a new level')
    sh.head('Nearly gone, gone')
    for hp in (30, 0):
        q = new()
        weapon(q, 'WeapNV357Revolver', 3, 1, 6, 12, .3)
        q.state(HPCur=hp, StInCombat=1, LimbHead=.3, LimbTorso=.2)
        sh.put(q, (0, 0, SX, SY), zoom=.478)
    sh.head('Colours', 'every colour is an option and changes at once')
    for t, g, h, a in (('244,240,230', '226,196,138', '176,26,24', '218,150,52'), ('255,196,92', '255,160,60', '200,84,20', '255,190,80'), ('150,255,170', '110,220,130', '60,170,80', '170,240,150'), ('226,240,255', '150,196,236', '196,40,60', '96,170,226')):
        q = new(TextColor=t, GoldColor=g, HpColor=h, ApColor=a)
        weapon(q, 'WeapHuntingRifle', 5, 4, 5, 36, .7)
        q.s.mates = [T('person', 0, 0, name='Boone', hp=.8, fatigue=.95)]
        q.state(HPCur=150, APCur=60, XPRatio=.5)
        sh.put(q, (40, 1090, 640, 1390))
    sh.row()
    return sh.im.crop((0, 0, SX, sh.y + 20))


if __name__ == '__main__':
    repo, stand, back, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    for n in sys.argv[5:] or ['day', 'night', 'sheet_a', 'sheet_b']:
        if n.startswith('sheet'):
            globals()[n](repo, stand).save(os.path.join(out, n + '.png'))
            continue
        st = stage(repo, stand)
        getattr(sc, n)(st)
        st.draw(view(backdrop(os.path.join(back, n + '.png')))).save(os.path.join(out, n + '.png'))
        print(n, st.s.errors + sorted(st.s.missing) or 'ok')
