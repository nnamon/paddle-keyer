"""Export a dithered photo as a print-safe ink mask (white silk = 1) at 40 px/mm.
Usage: python3 export_dither.py photo.jpg out.png method gamma x0 y0 x1 y1"""
import sys
saved = list(sys.argv)
photo, out, method, gm = saved[1], saved[2], saved[3], float(saved[4])
sys.argv = [saved[0], photo, "/tmp/claude-0/_bench_scratch.png"] + saved[5:9]
exec(open("bench.py").read().split("methods = []")[0])
fns = dict(METHODS)
ink = fns[method](gm)
ink = ndimage.binary_opening(ink, structure=disk(max(1, int((MIN_FEAT * PX - 1) // 2))))   # nothing below 0.15 mm
Image.fromarray((ink * 255).astype(np.uint8)).save(out)
print(out, ink.shape, f"coverage {ink.mean():.2f}")
