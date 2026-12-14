"""
Assemble the photomontage construction sequence into MP4.

For each matched photo: actual photo (phase 2) -> phases 3..8 with cross-dissolves,
a slow continuous push-in and lower-third captions.  Output 1920x1080 / 24 fps H.264.

usage: python make_video.py out.mp4 dir_with_IMG_xxxx_Pn.jpg IMG_0371 IMG_0364 ...
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS, W, H = 24, 1920, 1080
HOLD, FADE = 2.4, 1.0
CAPS = {2: ("PHASE 2", "Site preparation  —  actual site photograph"), 3: ("PHASE 3", "Foundations"),
        4: ("PHASE 4", "Structural steel"), 5: ("PHASE 5", "Building enclosure"), 6: ("PHASE 6", "MEP installation"),
        7: ("PHASE 7", "Site development"), 8: ("PHASE 8", "Completed data center")}
FONT_B = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FONT_R = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"


def font(p, s):
    try: return ImageFont.truetype(p, s)
    except OSError: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", s)


def kb(img, t, z0=1.0, z1=1.12, cx=0.5, cy=0.55):
    """Ken-Burns crop at progress t (0..1) -> W x H"""
    w, h = img.size; z = z0 + (z1 - z0) * (t * t * (3 - 2 * t))
    cw, ch = w / z, w / z * H / W
    if ch > h: ch = h; cw = h * W / H
    x0 = (w - cw) * cx; y0 = (h - ch) * cy
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def caption(fr, phase, alpha=1.0, sub=None):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle([0, H - 150, W, H], fill=(0, 0, 0, int(120 * alpha)))
    d.rectangle([80, H - 118, 86, H - 38], fill=(255, 196, 0, int(255 * alpha)))
    a, b = CAPS[phase]
    d.text((110, H - 122), a, font=font(FONT_B, 30), fill=(255, 196, 0, int(255 * alpha)))
    d.text((110, H - 86), b, font=font(FONT_R, 44), fill=(255, 255, 255, int(255 * alpha)))
    if sub: d.text((W - 80, H - 60), sub, font=font(FONT_R, 22), fill=(220, 220, 220, int(200 * alpha)), anchor="rs")
    return Image.alpha_composite(fr.convert("RGBA"), ov).convert("RGB")


def title_card(lines, n):
    fr = Image.new("RGB", (W, H), (14, 16, 20)); d = ImageDraw.Draw(fr)
    y = H // 2 - 40 * len(lines)
    for i, (txt, sz) in enumerate(lines):
        d.text((W // 2, y), txt, font=font(FONT_B if i == 0 else FONT_R, sz), fill=(255, 255, 255) if i == 0 else (190, 195, 200), anchor="mm"); y += sz + 30
    return [fr] * n


def sequence(folder, tag, phases=(2, 3, 4, 5, 6, 7, 8), sub=None):
    imgs = {}
    for p in phases:
        f = os.path.join(folder, f"{tag}_P{p}.jpg") if p != 2 else os.path.join(folder, f"{tag}_photo.jpg")
        imgs[p] = Image.open(f).convert("RGB")
    seg = int((HOLD + FADE) * FPS); total = seg * len(phases); frames = []
    for i in range(total):
        t = i / (total - 1); k = min(i // seg, len(phases) - 1); local = (i - k * seg) / FPS
        a = kb(imgs[phases[k]], t)
        if local > HOLD and k + 1 < len(phases):
            m = (local - HOLD) / FADE; m = m * m * (3 - 2 * m)
            a = Image.blend(a, kb(imgs[phases[k + 1]], t), m)
            fr = caption(a, phases[k] if m < 0.5 else phases[k + 1], abs(1 - 2 * m), sub)
        else:
            fr = caption(a, phases[k], min(1.0, local / 0.4) if k else 1.0, sub)
        frames.append(fr)
    return frames


def write(frames_iter, out):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for fr in frames_iter: p.stdin.write(np.asarray(fr, np.uint8).tobytes())
    p.stdin.close(); p.wait()


if __name__ == "__main__":
    out, folder, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
    def gen():
        yield from title_card([("DATA CENTER CAMPUS — BUILDINGS B, C & D", 56), ("Construction sequence  ·  photomontage on drone survey photographs", 32)], FPS * 3)
        for tg in tags:
            for fr in sequence(folder, tg, sub=f"Drone photo {tg.replace('_', ' ')}  ·  3D massing composited"): yield fr
        yield from title_card([("COMPLETED CAMPUS", 56), ("Building positions from site plan · scale & heights estimated · for visualization only", 28)], FPS * 3)
    write(gen(), out)
    print("wrote", out)
