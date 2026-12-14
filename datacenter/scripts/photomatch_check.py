"""QC for a solved camera: project the orthophoto + map footprints into the photo."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_data as S
from camsolve import unproject, project, ORTHO_TO_MAP, w

ORTHO = os.path.join(os.path.dirname(__file__), "..", "reference", "orthophoto_IMG_0361.png")


def ortho_projection(prm, W, H, scale=4):
    o = np.array(Image.open(ORTHO).convert("RGBA"), float)
    s, ox, oy = ORTHO_TO_MAP
    ww, hh = W // scale, H // scale
    vv, uu = np.mgrid[0:hh, 0:ww]
    uv = np.stack([uu.ravel() * scale + scale / 2, vv.ravel() * scale + scale / 2], 1)
    g, t = unproject(prm, uv, W, H)
    mx = g[:, 0] / S.SCALE_M_PER_PX + S.ORIGIN_PX[0]
    my = S.ORIGIN_PX[1] - g[:, 1] / S.SCALE_M_PER_PX
    oxp = (mx - ox) / s; oyp = (my - oy) / s
    ok = (t > 0) & (oxp >= 0) & (oyp >= 0) & (oxp < o.shape[1] - 1) & (oyp < o.shape[0] - 1)
    out = np.zeros((hh * ww, 4))
    out[ok] = o[oyp[ok].astype(int), oxp[ok].astype(int)]
    out = out.reshape(hh, ww, 4)
    out[..., 3] *= (out[..., :3].min(2) < 245)
    return out


def draw(cfg, outpath, alpha=0.45):
    im = Image.open(cfg["photo"]).convert("RGB"); W, H = im.size
    prm = cfg["solution"]
    op = ortho_projection(prm, W, H)
    oimg = Image.fromarray(op.astype(np.uint8), "RGBA").resize((W, H))
    a = np.array(oimg)[..., 3:4] / 255.0 * alpha
    base = np.array(im, float)
    comb = base * (1 - a) + np.array(oimg)[..., :3] * a
    im2 = Image.fromarray(comb.astype(np.uint8)); d = ImageDraw.Draw(im2)
    a_ = math.radians(S.BLDG_ROT_DEG); u = (math.sin(a_), math.cos(a_)); v = (math.cos(a_), -math.sin(a_))
    for n, (cx, cy), L in S.BUILDINGS:
        Wd = S.BLDG_WIDTH_PX
        cs = [(cx + su * u[0] * L / 2 + sv * v[0] * Wd / 2, cy + su * u[1] * L / 2 + sv * v[1] * Wd / 2) for su, sv in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))]
        P = np.array([w(*c) for c in cs])
        q, z = project(prm, P, W, H)
        if (z > 0).all(): d.line([tuple(x) for x in q], fill=(255, 0, 255), width=4)
    for c in cfg["points"]:
        q, z = project(prm, w(*c["map"])[None], W, H)
        d.ellipse([c["img"][0] - 8, c["img"][1] - 8, c["img"][0] + 8, c["img"][1] + 8], outline=(0, 255, 0), width=3)
        d.line([tuple(c["img"]), tuple(q[0])], fill=(255, 0, 0), width=3)
    im2.save(outpath)


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1]))
    draw(cfg, sys.argv[2])
