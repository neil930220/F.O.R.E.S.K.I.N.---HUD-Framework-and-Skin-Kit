"""O.V.U.M. preview: the views of DATA (NOTES / CHALLENGES / RADIO) and OVERALL (RECORDS / REPUTATION), 0.57.

fill(ui, setv, page, model, size) puts a model (a small dict, below: SAMPLE) into the built tiles the way the game's
scripts / OVUM.dll do; it is the reference for them. preview.py --page notes --page-snapshot FILE.json takes a model from
a file. size(picture) -> (w, h) of a texture or None. The samples: names and values from Bald's stock Pip-Boy screenshots
of 12-29 where he showed them, the rest made up."""
import json

OVUM = 'HUDMainMenu/HSF_Root/OVUM'
VIEWS = ('notes', 'challenges', 'radio', 'records', 'reputation')       # SubBuild.gek's view numbers
ROOT = {'notes': 'P/D/Nt', 'challenges': 'P/D/Cg', 'radio': 'P/D/Rd', 'records': 'P/O/Rc', 'reputation': 'P/O/Rp'}
SHOT = 'ovum_preview\\'             # pictures only this preview has (preview_assets/), else a grey stand-in

DIARY = """June 21
Our settlement was attacked by looters. Damn assholes burned nearly everything they didn't take. Frankie went off to join them, he said it was the new way of life or some shit. Not for me it isn't, I don't care if I'm on my own now, I'll find a way.
There was no point trying to persuade Frankie to join me. I know Dad told me to look out for him but I gave up on that a long time ago.

June 23
I found a town that looks safe. I think it's Olney, we used to visit Aunt Win there when we were kids, but it looks different to how I remember. Now there are barricades everywhere and many of the tall buildings are ruined."""

NOTES = {
    'count': '16 NOTES     3 NEW', 'filter': 0, 'page': [1, 1], 'sel': 2,       # rows: name, kind, new, tracked quest
    'rows': [['Note from Dad', 1, 0, 1], ['Emergency Operation Procedures', 0, 0, 0], ["Frank's Diary 2082", 0, 0, 0],
             ["Frankie's Diary 2082", 0, 1, 0], ['Littlehorn & Associates', 0, 0, 0], ['Message to Moriarty', 0, 0, 0],
             ["Moriarty's Info on Dad", 0, 0, 1], ["Moriarty's Password", 0, 0, 0], ["Overseer's Terminal Password", 0, 0, 0],
             ['Polite Notice', 0, 0, 0], ['Property Deed: Megaton House', 0, 0, 0], ['Raiding Map', 0, 1, 0],
             ['Sanitizer Instructions', 0, 0, 0], ['Song of the Lightman', 0, 0, 0], ['The Guardians of Gillyfrond', 0, 1, 0],
             ["Torn Explorer's Note", 0, 0, 0]],
    'kind': 'NOTE', 'name': "Frank's Diary 2082", 'quest': '', 'text': DIARY, 'scroll': 0, 'play': 0}
TAPE = dict(NOTES, sel=0, kind='HOLOTAPE', name='Note from Dad', quest='ESCAPE!', play=1, turn=.5, text=(
    'I don\'t really know how to tell you this. I hope you\'ll understand, but I know you might be angry. I thought about '
    'it for a long time, but in the end, I decided it was best for you not to know.\n\n(sample words - the game\'s own '
    'words of the tape stand here)'))
LONG = dict(NOTES, scroll=.4, text='\n\n'.join(['(a long text to see the scroll bar) ' + DIARY] * 4))
CHALLENGE_ROWS = [          # name, what to do, done, of, stars, kind (the game's type number)
    ['Bug Stomper', 'Kill 100 mutated insects.', 81, 100, 0, 2], ['Animal Control', 'Kill 100 mutated animals.', 64, 100, 0, 2],
    ['Birds are Dicks', 'Kill 25 birds.', 14, 25, 0, 1], ['Rough and Tumble', 'Cause 10,000 damage with fists.', 5120, 10000, 0, 8],
    ['Demise of the Machines', 'Destroy 100 robots.', 43, 100, 0, 2], ["Dyin' Ain't Much of a Living", 'Kill 5 bounty hunters.', 2, 5, 2, 0],
    ['Lord Death of Murder Mountain', 'Kill 1000 of any enemy.', 262, 1000, 0, 2], ['Desert Survivalist', 'Heal 10,000 points of damage with food.', 2210, 10000, 0, 11],
    ['Armed For Bear', 'Kill 15 bears of any kind while you carry nothing better than a big knife.', 3, 15, 3, 0],
    ['Walker of the Mojave', 'Find 50 places.', 9, 50, 0, 4], ['Abominable', 'Kill 100 abominations.', 12, 100, 0, 2],
    ['A Fistful of Hollars', 'Kill 50 enemies with your bare fists.', 5, 50, 0, 0], ['Artful Pocketer', 'Pick 50 pockets.', 4, 50, 0, 11],
    ['Jury Rigger', 'Repair 30 items.', 2, 30, 0, 12], ['Against All Tyrants', 'Kill 10 leaders of any faction.', 0, 10, 3, 0],
    ['Benefit Or a Hazard', 'Destroy 50 robots with a hammer.', 0, 50, 1, 2], ['Chinese Zodiac', 'Kill 12 kinds of animals.', 0, 12, 1, 0],
    ['The Courier Who Broke the Bank', 'Win at every casino.', 1, 1, 0, 13]]
KIND = {0: 'ch_kill', 1: 'ch_kill', 2: 'ch_kill', 3: 'ch_hit', 4: 'ch_place', 5: 'ch_use', 6: 'ch_get', 7: 'nav_skills',
        8: 'ch_damage', 9: 'ch_use', 10: 'ch_get', 11: 'ch_count', 12: 'ch_craft', 13: 'dt_chal'}
CHALLENGES = {'count': '15 OF 86 DONE', 'filter': 0, 'near': 1, 'hide': 0, 'page': [1, 5], 'hover': 4,
              'cards': [dict(n=n, d=d, v=v, of=of, st=st, pic='FORESKIN\\Addons\\OVUM\\%s.dds' % KIND[k])
                        for n, d, v, of, st, k in CHALLENGE_ROWS]}
RADIO = {'count': '3 STATIONS', 'rows': [['Conelrad 640-1240', 1], ['Enclave Radio', 0], ['Galaxy News Radio', 0]],
         'sel': 2, 'on': 2, 'signal': 84, 'wa': 300, 'wb': 700, 'am': .8}
STATS = [['Quests Completed', 5], ['Locations Discovered', 24], ['People Killed', 93], ['Creatures Killed', 169],
         ['Locks Picked', 53], ['Computers Hacked', 1], ['Stimpaks Taken', 44], ['Rad-X Taken', 1], ['RadAway Taken', 1],
         ['Chems Taken', 9], ['Times Addicted', 0], ['Mines Disarmed', 3], ['Speech Successes', 0], ['Pockets Picked', 18],
         ['Pants Exploded', 0], ['Books Read', 1], ['Health From Stimpaks', 1840], ['Weapons Created', 1],
         ['Health From Food', 612], ['Water Consumed', 37], ['Sandman Kills', 0], ['Paralyzing Punches', 0],
         ['Robots Disabled', 0], ['Times Slept', 18], ['Corpses Eaten', 0], ['Mysterious Stranger Visits', 0],
         ['Doctor Bags Used', 4], ['Challenges Completed', 15], ['Miss Fortunate Occurrences', 0], ['Disintegrations', 12],
         ['Have Limbs Crippled', 7], ['Speech Failures', 2], ['Items Crafted', 23], ['Weapon Modifications', 2],
         ['Items Repaired', 31], ['Total Things Killed', 262], ['Dismembered Limbs', 65], ['Caravan Games Won', 0],
         ['Caravan Games Lost', 0], ['Barter Amount Traded', 492], ['Roulette Games Played', 0],
         ['Blackjack Games Played', 0], ['Slots Games Played', 0]]
RECORDS = {'pic': SHOT + 'karma.dds', 'title': 'Fat Cat', 'band': 'VERY EVIL', 'karma': -1000, 'stats': STATS,
           'more': [['Captives Rescued', 0], ['Contracts Completed', 0], ['People Mezzed', 0], ['Printing Cards Found', 0]]}
_reps = [['Brotherhood Outcasts', 'Accepted', 7, 0, 50, 1], ['Megaton', 'Shunned', 2, 3, 20, -1],
         ["Caesar's Legion", 'Vilified', 0, 100, 100, -1], ['Goodsprings', 'Idolized', 15, 0, 15, 1],
         ['NCR', 'Liked', 44, 9, 80, 1], ['Novac', 'Unpredictable', 11, 12, 20, 0],
         ['Powder Gangers', 'Hated', 2, 11, 20, -1], ['The Kings', 'Neutral', 3, 0, 40, 0]]
REPUTATION = {'cards': [dict(n=n, t=t, fame=f, infamy=q, max=m, mood=md, pic=SHOT + 'reputation.dds')
                        for n, t, f, q, m, md in _reps], 'hover': 2}
SAMPLE = {'notes': NOTES, 'challenges': CHALLENGES, 'radio': RADIO, 'records': RECORDS, 'reputation': REPUTATION}
VARIANT = {'tape': ('notes', TAPE), 'long': ('notes', LONG), 'radio-off': ('radio', dict(RADIO, on=-1, am=0, signal=0)),
           'two': ('reputation', dict(REPUTATION, cards=REPUTATION['cards'][:2], hover=-1))}
PART = 10000        # a note's words go into Tx, Ty, Tz in parts of at most this many letters


def parts(s):
    """cut at line breaks (at a space where a paragraph is longer than a part); the break itself is dropped"""
    out = []
    while len(s) > PART and len(out) < 2:
        at = max(s.rfind('\n', 1, PART), 0) or max(s.rfind(' ', 1, PART), 0) or PART
        out.append(s[:at])
        s = s[at + (s[at:at + 1] in '\n '):]
    out.append(s)
    return out + [' '] * (3 - len(out))


def settle(tiles, num, put, page, m):
    """after the words are laid out: how far they reach decides the scroll bar"""
    if page != 'notes' or 'Bw' not in tiles:
        return
    high = num(tiles['Bw'], '_h')
    last = [tiles[n] for n in ('Tx', 'Ty', 'Tz') if n in tiles]
    whole = 6 + sum(num(t, 'height') for t in last)
    if whole <= high:
        return
    ln = num(tiles['Bw'], '_ln') or 1.0      # 0.57: whole lines, as the game scrolls
    end = -(-(whole - high) // ln) * ln     # the last line fully in at the bottom
    sy = round((end * m.get('scroll', 0)) / ln) * ln
    put(tiles['Bw'], '_sy', sy)
    put(tiles['Sb'], '_on', 1)
    put(tiles['Sb'], '_th', max(40, high * high / whole))
    put(tiles['Sb'], '_ty', (high - max(40, high * high / whole)) * (sy / end if end else 0))


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def number(v):
    return '{:,}'.format(int(v)) if float(v) == int(v) else '%.1f' % v


def fit(size, fn, w, h):
    """(x, y, width, height) of the picture inside the box w x h: as big as the box allows"""
    wh = size(fn) if fn else None
    if not wh:
        return 0, 0, w, h
    k = min(w / wh[0], h / wh[1])
    return (w - wh[0] * k) / 2, (h - wh[1] * k) / 2, wh[0] * k, wh[1] * k


def fill(ui, setv, page, m, size, wide):
    R = ROOT[page] + '/'
    def short(tile, s, room):
        """the text cut to the room (units), with "..." - wide(text tile, words) measures it"""
        t = ui.tile(OVUM + '/' + R + tile)
        if t is None or wide(t, s) <= room:
            return s
        while s and wide(t, s + '...') > room:
            s = s[:-1]
        return s.rstrip(' ,.-') + '...'
    def num(path):
        el = ui.trait_el(OVUM + '/' + R + path)[1]
        return float(el.text) if el is not None and el.text else 0.0
    def put(tile, text=None, **traits):
        for k, v in traits.items():
            setv(R + tile + '/' + k if tile else ROOT[page] + '/' + k, '%g' % v if not isinstance(v, str) else v)
        if text is not None:
            setv(R + tile + '/string', text if text else ' ')
    def picture(tile, fn, box=None):
        """the picture into the tile's box _ix _iy _iw _ih"""
        bx, by, bw, bh = box or (num(tile + '/_ix'), num(tile + '/_iy'), num(tile + '/_iw'), num(tile + '/_ih'))
        x, y, w, h = fit(size, fn, bw, bh)
        setv(R + tile + '/I/filename', fn)
        for k, v in (('x', bx + x), ('y', by + y), ('width', w), ('height', h)):
            setv(R + tile + '/I/' + k, '%g' % v)
    if 'count' in m and page in VIEWS[:3]:
        setv('P/D/Dn/string', m['count'])
    if 'page' in m:
        put('Pg', '%d / %d' % tuple(m['page']))

    if page == 'notes':
        for i in range(4):
            put('Nf%d' % i, _act=int(i == m['filter']))
        for i in range(17):
            has = i < len(m['rows'])
            put('R%d' % i, _has=int(has))
            if has:
                n, kind, new, quest = m['rows'][i]
                put('R%d' % i, _nw=new, _qs=quest, _sel=int(i == m['sel']), _hov=int(i == m.get('hover', -1)))
                put('R%d/N' % i, short('R%d/N' % i, n, num('R%d/_tw' % i)))
                setv(R + 'R%d/Ic/filename' % i, 'FORESKIN\\Addons\\OVUM\\dt_%s.dds' % ('note', 'tape', 'pic')[kind])
        kind = m['rows'][m['sel']][1] if m['rows'] else 0
        put('Hd', _has=1, _kd=kind, _qs=int(bool(m.get('quest'))))
        for k, key in (('Kd', 'kind'), ('Nm', 'name'), ('Qs', 'quest')):
            s = m.get(key) or ' '
            put('Hd/' + k, short('Hd/Nm', s, 928 - 326 * (kind == 1)) if k == 'Nm' else s)
        put('Bp', _on=int(kind == 1), _ply=m.get('play', 0), _hov=m.get('playhover', 0), _rz=m.get('turn', 0))
        put('Bp/L', 'STOP' if m.get('play') else 'PLAY')
        if m.get('image'):
            w, h = fit(size, m['image'], num('Ib/_bw'), num('Ib/_bh'))[2:]
            setv(R + 'Im/filename', m['image'])
            put('', _iw=w, _ih=h)
        for name, words in zip(('Tx', 'Ty', 'Tz'), parts((m.get('text') or ' ').replace('\r\n', '\n'))):
            put('Bw/' + name, words)
    elif page == 'challenges':
        for i in range(4):
            put('Cf%d' % i, _act=int(i == m['filter']))
        put('Cs0', _act=m['near'])
        put('Cs1', _act=m['hide'])
        for i in range(18):
            t = 'ABC'[i % 3] + str(i // 3)
            has = i < len(m['cards'])
            put(t, _has=int(has))
            if not has:
                continue
            c = m['cards'][i]
            done = c['v'] >= c['of'] or c.get('done')
            name = c['n'].rstrip('* ')          # the game writes the stars behind the name
            put(t, _dn=int(bool(done)), _nw=int(c['v'] <= 0), _fr=min(1.0, c['v'] / c['of']), _hov=int(i == m.get('hover', -1)),
                _st=c.get('st') or c['n'].count('*'))
            st = c.get('st') or c['n'].count('*')
            put(t + '/N', short(t + '/N', name, num(t + '/_tw') - (9 + 15 * st if st else 0)))
            put(t + '/D', c['d'])
            put(t + '/V', 'DONE' if done else '%s / %s' % (number(c['v']), number(c['of'])))
            picture(t, c['pic'], c.get('box'))
    elif page == 'radio':
        n = len(m['rows'])
        for i in range(12):
            has = i < n
            put('R%d' % i, _has=int(has))
            put('Dm%d' % i, _has=int(has))
            if not has:
                continue
            name, far = m['rows'][i]
            on = int(i == m['on'])
            put('R%d' % i, _far=far, _sel=int(i == m['sel']), _ply=on, _hov=int(i == m.get('hover', -1)))
            put('R%d/N' % i, name)
            put('R%d/S' % i, 'ON AIR' if on else 'OUT OF RANGE' if far else ' ')
            put('Dm%d' % i, _fx=(i + 1) / (n + 1), _sel=int(i == m['sel']), _ply=on, _lb=int(n <= 5 or i == m['sel'] or on))
            put('Dm%d/N' % i, name)
        playing = m['on'] == m['sel']
        put('Hs', _has=1, _ply=int(playing))
        put('Hs/Nm', m['rows'][m['sel']][0])
        put('Hs/St', 'ON AIR' if playing else 'OUT OF RANGE' if m['rows'][m['sel']][1] else 'OFF')
        put('Bt', _on=int(playing or not m['rows'][m['sel']][1]), _ply=int(playing))
        put('Bt/L', 'TURN OFF' if playing else 'TUNE IN')
        put('Wv', _wa=m['wa'], _wb=m['wb'], _am=m['am'])
        put('Sg', _fr=m['signal'] / 100.0)
        put('Sg/V', '%d %%' % m['signal'] if m['on'] >= 0 else ' ')
        put('', _nx=(m['sel'] + 1) / (n + 1))
    elif page == 'records':
        x, y, w, h = fit(size, m['pic'], num('Kb/_bw'), num('Kb/_bh'))
        setv(R + 'Ki/filename', m['pic'])
        put('', _iw=w, _ih=h)
        put('Kt', m['title'])
        put('Ks', m['band'])
        put('Kv', number(m['karma']))
        put('Kn', _fx=max(0.0, min(1.0, m['karma'] / 2000.0 + .5)))
        for i, (name, v) in enumerate(m['stats']):
            put('R%d' % i, _z=int(not v))
            put('R%d/K' % i, name)
            put('R%d/V' % i, number(v))
        put('Xt', _has=int(bool(m.get('more'))), _n=len(m.get('more', ())[:5]))
        for i, (name, v) in enumerate(m.get('more', ())[:5]):
            put('X%d' % i, _has=1, _z=int(not v))
            put('X%d/K' % i, name)
            put('X%d/V' % i, number(v))
    elif page == 'reputation':
        for i in range(12):
            t = 'AB'[i % 2] + str(i // 2)
            has = i < len(m['cards'])
            put(t, _has=int(has))
            if not has:
                continue
            c = m['cards'][i]
            put(t, _good=int(c['mood'] > 0), _bad=int(c['mood'] < 0), _fm=min(1.0, c['fame'] / c['max']),
                _in=min(1.0, c['infamy'] / c['max']), _hov=int(i == m.get('hover', -1)))
            put(t + '/N', c['n'])
            put(t + '/T', c['t'])
            put(t + '/Vf', number(c['fame']))
            put(t + '/Vi', number(c['infamy']))
            picture(t, c['pic'], c.get('box'))
        put('Rz', ' ' if m['cards'] else 'NOBODY KNOWS YOU YET')
