"""Writes a Fallout 3 / New Vegas NIF (20.2.0.7, user 11, stream 34) of nodes and plain shapes, nothing but numpy needed.

node(name, at, rot, kids)          rot: 3x3 for column vectors
shape(name, v, n, uv, tris, tex=(diffuse, normal), gloss, spec, emit)
save(path, root, strings=None)     root: a node, written as a BSFadeNode"""
import struct
import numpy as np

F1, F2 = 0x82000001, 0x1                                                # specular, remappable textures, z test | z write


def node(name, at=(0, 0, 0), rot=None, kids=()): return dict(name=name, at=np.asarray(at, float), rot=np.eye(3) if rot is None else np.asarray(rot, float), kids=list(kids))


def shape(name, v, n, uv, tris, tex, gloss=30.0, spec=(0.8, 0.78, 0.74), emit=(0, 0, 0)):
    return dict(name=name, v=np.asarray(v, 'f4'), n=np.asarray(n, 'f4'), uv=np.asarray(uv, 'f4'), tris=np.asarray(tris, 'u2'), tex=tex, gloss=gloss, spec=spec, emit=emit)


def tangents(v, n, uv, t):
    """(along v, along u): the order in which these files keep them"""
    e1, e2 = v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]; d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    s = np.where(d1[:, :1] * d2[:, 1:] - d2[:, :1] * d1[:, 1:] >= 0, 1.0, -1.0); unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
    out = []
    for w in ((d1[:, :1] * e2 - d2[:, :1] * e1) * s, (d2[:, 1:] * e1 - d1[:, 1:] * e2) * s):
        a = np.zeros(v.shape); [np.add.at(a, t[:, k], unit(w)) for k in range(3)]; a = a - n * (a * n).sum(1, keepdims=True)
        bad = np.linalg.norm(a, axis=1) < 1e-6
        if bad.any(): a[bad] = np.cross(n[bad], np.where(np.abs(n[bad][:, :1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]]))
        out.append(unit(a).astype('f4'))
    return out


def save(path, root, strings=None, tan=None):
    names, types, blocks = list(strings or []), [], []
    def s(q):
        if q not in names: names.append(q)
        return names.index(q)
    def new(typ): types.append(typ); blocks.append(None); return len(blocks) - 1
    f = lambda a: np.asarray(a, '<f4').tobytes()
    def av(o, props): return struct.pack('<iIiI', s(o['name']), 0, -1, 0x8000E) + f(o.get('at', np.zeros(3))) + f(o.get('rot', np.eye(3))) + f(1) + struct.pack('<I%di' % len(props), len(props), *props) + struct.pack('<i', -1)
    def put(o, top=False):
        if 'kids' in o:
            i = new('BSFadeNode' if top else 'NiNode'); k = [put(q) for q in o['kids']]
            blocks[i] = av(o, ()) + struct.pack('<I%di' % len(k), len(k), *k) + struct.pack('<I', 0); return i
        i, sh, ts, m, d = [new(t) for t in ('NiTriShape', 'BSShaderPPLightingProperty', 'BSShaderTextureSet', 'NiMaterialProperty', 'NiTriShapeData')]
        blocks[i] = av(o, (sh, m)) + struct.pack('<iiIiB', d, -1, 0, 0, 0)
        blocks[sh] = struct.pack('<iIiHIIIfIififf', -1, 0, -1, 1, 1, F1, F2, 1.0, 3, ts, 0.0, 0, 4.0, 1.0)
        tx = [q.encode() for q in o['tex']] + [b''] * (6 - len(o['tex'])); blocks[ts] = struct.pack('<i', 6) + b''.join(struct.pack('<I', len(q)) + q for q in tx)
        blocks[m] = struct.pack('<iIi', s(o['name'] + 'Mat'), 0, -1) + f(o['spec']) + f(o['emit']) + f([o['gloss'], 1, 1])
        v, n, uv, t = o['v'], o['n'], o['uv'], o['tris']; nv = len(v); assert nv < 65536 and len(t) * 3 < 2 ** 31
        a, b = (tan or {}).get(o['name']) or tangents(v.astype(float), n.astype(float), uv.astype(float), t.astype(int)); c = (v.min(0) + v.max(0)) / 2; r = np.linalg.norm(v - c, axis=1).max()
        blocks[d] = struct.pack('<iHBBB', 0, nv, 0, 0, 1) + f(v) + struct.pack('<HB', 0x1001, 1) + f(n) + f(a) + f(b) + f(c) + f(r) + b'\0' + f(uv) + struct.pack('<Hi', 0x4000, -1) \
            + struct.pack('<HIB', len(t), 3 * len(t), 1) + t.astype('<u2').tobytes() + struct.pack('<H', 0)
        return i
    put(root, True); kinds = list(dict.fromkeys(types)); q = lambda x: struct.pack('<I', len(x)) + x.encode()
    out = b'Gamebryo File Format, Version 20.2.0.7\n' + struct.pack('<IBIII', 0x14020007, 1, 11, len(blocks), 34) + b'\1\0' * 3 + struct.pack('<H', len(kinds)) + b''.join(map(q, kinds)) \
        + struct.pack('<%dH' % len(types), *[kinds.index(t) for t in types]) + struct.pack('<%dI' % len(blocks), *map(len, blocks)) + struct.pack('<II', len(names), max(map(len, names))) + b''.join(map(q, names)) \
        + struct.pack('<I', 0) + b''.join(blocks) + struct.pack('<Ii', 1, 0)
    open(path, 'wb').write(out); return len(out)
