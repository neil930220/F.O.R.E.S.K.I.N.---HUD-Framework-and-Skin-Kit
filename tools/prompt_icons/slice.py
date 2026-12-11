"""Prompt icons from 4 x 2 icon sheets (light icons on black, e.g. made with an image AI) -> white BC2 (DXT3) .dds
with the icon's brightness as alpha, so the HUD can tint it like any Icon widget.

    python3 slice.py [--color [--frame W,R]] <out dir> <sheet.png> name1,name2,...,name8 [<sheet.png> names ...]

--color (B.O.N.E.R. effect icons, 2026-12-10): keep the picture's own colours. Only the black around the drawing is
taken away (the near-black area that reaches the cell's edge), the rest stays as drawn, dark parts too; DXT5 with alpha.
Show such an icon with Color=255,255,255 so the HUD does not tint it.

Each sheet is cut into 4 columns x 2 rows (left to right, top row first); in each cell the bright pixels are
trimmed to a square with a small margin and scaled to SIZE x SIZE. Also writes preview.png (all icons on a dark
HUD-like background) into the out dir. A name '-' skips that cell.
"""
import os, struct, sys
import numpy as np
from PIL import Image

SIZE = 128
MARGIN = 0.06		# of the square's side, each edge
THRESH = 40		# brightness that counts as icon when trimming
FRAME = None		# --frame W,R (--color): a W px border (at 128) with R px round corners round each icon
BLACK = 8		# --color: the sheet's background (AI JPEG black is 0..3; dark frames are ~20, they must stay)


def bc2(mask):
	"""mask: L image (coverage). White colour, explicit 4-bit alpha."""
	A = np.asarray(mask, np.float32)
	A4 = np.clip(np.round(A / 17.0), 0, 15).astype(np.uint8)
	H, W = A4.shape
	out = bytearray()
	for by in range(0, H, 4):
		for bx in range(0, W, 4):
			blk = A4[by:by + 4, bx:bx + 4].flatten()
			for k in range(0, 16, 2):
				out.append(blk[k] | (blk[k + 1] << 4))
			out += struct.pack('<HHI', 0xFFFF, 0xFFFF, 0)
	return bytes(out)


def write_dds(path, mask):
	W, H = mask.size
	data = bc2(mask)
	hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
	pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT3', 0, 0, 0, 0, 0)
	caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
	with open(path, 'wb') as f:
		f.write(hdr + pf + caps + data)


def cut(sheet_path, color=False):
	rgb = np.asarray(Image.open(sheet_path).convert('RGB'), np.float32)
	img = Image.open(sheet_path).convert('L')
	L = np.asarray(img, np.float32)
	if color:
		L = rgb.max(axis=2)
	H, W = L.shape
	# the icons' own white (the AI draws light grey): stretch it to full alpha
	top = np.percentile(L[L > THRESH], 95) if (L > THRESH).any() else 255.0
	cells = []
	for r in range(2):
		for c in range(4):
			x0, x1 = int(W * c / 4), int(W * (c + 1) / 4)
			y0, y1 = int(H * r / 2), int(H * (r + 1) / 2)
			cell = L[y0:y1, x0:x1]
			if color:
				# colour sheets draw each icon in its own (often dark) square frame: trim to the largest
				# non-black blob, so a dark frame edge is not cut and stray JPEG noise does not count
				from scipy import ndimage as ndi
				lab, n = ndi.label(ndi.binary_opening(cell > BLACK, iterations=2))
				if n == 0:
					cells.append(None)
					continue
				big = np.argmax(ndi.sum(np.ones_like(cell), lab, range(1, n + 1))) + 1
				ys, xs = np.nonzero(lab == big)
			else:
				ys, xs = np.nonzero(cell > THRESH)
			if len(xs) == 0:
				cells.append(None)
				continue
			bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
			side = max(bx1 - bx0, by1 - by0)
			side = int(side / (1 - 2 * (0.01 if color else MARGIN)))
			cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
			sq = np.zeros((side, side), np.float32)
			sx0, sy0 = int(round(cx - side / 2)), int(round(cy - side / 2))
			# paste the cell part that falls inside the square (the rest stays black)
			ax0, ay0 = max(sx0, 0), max(sy0, 0)
			ax1, ay1 = min(sx0 + side, cell.shape[1]), min(sy0 + side, cell.shape[0])
			sq[ay0 - sy0:ay1 - sy0, ax0 - sx0:ax1 - sx0] = cell[ay0:ay1, ax0:ax1]
			if color:
				cells.append(color_cell(rgb[y0:y1, x0:x1], sx0, sy0, side))
				continue
			a = np.clip((sq - 12.0) / (top - 12.0) * 255.0, 0, 255).astype(np.uint8)
			cells.append(Image.fromarray(a, 'L').resize((SIZE, SIZE), Image.LANCZOS))
	return cells


def color_cell(cell, sx0, sy0, side):
	"""the cell's square in colour; alpha 0 on the black that touches the square's edge (the background), soft edge"""
	from scipy import ndimage as ndi
	sq = np.zeros((side, side, 3), np.float32)
	ax0, ay0 = max(sx0, 0), max(sy0, 0)
	ax1, ay1 = min(sx0 + side, cell.shape[1]), min(sy0 + side, cell.shape[0])
	sq[ay0 - sy0:ay1 - sy0, ax0 - sx0:ax1 - sx0] = cell[ay0:ay1, ax0:ax1]
	dark = sq.max(axis=2) <= BLACK
	lab, n = ndi.label(dark)
	edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
	bg = np.isin(lab, list(edge))
	a = ndi.gaussian_filter((~bg).astype(np.float32), max(0.6, side / 256.0))
	# a pixel at the edge keeps its own brightness as alpha too, so a dark halo does not show
	a = np.maximum(a * (~bg), np.clip((sq.max(axis=2) - 2) / BLACK, 0, 1)) * (~bg | (sq.max(axis=2) > BLACK))
	im = np.dstack([sq, np.clip(a, 0, 1) * 255]).astype(np.uint8)
	im = Image.fromarray(im, 'RGBA').resize((SIZE, SIZE), Image.LANCZOS)
	return framed(im) if FRAME else im


def framed(im):
	"""(owner 2026-12-11) the icon in a rounded square: corners cut round (R px), a light W px border along the edge,
	drawn 4x and scaled down so the curve is smooth"""
	from PIL import ImageDraw
	w, r = FRAME
	k = 4
	S = SIZE * k
	shape = Image.new('L', (S, S), 0)
	ImageDraw.Draw(shape).rounded_rectangle((0, 0, S - 1, S - 1), radius=r * k, fill=255)
	inner = Image.new('L', (S, S), 0)
	ImageDraw.Draw(inner).rounded_rectangle((w * k, w * k, S - 1 - w * k, S - 1 - w * k), radius=max(1, (r - w) * k), fill=255)
	shape, inner = shape.resize((SIZE, SIZE), Image.LANCZOS), inner.resize((SIZE, SIZE), Image.LANCZOS)
	a = np.asarray(im, np.float32)
	sh, inn = np.asarray(shape, np.float32) / 255, np.asarray(inner, np.float32) / 255
	ring = np.clip(sh - inn, 0, 1)[..., None]
	rgb = a[..., :3] * (1 - ring) + np.array([214, 218, 224]) * ring
	alpha = np.maximum(a[..., 3] * inn, 235 * ring[..., 0]) * (sh > 0)
	alpha = np.minimum(alpha, sh * 255)
	return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), 'RGBA')


def main():
	global FRAME
	color = '--color' in sys.argv
	argv = [a for a in sys.argv if a != '--color']
	if '--frame' in argv:
		i = argv.index('--frame')
		FRAME = tuple(int(v) for v in argv[i + 1].split(','))
		del argv[i:i + 2]
	out = argv[1]
	os.makedirs(out, exist_ok=True)
	made = []
	args = argv[2:]
	for i in range(0, len(args), 2):
		names = args[i + 1].split(',')
		cells = cut(args[i], color)
		for name, m in zip(names, cells):
			if name == '-' or m is None:
				continue
			if color:
				m.save(os.path.join(out, name + '.dds'), pixel_format='DXT5')
			else:
				write_dds(os.path.join(out, name + '.dds'), m)
			made.append((name, m))
			print(name)
	# preview: every icon on a dark HUD-like background, tinted HUD green, 8 per row
	n = len(made)
	cols = 8
	rows = (n + cols - 1) // cols
	pad = 24
	pv = Image.new('RGB', (cols * (SIZE + pad) + pad, rows * (SIZE + pad + 18) + pad), (18, 22, 18))
	tint = Image.new('RGB', (SIZE, SIZE), (130, 232, 112))
	from PIL import ImageDraw
	d = ImageDraw.Draw(pv)
	for k, (name, m) in enumerate(made):
		x = pad + (k % cols) * (SIZE + pad)
		y = pad + (k // cols) * (SIZE + pad + 18)
		if m.mode == 'RGBA':
			pv.paste(m.convert('RGB'), (x, y), m.getchannel('A'))
		else:
			pv.paste(tint, (x, y), m)
		d.text((x, y + SIZE + 3), name, fill=(150, 150, 150))
	pv.save(os.path.join(out, 'preview.png'))


if __name__ == '__main__':
	main()
