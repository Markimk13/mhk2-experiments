"""The black disc of a Wurfloch on pictures of items_special.py's step holeside: per picture the
widest black run (y >= 250) and R/d = (x_out - x_in) / |x_out + x_in - 2 c|, c the picture's middle
column (the camera is right behind the kart, so the lateral distance in the world at any depth is
proportional to the distance from that column). Belongs in .claude/sandbox/tools/.
usage: disc_ratio.py <png_crop.py's folder> <picture> [picture ...]"""
import sys
sys.path.insert(0, sys.argv[1])
import png_crop as C
for f in sys.argv[2:]:
    w, h, b, rows = C.read(f)
    px = lambda x, y: rows[y][x * b:x * b + 3]
    best = None
    for y in range(250, h):
        xs = [x for x in range(w) if max(px(x, y)) < 12]
        if not xs:
            continue
        runs, st, pr = [], xs[0], xs[0]
        for x in xs[1:]:
            if x != pr + 1:
                runs.append((st, pr))
                st = x
            pr = x
        runs.append((st, pr))
        r = max(runs, key=lambda r: r[1] - r[0])
        if best is None or r[1] - r[0] > best[1][1] - best[1][0]:
            best = (y, r)
    if best is None:
        print(f, "no black")
        continue
    y, (a, bb) = best
    c = (w - 1) / 2
    print(f, "widest run y", y, "x", a, bb, "R/d = %.3f" % ((bb - a) / abs(a + bb - 2 * c)) if a + bb != 2 * c else "")
