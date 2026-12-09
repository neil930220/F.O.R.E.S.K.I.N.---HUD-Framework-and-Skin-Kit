#!/usr/bin/env python3
"""Prompt stack migration (FORESKIN 1.4.0, chat/prompt-anchor, stage 4).

Puts rows under the prompt into the stack ([Prompt] Rows, PromptLayout.gek): the rows then sit one under the other
by themselves. For the listed widgets (top first):
  - [Prompt] Rows = the list, Gap = --gap (default 2)
  - every row's Y = the first row's Y (where the stack starts; the stack adds the rows above that show)
  - their MoveY.<Type> keys go (the stack places them now); MoveX.<Type> stay
A backup of the skin.ini is written first (beside it, or into --backup-dir).

  python3 tools/prompt_stack_migrate.py --rows TgtWorth,TgtCarry,TgtOwned [--gap 2] [--start "TgtPromptY + 20u"]
                                        [--dry-run] [--backup-dir DIR] skin.ini

Never on a skin.ini while the game runs (the editor saves its in-memory skin over it).
"""
import os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prompt_anchor_migrate import Ini, TYPES  # noqa: E402


def main(argv):
    rows, gap, start, dry, bdir, files = [], '2', None, False, None, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--rows':
            i += 1
            rows = [r.strip() for r in argv[i].split(',') if r.strip()]
        elif a == '--gap':
            i += 1
            gap = argv[i]
        elif a == '--start':
            i += 1
            start = argv[i]
        elif a == '--dry-run':
            dry = True
        elif a == '--backup-dir':
            i += 1
            bdir = argv[i]
        else:
            files.append(a)
        i += 1
    if not rows or not files:
        print(__doc__)
        return 1
    for path in files:
        ini = Ini(path)
        secs = {s.lower(): s for s in ini.sections()}
        missing = [r for r in rows if r.lower() not in secs]
        if missing:
            print('%s: no such widget(s): %s - nothing written' % (path, ', '.join(missing)))
            continue
        rows = [secs[r.lower()] for r in rows]
        y0 = start or ini.get(rows[0], 'Y') or '0'
        print('%s:' % path)
        print('  [Prompt] Rows=%s  Gap=%s  - every row Y=%s' % (', '.join(rows), gap, y0))
        n = 0
        for r in rows:
            old = ini.get(r, 'Y')
            if old != y0:
                print('  [%s] Y: %s -> %s' % (r, old, y0))
                ini.set(r, 'Y', y0)
            a, b = ini._sec(r)
            keep = []
            for k, l in enumerate(ini.lines):
                if a < k < b and '=' in l and not l.lstrip().startswith(';'):
                    key = l.split('=', 1)[0].strip()
                    if key.lower().startswith('movey.') and key[6:].lower() in [t.lower() for t in TYPES]:
                        print('  [%s] %s dropped (was %s)' % (r, key, l.split('=', 1)[1].strip()))
                        n += 1
                        continue
                keep.append(l)
            ini.lines = keep
        if ini._sec('Prompt')[0] is None:
            while ini.lines and ini.lines[-1] == '':
                ini.lines.pop()
            ini.lines += ['', '[Prompt]', 'Rows=' + ', '.join(rows), 'Gap=' + gap, '']
        else:
            ini.set('Prompt', 'Rows', ', '.join(rows))
            ini.set('Prompt', 'Gap', gap)
        print('  %d MoveY.<Type> key(s) dropped' % n)
        if dry:
            print('  (dry run - nothing written)')
            continue
        d = bdir or os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        bak = os.path.join(d, os.path.basename(path) + '.before-prompt-stack-' + time.strftime('%Y%m%d-%H%M%S'))
        shutil.copy2(path, bak)
        ini.save(path)
        print('  written; the old file is %s' % bak)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
