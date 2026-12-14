"""Project a matched photo onto the ground (map-pixel space) for QC."""
import json, sys, os, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_data as S
from camsolve import project

def rectify(cfg, mx0=220, my0=100, mx1=470, my1=460, z=4):
    im = np.array(Image.open(cfg["photo"]).convert("RGB")); H, W = im.shape[:2]
    ww, hh = (mx1 - mx0) * z, (my1 - my0) * z
    yy, xx = np.mgrid[0:hh, 0:ww]
    mx = mx0 + xx.ravel() / z; my = my0 + yy.ravel() / z
    P = np.stack([(mx - S.ORIGIN_PX[0]) * S.SCALE_M_PER_PX, (S.ORIGIN_PX[1] - my) * S.SCALE_M_PER_PX, np.zeros_like(mx)], 1)
    q, d = project(cfg["solution"], P, W, H)
    ok = (d > 0) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < W) & (q[:, 1] < H)
    out = np.zeros((hh * ww, 3), np.uint8)
    out[ok] = im[q[ok, 1].astype(int), q[ok, 0].astype(int)]
    img = Image.fromarray(out.reshape(hh, ww, 3)); d_ = ImageDraw.Draw(img)
    a = math.radians(S.BLDG_ROT_DEG); u = (math.sin(a), math.cos(a)); v = (math.cos(a), -math.sin(a))
    for n, (cx, cy), L in S.BUILDINGS:
        Wd = S.BLDG_WIDTH_PX
        cs = [((cx + su*u[0]*L/2 + sv*v[0]*Wd/2 - mx0) * z, (cy + su*u[1]*L/2 + sv*v[1]*Wd/2 - my0) * z) for su, sv in ((-1,-1),(-1,1),(1,1),(1,-1),(-1,-1))]
        d_.line(cs, fill=(255, 0, 255), width=2)
    return img

if __name__ == "__main__":
    ims = [rectify(json.load(open(f))) for f in sys.argv[1:-1]]
    W = sum(i.width for i in ims); out = Image.new("RGB", (W, ims[0].height))
    x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width
    out.save(sys.argv[-1])
