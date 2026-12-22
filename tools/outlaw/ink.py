"""Drawing helpers: vector shapes through skia, then wear (chips, dry ink, paper grain) from noise. Everything the skin shows is
drawn here or in art.py; nothing comes from another game."""
import numpy as np
import skia
from PIL import Image
from scipy import ndimage as ndi

SS = 4


def noise(h, w, scale, seed, octaves=3):
    """smooth noise with mean 0 and spread about 1; scale = size of the largest blobs in pixels"""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        s = max(scale / 2 ** o, 1.0)
        g = r.normal(0, 1, (int(h / s) + 4, int(w / s) + 4)).astype(np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        out += amp * ndi.map_coordinates(g, [yy / s + 1, xx / s + 1], order=1)
        tot += amp * amp
        amp *= 0.6
    out /= np.sqrt(tot)
    return out / max(out.std(), 1e-3)


def svg(body, w, h, ss=SS, box=None):
    """coverage (0 .. 1) of white-on-nothing SVG drawn w x h, ss times larger"""
    box = box or (0, 0, w, h)
    t = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%g %g %g %g" fill="#fff" stroke="none">%s</svg>' % (
        w * ss, h * ss, *box, body)
    raw = t.encode()                                       # skia only looks at the bytes: they have to stay
    d = skia.SVGDOM.MakeFromStream(skia.MemoryStream(raw))
    assert d is not None, body[:80]
    a = np.zeros((h * ss, w * ss, 4), np.uint8)
    s = skia.Surface(a)
    d.setContainerSize(skia.Size(w * ss, h * ss))
    s.getCanvas().clear(0)
    d.render(s.getCanvas())
    s.flushAndSubmit()
    return a[..., 3].astype(np.float32) / 255


def down(a, ss=SS):
    h, w = a.shape[0] // ss, a.shape[1] // ss
    return a[:h * ss, :w * ss].reshape(h, ss, w, ss, *a.shape[2:]).mean((1, 3))


def worn(a, seed, amount=0.5, ss=SS, scale=9):
    """a line drawn with a dry pen: thinner and fainter in places, a few gaps"""
    h, w = a.shape
    n = noise(h, w, scale * ss, seed, 4)
    f = noise(h, w, 1.6 * ss, seed + 1, 2)
    k = np.clip(1.05 - amount * np.clip(n * 0.55 + f * 0.45 + 0.1, 0, 2.2), 0.12, 1)
    return a * k


def flat(al, rgb=(255, 255, 255)):
    h, w = al.shape
    out = np.empty((h, w, 4), np.float32)
    out[..., :3] = rgb
    out[..., 3] = al * 255
    return out


def over(under, top):
    """two straight-alpha pictures (float, 0 .. 255) of one size"""
    a, b = under[..., 3:] / 255, top[..., 3:] / 255
    al = b + a * (1 - b)
    rgb = (top[..., :3] * b + under[..., :3] * a * (1 - b)) / np.maximum(al, 1e-4)
    return np.dstack([rgb, al * 255])


def shade(a, r, k):
    """a soft dark rim round a shape (coverage), r = blur in its own pixels"""
    return np.clip(ndi.gaussian_filter(a, r) * k, 0, 1)


def pic(a):
    return Image.fromarray(np.asarray(a).clip(0, 255).round().astype('uint8'), 'RGBA')


def inked(body, w, h, seed, box=None, wear=0.18, rim=0.0, rim_r=1.4):
    """a white picture of an SVG, a little worn; rim = strength of a dark edge behind it"""
    a = svg(body, w, h, box=box)
    a = down(worn(a, seed, wear, scale=5))
    out = flat(a)
    if rim:
        out = over(flat(np.maximum(shade(a, rim_r, rim), shade(a, rim_r * 2.2, rim * 0.6)), (0, 0, 0)), out)
    return pic(out)
