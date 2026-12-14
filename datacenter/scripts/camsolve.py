"""
Photo-matching: solve the drone camera for each site photo.

Camera model: pinhole, square pixels, principal point at image centre,
unknowns = position (X,Y,Z m), heading, pitch, roll (deg), focal length (px).

Step 1  least-squares fit to hand-picked control points (photo px <-> map px)
        and control lines (photo points that must lie on a map polyline).
Step 2  optional refinement: maximise correlation between the photo and the
        georeferenced orthophoto projected through the camera.

Map px -> world metres uses site_data.px().  Ground is assumed level (Z=0)
inside the graded area.
"""
import json, math, os, sys
import numpy as np
from scipy.optimize import least_squares, minimize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_data as S

ORTHO_TO_MAP = (0.81, 125.0, 4.0)   # map = off + s*ortho   (fitted by correlation)


def basis(h, p, r):
    h, p, r = map(math.radians, (h, p, r))
    fw = np.array([math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)])
    r0 = np.array([math.cos(h), -math.sin(h), 0.0])
    u0 = np.cross(r0, fw)
    rt = r0 * math.cos(r) + u0 * math.sin(r)
    up = u0 * math.cos(r) - r0 * math.sin(r)
    return fw, rt, up


def project(params, P, W, H):
    X, Y, Z, h, p, r, f = params
    fw, rt, up = basis(h, p, r)
    d = P - np.array([X, Y, Z])
    z = d @ fw
    return np.stack([W / 2 + f * (d @ rt) / z, H / 2 - f * (d @ up) / z], 1), z


def unproject(params, uv, W, H, zg=0.0):
    """photo px -> ground point (Z=zg)"""
    X, Y, Z, h, p, r, f = params
    fw, rt, up = basis(h, p, r)
    dx = (uv[:, 0] - W / 2) / f
    dy = (H / 2 - uv[:, 1]) / f
    ray = fw[None] + dx[:, None] * rt[None] + dy[:, None] * up[None]
    t = (zg - Z) / ray[:, 2]
    g = np.array([X, Y, Z])[None] + t[:, None] * ray
    return g, t


def w(mx, my):
    x, y = S.px(mx, my)
    return np.array([x, y, 0.0])


def seg_dist(q, poly):
    best = np.inf
    for a, b in zip(poly[:-1], poly[1:]):
        ab = b - a
        t = np.clip(np.dot(q - a, ab) / np.dot(ab, ab), 0, 1)
        best = min(best, np.linalg.norm(q - (a + t * ab)))
    return best


def solve(cfg, W, H):
    pts = [(np.array(c["img"], float), w(*c["map"])) for c in cfg["points"]]
    lines = [(np.array(l["img"], float), [np.array(S.px(*m)) for m in l["map"]]) for l in cfg.get("lines", [])]

    def res(prm):
        out = []
        for uv, P in pts:
            q, z = project(prm, P[None], W, H)
            out += list((q[0] - uv) / 3.0) if z[0] > 0 else [1e3, 1e3]
        for uvs, poly in lines:
            g, t = unproject(prm, uvs, W, H)
            for gi, ti in zip(g, t):
                # ground distance (m) -> approx px via local scale
                out.append(seg_dist(gi[:2], poly) / 2.0 if ti > 0 else 1e3)
        return np.array(out)

    x0 = np.array(cfg["init"], float)
    lo = cfg.get("lower", [-1e5, -1e5, 30, -720, -89, -45, 800])
    hi = cfg.get("upper", [1e5, 1e5, 400, 720, 0, 45, 4000])
    x0 = np.clip(x0, np.array(lo) + 1e-6, np.array(hi) - 1e-6)
    r = least_squares(res, x0, x_scale=[100, 100, 30, 5, 3, 2, 200], bounds=(lo, hi), max_nfev=20000)
    return r.x, res(r.x)


if __name__ == "__main__":
    cfgfile = sys.argv[1]
    cfg = json.load(open(cfgfile))
    from PIL import Image
    im = Image.open(cfg["photo"]); W, H = im.size
    prm, rr = solve(cfg, W, H)
    print("params X,Y,Z,head,pitch,roll,f =", np.round(prm, 2))
    print("residuals", np.round(rr, 1))
    cfg["solution"] = list(map(float, prm))
    json.dump(cfg, open(cfgfile, "w"), indent=1)
