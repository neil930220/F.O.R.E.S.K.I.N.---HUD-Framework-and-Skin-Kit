#!/usr/bin/env python3
"""Widgets that sit beside a stacked row follow it (StackWith=, FORESKIN 1.4.0 prompt stack).

After tools/prompt_stack_migrate.py the rows of the stack got one Y and lost their MoveY.<Type>; a widget beside a
row (the lock badge beside the lock row) stayed where it was. This gives it StackWith=<row>[, <row2>] (it then
moves down with that row while the row shows) and changes its MoveY.<Type> so that, for every type where it had
the row's own place, it keeps the same distance to the row as before:
    MoveY.T(new) = MoveY.T(old) - (rowY(old) - rowY(new)) - rowMoveY.T(old)       (pixels at BaseHeight)
The old row values come from the skin.ini before the stack migration (--before). Only types where the row had its
own MoveY.<Type> are changed (there the row was really used).

  python3 tools/prompt_stack_follow.py --before OLD.ini --follow TgtBadge=TgtLock
        --follow "TgtBadgeKey=TgtKeyHave,TgtKeyNeed" [--dry-run] [--backup-dir DIR] skin.ini
(the first row named is the one whose old place is used)
"""
import os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prompt_anchor_migrate import Ini, TYPES, fmt, num  # noqa: E402


def offset_px(expr, unit):
    """the number part of 'TgtPromptY + 92u' / 'TgtPromptY - 133' in pixels"""
    m = re.match(r'^\s*TgtPromptY\s*(?:([+-])\s*([0-9.]+)\s*(u|px)?)?\s*$', expr or '', re.I)
    if not m:
        return None
    if not m.group(1):
        return 0.0
    v = float(m.group(2)) * (unit if (m.group(3) or '').lower() == 'u' else 1.0)
    return v if m.group(1) == '+' else -v


def main(argv):
    before, follows, dry, bdir, files = None, [], False, None, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--before':
            i += 1
            before = argv[i]
        elif a == '--follow':
            i += 1
            w, rows = argv[i].split('=', 1)
            follows.append((w.strip(), [r.strip() for r in rows.split(',') if r.strip()]))
        elif a == '--dry-run':
            dry = True
        elif a == '--backup-dir':
            i += 1
            bdir = argv[i]
        else:
            files.append(a)
        i += 1
    if not before or not follows or not files:
        print(__doc__)
        return 1
    old = Ini(before)
    for path in files:
        ini = Ini(path)
        base = num(ini.get('Skin', 'BaseHeight'), 960) or 960
        unit = base / 960.0
        print('%s: (1u = %s px)' % (path, fmt(unit)))
        for w, rows in follows:
            r = rows[0]
            o_old, o_new = offset_px(old.get(r, 'Y'), unit), offset_px(ini.get(r, 'Y'), unit)
            if o_old is None or o_new is None:
                print('  [%s]: [%s] Y is not "TgtPromptY +/- n" - skipped' % (w, r))
                continue
            shift = o_old - o_new
            for t in TYPES:
                rm = old.get(r, 'MoveY.' + t)
                if rm in (None, ''):
                    continue
                cur = ini.get(w, 'MoveY.' + t)
                new = fmt(num(cur) - shift - num(rm))
                print('  [%s] MoveY.%s: %s -> %s' % (w, t, cur if cur is not None else '(none)', new))
                ini.set(w, 'MoveY.' + t, new)
            ini.set(w, 'StackWith', ', '.join(rows))
            print('  [%s] StackWith=%s' % (w, ', '.join(rows)))
        if dry:
            print('  (dry run - nothing written)')
            continue
        d = bdir or os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        bak = os.path.join(d, os.path.basename(path) + '.before-stack-follow-' + time.strftime('%Y%m%d-%H%M%S'))
        shutil.copy2(path, bak)
        ini.save(path)
        print('  written; the old file is %s' % bak)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
