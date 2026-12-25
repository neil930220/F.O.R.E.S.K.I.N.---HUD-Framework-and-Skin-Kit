"""Pictures of a model file by itself: show.py MODFOLDER squeeze OUT.jpg [yaw,pitch[,distance[,x,y,z]] ...] [press=0..1]"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import gl, pose, scene


class Files:
    def __init__(self, top): self.top = top; self.own = {os.path.relpath(os.path.join(d, f), top).replace('/', '\\').lower(): os.path.join(d, f) for d, _, fs in os.walk(top) for f in fs}
    def __contains__(self, k): return k.lower() in self.own
    def read(self, k): return open(self.own[k.lower()], 'rb').read()


def shapes(m):
    m.update(); out = []
    for s in m.shapes:
        W = s.node.world; r = lambda a: a @ W[:3, :3].T
        out.append(dict(v=r(s.v) + W[:3, 3], n=r(s.n), tan=r(s.tan), bit=r(s.bit), uv=s.uv, col=None, tris=s.tris, tex=s.tex, af=0, at=128, mat=s.mat, name=s.name))
    return out


def main():
    src = Files(sys.argv[1]); m = scene.Model(src.read('meshes\\JERK\\%s.nif' % sys.argv[2])); press = [float(a[6:]) for a in sys.argv if a.startswith('press=')]
    if press:
        import squeeze
        for k, (p, q, _) in squeeze.parts(m.byname['##jerklever'].rest, press[0]).items():
            if k.lower() in m.byname: n = m.byname[k.lower()]; n.local[:3, 3] = p; n.local[:3, :3] = scene.quat_mat(q)
    views = [[float(x) for x in a.split(',')] for a in sys.argv[4:] if '=' not in a] or [(0, 8), (35, 15), (-35, 15), (180, 5)]; rd = gl.Renderer(src); geo = shapes(m); W = Image.new('RGB', (800 * min(len(views), 2), 1000 * ((len(views) + 1) // 2)))
    for i, v in enumerate(views):
        yaw, pitch, dist = v[0], v[1], v[2] if len(v) > 2 else 34; c = np.array(v[3:6] if len(v) > 5 else (0.6, 0, -.3)); a, b = np.radians(yaw), np.radians(pitch)
        eye = c + dist * np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)])
        W.paste(rd.draw(geo, gl.look_at(eye, c, np.array([0, 0, 1.0])), gl.perspective(24, .8, 1, 200), (800, 1000), bg=(96, 104, 112, 255), lights=dict(key_dir=(-0.5, 0.6, 0.6), amb=(.24, .24, .26), fill_col=(.45, .48, .52))).convert('RGB'), (800 * (i % 2), 1000 * (i // 2)))
    W.save(sys.argv[3], quality=90)


if __name__ == '__main__': main()
