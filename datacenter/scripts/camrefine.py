"""Refine a solved camera by matching photo vs projected orthophoto
(saturation + brightness structure), regularised by the control points."""
import json, sys, os
import numpy as np
from PIL import Image
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_data as S
from camsolve import unproject, project, ORTHO_TO_MAP, w, solve

SC = 8
def feat(rgb):
    rgb = rgb / 255.0
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / (mx + 1e-3)
    return np.stack([gaussian_filter(sat, 1.5), gaussian_filter(rgb.mean(-1), 1.5)], -1)

def main(cfgfile, ymin_frac=0.18):
    cfg = json.load(open(cfgfile))
    im = Image.open(cfg["photo"]).convert("RGB"); W, H = im.size
    P = feat(np.array(im.resize((W // SC, H // SC)), float))
    o = np.array(Image.open(os.path.join(os.path.dirname(__file__), "..", "reference", "orthophoto_IMG_0361.png")).convert("RGBA"), float)
    O = feat(o[..., :3]); Oa = (o[..., 3] > 200) & (o[..., :3].min(-1) < 245)
    s, ox, oy = ORTHO_TO_MAP
    hh, ww = H // SC, W // SC
    vv, uu = np.mgrid[0:hh, 0:ww]
    uv = np.stack([uu.ravel() * SC + SC / 2, vv.ravel() * SC + SC / 2], 1)
    rowok = (uv[:, 1] > H * ymin_frac)
    pts = [(np.array(c["img"], float), w(*c["map"])) for c in cfg["points"]]

    def score(prm, verbose=False):
        g, t = unproject(prm, uv, W, H)
        mx = g[:, 0] / S.SCALE_M_PER_PX + S.ORIGIN_PX[0]; my = S.ORIGIN_PX[1] - g[:, 1] / S.SCALE_M_PER_PX
        oxp = (mx - ox) / s; oyp = (my - oy) / s
        ok = rowok & (t > 0) & (oxp >= 0) & (oyp >= 0) & (oxp < o.shape[1] - 1) & (oyp < o.shape[0] - 1)
        xi, yi = oxp[ok].astype(int), oyp[ok].astype(int)
        ok2 = Oa[yi, xi]
        if ok2.sum() < 500: return 10.0
        A = O[yi[ok2], xi[ok2]]; B = P.reshape(-1, 2)[ok][ok2]
        c = 0
        for k in range(2):
            a = (A[:, k] - A[:, k].mean()) / (A[:, k].std() + 1e-6); b = (B[:, k] - B[:, k].mean()) / (B[:, k].std() + 1e-6)
            c += (a * b).mean()
        pen = 0
        for uvp, Pw in pts:
            q, z = project(prm, Pw[None], W, H)
            pen += min(np.sum((q[0] - uvp) ** 2), 1e6) / (40.0 ** 2)
        if verbose: print("corr", c / 2, "pen", pen / len(pts), "cover", ok2.sum())
        return -c / 2 + cfg.get("pen_weight", 0.05) * pen / max(len(pts), 1)

    x0 = np.array(cfg["solution"], float)
    print("start", score(x0, True))
    lo = np.array(cfg.get("lower", [-1e5, -1e5, 30, -720, -89, -45, 800])); hi = np.array(cfg.get("upper", [1e5, 1e5, 400, 720, 0, 45, 4000]))
    step = np.array([30, 30, 12, 3, 2, 1.5, 60.0])
    f = lambda z: score(np.clip(x0 + z * step, lo, hi)) + 0.01 * np.sum(np.maximum(0, np.abs(z) - 6) ** 2)
    best = (f(np.zeros(7)), np.zeros(7))
    rng = np.random.default_rng(1)
    for it in range(int(cfg.get("restarts", 6))):
        z0 = best[1] + (rng.normal(0, 0.7, 7) if it else 0)
        sim = np.vstack([z0] + [z0 + np.eye(7)[i] * 0.8 for i in range(7)])
        r = minimize(f, z0, method="Nelder-Mead", options={"initial_simplex": sim, "xatol": 1e-3, "fatol": 1e-5, "maxfev": 1500})
        if r.fun < best[0]: best = (r.fun, r.x); print(" it", it, r.fun)
    best = (best[0], np.clip(x0 + best[1] * step, lo, hi))
    print("end", score(best[1], True), np.round(best[1], 2))
    cfg["solution"] = list(map(float, best[1]))
    json.dump(cfg, open(cfgfile, "w"), indent=1)

if __name__ == "__main__":
    main(sys.argv[1])
