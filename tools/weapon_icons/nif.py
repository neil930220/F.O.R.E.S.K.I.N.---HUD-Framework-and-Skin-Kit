"""Just enough of the NIF 20.2.0.7 format (Fallout 3 / New Vegas) to get triangle geometry out."""
import struct
import numpy as np

class R:
    def __init__(self, d, p=0): self.d, self.p = d, p
    def u8(self): v = self.d[self.p]; self.p += 1; return v
    def u16(self): v, = struct.unpack_from('<H', self.d, self.p); self.p += 2; return v
    def u32(self): v, = struct.unpack_from('<I', self.d, self.p); self.p += 4; return v
    def i32(self): v, = struct.unpack_from('<i', self.d, self.p); self.p += 4; return v
    def f32(self): v, = struct.unpack_from('<f', self.d, self.p); self.p += 4; return v
    def fs(self, n): v = np.frombuffer(self.d, '<f4', n, self.p).copy(); self.p += 4 * n; return v
    def us(self, n): v = np.frombuffer(self.d, '<u2', n, self.p).copy(); self.p += 2 * n; return v
    def sstr(self): n = self.u8(); s = self.d[self.p:self.p + n]; self.p += n; return s
    def szstr(self): n = self.u32(); s = self.d[self.p:self.p + n]; self.p += n; return s.decode('cp1252', 'replace')

NODES = {'NiNode', 'BSFadeNode', 'BSValueNode', 'NiBillboardNode', 'BSOrderedNode', 'NiSwitchNode',
         'NiLODNode', 'BSMultiBoundNode', 'BSBlastNode', 'BSDamageStage', 'BSMasterParticleSystem'}
SHAPES = {'NiTriShape', 'NiTriStrips', 'BSLODTriShape', 'BSSegmentedTriShape'}

class Nif:
    def __init__(self, data):
        r = R(data)
        nl = data.index(b'\n'); r.p = nl + 1
        self.version = r.u32(); r.u8()
        self.user = r.u32(); nblocks = r.u32(); self.bsver = r.u32()
        r.sstr(); r.sstr(); r.sstr()
        ntypes = r.u16(); types = [r.szstr() for _ in range(ntypes)]
        self.types = [types[r.u16() & 0x7FFF] for _ in range(nblocks)]
        sizes = [r.u32() for _ in range(nblocks)]
        nstr = r.u32(); r.u32(); self.strings = [r.szstr() for _ in range(nstr)]
        ngroups = r.u32(); r.p += 4 * ngroups
        self.offs = []
        for s in sizes: self.offs.append(r.p); r.p += s
        self.data, self.sizes = data, sizes
        self.flags32 = self.bsver > 26
        # the scene root: the first node / shape (a few models start with BSXFlags or extra data - the Daniel's hat
        # ground model of STARS TTW, 2026-12-15)
        self.root = next((i for i, t in enumerate(self.types) if t in NODES or t in SHAPES), 0)
        if not self._sizes_add_up():
            self._fix_offsets()

    def _sizes_add_up(self):
        """the block sizes of the header end where the footer (roots) does: the end of the file"""
        if not self.offs: return True
        end = self.offs[-1] + self.sizes[-1]
        if end + 4 > len(self.data): return False
        n, = struct.unpack_from('<I', self.data, end)
        return end + 4 + 4 * n == len(self.data)

    def _fix_offsets(self):
        """a header whose geometry data sizes are wrong (the engine reads blocks one after the other and never uses
        them; Nuclear Sunset's Jet: 5992 bytes short): the real end of each NiTriShapeData / NiTriStripsData moves
        the blocks after it. Kept only when the sizes then add up"""
        offs0, sizes0 = list(self.offs), list(self.sizes)
        shift = 0
        try:
            for i, t in enumerate(self.types):
                self.offs[i] = offs0[i] + shift
                if t in ('NiTriShapeData', 'NiTriStripsData'):
                    real = self._geom_end(i) - self.offs[i]
                    shift += real - sizes0[i]; self.sizes[i] = real
            if self._sizes_add_up(): return
        except Exception:
            pass
        self.offs, self.sizes = offs0, sizes0

    def _geom_end(self, i):
        """where a NiTriShapeData / NiTriStripsData block really ends (geom() read to the end)"""
        r = R(self.data, self.offs[i]); typ = self.types[i]
        r.i32(); nv = r.u16(); r.u8(); r.u8()
        if r.u8(): r.p += 12 * nv
        vf = r.u16()
        if self.bsver > 34: r.u32()
        if r.u8():
            r.p += 12 * nv
            if vf & 4096: r.p += 24 * nv
        r.p += 16
        if r.u8(): r.p += 16 * nv
        if vf & 1: r.p += 8 * nv
        r.u16(); r.i32()
        nt = r.u16()
        if typ == 'NiTriShapeData':
            r.u32()
            if r.u8(): r.p += 6 * nt
            for _ in range(r.u16()):
                r.p += 2 * r.u16()
        else:
            ns = r.u16(); lens = [r.u16() for _ in range(ns)]
            if r.u8(): r.p += 2 * sum(lens)
        return r.p

    def s(self, i): return self.strings[i] if 0 <= i < len(self.strings) else ''

    def avobj(self, i):
        """name, flags, 4x4 local transform, children (for nodes) or data ref (for shapes)"""
        r = R(self.data, self.offs[i])
        name = self.s(r.i32()); ne = r.u32(); r.p += 4 * ne; r.i32()
        flags = r.u32() if self.flags32 else r.u16()
        t = r.fs(3); rot = r.fs(9).reshape(3, 3); sc = r.f32()
        np_ = r.u32(); r.p += 4 * np_; r.i32()
        m = np.eye(4); m[:3, :3] = rot.T * sc if False else rot * sc; m[:3, 3] = t
        typ = self.types[i]
        extra = None
        if typ in NODES:
            nc = r.u32(); extra = [r.i32() for _ in range(nc)]
        elif typ in SHAPES:
            extra = r.i32()
        return name, flags, m, extra

    def geom(self, i):
        """vertices (n,3) and triangles (m,3) of a NiTriShapeData / NiTriStripsData block"""
        r = R(self.data, self.offs[i]); typ = self.types[i]
        r.i32(); nv = r.u16(); r.u8(); r.u8()
        hasv = r.u8(); v = r.fs(3 * nv).reshape(-1, 3) if hasv else np.zeros((0, 3))
        vf = r.u16()
        if self.bsver > 34: r.u32()
        hasn = r.u8()
        if hasn:
            r.p += 12 * nv
            if vf & 4096: r.p += 24 * nv
        r.p += 16
        if r.u8(): r.p += 16 * nv
        nuv = (vf & 63) | ((vf & 1) if self.bsver else 0)
        nuv = 1 if (vf & 1) else 0
        r.p += 8 * nv * nuv
        r.u16(); r.i32()
        nt = r.u16()
        if typ == 'NiTriShapeData':
            r.u32()
            tris = r.us(3 * nt).reshape(-1, 3).astype(np.int64) if r.u8() else np.zeros((0, 3), np.int64)
        else:
            ns = r.u16(); lens = [r.u16() for _ in range(ns)]
            tris = []
            if r.u8():
                for L in lens:
                    pts = r.us(L)
                    for k in range(L - 2):
                        a, b, c = pts[k], pts[k + 1], pts[k + 2]
                        if a == b or b == c or a == c: continue
                        tris.append((a, b, c) if k % 2 == 0 else (a, c, b))
            tris = np.array(tris, np.int64).reshape(-1, 3)
        return v, tris

    def walk(self, skip=lambda name, typ: False):
        """yield (path, shape name, world-space vertices, triangles) for every visible shape"""
        roots = [0]
        out = []
        def rec(i, M, path):
            typ = self.types[i]
            if typ not in NODES and typ not in SHAPES: return
            name, flags, m, extra = self.avobj(i)
            if flags & 1: return  # hidden
            if skip(name, typ): return
            W = M @ m
            p = path + '/' + name
            if typ in NODES:
                for c in extra:
                    if c >= 0: rec(c, W, p)
            elif extra is not None and extra >= 0:
                v, t = self.geom(extra)
                if len(v) and len(t):
                    vw = (W[:3, :3] @ v.T).T + W[:3, 3]
                    out.append((p, typ, vw, t))
        rec(self.root, np.eye(4), '')
        return out


# ---------------------------------------------------------------- detail icons: normals, UVs, diffuse texture
PROPS_WITH_TEXSET = {'BSShaderPPLightingProperty', 'Lighting30ShaderProperty', 'BSShaderNoLightingProperty'}

def _props(self, i):
    r = R(self.data, self.offs[i])
    r.i32(); ne = r.u32(); r.p += 4 * ne; r.i32()
    r.u32() if self.flags32 else r.u16()
    r.p += 12 + 36 + 4
    n = r.u32()
    return [r.i32() for _ in range(n)]

def _texture(self, shape):
    """diffuse texture path of a shape (BSShaderPPLightingProperty -> BSShaderTextureSet[0]) or ''"""
    for p in _props(self, shape):
        if p < 0 or self.types[p] not in PROPS_WITH_TEXSET: continue
        r = R(self.data, self.offs[p])
        r.i32(); ne = r.u32(); r.p += 4 * ne; r.i32()
        r.u16(); r.u32(); r.u32(); r.u32(); r.f32()   # flags, shader type, shader flags 1 / 2, env map scale
        if self.types[p] == 'BSShaderNoLightingProperty':
            r.u32(); return r.szstr()                    # clamp mode, file name
        r.u32(); ts = r.i32()                            # clamp mode, texture set
        if ts >= 0 and self.types[ts] == 'BSShaderTextureSet':
            q = R(self.data, self.offs[ts]); n = q.i32()
            if n > 0: return q.szstr()
    return ''

def _alpha_tested(self, shape):
    return any(p >= 0 and self.types[p] == 'NiAlphaProperty' for p in _props(self, shape))

def _alpha_blended(self, shape):
    """True when the shape's NiAlphaProperty blends (flag bit 0) and does not test (bit 9): see-through, the way the
    game draws a plastic bag or glass - not cut at an alpha threshold (S.P.E.R.M., the Blood Draw Kit's bag)"""
    for p in _props(self, shape):
        if p >= 0 and self.types[p] == 'NiAlphaProperty':
            r = R(self.data, self.offs[p]); r.i32(); ne = r.u32(); r.p += 4 * ne; r.i32()
            f = r.u16()
            # additive (destination factor ONE: glows, sparks, energy fields) stays cut as before - drawn see-through
            # they became grey slabs (Shock Baton field, Radioactive Gore, Plasma Mine)
            return bool(f & 1) and not (f & 0x200) and (f >> 5) & 15 != 0
    return False

def _geom_full(self, i):
    """vertices, normals (or None), uvs (or None), triangles"""
    r = R(self.data, self.offs[i]); typ = self.types[i]
    r.i32(); nv = r.u16(); r.u8(); r.u8()
    v = r.fs(3 * nv).reshape(-1, 3) if r.u8() else np.zeros((0, 3))
    vf = r.u16()
    if self.bsver > 34: r.u32()
    nrm = None
    if r.u8():
        nrm = r.fs(3 * nv).reshape(-1, 3)
        if vf & 4096: r.p += 24 * nv
    r.p += 16
    if r.u8(): r.p += 16 * nv
    uv = r.fs(2 * nv).reshape(-1, 2) if vf & 1 else None
    self_p = r.p
    v2, tris = self.geom(i)
    return v, nrm, uv, tris

def shapes3d(self, skip=lambda name, typ: False):
    """every visible shape: dict(path, v (world), n (world, may be None), uv, tris, tex, alpha)"""
    out = []
    def rec(i, M, path):
        typ = self.types[i]
        if typ not in NODES and typ not in SHAPES: return
        name, flags, m, extra = self.avobj(i)
        if flags & 1 or skip(name, 'shape' if typ in SHAPES else typ): return
        W = M @ m; p = path + '/' + name
        if typ in NODES:
            for c in extra:
                if c >= 0: rec(c, W, p)
        elif extra is not None and extra >= 0:
            v, n, uv, t = _geom_full(self, extra)
            if len(v) and len(t):
                R3 = W[:3, :3]
                vw = (R3 @ v.T).T + W[:3, 3]
                nw = None
                if n is not None:
                    nw = (R3 @ n.T).T
                    nw /= np.maximum(np.linalg.norm(nw, axis=1, keepdims=True), 1e-9)
                out.append(dict(path=p, v=vw, n=nw, uv=uv, tris=t, tex=_texture(self, i), alpha=_alpha_tested(self, i), blend=_alpha_blended(self, i)))
    rec(self.root, np.eye(4), '')
    return out

Nif.shapes3d = shapes3d
