"""A small ray marcher for soft shapes (numba): the heart of the chest scan and the face on the small monitor.

A shape is a numba function scene(x, y, z, P) -> (distance, material) in its own units, x right, y DOWN, z towards the
viewer, P = a float array of parameters. gbuf() looks at it straight from the front (optionally with a little
perspective) and gives depth, normal, material, ambient occlusion and the hit point; the colours are done in numpy."""
import math

import numpy as np
from numba import njit, prange

F = dict(fastmath=True)


@njit(**F)
def clamp(x, a, b):
    return a if x < a else b if x > b else x


@njit(**F)
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


@njit(**F)
def smax(a, b, k):
    return -smin(-a, -b, k)


@njit(**F)
def sphere(x, y, z, cx, cy, cz, r):
    x -= cx
    y -= cy
    z -= cz
    return math.sqrt(x * x + y * y + z * z) - r


@njit(**F)
def ell(x, y, z, cx, cy, cz, rx, ry, rz):
    x = (x - cx)
    y = (y - cy)
    z = (z - cz)
    k0 = math.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2)
    k1 = math.sqrt((x / (rx * rx)) ** 2 + (y / (ry * ry)) ** 2 + (z / (rz * rz)) ** 2)
    if k1 < 1e-9:
        return -min(rx, ry, rz)
    return k0 * (k0 - 1.0) / k1


@njit(**F)
def rot(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return c * x + s * y, -s * x + c * y


@njit(**F)
def cap(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    """capsule from a to b, radius ra .. rb"""
    px, py, pz = x - ax, y - ay, z - az
    dx, dy, dz = bx - ax, by - ay, bz - az
    t = clamp((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz + 1e-12), 0.0, 1.0)
    px -= dx * t
    py -= dy * t
    pz -= dz * t
    return math.sqrt(px * px + py * py + pz * pz) - (ra + (rb - ra) * t)


@njit(**F)
def rbox(x, y, z, cx, cy, cz, hx, hy, hz, r):
    qx, qy, qz = abs(x - cx) - hx + r, abs(y - cy) - hy + r, abs(z - cz) - hz + r
    ox, oy, oz = max(qx, 0.0), max(qy, 0.0), max(qz, 0.0)
    return math.sqrt(ox * ox + oy * oy + oz * oz) + min(max(qx, max(qy, qz)), 0.0) - r


@njit(**F)
def torus_arc(x, y, z, cx, cy, cz, R, r):
    """ring in the x / y plane"""
    x -= cx
    y -= cy
    z -= cz
    q = math.sqrt(x * x + y * y) - R
    return math.sqrt(q * q + z * z) - r


def marcher(scene):
    @njit(parallel=True, fastmath=True)
    def go(P, w, h, x0, y0, sx, sy, zt, zb, persp, steps, aostep):
        """w x h rays over x0 .. x0 + w * sx; from z = zt down to zb. persp > 0: the camera stands at that distance"""
        dep = np.full((h, w), 1e9)
        mat = np.zeros((h, w), np.int64)
        nor = np.zeros((h, w, 3))
        ao = np.ones((h, w))
        pos = np.zeros((h, w, 3))
        for j in prange(h):
            for i in range(w):
                px, py = x0 + (i + 0.5) * sx, y0 + (j + 0.5) * sy
                if persp > 0:
                    dx, dy, dz = px, py, -persp
                    l = math.sqrt(dx * dx + dy * dy + dz * dz)
                    dx, dy, dz = dx / l, dy / l, dz / l
                    ox, oy, oz = 0.0, 0.0, persp
                    t = (persp - zt) / -dz
                else:
                    dx, dy, dz = 0.0, 0.0, -1.0
                    ox, oy, oz = px, py, zt
                    t = 0.0
                hit = False
                x = y = z = 0.0
                m = 0
                for s in range(steps):
                    x, y, z = ox + dx * t, oy + dy * t, oz + dz * t
                    d, m = scene(x, y, z, P)
                    if d < 0.0008 * (abs(zt) + 1):
                        hit = True
                        break
                    t += d * 0.8
                    if z < zb:
                        break
                if not hit:
                    continue
                e = 0.0012 * (abs(zt) + 1)
                nx = scene(x + e, y, z, P)[0] - scene(x - e, y, z, P)[0]
                ny = scene(x, y + e, z, P)[0] - scene(x, y - e, z, P)[0]
                nz = scene(x, y, z + e, P)[0] - scene(x, y, z - e, P)[0]
                l = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
                nx, ny, nz = nx / l, ny / l, nz / l
                o = 0.0
                sc = 1.0
                for q in range(1, 6):
                    hh = aostep * q
                    o += (hh - scene(x + nx * hh, y + ny * hh, z + nz * hh, P)[0]) * sc
                    sc *= 0.72
                ao[j, i] = clamp(1.0 - 1.6 * o / (aostep * 5), 0.0, 1.0)
                dep[j, i] = z
                mat[j, i] = m
                nor[j, i, 0], nor[j, i, 1], nor[j, i, 2] = nx, ny, nz
                pos[j, i, 0], pos[j, i, 1], pos[j, i, 2] = x, y, z
        return dep, mat, nor, ao, pos

    @njit(parallel=True, fastmath=True)
    def shadow(P, pos, mat, lx, ly, lz, tmax, k):
        """soft shadow towards the light"""
        h, w = mat.shape
        out = np.ones((h, w))
        for j in prange(h):
            for i in range(w):
                if mat[j, i] == 0:
                    continue
                x, y, z = pos[j, i]
                res = 1.0
                t = tmax * 0.02
                for s in range(48):
                    d = scene(x + lx * t, y + ly * t, z + lz * t, P)[0]
                    res = min(res, k * d / t)
                    t += clamp(d, tmax * 0.004, tmax * 0.08)
                    if res < 0.003 or t > tmax:
                        break
                out[j, i] = clamp(res, 0.0, 1.0)
        return out
    return go, shadow
