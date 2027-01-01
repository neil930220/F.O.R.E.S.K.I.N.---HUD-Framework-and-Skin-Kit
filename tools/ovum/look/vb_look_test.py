"""0.60: in Vault Boy mode the letter key (Key picture, Ab on skill cards, Lt on S.P.E.C.I.A.L. rows) hides.
Checks look_skills.xml: each such tile's <visible> reads _vb of a tile that has a _vb trait, equal to 0; 0.60.1: Vb above VbWell."""
import re, sys, xml.etree.ElementTree as ET

def main(path='look_skills.xml'):
    s = open(path, encoding='utf-8', errors='replace').read()
    s = re.sub(r'<\?xml.*?\?>', '', s)
    s = re.sub(r'&(?!amp;|lt;|gt;|quot;|apos;)', '&amp;', s)
    root = ET.fromstring('<r>' + s + '</r>')
    par = {c: p for p in root.iter() for c in p}
    bad, n = [], 0
    for el in root.iter():
        if el.tag not in ('image', 'text') or el.get('name') not in ('Key', 'Ab', 'Lt'):
            continue
        n += 1
        v = el.find('visible')
        cp = v.find('copy') if v is not None else None
        if cp is None or cp.get('trait') != '_vb' or (v.findtext('eq') or '').strip() != '0':
            bad.append((el.get('name'), 'visible is not _vb eq 0')); continue
        src = cp.get('src')
        if src == 'parent()':
            t = par[el]
        else:
            m = re.match(r'sibling\((\w+)\)', src)
            t = next((c for c in par[el] if c.get('name') == m.group(1)), None) if m else None
        if t is None or t.find('_vb') is None:
            bad.append((el.get('name'), 'source %s has no _vb' % src))
    # 0.60.1: the game's drawing Vb lies above its dark well VbWell (the same depth drew either one on top)
    for p in root.iter():
        kids = {c.get('name'): c for c in p if c.tag == 'image'}
        if 'Vb' in kids and 'VbWell' in kids:
            n += 1
            dv, dw = (float(kids[k].findtext('depth') or 0) for k in ('Vb', 'VbWell'))
            if dv <= dw:
                bad.append(('Vb', 'depth %g not above VbWell %g in %s' % (dv, dw, p.get('name'))))
    for b in bad:
        print('FAIL', *b)
    print('vb_look_test: %d letter tiles, %d failed' % (n, len(bad)))
    return 1 if bad or n == 0 else 0

if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
