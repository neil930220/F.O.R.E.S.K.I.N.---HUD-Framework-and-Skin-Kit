#!/usr/bin/env python3
"""S.A.C.K. 1.2: write the right-click menu / amount picker / INSPECT window build scripts.

Owner request 2026-12-15 (Bald: "add right click to sack as well, and inspect, note, sack and bank can work without
other"): S.A.C.K. shows B.A.N.K.'s item menu (Ctx), amount picker (Amt) and INSPECT window (Isp) on the HUD. The look
is B.A.N.K.'s style A, taken once from its generated menus/prefabs/BANK/Frame_A.xml (chat/bank, tools/bank/gen_frame.py)
and written here as plain .gek inject scripts, so S.A.C.K. needs no B.A.N.K. file at run time. Icons point at S.A.C.K.'s
own copies (textures/FORESKIN/Addons/SACK/icons).

    python3 tools/sack/gen_pop.py [path/to/Frame_A.xml]

writes sack/NVSE/user_defined_functions/SACK/PopCtx.gek, PopAmt.gek, PopIsp.gek. Each inject stays under
15000 bytes (xNVSE's 16 KB format buffer); the INSPECT window's 16 stat rows go one an inject from one template.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'bank/menus/prefabs/BANK/Frame_A.xml'
OUT = HERE / 'sack/NVSE/user_defined_functions/SACK'
ROOT = 'HUDMainMenu/HSF_Root/SACK'
CHUNK = 360
ICONS = set()


def grab(s, name):
    i = s.index(f'<rect name="{name}">')
    depth = 0
    for m in re.finditer(r'<(/?)rect\b[^>]*>', s[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return s[i:i + m.end()]
    raise ValueError(name)


def fix(xml):
    def icon(m):
        ICONS.add(m.group(1))
        return 'FORESKIN\\Addons\\SACK\\icons\\' + m.group(1)
    xml = re.sub(r'FORESKIN\\Addons\\BANK\\icons\\([a-z_0-9]+\.dds)', icon, xml)
    assert not re.search(r'[;{}%&"]', xml.replace('"', '')), 'a character a .gek string cannot hold'
    return xml.replace('<font>2</font>', '<font>\x02</font>')


def lines(xml, var='sHSFXml', first=True, args=''):
    """Sv_Construct lines building xml into var; \x01 = a %g that takes args (the row number), \x02 = one that takes the
    font (fHSFPf, FONT below)."""
    out = []
    pos = 0
    while pos < len(xml):
        end = pos + CHUNK
        while end < len(xml) and xml[end - 1] == '\\':   # never end a string literal on a backslash
            end += 1
        part = xml[pos:end]
        pos = end
        esc = part.replace('"', '%q').replace('\x01', '%g').replace('\x02', '%g')
        a = ''.join(' ' + (args if c == '\x01' else 'fHSFPf') for c in part if c in '\x01\x02')
        op = '=' if first else '+='
        first = False
        out.append(f'\t{var} {op} Sv_Construct "{esc}"{a}')
    return out


HEAD = ('\t; S.A.C.K. 1.2 - written by tools/sack/gen_pop.py from B.A.N.K.\'s Frame_A.xml (style A), do not edit by hand.\n'
        '\t; Pop.gek calls it once, the first time the menu or the INSPECT window is needed (the tiles are not made at load).\n')


# the texts are made for game font 2; the font S.A.C.K. uses instead when the player picked one ([SACK] Font, or the
# skin's Text font option: a language's own font) - not its two usual ones, 3 and Bender
FONT = ['\tLet fHSFPf := GetUIFloat "HUDMainMenu/HSF_Root/SACK/_fnt"', '\tIf fHSFPf < 1 || fHSFPf == 3 || fHSFPf == 27',
        '\t\tLet fHSFPf := 2', '\tEndIf']


def write(name, body, decl):
    txt = '\n'.join(decl) + '\n\nBegin Function {}\n\n' + HEAD + '\n'.join(body) + '\n\nEnd\n'
    (OUT / name).write_bytes(txt.encode('ascii'))
    print(name, len(txt), 'bytes')


def main():
    s = SRC.read_text(encoding='ascii')
    ctx, amt, isp = (fix(grab(s, n)) for n in ('Ctx', 'Amt', 'Isp'))
    for n, x in (('Ctx', ctx), ('Amt', amt)):
        assert len(x) < 14000, (n, len(x))
        body = FONT + lines(x) + [f'\tInjectUIComponent "{ROOT}" "%z " sHSFXml', '\tSv_Destruct sHSFXml']
        write(f'Pop{n}.gek', body, ['String_Var sHSFXml', 'Float fHSFPf'])
    # the window without its rows, then the rows K0..K15 from K0's text
    i = isp.index('<rect name="Rows">')
    j = isp.index('<rect name="K0">')
    k = isp.index('<rect name="K1">')
    row = isp[j:k]
    m = grab(isp, 'K15')
    rows_end = isp.index(m) + len(m)
    shell = isp[:j] + isp[rows_end:]
    assert len(shell) < 14000 and '<rect name="Rows">' in shell, len(shell)
    tmpl = row.replace('<rect name="K0">', '<rect name="K\x01">', 1)
    # one row an inject (one tile a string, as everywhere in FORESKIN)
    body = FONT + lines(shell) + [f'\tInjectUIComponent "{ROOT}" "%z " sHSFXml', '\tLet iHSFI := 0', '\tWhile iHSFI < 16']
    body += ['\t' + ln for ln in lines(tmpl, args='iHSFI')]
    body += [f'\t\tInjectUIComponent "{ROOT}/Isp/Rows" "%z " sHSFXml', '\t\tLet iHSFI += 1', '\tLoop',
             '\tSv_Destruct sHSFXml']
    write('PopIsp.gek', body, ['String_Var sHSFXml', 'Int iHSFI', 'Float fHSFPf'])
    print('icons:', ' '.join(sorted(ICONS)))


if __name__ == '__main__':
    main()
