"""Add a dark outline to white compass marker icons, so they read on bright skies.

    python3 outline.py <in dir with 1..19.dds (white DXT3, alpha = icon)> <out dir> [radius px]

The icon is shrunk a little to leave room, then an outline is grown around it. Output is uncompressed
A8R8G8B8 .dds: colour white on the icon, black on the outline. The HUD tint multiplies the colour, so the
fill takes the marker colour and the outline stays black. Also writes preview.png.
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageFilter

SIZE = 128


def read_dxt3_alpha(path):
	d = open(path, 'rb').read()
	H, W = struct.unpack_from('<II', d, 12)
	data = d[128:]
	A = np.zeros((H, W), np.uint8)
	k = 0
	for by in range(0, H, 4):
		for bx in range(0, W, 4):
			blk = data[k:k + 8]; k += 16
			for i in range(16):
				v = (blk[i // 2] >> (4 * (i & 1))) & 15
				A[by + i // 4, bx + i % 4] = v * 17
	return Image.fromarray(A, 'L')


def write_argb(path, rgba):
	W, H = rgba.size
	a = np.asarray(rgba, np.uint8)
	bgra = a[:, :, [2, 1, 0, 3]].tobytes()
	hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x100F, H, W, W * 4, 0, 0)
	pf = struct.pack('<II4sIIIII', 32, 0x41, b'\0\0\0\0', 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000)
	caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
	open(path, 'wb').write(hdr + pf + caps + bgra)


def outline(mask, r):
	inner = SIZE - 2 * (r + 2)
	m = Image.new('L', (SIZE, SIZE), 0)
	m.paste(mask.resize((inner, inner), Image.LANCZOS), (r + 2, r + 2))
	ys, xs = np.mgrid[-r:r + 1, -r:r + 1]
	disk = (xs * xs + ys * ys) <= r * r + r
	M = np.asarray(m, np.float32)
	O = np.zeros_like(M)
	for dy, dx in zip(*np.nonzero(disk)):
		O = np.maximum(O, np.roll(np.roll(M, dy - r, 0), dx - r, 1))
	O = np.asarray(Image.fromarray(O.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32)
	A = np.maximum(M, O * 0.9)
	C = np.where(A > 0, M / np.maximum(A, 1) * 255, 0)
	rgba = np.dstack([C, C, C, A]).clip(0, 255).astype(np.uint8)
	return Image.fromarray(rgba, 'RGBA')


def main():
	src, dst = sys.argv[1], sys.argv[2]
	r = int(sys.argv[3]) if len(sys.argv) > 3 else 7
	os.makedirs(dst, exist_ok=True)
	pv = Image.new('RGB', (19 * 72 + 8, 160), (200, 205, 210))
	for i in range(1, 20):
		im = outline(read_dxt3_alpha(os.path.join(src, f'{i}.dds')), r)
		write_argb(os.path.join(dst, f'{i}.dds'), im)
		a = np.asarray(im, np.float32) / 255
		tint = np.array([214, 220, 226], np.float32) / 255
		for s, y in ((64, 8), (32, 100)):
			t = Image.fromarray((np.dstack([a[:, :, 0:3] * tint * 255, a[:, :, 3] * 255])).astype(np.uint8), 'RGBA').resize((s, s), Image.LANCZOS)
			pv.paste(t, (8 + (i - 1) * 72, y), t)
	pv.save(os.path.join(dst, 'preview.png'))


main()
