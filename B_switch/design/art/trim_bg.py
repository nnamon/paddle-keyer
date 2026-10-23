"""Fade the left-side background out around the person outline. Usage: python3 trim_bg.py A B out.png
(background kept fully within A mm of the people, gone beyond B mm, removed in whole 0.15 mm dots)"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage
A, B, out_path = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
person = np.asarray(Image.open(sys.argv[4] if len(sys.argv) > 4 else 'person_left.png')) > 0
ink = np.asarray(Image.open('../v002/board/art/band_a3_trim.png').convert('L')) > 127
H, W = ink.shape
P = np.asarray(Image.fromarray(person.astype(np.uint8) * 255).resize((W, H), Image.BILINEAR)) > 127
dist = ndimage.distance_transform_edt(~P) / 40.0
keepp = np.clip((B - dist) / max(B - A, 1e-6), 0, 1)
r = np.kron(np.random.default_rng(7).random((H // 6 + 1, W // 6 + 1)), np.ones((6, 6)))[:H, :W]
keep = P | (r < keepp)
keep[:, np.arange(W) / 40 >= 330 / 889 * 32.5] = True
out = ink & keep
yy, xx = np.mgrid[-2:3, -2:3]
out = ndimage.binary_opening(out, structure=xx ** 2 + yy ** 2 <= 4)
print('removed mm2', (ink & ~out).sum() / 1600)
Image.fromarray((out * 255).astype(np.uint8)).save(out_path)
