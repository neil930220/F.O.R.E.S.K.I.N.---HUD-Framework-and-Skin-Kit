"""HitPulse and HealOn (DxBody.gek): a hit flashes, a heal glows; HP that a chem, clothes or a new level bring and take away do neither:
    python test_body.py <repo>"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gek
import sim
from shot import Stage

R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..'))
gek.WORDS.update(m_getpermav=0, m_getavmod=0)
sim.ARITY.update(m_getpermav=(1, 1), m_getavmod=(1, 2))
bad = []
s = Stage([os.path.join(R, 'core')], 'Vanilla').s
s.tick(33, 5)
f32 = lambda x: struct.unpack('f', struct.pack('f', x))[0]     # (the game keeps its values in 32 bits)
# the game's HP (seen 2026-12-25): its own (level, perks, 20 for each point of Endurance without an end) + the Health effects, with an end
# (a chem) and without (worn) - the damage. Endurance of a chem gives none
# (a perk's: it stands in the permanent value too, a frame after it is among the effects)
hp = dict(own=327.3, chem=0.0, hurt=0.0, worn=40.0, end=8.0, perk=0.0)
s.m_getav = lambda av, who=None: f32({'health': hp['own'] + hp['worn'] + hp['chem'] - hp['hurt'], 'endurance': hp['end']}.get(av, 100.0 if av.endswith('condition') else 0.0))
s.m_getpermav = lambda av, who=None: f32(hp['own'])
s.m_getavmod = lambda av, kind=3, who=None: f32({1: hp['worn'] + hp['perk'], 2: hp['chem'], 3: hp['worn'] + hp['chem'] + hp['perk']}[int(kind)])
f = s.compilescript('FORESKIN\\DxBody.gek')


def go(what, pulse, heal, then=None, **k):
    """the values change (then: others one frame later), half a second goes by: was there a hit, was there a heal?"""
    for i in range(45):
        s.tick(33, 1)
        s.call(f, [])
    hp.update({n: hp[n] + v for n, v in k.items()})
    top = [0, 0]
    for i in range(15):
        s.tick(33, 1)
        if i == 1:
            hp.update({n: hp[n] + v for n, v in (then or {}).items()})
        s.call(f, [])
        top = [max(top[0], s.getuifloat('HUDMainMenu/_HSF+HitPulse')), max(top[1], s.getuifloat('HUDMainMenu/_HSF+HealOn'))]
    ok = (top[0] > 0, top[1] > 0) == (pulse, heal)
    print('%-4s %-66s hit %.2f heal %.2f' % ('ok' if ok else 'BAD', what, *top))
    if not ok:
        bad.append(what)


go('nothing happens', False, False)
go('a hit', True, False, hurt=15)
go('a heal', False, True, hurt=-15)
go('a poison tick, under half a percent', False, False, hurt=1)
go('Buffout: +60 HP, +4 Endurance', False, False, chem=60, end=4)
go('a hit while it lasts', True, False, hurt=15)
go('... ends', False, False, chem=-60, end=-4)
go('a chem with Endurance only', False, False, end=3)
go('... ends', False, False, end=-3)
go('clothes with Endurance put on: 20 HP more', False, False, own=20, end=1)
go('... taken off', False, False, own=-20, end=-1)
go('an armour with +200 HP (over 512, where the numbers get coarser)', False, False, worn=200)
go('... taken off', False, False, worn=-200)
go('a new level', False, False, own=5)
go('Buffout ends and a hit in the same frame, chem first', False, False, chem=60)
go('...', True, False, chem=-60, hurt=20)
go('a perk with +30 HP: among the effects, a frame later in the HP', False, False, perk=30, then=dict(own=30))
go('a hit after it', True, False, hurt=15)
go('... goes again', False, False, perk=-30, then=dict(own=-30))
go('... comes in one frame', False, False, perk=30, own=30)
go('... goes in one frame', False, False, perk=-30, own=-30)
go('a perk while HP come back a little at a time', False, True, perk=30, hurt=-0.3, then=dict(own=30, hurt=-0.3))
go('an armour that gives Endurance and HP, 40 each', False, False, own=40, worn=40)
go('... taken off, a frame between the two', False, False, own=-40, then=dict(worn=-40))
go('Buffout and an armour in the same frame', False, False, chem=60, worn=-40, own=-40)
go('a heal of 30 while Buffout ends', False, True, chem=-60, hurt=-30)
print(s.errors or 'no errors')
print('BAD: %s' % bad if bad or s.errors else 'all fine')
sys.exit(1 if bad or s.errors else 0)
