"""Offscreen OpenGL (moderngl, EGL) drawing of posed geometry: diffuse * (key + fill + rim) with the normal map and
its alpha as specular. Supersampled, then reduced."""
import io
import numpy as np
from PIL import Image
import moderngl

VS = """
#version 330
uniform mat4 mvp; uniform mat4 view;
in vec3 pos; in vec3 nrm; in vec3 tan; in vec3 bit; in vec2 uv; in vec4 col;
out vec3 vn; out vec3 vt; out vec3 vb; out vec2 vuv; out vec4 vcol; out vec3 vpos;
void main() {
  gl_Position = mvp * vec4(pos, 1.0);
  vn = mat3(view) * nrm; vt = mat3(view) * tan; vb = mat3(view) * bit;
  vpos = (view * vec4(pos, 1.0)).xyz; vuv = uv; vcol = col;
}
"""
FS = """
#version 330
uniform sampler2D dif; uniform sampler2D nmap; uniform int has_n; uniform int has_tan;
uniform float athr; uniform int atest; uniform float gloss; uniform float spec_k;
uniform vec3 key_dir; uniform vec3 key_col; uniform vec3 fill_dir; uniform vec3 fill_col;
uniform vec3 rim_dir; uniform vec3 rim_col; uniform vec3 amb;
in vec3 vn; in vec3 vt; in vec3 vb; in vec2 vuv; in vec4 vcol; in vec3 vpos;
out vec4 frag;
void main() {
  vec4 d = texture(dif, vuv) * vec4(vcol.rgb, 1.0) * vec4(1.0, 1.0, 1.0, vcol.a);
  if (atest == 1 && d.a * 255.0 < athr) discard;
  vec3 N = normalize(vn);
  float s_amt = 0.35;
  if (has_n == 1) {
    vec4 nm = texture(nmap, vuv);
    s_amt = nm.a;
    if (has_tan == 1) {
      vec3 t = nm.rgb * 2.0 - 1.0;
      N = normalize(normalize(vt) * t.x + normalize(vb) * t.y + N * t.z);
    }
  }
  if (!gl_FrontFacing) N = -N;
  vec3 V = normalize(-vpos);
  vec3 c = amb * d.rgb;
  vec3 dirs[3] = vec3[3](key_dir, fill_dir, rim_dir);
  vec3 cols[3] = vec3[3](key_col, fill_col, rim_col);
  for (int i = 0; i < 3; i++) {
    vec3 L = normalize(dirs[i]);
    float nl = max(dot(N, L), 0.0);
    c += cols[i] * d.rgb * nl;
    vec3 H = normalize(L + V);
    c += cols[i] * spec_k * s_amt * pow(max(dot(N, H), 0.0), gloss) * (nl > 0.0 ? 1.0 : 0.0);
  }
  // rim: grazing light from behind
  float fr = pow(1.0 - max(dot(N, V), 0.0), 3.0);
  c += rim_col * fr * 0.35 * max(dot(N, normalize(rim_dir)) + 0.3, 0.0);
  frag = vec4(c, d.a);
}
"""


def look_at(eye, target, up):
    f = target - eye; f = f / np.linalg.norm(f)
    s = np.cross(f, up); s = s / np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def perspective(fov_deg, aspect, near, far):
    f = 1 / np.tan(np.radians(fov_deg) / 2)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect; m[1, 1] = f
    m[2, 2] = (far + near) / (near - far); m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


class Renderer:
    def __init__(self, src, log=print):
        self.src, self.log = src, log
        self.ctx = moderngl.create_standalone_context(backend='egl')
        self.prog = self.ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.tex = {}
        white = self.ctx.texture((1, 1), 4, bytes([255, 255, 255, 255]))
        self.white = white
        self.flat = self.ctx.texture((1, 1), 4, bytes([128, 128, 255, 90]))

    def texture(self, path):
        if not path: return None
        p = path.replace('/', '\\').lower().lstrip('\\')
        if not p.startswith('textures\\'): p = 'textures\\' + p
        if p in self.tex: return self.tex[p]
        t = None
        if p in self.src:
            try:
                im = Image.open(io.BytesIO(self.src.read(p))).convert('RGBA')
                t = self.ctx.texture(im.size, 4, im.tobytes())
                t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
                t.anisotropy = 8.0
            except Exception as e:
                self.log('texture %s: %s' % (p, e))
        else:
            self.log('texture missing: %s' % p)
        self.tex[p] = t
        return t

    def draw(self, shapes, view, proj, size, ss=2, bg=(0, 0, 0, 0), lights=None):
        W, H = size[0] * ss, size[1] * ss
        fbo = self.ctx.simple_framebuffer((W, H), components=4, samples=4)
        fbo.use()
        fbo.clear(*[c / 255.0 for c in bg[:3]], bg[3] / 255.0, depth=1.0)
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.ctx.disable(moderngl.CULL_FACE)
        mvp = (proj @ view).astype('f4')
        P = self.prog
        P['mvp'].write(mvp.T.tobytes()); P['view'].write(view.astype('f4').T.tobytes())
        L = dict(key_dir=(-0.5, 0.6, 0.6), key_col=(1.05, 0.98, 0.9), fill_dir=(0.7, -0.1, 0.5),
                 fill_col=(0.32, 0.36, 0.42), rim_dir=(0.2, 0.5, -1.0), rim_col=(0.9, 0.85, 0.8),
                 amb=(0.16, 0.16, 0.18))
        L.update(lights or {})
        for k, v in L.items():
            P[k].value = tuple(v)
        P['dif'].value = 0; P['nmap'].value = 1
        blended = []
        for sh in shapes:
            if sh['af'] & 1 and not sh['af'] & 0x200:
                blended.append(sh); continue
            self._shape(sh)
        if blended:
            self.ctx.enable(moderngl.BLEND)
            self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
            for sh in blended: self._shape(sh)
            self.ctx.disable(moderngl.BLEND)
        out = self.ctx.simple_framebuffer((W, H), components=4)
        self.ctx.copy_framebuffer(out, fbo)
        im = Image.frombytes('RGBA', (W, H), out.read(components=4)).transpose(Image.FLIP_TOP_BOTTOM)
        if ss > 1: im = im.resize(size, Image.LANCZOS)
        # a framebuffer's release leaves its renderbuffers alive: 120 MB for each 720p picture (a film took 50 GB of memory)
        for f in (fbo, out):
            for r in (*f.color_attachments, f.depth_attachment): r.release()
            f.release()
        return im

    def _shape(self, sh):
        nv = len(sh['v'])
        z3 = np.zeros((nv, 3), 'f4')
        n = sh['n'] if sh['n'] is not None else z3 + (0, 0, 1)
        has_tan = sh['tan'] is not None and sh['bit'] is not None
        uv = sh['uv'] if sh['uv'] is not None else np.zeros((nv, 2))
        col = sh['col'] if sh['col'] is not None else np.ones((nv, 4))
        # FNV NIFs store "tangents" / "bitangents" swapped against the usual naming
        data = np.hstack([sh['v'], n, sh['bit'] if has_tan else z3, sh['tan'] if has_tan else z3, uv, col]).astype('f4')
        vbo = self.ctx.buffer(data.tobytes())
        ibo = self.ctx.buffer(sh['tris'].astype('u4').tobytes())
        vao = self.ctx.vertex_array(self.prog, [(vbo, '3f 3f 3f 3f 2f 4f', 'pos', 'nrm', 'tan', 'bit', 'uv', 'col')], ibo)
        d = self.texture(sh['tex'][0]) or self.white
        nm = self.texture(sh['tex'][1])
        d.use(0); (nm or self.flat).use(1)
        P = self.prog
        P['has_n'].value = 1 if nm else 0
        P['has_tan'].value = 1 if has_tan else 0
        P['atest'].value = 1 if sh['af'] & 0x200 else 0
        P['athr'].value = float(sh['at'])
        gl = (sh['mat'] or {}).get('gloss', 20.0) or 20.0
        P['gloss'].value = float(max(4.0, min(gl, 120.0)))
        P['spec_k'].value = 0.9
        vao.render(moderngl.TRIANGLES)
        vao.release(); vbo.release(); ibo.release()
