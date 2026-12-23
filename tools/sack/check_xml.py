#!/usr/bin/env python3
"""Check the XML that sack/.../SACK/Build.gek injects, without the game: every Sv_Construct format string is filled
with sample values (%q -> ", %g -> 1, %z -> the other string variable when it holds XML) and each InjectUIComponent
payload is parsed as XML. Finds tags that do not close and the like.   python3 tools/sack/check_xml.py"""
import re, sys, xml.etree.ElementTree as ET, os
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '../../sack/NVSE/user_defined_functions/SACK/Build.gek')
vars_, n, bad = {}, 0, 0
for ln, line in enumerate(open(path, encoding='latin-1'), 1):
    code = line.strip()
    m = re.match(r'(sHSF\w+)\s*(\+?=)\s*Sv_Construct\s+"(.*)"(.*)$', code)
    if m:
        name, op, fmt, args = m.groups()
        args = re.findall(r'\((?:[^()]|\([^()]*\))*\)|\S+', args.split(';')[0])
        out, i = '', 0
        for tok in re.split(r'(%[qgz])', fmt):
            if tok == '%q':
                out += '"'
            elif tok == '%g':
                out += '1'; i += 1
            elif tok == '%z':
                out += vars_.get(args[i], 'S') if i < len(args) else 'S'; i += 1
            else:
                out += tok
        if i != len(args):
            print('line %d: %d values for %d places' % (ln, len(args), i)); bad += 1
        vars_[name] = (vars_.get(name, '') if op == '+=' else '') + out
        continue
    m = re.match(r'InjectUIComponent\s+"[^"]*"\s+"%z ?"\s+(sHSF\w+)', code)
    if m:
        n += 1
        try:
            root = ET.fromstring(vars_[m.group(1)])
            print('line %d: ok  <%s name=%s> %d children, %d chars' % (ln, root.tag, root.get('name'), len(root), len(vars_[m.group(1)])))
        except ET.ParseError as e:
            bad += 1
            print('line %d: BAD XML (%s)\n   %s' % (ln, e, vars_[m.group(1)]))
print('%d payloads, %d problems' % (n, bad))
if not n:
    print("no InjectUIComponent found - nothing was checked")
sys.exit(1 if bad or not n else 0)
