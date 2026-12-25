"""Writes a KF of our own: NIF 20.2.0.7, user 11, BS 34, one NiControllerSequence whose controlled blocks are
NiTransformInterpolators (constant, or with a NiTransformData of linear keys), and its NiTextKeyExtraData.

    w = Writer('SpecialIdle', stop=2.0, cycle=CLAMP)
    w.text = [(0.0, 'start'), (2.0, 'end')]
    w.add('Bip01 L Hand', prio=90, times=[...], trans=(n, 3) or (3,), rot=(n, 4) wxyz or (4,), scale=None)
    open(path, 'wb').write(w.bytes())

A part that is None is left to the node's rest value (-FLT_MAX in the file, as the game's own files do). check() walks
a file block by block and fails if any block is not exactly as long as its header entry says."""
import struct
import numpy as np
from scene import Nif, R

LOOP, REVERSE, CLAMP = 0, 1, 2
NONE = -3.4028234663852886e38
LINEAR = 1


def reduce_keys(t, v, tol, quat=False):
    """indices of the keys needed so that linear interpolation stays within tol (units, or degrees for quats)"""
    n = len(t)
    keep = {0, n - 1}
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2: continue
        f = ((t[a + 1:b] - t[a]) / (t[b] - t[a]))[:, None]
        if quat:
            d = float(np.clip(np.dot(v[a], v[b]), -1, 1)); th = np.arccos(d)
            if d < 0.5 and b - a > 1:                                   # more than a third of a turn: which way round would be left to the reader
                k = (a + b) // 2; keep.add(k); stack += [(a, k), (k, b)]; continue
            if th < 1e-4: x = v[a] + f * (v[b] - v[a])
            else: x = (np.sin((1 - f) * th) * v[a] + np.sin(f * th) * v[b]) / np.sin(th)
            x = x / np.linalg.norm(x, axis=1, keepdims=True)
            # chord length, not the dot product: float32 / arccos noise near 1 would read as 0.03 degrees
            err = np.degrees(4 * np.arcsin(np.clip(np.linalg.norm(x - v[a + 1:b], axis=1) / 2, 0, 1)))
        else:
            err = np.linalg.norm(v[a] + f * (v[b] - v[a]) - v[a + 1:b], axis=1)
        k = int(np.argmax(err))
        if err[k] > tol:
            k += a + 1; keep.add(k); stack += [(a, k), (k, b)]
    return sorted(keep)


class Writer:
    def __init__(self, name, stop, start=0.0, cycle=CLAMP, accum='Bip01', tol_t=0.004, tol_r=0.02):
        self.name, self.start, self.stop, self.cycle, self.accum = name, start, stop, cycle, accum
        self.tol_t, self.tol_r = tol_t, tol_r
        self.text, self.tracks = [], []

    def add(self, node, prio, times=None, trans=None, rot=None, scale=None, fine=False):
        """each of trans / rot / scale: None, one constant value, or one value per time; fine: a
        quarter of the usual tolerance when keys are left out"""
        if any(node.lower() == x[0].lower() for x in self.tracks):
            raise ValueError('two tracks for ' + node)
        self.tracks.append((node, prio, times, trans, rot, scale, 0.25 if fine else 1.0))

    def bytes(self):
        strings, sidx = [], {}

        def s(x):
            if x is None: return -1
            if x not in sidx: sidx[x] = len(strings); strings.append(x)
            return sidx[x]
        text = sorted(self.text, key=lambda k: k[0])
        low = [k[1].lower() for k in text]
        if low.count('start') != 1 or low.count('end') != 1:
            raise ValueError('text keys need one start and one end')
        blocks = [('NiControllerSequence', None)]
        entries = []
        for node, prio, times, trans, rot, scale, tol in self.tracks:
            head, data = self._interp(times, trans, rot, scale, tol)
            i = len(blocks)
            ref = i + 1 if data else -1
            blocks.append(('NiTransformInterpolator', head + struct.pack('<i', ref)))
            if data: blocks.append(('NiTransformData', data))
            entries.append((i, prio, node))
        tk = len(blocks)
        body = struct.pack('<iII', s(self.name), len(entries), 1)
        for i, prio, node in entries:
            body += struct.pack('<iiBiiiii', i, -1, prio, s(node), -1, s('NiTransformController'), -1, -1)
        body += struct.pack('<fiIfffiiH', 1.0, tk, self.cycle, 1.0, self.start, self.stop, -1, s(self.accum), 0)
        blocks[0] = ('NiControllerSequence', body)
        blocks.append(('NiTextKeyExtraData', struct.pack('<iI', -1, len(text))
                       + b''.join(struct.pack('<fi', t, s(x)) for t, x in text)))
        types = []
        for t, _ in blocks:
            if t not in types: types.append(t)
        enc = [x.encode('cp1252') for x in strings]
        out = b'Gamebryo File Format, Version 20.2.0.7\n' + struct.pack('<IBIII', 0x14020007, 1, 11, len(blocks), 34)
        out += b'\x01\x00' * 3                                              # author, process script, export script
        out += struct.pack('<H', len(types))
        out += b''.join(struct.pack('<I', len(t)) + t.encode() for t in types)
        out += b''.join(struct.pack('<H', types.index(t)) for t, _ in blocks)
        out += b''.join(struct.pack('<I', len(b)) for _, b in blocks)
        out += struct.pack('<II', len(enc), max(map(len, enc)))
        out += b''.join(struct.pack('<I', len(x)) + x for x in enc)
        out += struct.pack('<I', 0)                                         # groups
        out += b''.join(b for _, b in blocks)
        return out + struct.pack('<Ii', 1, 0)                               # footer: one root, block 0

    def _interp(self, times, trans, rot, scale, tol=1.0):
        t = None if times is None else np.asarray(times, float)
        if t is not None and (len(t) < 2 or np.any(np.diff(t) <= 0)):
            raise ValueError('key times must rise')
        head, parts, keyed = b'', {}, False
        for k, v, dim in (('t', trans, 3), ('r', rot, 4), ('s', scale, 1)):
            if v is None:
                head += struct.pack('<%df' % dim, *[NONE] * dim); parts[k] = None; continue
            v = np.asarray(v, float)
            if not np.all(np.isfinite(v)): raise ValueError('not a number in a track')
            const = v.ndim == (0 if dim == 1 else 1)
            v = v.reshape(-1, dim)
            if k == 'r':
                v = v / np.linalg.norm(v, axis=1, keepdims=True)
                for i in range(1, len(v)):                                  # the short way round
                    if np.dot(v[i], v[i - 1]) < 0: v[i] = -v[i]
            if not const and (t is None or len(v) != len(t)): raise ValueError('one value per key time')
            keys = [0] if const else reduce_keys(t, v, tol * (self.tol_r if k == 'r' else self.tol_t), k == 'r')
            if len(keys) == 2 and np.abs(v[keys[0]] - v[keys[1]]).max() < 1e-6: keys = [0]
            head += struct.pack('<%df' % dim, *v[0])
            if len(keys) > 1: parts[k] = (keys, v); keyed = True
            else: parts[k] = ([0], v)
        if not keyed: return head, None
        data = b''
        for k in 'rts':
            p = parts[k]
            if p is None: data += struct.pack('<I', 0); continue
            keys, v = p
            tt = [float(t[i]) for i in keys]                                # a still part keeps one key
            data += struct.pack('<II', len(keys), LINEAR)
            data += b''.join(struct.pack('<%df' % (1 + v.shape[1]), a, *v[i]) for a, i in zip(tt, keys))
        return head, data


def check(data):
    """every block of a KF read to its end: {block type: count}; raises where a length does not match"""
    n = Nif(data)
    if (n.version, n.user, n.bsver) != (0x14020007, 11, 34): raise ValueError('version %x %d %d' % (n.version, n.user, n.bsver))
    if not n._sizes_add_up(): raise ValueError('block sizes do not end at the footer')
    seen = {}

    def group(r, size):
        c = r.u32()
        if c:
            typ = r.u32(); r.p += c * 4 * (1 + size * {1: 1, 2: 3, 5: 1}.get(typ, 1) + (3 if typ == 3 else 0))
    for i, typ in enumerate(n.types):
        r = R(data, n.offs[i])
        if typ == 'NiControllerSequence':
            r.i32(); c = r.u32(); r.p += 4 + 29 * c + 32; c = r.u16(); r.p += 4 * c
        elif typ == 'NiTransformInterpolator':
            r.p += 32
            d = r.i32()
            if d >= 0 and n.types[d] != 'NiTransformData': raise ValueError('interpolator %d -> %s' % (i, n.types[d]))
        elif typ == 'NiTransformData':
            c = r.u32()
            if c:
                rt = r.u32()
                if rt == 4:
                    for _ in range(3): group(r, 1)
                else: r.p += c * (20 + (12 if rt == 3 else 0))
            group(r, 3); group(r, 1)
        elif typ == 'NiTextKeyExtraData':
            r.i32(); c = r.u32(); r.p += 8 * c
        else:
            seen[typ] = seen.get(typ, 0) + 1; continue                      # not one of ours: length not checked
        if r.p != n.offs[i] + n.sizes[i]:
            raise ValueError('block %d %s: read %d of %d bytes' % (i, typ, r.p - n.offs[i], n.sizes[i]))
        seen[typ] = seen.get(typ, 0) + 1
    return seen
