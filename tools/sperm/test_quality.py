"""S.P.E.R.M.'s quality question and --quality, without a game: python3 tools/sperm/test_quality.py
Two made-up rounds of ammo (they need no model) go through the whole item pass, in worker processes, again and again."""
import builtins, json, os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bad = []


def check(what, ok, more=''):
    print('ok ' if ok else 'BAD', what, '' if ok else more)
    if not ok: bad.append(what)


class Source(dict):
    plugins = []

    def read(s, k): return s[k]


def main():
    from test_stop import app
    sys.path.insert(0, app())
    import loadorder, sperm
    src = Source()
    items = {(0, i): dict(type='AMMO', edid=e, name=n, dflags=0, models={}, plugin='a.esp') for i, (e, n) in
             enumerate((('Ammo556mm', '5.56mm Round'), ('Ammo10mm', '10mm Round')))}
    loadorder.items = lambda src, log=None: items
    sperm.open_source, sperm.missing = lambda spec: src, lambda spec: None
    out = tempfile.mkdtemp(prefix='sperm_q_')
    pics = os.path.join(out, sperm.REL_PIC)

    def run(*more, typed=None):
        """(the pictures' widths and heights, which were drawn now, how often it asked)"""
        for f in os.listdir(pics) if os.path.isdir(pics) else (): os.utime(os.path.join(pics, f), (1, 1))
        asked, answers = [], list(typed or [])

        class In:
            isatty = staticmethod(lambda: typed is not None)
            close = staticmethod(lambda: None)         # (the worker processes close it)
        old, sys.stdin, oldin = sys.stdin, In, builtins.input
        builtins.input = lambda t='': (asked.append(t), answers.pop(0))[1]
        sys.argv = ['sperm.py', '--data', out, '--plugins', os.devnull, '--out', out, '--jobs', '2', '--what', 'items', *more]
        try: sperm.main()
        finally: sys.stdin, builtins.input = old, oldin
        size, new = set(), 0
        for f in os.listdir(pics):
            p = os.path.join(pics, f)
            size.add(struct.unpack_from('<II', open(p, 'rb').read(20), 12)); new += os.path.getmtime(p) > 1
        return size, new, len(asked)
    is_ = lambda what, got, want: check(what, got == want, '%s, not %s' % (got, want))
    is_('not asked when nobody can type: 168', run(), ({(168, 168)}, 2, 0))
    cp = os.path.join(out, sperm.CACHE)
    c = json.load(open(cp)); q = c.pop('#quality'); json.dump(c, open(cp, 'w'))
    check('the cache keeps the quality; a 168 stamp is the one of 1.5 before the choice', q == 168 and all('|q' not in d for v in c.values() for d in v['drawn'].values()), c)
    is_('a cache without a quality is 168: Enter draws nothing', run(typed=['']), ({(168, 168)}, 0, 1))
    is_('wrong answers are asked again, 336 draws all again', run(typed=['12', 'x', '336']), ({(336, 336)}, 2, 3))
    is_('Enter = the last choice, nothing drawn', run(typed=['']), ({(336, 336)}, 0, 1))
    is_('--quality 84 does not ask and draws all again', run('--quality', '84', typed=[]), ({(84, 84)}, 2, 0))
    is_('not asked: the last choice, nothing drawn', run(), ({(84, 84)}, 0, 0))
    is_('--redo keeps the last choice', run('--redo'), ({(84, 84)}, 2, 0))
    print('%d of the checks failed' % len(bad) if bad else 'all right')
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
