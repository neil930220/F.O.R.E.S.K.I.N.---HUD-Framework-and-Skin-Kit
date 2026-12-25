"""Preview pictures of the skin: FORESKIN's own scripts and the skin's build it in the simulator (tools/hudsim), backdrop.py's desert is behind
it. Not screenshots of the game.

    python preview.py <repo> <folder with bd_day.png, bd_night.png> <out dir> [day night ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'hudsim'))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageFilter

import sim
from shot import Stage

P = 'FORESKIN\\Prompt\\'
W = 'FORESKIN\\WeaponDetail\\Right\\'
SX, SY = 2560, 1440
ZOOM = 1.06


def effects(*rows):
    """name, time as text, kind, seconds left (None = has no time)"""
    d = dict(FxCount=len(rows))
    for i in range(6):
        n, t, k, left = rows[i] if i < len(rows) else ('-', ' ', 0, None)
        d.update({'Fx%dName' % i: n, 'Fx%dTime' % i: t, 'Fx%dKind' % i: k, 'Fx%dTimed' % i: int(left is not None), 'Fx%dLeft' % i: left or 0, 'Fx%dOn' % i: int(i < len(rows))})
    return d


def backdrop(path):
    """the half-size render at the screen's size, some of the camera's grain back in it"""
    im = Image.open(path).convert('RGB')
    w, h = round(im.width * 2 * ZOOM), round(im.height * 2 * ZOOM)
    im = im.resize((w, h), Image.BICUBIC).filter(ImageFilter.UnsharpMask(2.2, 70, 2))
    a = np.asarray(im).astype(np.int16)
    r = np.random.default_rng(1)
    g = np.asarray(Image.fromarray((r.normal(128, 17, (h // 2, w // 2))).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.int16) - 128
    g2 = r.integers(-4, 5, (h, w), dtype=np.int16)
    return (a + (g // 5 + g2)[..., None]).clip(0, 255).astype(np.uint8)


def view(back, heading=0.0, bob=0.0):
    """what the eyes see with the head turned by so many degrees"""
    x = (back.shape[1] - SX) / 2 + np.tan(np.radians(heading)) * SX / 2 / np.tan(np.radians(37.5)) * ZOOM
    y = (back.shape[0] - SY) * 0.72 + bob
    x, y = int(round(min(max(x, 0), back.shape[1] - SX))), int(round(min(max(y, 0), back.shape[0] - SY)))
    return back[y:y + SY, x:x + SX]


BASE = dict(HPMax=200, APMax=85, AmmoUsesAmmo=1, WpnIsOut=1, WpnHasCnd=1, WpnHasIcon=1, ArmorHasCnd=1, HelmetHasCnd=1, HcIsActive=1)
DAY = dict(
    ammo=('Ammo556mm', '5.56mm Round'),
    state=dict(
        HPCur=186, APCur=71, RadValue=120, AmmoClip=16, WpnClipSize=20, AmmoReserve=164, WpnCndRatio=.78, WpnIconDetail=W + 'WeapNVServiceRifle.dds',
        ArmorCnd=87, ArmorCndRatio=.87, HelmetCnd=64, HelmetCndRatio=.64, DtValue=15, HcWaterLeft=62, HcFoodLeft=84, HcSleepLeft=91, ClkHour=16, ClkMin=37,
        LocAge=2, LocNameUp='GOODSPRINGS', LocAreaUp='MOJAVE WASTELAND', LocHasArea=1, PlayerHeading=0,
        QstNameUp='BACK IN THE SADDLE', Qst0Text='Follow Sunny Smiles to the campfire south of the water tower.', Qst1Text='Clear the geckos from the well.', Qst2Text='Talk to Sunny in the saloon.', Qst2Done=1,
        Ntf0Title='5.56mm Round x24', Ntf0Sub='Added', Ntf0Cat=3, Ntf0Icon=P + 'prompt_container.dds', Ntf0Age=.8, Ntf1Title='Goodsprings Source', Ntf1Sub='Discovered', Ntf1Cat=5, Ntf1Glyph=5, Ntf1Age=2.0,
        TgtOn=1, TgtHasIcon=1, TgtHasName=1, TgtName='Ammunition Box', TgtKey='E)', TgtAction='Open', TgtIcon=P + 'prompt_container.dds',
        **effects(('Med-X', '3:42', 0, 222), ('Bighorner Steak', '0:48', 0, 48)), **BASE),
    markers=[(-24, 0, 0, 4, 140, 0), (17, 0, 1, 18, 60, 0), (33, 0, 0, 8, 200, 0)])
NIGHT = dict(
    ammo=('AmmoMicroFusionCell', 'Microfusion Cell'), face=8,
    state=dict(
        HPCur=47, APCur=30, RadValue=430, AmmoClip=3, WpnClipSize=12, AmmoReserve=24, WpnCndRatio=.31, WpnIconDetail=W + 'WeapPlasmaRifle.dds',
        ArmorCnd=22, ArmorCndRatio=.22, HelmetCnd=48, HelmetCndRatio=.48, DtValue=9, HcWaterLeft=38, HcFoodLeft=55, HcSleepLeft=24, HcSleep=760, HcFood=450, HcWater=620, ClkHour=23, ClkMin=8, ClkDay=22,
        LimbLArm=0, LimbHead=.45, LimbTorso=.7, LimbRLeg=.85, StInCombat=1, StIsSneaking=1, SneakLevel=2, SneakAlert=1, PlayerHeading=0,
        EnemyIsActive=1, EnemyScreenX=935, EnemyScreenY=276, EnemyHPRatio=.62,
        Ntf0Title='Left arm crippled', Ntf0Cat=2, Ntf0Glyph=2, Ntf0Hue=1, Ntf0Age=1.0,
        **effects(('Cazador Poison', '0:08', 1, 8), ('Psycho', '2:15', 0, 135)), **BASE),
    stock=dict(EnemyName='LEGION ASSASSIN', SneakText='CAUTION'),
    markers=[(-8, 1, 0, 19, 12, 1), (-31, 1, 0, 19, 40, 1), (14, 0, 1, 18, 260, 0)])
SCENES = dict(day=('bd_day.png', DAY), night=('bd_night.png', NIGHT))


def stage(repo, user=None):
    return Stage([os.path.join(repo, 'crt'), os.path.join(repo, 'core')], 'CRT', user=user)


def play(st, sc):
    """puts a scene on the stage"""
    if 'ammo' in sc:
        st.ammo(*sc['ammo'])
    st.state(**sc['state'])
    st.stock(**sc.get('stock', {}))
    st.markers(sc.get('markers', []))
    st.settle()
    if 'face' in sc:                                          # a moment that passes: hold it
        s = st.s
        v = s.getuifloat('HUDMainMenu/_HSF+CrtFace')
        tier = (int(v) - 100) % 32 // 8
        f = sc['face']
        s.set(CrtFace=100 + tier * 8 + f + (24 if f > 7 else 0) + v - int(v))
        s.ver += 1


def still(st, back=None):
    """one picture: warnings blink, so the half in which they can be seen"""
    s = st.s
    g = lambda n: s.getuifloat('HUDMainMenu/_HSF+' + n)
    out = g('HPCur') < .25 * g('HPMax') or min(g('Limb' + x) for x in ('Head', 'Torso', 'LArm', 'RArm', 'LLeg', 'RLeg')) < .01      # these are gone at 1
    s.set(Blink=int(not out))
    s.ver += 1
    return st.draw(back)


# ------------------------------------------------------------------------------------------------------- sheets with the parts
FONTS = os.environ.get('CRT_FONTS', '/tmp/crt/fonts')
BOARD = (46, 43, 39)
TOWER_BOX, AMMO_BOX, FACE_BOX = (0, 896, 384, 1440), (2084, 1220, 2560, 1440), (93, 932, 229, 1068)


class Sheet:
    def __init__(self, h):
        self.im = Image.new('RGB', (SX, h), BOARD)
        self.y = 0

    def text(self, x, y, s, size=26, col=(226, 212, 178), font='barlow-condensed-600', anchor='ls'):
        from PIL import ImageDraw, ImageFont
        ImageDraw.Draw(self.im).text((x, y), s, font=ImageFont.truetype(os.path.join(FONTS, font + '.ttf'), size), fill=col, anchor=anchor)

    def head(self, s, sub=''):
        from PIL import ImageDraw
        self.y += 18
        ImageDraw.Draw(self.im).line((40, self.y + 44, SX - 40, self.y + 44), fill=(96, 86, 70), width=1)
        self.text(40, self.y + 34, s.upper(), 32, (255, 158, 52))
        self.text(SX - 40, self.y + 32, sub, 23, (176, 164, 138), anchor='rs')
        self.y += 56

    def put(self, im, x, note=''):
        self.im.paste(im, (int(x), int(self.y)))
        if note:
            self.text(x + im.width / 2, self.y + im.height + 20, note, 22, (190, 178, 152), anchor='ms')


FLAT = np.full((SY, SX, 3), BOARD, np.uint8)
CALM_ = dict(HPCur=200, APCur=85, RadValue=0, AmmoClip=20, WpnClipSize=20, AmmoReserve=164, WpnCndRatio=.78, WpnIconDetail=W + 'WeapNVServiceRifle.dds', ArmorCnd=87, ArmorCndRatio=.87,
             HelmetCnd=64, HelmetCndRatio=.64, DtValue=15, **dict(BASE, HcIsActive=0))


def expression(st, n):
    """0 .. 15 as in Tick.gek"""
    s = st.s
    v = s.getuifloat('HUDMainMenu/_HSF+CrtFace')
    s.set(CrtFace=100 + (int(v) - 100) % 32 // 8 * 8 + n + (24 if n > 7 else 0) + v - int(v))


def sheet_a(repo):
    sh = Sheet(1980)
    st = stage(repo)
    st.ammo('Ammo556mm', '5.56mm Round')
    sh.head('Medi-Scope 6', 'heart = HP   lungs = AP   lamps = rads (or HP / AP)   the pulse gets faster and rougher, the face takes it badly')
    for i, (note, d, f) in enumerate((
            ('well', dict(HPCur=200, APCur=85), 2), ('70 %', dict(HPCur=140, APCur=62, RadValue=120), 0), ('45 %, hit from the right', dict(HPCur=90, APCur=40, RadValue=260, HitPulse=.45, Flicker=1), 9),
            ('20 %, body parts hurt', dict(HPCur=40, APCur=16, RadValue=430, HitPulse=0, LimbLArm=0, LimbHead=.4, LimbTorso=.7), 12), ('0 %', dict(HPCur=0, APCur=0, RadValue=430, LimbLArm=1, LimbHead=1, LimbTorso=1), 0))):
        st.state(**dict(CALM_, **d))
        st.settle()
        expression(st, f)
        sh.put(still(st, FLAT).crop(TOWER_BOX), 30 + 388 * i, note)
    st.state(**dict(CALM_, HcIsActive=1, HcWaterLeft=62, HcFoodLeft=33, HcSleepLeft=80, HcFood=670, HPCur=150, APCur=70, RadValue=310, RadRate=2.4, RadRecent=0,
                    **effects(('Bark Scorpion Poison', '0:07', 1, 7), ('Alcohol Withdrawal', ' ', 2, None), ('Med-X', '3:42', 0, 222), ('Buffout', '4:10', 0, 250))))
    st.stock(RadRateText='+2', RadRateLabel='RADS')
    st.settle()
    sh.put(still(st, FLAT).crop((0, 896, 600, 1440)), 30 + 388 * 5, 'hardcore tubes, rads coming in, labels for chems')
    sh.y += 590
    sh.head('Three faces, 64 pictures each', 'a folder with 64 pictures is a new one')
    names = ['ahead', 'left', 'right', 'blink', 'grin', 'wince', 'ouch', 'aiming', 'hit, left', 'hit, right', 'shouting', 'sick', 'worn out', 'sneaking', 'sneaking', 'pleased']
    for r, (who, hp) in enumerate((('Courier', 200), ('Lady', 130), ('Ghoul', 200))):
        q = stage(repo, dict(Face=who))
        q.state(**dict(CALM_, HPCur=hp))
        q.settle()
        for i in range(16):
            expression(q, i)
            sh.put(still(q, FLAT).crop(FACE_BOX), 46 + 155 * i, names[i] if r == 2 else '')
        sh.y += 146
    sh.y += 28
    sh.head('Ammunition', '105 rows of cartridges, one for one in the window; power cells; flamer fuel; big magazines in proportion')
    rows = [('Ammo556mmArmorPiercing', '5.56mm, Armor Piercing', 24, 30, 'WeapNVServiceRifle'), ('Ammo308', '.308 Round', 5, 5, 'WeapHuntingRifle'), ('Ammo9mmHollowPoint', '9mm, Hollow Point', 11, 13, 'WeapNV9mmPistol'),
            ('Ammo4570', '.45-70 Gov\'t', 4, 5, 'WeapNVHuntingRevolver'), ('Ammo12GaSlug', '12 Ga., Slug', 6, 8, 'WeapNVHuntingShotgun'),
            ('Ammo5mm', '5mm Round', 153, 240, 'WeapMinigun'), ('Ammo45Auto', '.45 Auto', 7, 7, 'NVDLC02Weap45AutoPistol'), ('Ammo40mmGrenade', '40mm Grenade', 3, 6, 'WeapNVGrenadeMachinegun'),
            ('AmmoMissile', 'Missile', 1, 1, 'WeapMissileLauncher'), ('AmmoFatMans', 'Mini Nuke', 1, 1, 'WeapFatMan'),
            ('AmmoSmallEnergyCell', 'Energy Cell', 21, 30, 'WeapLaserPistol'), ('AmmoMicroFusionCellMaxCharge', 'Microfusion Cell, Max Charge', 3, 24, 'WeapLaserRifle'), ('AmmoElectronChargePack', 'Electron Charge Pack', 160, 200, 'WeapGatlingLaser'),
            ('AmmoFlamerFuel', 'Flamer Fuel', 41, 60, 'WeapFlamer'), (None, '', 0, 0, 'WeapNVMachete')]
    st = stage(repo)
    have = set(x.lower() for x in os.listdir(os.path.join(repo, 'core', 'textures', 'FORESKIN', 'WeaponDetail', 'Right')))
    for i, (e, n, c, m, w) in enumerate(rows):
        if w.lower() + '.dds' not in have:
            print('no picture of', w)
        d = dict(CALM_, AmmoClip=c, WpnClipSize=m, WpnIconDetail=W + w + '.dds', WpnCndRatio=(.9, .75, .55, .8, .35, .62)[i % 6])
        if e:
            st.ammo(e, n)
        else:
            d['AmmoUsesAmmo'] = 0
        st.state(**d)
        st.s.tick(33, 8)
        st.settle()
        sh.put(still(st, FLAT).crop(AMMO_BOX), 46 + 498 * (i % 5))
        if i % 5 == 4:
            sh.y += 216
    return sh.im.crop((0, 0, SX, sh.y + 20))


def sheet_b(repo):
    sh = Sheet(2300)
    st = stage(repo)
    sh.head('Paper', 'print-out with torn end, clipboard as long as it needs to be, telegrams with a rubber stamp')
    st.state(**CALM_)
    st.state(Ntf0Title='Saving', Ntf0Cat=1, Ntf0Spin=1, Ntf0Glyph=1, Ntf0Age=.5, Ntf1Title='Followers of the Apocalypse: Liked', Ntf1Sub='Reputation', Ntf1Cat=6, Ntf1Glyph=6, Ntf1Age=1.2,
             Ntf2Title='Left arm crippled', Ntf2Cat=2, Ntf2Glyph=2, Ntf2Hue=1, Ntf2Age=1.8, Ntf3Title='Stimpak x3', Ntf3Sub='Added', Ntf3Cat=3, Ntf3Icon=P + 'prompt_item.dds', Ntf3Age=2.4,
             QstNameUp='THREE-CARD BOUNTY', Qst0Text='Kill the Fiend leaders: Violet, Driver Nephi and Cook-Cook, and bring their heads to Major Dhatri.', Qst1Text='Bring back proof of the kills.', Qst2Text='Talk to Major Dhatri.', Qst2Done=2,
             Qst3Text='Get to Camp McCarran.', Qst3Done=1, NtfBOn=1, NtfBAge=1, NtfBKind=1, NtfBTitle='QUEST COMPLETED', NtfBName='Ghost Town Gunfight', XPIsActive=1, XPRatio=.86, LocAge=2,
             LocNameUp='CAMP MCCARRAN', LocAreaUp='NEW VEGAS', LocHasArea=1)
    st.stock(XPGain='+450', XPLevel='11', XPNextLevel='12')
    st.markers([(-24, 0, 0, 4, 140, 0), (17, 0, 1, 18, 60, 0), (33, 1, 0, 19, 200, 1)])
    st.settle()
    im = still(st, FLAT)
    sh.put(im.crop((16, 0, 500, 330)), 40)
    sh.put(im.crop((890, 0, 1670, 340)), 560)
    sh.put(im.crop((2220, 0, 2560, 206)), 2196)
    sh.put(im.crop((2100, 206, 2560, 650)), 1700)
    y = sh.y
    for k in list(st.raw):
        if k.startswith('Ntf') or k.startswith('Qst'):
            st.raw.pop(k)
    st = stage(repo)
    st.state(**CALM_)
    st.state(NtfBOn=1, NtfBAge=1, NtfBKind=2, NtfBTitle='QUEST FAILED', NtfBName='Come Fly With Me')
    st.settle()
    sh.y += 336
    sh.put(still(st, FLAT).crop((890, 196, 1670, 336)), 560)
    sh.y = y + 340
    # prompts
    kinds = [dict(TgtName='Ammunition Box', TgtAction='Open', TgtIcon=P + 'prompt_container.dds', TgtBadge=P + 'state_locked.dds', TgtHasBadge=1, TgtLocked=1, TgtLockLevel=50, TgtLockSkill=32),
             dict(TgtName='Doctor Mitchell', TgtAction='Talk', TgtIcon=P + 'prompt_person.dds')]
    for i, k in enumerate(kinds):
        q = stage(repo)
        q.state(**CALM_)
        q.state(TgtOn=1, TgtHasIcon=1, TgtHasName=1, TgtKey='E)', **k)
        q.settle()
        sh.put(still(q, FLAT).crop((1160, 730, 1400, 890)), 60 + 240 * i)
    sh.y = y + 500
    sh.head('Sneaking', 'the pen of a polygraph: hidden, detected, caution, danger')
    for i, (w, al) in enumerate((('HIDDEN', 0), ('DETECTED', 0), ('CAUTION', 1), ('DANGER', 1))):
        q = stage(repo)
        q.state(**CALM_)
        q.state(StIsSneaking=1, SneakLevel=i, SneakAlert=al)
        q.stock(SneakText=w)
        q.settle()
        sh.put(still(q, FLAT).crop((1026, 1340, 1534, 1436)), 60 + 640 * i)
    sh.y += 110
    sh.head('Phosphor', 'any two colours (options), the paper and the label tape too')
    for i, (note, a, b) in enumerate((('amber (as it comes)', '255,158,52', '240,214,176'), ('green', '96,255,120', '200,255,214'), ('ice', '130,214,255', '226,244,255'), ('white', '236,236,224', '190,200,210'), ('red', '255,74,48', '255,170,140'))):
        q = stage(repo, dict(CrtColor=a, CrtColor2=b))
        q.ammo('Ammo556mm', '5.56mm Round')
        q.state(**dict(CALM_, HPCur=160, APCur=66, AmmoClip=17, RadValue=100))
        q.settle()
        im = still(q, FLAT)
        sh.put(im.crop(TOWER_BOX), 60 + 498 * i, note)
    sh.y += 590
    return sh.im.crop((0, 0, SX, sh.y))


if __name__ == '__main__':
    repo, back, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    for n in sys.argv[4:] or list(SCENES) + ['sheet_a', 'sheet_b']:
        if n.startswith('sheet'):
            dict(sheet_a=sheet_a, sheet_b=sheet_b)[n](repo).save(os.path.join(out, n + '.png'))
            print(n)
            continue
        f, sc = SCENES[n]
        st = stage(repo)
        play(st, sc)
        still(st, view(backdrop(os.path.join(back, f)))).save(os.path.join(out, n + '.png'))
        bad = [e for e in st.s.errors if 'IsInInterior' not in e] + sorted(st.s.missing)
        print(n, bad or 'ok')
