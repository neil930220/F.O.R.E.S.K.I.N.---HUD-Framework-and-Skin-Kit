#!/usr/bin/env python3
"""Prompt anchor migration (FORESKIN 1.4.0, chat/prompt-anchor).

Since 1.4.0 a HIDDEN prompt ([Stock.Prompt] Hide=1 / Alpha=0, or the same on a [Stock.Prompt.<Type>]) is a fixed
anchor for the widgets under it (TgtPromptX / TgtPromptY): the game's place + [Stock.Prompt] X / Y, or the
floating box. Before, the hidden per-type X / Y and InfoX / InfoY (values nobody sees) moved those widgets too.

This keeps a skin looking the same: for every hidden prompt type whose old anchor differed from Default's, the
difference goes into MoveX.<Type> / MoveY.<Type> of every widget placed from the prompt (TgtPrompt in its X / Y,
no Parent). Floating types (Float=1): only the InfoX / InfoY difference mattered; not floating: X / Y as well.
It writes PromptAnchor=2 into [Stock.Prompt], so running it again changes nothing.

  python3 tools/prompt_anchor_migrate.py [--dry-run] [--backup-dir DIR] skin.ini [skin.ini ...]

Never on a skin.ini while the game runs (the editor saves its in-memory skin over it).
"""
import os, shutil, sys, time

TYPES = ['Item', 'Book', 'Container', 'Corpse', 'Door', 'LoadDoor', 'Terminal', 'Person', 'Merchant', 'Creature',
         'Water', 'Furniture', 'Bed', 'Workbench', 'Reloading', 'Chemistry', 'Cooking', 'Activator', 'Radio',
         'Casino', 'Other']
MARK = 'PromptAnchor'


class Ini:
    def __init__(s, path):
        raw = open(path, 'rb').read().decode('utf-8')
        s.crlf = '\r\n' in raw
        s.lines = raw.replace('\r\n', '\n').split('\n')

    def _sec(s, name):
        st = None
        for i, l in enumerate(s.lines):
            if l.lstrip().startswith('['):
                if st is not None:
                    return st, i
                if l.strip()[1:-1].strip().lower() == name.lower():
                    st = i
        return (st, len(s.lines)) if st is not None else (None, None)

    def sections(s):
        return [l.strip()[1:-1].strip() for l in s.lines if l.lstrip().startswith('[') and l.strip().endswith(']')]

    def get(s, name, key):
        a, b = s._sec(name)
        if a is None:
            return None
        for l in s.lines[a + 1:b]:
            if '=' in l and not l.lstrip().startswith(';'):
                k, v = l.split('=', 1)
                if k.strip().lower() == key.lower():
                    return v.split(';')[0].strip()
        return None

    def set(s, name, key, val):
        a, b = s._sec(name)
        for i in range(a + 1, b):
            l = s.lines[i]
            if '=' in l and not l.lstrip().startswith(';') and l.split('=', 1)[0].strip().lower() == key.lower():
                s.lines[i] = l.split('=', 1)[0] + '=' + val
                return
        # after the section's last non-empty line
        j = b
        while j - 1 > a and s.lines[j - 1].strip() == '':
            j -= 1
        s.lines.insert(j, key + '=' + val)

    def save(s, path):
        txt = '\n'.join(s.lines)
        if s.crlf:
            txt = txt.replace('\n', '\r\n')
        open(path, 'wb').write(txt.encode('utf-8'))


def num(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def fmt(x):
    x = round(x, 2)
    if x == int(x):
        return str(int(x))
    return ('%.2f' % x).rstrip('0').rstrip('.')


def migrate(path, dry, backup_dir):
    ini = Ini(path)
    D = 'Stock.Prompt'
    if ini._sec(D)[0] is None:
        print('%s: no [Stock.Prompt] - nothing to do' % path)
        return
    if num(ini.get(D, MARK)) >= 2:
        print('%s: already migrated (%s=%s)' % (path, MARK, ini.get(D, MARK)))
        return

    def val(sec, key, own_only=False):
        v = ini.get(sec, key) if ini._sec(sec)[0] is not None else None
        if v is None or v == '':
            return None if own_only else ini.get(D, key)
        return v

    d_hide = ini.get(D, 'Hide') == '1' or (ini.get(D, 'Alpha') not in (None, '') and num(ini.get(D, 'Alpha'), 255) <= 0)
    d = {k: num(ini.get(D, k)) for k in ('X', 'Y', 'InfoX', 'InfoY')}
    deltas = {}
    for t in TYPES:
        sec = D + '.' + t
        has = ini._sec(sec)[0] is not None
        # hidden for this type? (StockStyle: the type's Alpha / Hide, else Default's)
        hid = d_hide
        if has:
            h = ini.get(sec, 'Hide')
            a = ini.get(sec, 'Alpha')
            if a not in (None, ''):
                hid = num(a, 255) <= 0
            if h == '1':
                hid = True
            elif h == '0' and a in (None, '') and hid:
                hid = False
        if not hid or not has:
            continue
        fl = val(sec, 'Float')
        floats = (fl or '0').strip() == '1'
        dx = num(val(sec, 'InfoX')) - d['InfoX']
        dy = num(val(sec, 'InfoY')) - d['InfoY']
        if not floats:
            dx += num(val(sec, 'X')) - d['X']
            dy += num(val(sec, 'Y')) - d['Y']
        if abs(dx) > 0.004 or abs(dy) > 0.004:
            deltas[t] = (dx, dy)

    widgets = []
    for sec in ini.sections():
        if sec.lower().startswith('stock.') or sec.lower() in ('skin', 'palette', 'colors', 'colours'):
            continue
        x = ini.get(sec, 'X') or ''
        y = ini.get(sec, 'Y') or ''
        if 'tgtprompt' not in (x + ' ' + y).lower():
            continue
        if (ini.get(sec, 'Parent') or '').strip():
            continue
        widgets.append(sec)

    print('%s:' % path)
    if not deltas:
        print('  no hidden prompt type with its own anchor - only the mark is written')
    for t, (dx, dy) in deltas.items():
        print('  %-10s old anchor was %s, %s away from Default\'s' % (t, fmt(dx), fmt(dy)))
    changes = 0
    for w in widgets:
        for t, (dx, dy) in deltas.items():
            for key, dv in (('MoveX.' + t, dx), ('MoveY.' + t, dy)):
                if abs(dv) <= 0.004:
                    continue
                old = ini.get(w, key)
                new = fmt(num(old) + dv)
                print('  [%s] %s: %s -> %s' % (w, key, old if old is not None else '(none)', new))
                ini.set(w, key, new)
                changes += 1
    ini.set(D, MARK, '2')
    print('  %d widget(s) placed from the prompt, %d value(s) changed' % (len(widgets), changes))
    if dry:
        print('  (dry run - nothing written)')
        return
    bdir = backup_dir or os.path.dirname(os.path.abspath(path))
    os.makedirs(bdir, exist_ok=True)
    bak = os.path.join(bdir, os.path.basename(path) + '.before-prompt-anchor-' + time.strftime('%Y%m%d-%H%M%S'))
    shutil.copy2(path, bak)
    ini.save(path)
    print('  written; the old file is %s' % bak)


def main(argv):
    dry = False
    bdir = None
    files = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--dry-run':
            dry = True
        elif a == '--backup-dir':
            i += 1
            bdir = argv[i]
        else:
            files.append(a)
        i += 1
    if not files:
        print(__doc__)
        return 1
    for f in files:
        migrate(f, dry, bdir)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
