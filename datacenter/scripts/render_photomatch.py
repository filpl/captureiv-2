"""
Render the campus phases through a matched drone-photo camera and composite
them over the real photograph.

usage: python render_photomatch.py photomatch/IMG_0364.json outdir [scale] [samples] [phases]
"""
import json, math, os, sys
import numpy as np
import bpy, mathutils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camsolve import basis
import build_scene as B
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))


def setup_camera(cfg, W, H):
    X, Y, Z, h, p, r, f = cfg["solution"]
    fw, rt, up = basis(h, p, r)
    m = mathutils.Matrix(((rt[0], up[0], -fw[0], X), (rt[1], up[1], -fw[1], Y), (rt[2], up[2], -fw[2], Z), (0, 0, 0, 1)))
    cam = bpy.data.objects["PhotoCam"]; cam.matrix_world = m
    cam.data.lens = f * 36.0 / W
    sc = bpy.context.scene; sc.render.resolution_x = W; sc.render.resolution_y = H


def render(path, samples):
    sc = bpy.context.scene; sc.cycles.samples = samples; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def depth_override():
    m = bpy.data.materials.get("DEPTH") or bpy.data.materials.new("DEPTH")
    nt = m.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    cd = N.new("ShaderNodeCameraData"); dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 4000.0
    em = N.new("ShaderNodeEmission"); out = N.new("ShaderNodeOutputMaterial")
    nt.links.new(cd.outputs["View Distance"], dv.inputs[0]); nt.links.new(dv.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def composite(photo, rgba_path, depth_path, out_path, haze=(0.74, 0.77, 0.80), haze_k=2200.0, grade=0.92):
    P = np.asarray(Image.open(photo).convert("RGB"), float) / 255
    A = np.asarray(Image.open(rgba_path).convert("RGBA"), float) / 255
    rgb, a = A[..., :3], A[..., 3:4]
    if depth_path and os.path.exists(depth_path):
        D = np.asarray(Image.open(depth_path).convert("RGB"), float)[..., :1] / 255 * 4000.0
        hz = 1 - np.exp(-D / haze_k)
        rgb = rgb * (1 - hz * 0.85) + np.array(haze) * hz * 0.85
    # gentle grade toward photo: lower contrast & saturation slightly
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.85
    rgb = 0.04 + rgb * grade
    out = P * (1 - a) + rgb * a
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(out_path, quality=93)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    cfgf, outdir = args[0], args[1]
    scale = float(args[2]) if len(args) > 2 else 1.0
    samples = int(args[3]) if len(args) > 3 else 64
    phases = [int(x) for x in args[4].split(",")] if len(args) > 4 else [3, 4, 5, 6, 7, 8]
    cfg = json.load(open(cfgf)); os.makedirs(outdir, exist_ok=True)
    photo = os.path.join(HERE, "..", cfg["photo"])
    W0, H0 = Image.open(photo).size
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "..", "blend", "datacenter_campus.blend"))
    setup_camera(cfg, W0, H0)
    sc = bpy.context.scene; sc.render.resolution_percentage = int(scale * 100)
    tag = os.path.splitext(os.path.basename(cfgf))[0]
    small = photo
    if scale != 1.0:
        small = os.path.join(outdir, f"{tag}_photo_small.jpg")
        Image.open(photo).resize((int(W0 * scale), int(H0 * scale)), Image.LANCZOS).save(small, quality=95)
    for n in phases:
        B.set_phase(n)
        rp = os.path.join(outdir, f"{tag}_P{n}_layer.png"); dp = os.path.join(outdir, f"{tag}_P{n}_depth.png")
        render(rp, samples)
        vl = sc.view_layers[0]; vl.material_override = depth_override(); sc.view_settings.view_transform = "Raw"
        sc.render.film_transparent = True; g = bpy.data.objects["ShadowCatcher_Ground"]; g.hide_render = True
        render(dp, 1)
        vl.material_override = None; sc.view_settings.view_transform = "AgX"; g.hide_render = False
        composite(small, rp, dp, os.path.join(outdir, f"{tag}_P{n}.jpg"))
        print("done phase", n, flush=True)
