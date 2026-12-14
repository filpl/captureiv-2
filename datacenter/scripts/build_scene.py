"""
Build the data-centre campus (Buildings B, C, D) in Blender as phase collections.

Run:  python build_scene.py  [out.blend]      (uses the bpy module)

Collections
  P3_Foundations  P4_Structure  P5_Enclosure  P6_MEP  P7_SiteDevelopment  P8_Completed
  + ENV (shadow-catcher ground, lights)
Phase N shows every collection <= N (see set_phase()).

All building geometry is in a per-building local frame:
  x across the building (+x = east side, generator yard), y along (+y = north)
Massing / facade follows reference/final_*_rendering_*.png and
reference/building_isometric_IMG_0359.png.  Dimensions are ESTIMATED
(see docs/ASSUMPTIONS.md); footprint position, size and orientation come from site_data.py.
"""
import math, os, random, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_data as S

R = random.Random(7)
M = S.SCALE_M_PER_PX
PHASES = ["P3_Foundations", "P4_Structure", "P5_Enclosure", "P6_MEP", "P7_SiteDevelopment", "P8_Completed"]
PHASE_NAMES = {2: "Site preparation (actual photo)", 3: "Foundations", 4: "Structural steel", 5: "Building enclosure",
               6: "MEP installation", 7: "Site development", 8: "Completed data center"}

# ----------------------------------------------------------------------------- materials
MATS = {}


def principled(name, col, rough=0.6, metal=0.0, spec=0.5, emit=None):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = spec
    MATS[name] = m
    return m


def noisy(m, scale=0.4, amt=0.15, coord="Object", bump=0.0):
    """multiply base colour by object/world-space noise"""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]; base = tuple(b.inputs["Base Color"].default_value)
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs[coord], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - amt; mr.inputs["To Max"].default_value = 1 + amt
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    mul.inputs[6].default_value = base
    cc = N.new("ShaderNodeCombineColor")
    for i in range(3): L.new(mr.outputs["Result"], cc.inputs[i])
    L.new(cc.outputs[0], mul.inputs[7]); L.new(mul.outputs[2], b.inputs["Base Color"])
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def precast(name, col, joint_h=3.0, joint_v=9.0):
    """precast panels: horizontal joints every joint_h, vertical every joint_v (object space)"""
    m = principled(name, col, 0.75)
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])

    def joint(sock, period, width):
        md = N.new("ShaderNodeMath"); md.operation = "PINGPONG"; md.inputs[1].default_value = period / 2
        L.new(sock, md.inputs[0])
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = width
        L.new(md.outputs[0], lt.inputs[0]); return lt
    add = N.new("ShaderNodeMath"); add.operation = "ADD"
    L.new(sep.outputs["X"], add.inputs[0]); L.new(sep.outputs["Y"], add.inputs[1])
    jh = joint(sep.outputs["Z"], joint_h, 0.03); jv = joint(add.outputs[0], joint_v, 0.025)
    mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L.new(jh.outputs[0], mx.inputs[0]); L.new(jv.outputs[0], mx.inputs[1])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*col, 1); mix.inputs[7].default_value = (col[0] * 0.55, col[1] * 0.55, col[2] * 0.55, 1)
    L.new(mx.outputs[0], mix.inputs["Factor"]); L.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def make_materials():
    noisy(principled("concrete", (0.60, 0.59, 0.56), 0.85), 0.15, 0.10)
    noisy(principled("concrete_new", (0.50, 0.50, 0.48), 0.8), 0.08, 0.14)
    principled("formwork", (0.45, 0.30, 0.16), 0.8)
    principled("steel", (0.30, 0.32, 0.36), 0.45, 0.7)
    principled("steel_primer", (0.36, 0.17, 0.11), 0.6, 0.2)
    principled("deck", (0.40, 0.42, 0.45), 0.45, 0.8)
    precast("precast", (0.80, 0.76, 0.68))
    precast("precast_light", (0.86, 0.84, 0.79), 3.0, 6.0)
    noisy(principled("stone", (0.52, 0.47, 0.40), 0.9), 2.5, 0.25, bump=0.3)
    principled("glass", (0.025, 0.03, 0.04), 0.06, 0.4, 0.8)
    principled("frame", (0.035, 0.035, 0.04), 0.4, 0.3)
    principled("louver", (0.18, 0.19, 0.20), 0.5, 0.5)
    noisy(principled("roof", (0.62, 0.62, 0.60), 0.7), 0.05, 0.06)
    principled("unit", (0.80, 0.81, 0.81), 0.45, 0.3)
    principled("fan", (0.04, 0.04, 0.045), 0.5)
    principled("genset", (0.86, 0.86, 0.84), 0.45, 0.2)
    principled("tank", (0.82, 0.78, 0.68), 0.5, 0.1)
    principled("transformer", (0.42, 0.46, 0.44), 0.5, 0.4)
    noisy(principled("asphalt", (0.055, 0.055, 0.06), 0.85), 0.6, 0.2)
    principled("paint_white", (0.85, 0.85, 0.82), 0.6)
    principled("paint_yellow", (0.85, 0.65, 0.08), 0.6)
    noisy(principled("sidewalk", (0.66, 0.65, 0.62), 0.8), 0.3, 0.08)
    noisy(noisy(principled("lawn", (0.09, 0.20, 0.035), 0.95), 0.02, 0.35, coord="Object"), 0.6, 0.12, coord="Object", bump=0.2)
    noisy(principled("gravel", (0.48, 0.48, 0.46), 0.95), 0.5, 0.15)
    principled("fence", (0.03, 0.03, 0.03), 0.5, 0.6)
    principled("cat_yellow", (0.88, 0.62, 0.05), 0.45, 0.1)
    principled("crane_red", (0.65, 0.08, 0.05), 0.45, 0.1)
    principled("dark", (0.04, 0.04, 0.04), 0.6)
    principled("bark", (0.18, 0.13, 0.09), 0.9)
    for i, c in enumerate([(0.13, 0.25, 0.07), (0.20, 0.30, 0.09), (0.38, 0.30, 0.10), (0.45, 0.22, 0.07), (0.10, 0.20, 0.10)]):
        noisy(principled(f"foliage{i}", c, 0.9), 2.0, 0.3, bump=0.4)
    for i, c in enumerate([(0.75, 0.75, 0.75), (0.05, 0.05, 0.05), (0.40, 0.42, 0.45), (0.55, 0.05, 0.04), (0.08, 0.15, 0.40), (0.85, 0.85, 0.83), (0.25, 0.25, 0.27)]):
        principled(f"car{i}", c, 0.25, 0.5, 0.8)


# ----------------------------------------------------------------------------- mesh builder
class MB:
    def __init__(self):
        self.v = []; self.f = []; self.mi = []; self.names = []

    def mat(self, name):
        if name not in self.names: self.names.append(name)
        return self.names.index(name)

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        i = len(self.v); m = self.mat(mat)
        self.v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.f.append(tuple(i + k for k in q)); self.mi.append(m)

    def obox(self, cx, cy, z0, sx, sy, sz, ang, mat):
        """oriented box centred at cx,cy rotated by ang (rad) about z"""
        i = len(self.v); m = self.mat(mat); c, s = math.cos(ang), math.sin(ang)
        for z in (z0, z0 + sz):
            for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                x, y = dx * sx / 2, dy * sy / 2
                self.v.append((cx + c * x - s * y, cy + s * x + c * y, z))
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.f.append(tuple(i + k for k in q)); self.mi.append(m)

    def seg(self, p0, p1, t, mat):
        """square beam of thickness t between 3D points"""
        import mathutils
        a = mathutils.Vector(p0); b = mathutils.Vector(p1); d = b - a
        if d.length < 1e-6: return
        w = d.normalized(); u = w.cross(mathutils.Vector((0, 0, 1)) if abs(w.z) < 0.95 else mathutils.Vector((1, 0, 0))).normalized() * t / 2
        v = w.cross(u).normalized() * t / 2
        i = len(self.v); m = self.mat(mat)
        for p in (a, b):
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                self.v.append(tuple(p + u * su + v * sv))
        for q in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            self.f.append(tuple(i + k for k in q)); self.mi.append(m)

    def cyl(self, cx, cy, z0, z1, r, mat, n=16, cap=True):
        i = len(self.v); m = self.mat(mat)
        for z in (z0, z1):
            for k in range(n):
                a = 2 * math.pi * k / n; self.v.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        for k in range(n):
            k2 = (k + 1) % n; self.f.append((i + k, i + k2, i + n + k2, i + n + k)); self.mi.append(m)
        if cap:
            self.f.append(tuple(i + n + k for k in range(n))); self.mi.append(m)
            self.f.append(tuple(i + k for k in reversed(range(n)))); self.mi.append(m)

    def cone(self, cx, cy, z0, z1, r, mat, n=10):
        i = len(self.v); m = self.mat(mat)
        for k in range(n):
            a = 2 * math.pi * k / n; self.v.append((cx + r * math.cos(a), cy + r * math.sin(a), z0))
        self.v.append((cx, cy, z1))
        for k in range(n): self.f.append((i + k, i + (k + 1) % n, i + n)); self.mi.append(m)
        self.f.append(tuple(i + k for k in reversed(range(n)))); self.mi.append(m)

    def blob(self, cx, cy, cz, rx, rz, mat, n=8):
        """low-poly ellipsoid (tree crown)"""
        i = len(self.v); m = self.mat(mat); rings = 5
        self.v.append((cx, cy, cz - rz))
        for j in range(1, rings):
            ph = math.pi * j / rings - math.pi / 2
            for k in range(n):
                a = 2 * math.pi * k / n + j * 0.3
                jit = 1 + R.uniform(-0.12, 0.12)
                self.v.append((cx + rx * jit * math.cos(ph) * math.cos(a), cy + rx * jit * math.cos(ph) * math.sin(a), cz + rz * math.sin(ph)))
        self.v.append((cx, cy, cz + rz)); top = len(self.v) - 1
        for k in range(n): self.f.append((i, i + 1 + (k + 1) % n, i + 1 + k)); self.mi.append(m)
        for j in range(rings - 2):
            b0 = i + 1 + j * n; b1 = b0 + n
            for k in range(n):
                self.f.append((b0 + k, b0 + (k + 1) % n, b1 + (k + 1) % n, b1 + k)); self.mi.append(m)
        b0 = i + 1 + (rings - 2) * n
        for k in range(n): self.f.append((b0 + k, b0 + (k + 1) % n, top)); self.mi.append(m)

    def poly(self, pts2d, z, mat):
        i = len(self.v); m = self.mat(mat)
        self.v += [(x, y, z) for x, y in pts2d]
        self.f.append(tuple(range(i, i + len(pts2d)))); self.mi.append(m)

    def ribbon(self, pts2d, width, z, mat):
        m = self.mat(mat); n = len(pts2d); i = len(self.v)
        for k, (x, y) in enumerate(pts2d):
            a = pts2d[max(k - 1, 0)]; b = pts2d[min(k + 1, n - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1
            nx, ny = -dy / l * width / 2, dx / l * width / 2
            self.v += [(x + nx, y + ny, z), (x - nx, y - ny, z)]
        for k in range(n - 1):
            self.f.append((i + 2 * k, i + 2 * k + 1, i + 2 * k + 3, i + 2 * k + 2)); self.mi.append(m)

    def build(self, name, coll, loc=(0, 0, 0), rotz=0.0):
        if not self.v: return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for n in self.names: me.materials.append(MATS[n])
        me.polygons.foreach_set("material_index", self.mi)
        me.validate(); me.update()
        ob = bpy.data.objects.new(name, me); ob.location = loc; ob.rotation_euler = (0, 0, rotz)
        coll.objects.link(ob)
        return ob


# ----------------------------------------------------------------------------- helpers
def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def bldg_frame(b):
    name, (cx, cy), Lpx = b
    X, Y = S.px(cx, cy)
    return name, X, Y, Lpx * M, S.BLDG_WIDTH_PX * M, math.radians(S.BLDG_ROT_DEG)


def local_to_world(X, Y, rot, x, y):
    c, s = math.cos(rot), math.sin(rot)
    return X + c * x - s * y, Y + s * x + c * y


# ----------------------------------------------------------------------------- per-building parts
H = S.BLDG_HEIGHT; HA = 18.0; YW = S.YARD_WIDTH; ADM = 34.0   # admin block length (m)


def foundations(L, W):
    mb = MB()
    mb.box(-W / 2 - 0.6, -L / 2 - 0.6, -0.2, W / 2 + 0.6, L / 2 + 0.6, 0.35, "concrete_new")
    # perimeter grade beam / formwork edge
    for x0, y0, x1, y1 in ((-W / 2 - 0.9, -L / 2 - 0.9, -W / 2 - 0.6, L / 2 + 0.9), (W / 2 + 0.6, -L / 2 - 0.9, W / 2 + 0.9, L / 2 + 0.9),
                           (-W / 2 - 0.9, -L / 2 - 0.9, W / 2 + 0.9, -L / 2 - 0.6), (-W / 2 - 0.9, L / 2 + 0.6, W / 2 + 0.9, L / 2 + 0.9)):
        mb.box(x0, y0, -0.2, x1, y1, 0.6, "formwork")
    # pour joints / column footings (slightly darker squares)
    for x, y in col_grid(L, W):
        mb.box(x - 1.2, y - 1.2, 0.35, x + 1.2, y + 1.2, 0.38, "concrete")
    # yard slab
    mb.box(W / 2 + 2, -L / 2 + ADM, -0.2, W / 2 + YW, L / 2 - 4, 0.25, "concrete_new")
    return mb


def col_grid(L, W, sx=12.5, sy=None):
    nx = max(2, round(W / sx)); ny = max(2, round(L / 11.5))
    return [(-W / 2 + W * i / nx, -L / 2 + L * j / ny) for i in range(nx + 1) for j in range(ny + 1)]


def structure(L, W):
    mb = MB(); nx = max(2, round(W / 12.5)); ny = max(2, round(L / 11.5))
    xs = [-W / 2 + W * i / nx for i in range(nx + 1)]; ys = [-L / 2 + L * j / ny for j in range(ny + 1)]
    for x in xs:
        for y in ys:
            h = HA if y < -L / 2 + ADM else H
            mb.box(x - 0.25, y - 0.25, 0.35, x + 0.25, y + 0.25, h, "steel")
    for y in ys:   # girders across
        h = HA if y < -L / 2 + ADM else H
        mb.box(-W / 2, y - 0.2, h - 0.9, W / 2, y + 0.2, h, "steel_primer")
    for x in xs:   # girders along
        mb.box(x - 0.2, -L / 2, H - 0.9, x + 0.2, L / 2, H, "steel_primer")
    for k in range(int(W / 2.0) + 1):   # joists
        x = -W / 2 + k * 2.0
        mb.box(x - 0.06, -L / 2 + ADM, H - 0.5, x + 0.06, L / 2, H - 0.1, "steel")
    # bracing (X) in end bays
    for x0, x1 in ((xs[0], xs[1]), (xs[-2], xs[-1])):
        for yy in (ys[1], ys[-2]):
            pass
    for y0, y1 in ((ys[2], ys[3]), (ys[-4], ys[-3])):
        for x in (xs[0], xs[-1]):
            mb.seg((x, y0, 0.4), (x, y1, H - 1), 0.25, "steel"); mb.seg((x, y1, 0.4), (x, y0, H - 1), 0.25, "steel")
    # admin block floor levels
    for z in (6.0, 12.0):
        mb.box(-W / 2, -L / 2, z - 0.3, W / 2, -L / 2 + ADM, z, "deck")
    # partial roof deck on first half
    mb.box(-W / 2, -L / 2 + ADM, H, W / 2, -L / 2 + ADM + (L - ADM) * 0.2, H + 0.15, "deck")
    return mb


def enclosure(L, W):
    mb = MB(); t = 0.35; hp = H + 1.2; y0 = -L / 2; y1 = L / 2; ya = -L / 2 + ADM
    # main hall walls (precast) with stone base
    mb.box(-W / 2, ya, 0, -W / 2 + t, y1, hp, "precast")           # west
    mb.box(W / 2 - t, ya, 0, W / 2, y1, hp, "precast")             # east
    mb.box(-W / 2, y1 - t, 0, W / 2, y1, hp, "precast")            # north
    mb.box(-W / 2 - 0.12, ya, 0, -W / 2, y1, 2.6, "stone")
    mb.box(-W / 2, y1, 0, W / 2, y1 + 0.12, 2.6, "stone")
    mb.box(-W / 2, ya, H - 0.3, W / 2, y1, H, "roof")              # roof
    # west facade office band: vertical glass strips + dark glass bays
    y = ya + 3
    while y < y1 - 6:
        mb.box(-W / 2 - 0.08, y, 3.2, -W / 2, y + 1.3, 10.6, "glass")
        y += 3.0
    nb = max(2, int((L - ADM) / 55))
    for k in range(nb):
        yc = ya + (L - ADM) * (k + 0.5) / nb
        mb.box(-W / 2 - 1.4, yc - 5, 2.6, -W / 2, yc + 5, H + 2.5, "frame")
        mb.box(-W / 2 - 1.5, yc - 4.6, 3.0, -W / 2 - 1.3, yc + 4.6, H + 2.1, "glass")
    # louvers on east (yard) wall
    y = ya + 4
    while y < y1 - 6:
        mb.box(W / 2, y, 4.0, W / 2 + 0.1, y + 6.0, 9.0, "louver"); y += 9.0
    # admin / office block at south end (taller, glass)
    mb.box(-W / 2 - 4, y0, 0, W / 2, ya, HA - 0.3, "precast_light")
    mb.box(-W / 2 - 4, y0, HA - 0.3, W / 2, ya, HA + 0.9, "precast_light")
    mb.box(-W / 2 - 4.1, y0 - 0.1, 0, W / 2 + 0.1, ya, 3.0, "stone")
    # big framed glass box at SW corner (as in elevation rendering)
    mb.box(-W / 2 - 5.2, y0 - 1.2, 3.0, -W / 2 + 24, y0 + 0.3, HA + 1.5, "frame")
    mb.box(-W / 2 - 5.3, y0 - 1.35, 3.6, -W / 2 + 23.4, y0 - 1.15, HA + 0.9, "glass")
    mb.box(-W / 2 - 5.4, y0 - 1.2, 3.0, -W / 2 - 4.0, y0 + ADM - 4, HA + 1.5, "frame")
    mb.box(-W / 2 - 5.55, y0 - 0.6, 3.6, -W / 2 - 5.35, y0 + ADM - 4.6, HA + 0.9, "glass")
    # mullions on the glass box
    for k in range(9):
        x = -W / 2 - 5.2 + k * 3.6
        mb.box(x, y0 - 1.45, 3.6, x + 0.15, y0 - 1.3, HA + 0.9, "frame")
    for z in (8.0, 13.0):
        mb.box(-W / 2 - 5.2, y0 - 1.45, z, -W / 2 + 23.4, y0 - 1.3, z + 0.15, "frame")
    # glass to south facade remainder
    mb.box(-W / 2 + 26, y0 - 0.1, 4, W / 2 - 4, y0, HA - 2, "glass")
    # north-end stair / glass tower
    mb.box(-W / 2 - 1.5, y1 - 14, 0, -W / 2, y1 - 2, H + 3.5, "frame")
    mb.box(-W / 2 - 1.6, y1 - 13.5, 2.6, -W / 2 - 1.45, y1 - 2.5, H + 3.0, "glass")
    # yard screen wall (east)
    xw = W / 2 + YW
    mb.box(xw - 0.3, ya, 0, xw, y1 - 4, 4.5, "precast_light")
    mb.box(W / 2, y1 - 4.3, 0, xw, y1 - 4, 4.5, "precast_light")
    mb.box(W / 2, ya, 0, xw, ya + 0.3, 4.5, "precast_light")
    return mb


def mep(L, W):
    mb = MB(); ya = -L / 2 + ADM; y1 = L / 2
    # rooftop air-handling units: 3 rows near the east edge + exhaust fans
    for row, x in enumerate((W / 2 - 6, W / 2 - 15, -W / 2 + 10)):
        y = ya + 6
        while y < y1 - 8:
            if row < 2 or (int(y) // 9) % 2 == 0:
                mb.box(x - 2.8, y, H, x + 2.8, y + 6.5, H + 2.3, "unit")
                for k in range(2):
                    mb.cyl(x - 1.3 + 2.6 * k, y + 3.25, H + 2.3, H + 2.45, 1.0, "fan", n=12)
            y += 9.0
    # small exhaust fans field
    for i in range(int((L - ADM) / 20)):
        for j in range(3):
            mb.cyl(-W / 2 + 18 + j * 10, ya + 10 + i * 20, H, H + 1.4, 0.7, "unit", n=10)
    # admin rooftop units
    mb.box(-W / 2 + 8, -L / 2 + 6, HA + 0.9, -W / 2 + 26, -L / 2 + 16, HA + 3.4, "unit")
    # generator yard: gensets across the yard with exhaust stacks + transformers
    y = ya + 3
    k = 0
    while y < y1 - 10:
        x0 = W / 2 + 4
        mb.box(x0, y, 0.25, x0 + 12.0, y + 3.4, 4.4, "genset")
        mb.cyl(x0 + 10.8, y + 1.7, 4.4, 6.6, 0.32, "dark", n=8)
        if k % 3 == 0:
            mb.box(x0 + 13.5, y, 0.25, x0 + 16.5, y + 3.0, 3.0, "transformer")
        y += 5.6; k += 1
    return mb


def tanks(cx, cy, rot):
    mb = MB()
    for i in range(4):
        for j in range(2):
            mb.cyl(i * 13.0, j * 13.0, 0, 11.0, 5.5, "tank", n=24)
    return mb


def site_dev(L, W):
    """ring road, parking, sidewalks around one pad (local frame)"""
    mb = MB(); ya = -L / 2 + ADM
    xo0, xo1 = -W / 2 - 22, W / 2 + YW + 14; yo0, yo1 = -L / 2 - 20, L / 2 + 14
    rw = 9.0
    for x0, y0, x1, y1 in ((xo0, yo0, xo1, yo0 + rw), (xo0, yo1 - rw, xo1, yo1), (xo0, yo0, xo0 + rw, yo1), (xo1 - rw, yo0, xo1, yo1)):
        mb.box(x0, y0, 0.0, x1, y1, 0.08, "asphalt")
    # sidewalk around building
    mb.box(-W / 2 - 13, yo0 + rw, 0.0, -W / 2 - 5.6, yo1 - rw, 0.12, "sidewalk")
    # yard apron (asphalt between yard wall and road)
    mb.box(W / 2 + YW, yo0 + rw, 0.0, xo1 - rw, yo1 - rw, 0.07, "asphalt")
    # west parking strip along office facade with stalls
    mb.box(xo0 + rw, ya - 10, 0.0, -W / 2 - 13, yo1 - rw - 20, 0.08, "asphalt")
    y = ya - 9
    while y < yo1 - rw - 21:
        mb.box(xo0 + rw + 0.2, y, 0.08, xo0 + rw + 5.2, y + 0.12, 0.09, "paint_white"); y += 2.7
    # lawn strips between road and building
    mb.box(xo0 + rw, yo0 + rw, 0.0, -W / 2 - 5.6, yo1 - rw, 0.04, "lawn")
    return mb


def campus_lawn():
    """lawn over the whole building zone (P7) – hull of pads expanded"""
    mb = MB()
    pts = []
    for b in S.BUILDINGS:
        name, X, Y, L, W, rot = bldg_frame(b)
        for x, y in ((-W / 2 - 30, -L / 2 - 28), (W / 2 + YW + 22, -L / 2 - 28), (W / 2 + YW + 22, L / 2 + 22), (-W / 2 - 30, L / 2 + 22)):
            pts.append(local_to_world(X, Y, rot, x, y))
    hull = convex_hull(pts)
    try:   # keep lawn inside the graded limits of disturbance
        from shapely.geometry import Polygon
        clip = Polygon(hull).intersection(Polygon([S.px(*q) for q in S.LOD_PX]).buffer(-25))
        if clip.geom_type == "Polygon": hull = list(clip.exterior.coords)[:-1]
    except ImportError:
        pass
    mb.poly(hull, 0.02, "lawn")
    return mb


def convex_hull(p):
    p = sorted(set(p))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0: lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(up) >= 2 and cross(up[-2], up[-1], q) <= 0: up.pop()
        up.append(q)
    return lo[:-1] + up[:-1]


def tree(mb, x, y, h, kind):
    if kind == "ever":
        mb.cyl(x, y, 0, h * 0.25, 0.18, "bark", n=6, cap=False)
        mb.cone(x, y, h * 0.15, h, h * 0.28, "foliage4", n=9)
    else:
        mb.cyl(x, y, 0, h * 0.5, 0.2, "bark", n=6, cap=False)
        for k in range(4):
            a = R.uniform(0, 6.28); d = h * 0.14 if k else 0
            mb.blob(x + d * math.cos(a), y + d * math.sin(a), h * (0.6 + 0.08 * k), h * R.uniform(0.2, 0.28), h * R.uniform(0.2, 0.27), f"foliage{kind}", n=8)


def landscaping(L, W):
    mb = MB(); xo0 = -W / 2 - 22; yo0, yo1 = -L / 2 - 20, L / 2 + 14
    y = yo0 + 14
    while y < yo1 - 10:
        tree(mb, xo0 - 5, y + R.uniform(-1, 1), R.uniform(8, 11), R.choice([0, 1, 2, 3, "ever"])); y += 16
    y = yo0 + 20
    while y < yo1 - 10:
        tree(mb, -W / 2 - 9.5, y, R.uniform(6, 8), R.choice([0, 1, 2])); y += 22
    # cars in parking strip
    ya = -L / 2 + ADM; y = ya - 9
    while y < yo1 - 9 - 21:
        if R.random() < 0.6:
            car(mb, xo0 + 9 + 2.6, y + 1.35, 0.0)
        y += 2.7
    return mb


def car(mb, x, y, ang):
    m = f"car{R.randrange(7)}"
    mb.obox(x, y, 0.15, 4.6, 1.85, 0.8, ang + math.pi / 2 * 0, m)
    mb.obox(x - 0.2, y, 0.95, 2.6, 1.7, 0.55, ang, "glass")


def crawler_crane(mb, x, y, ang, boom_ang=60, boom_len=55):
    mb.obox(x, y, 0, 8, 6.5, 1.4, ang, "dark")
    mb.obox(x, y, 1.4, 6, 4, 3.0, ang, "crane_red")
    c, s = math.cos(ang), math.sin(ang); ba = math.radians(boom_ang)
    p0 = (x + c * 2, y + s * 2, 3.5); p1 = (x + c * (2 + boom_len * math.cos(ba)), y + s * (2 + boom_len * math.cos(ba)), 3.5 + boom_len * math.sin(ba))
    for off in (-0.8, 0.8):
        q0 = (p0[0] - s * off, p0[1] + c * off, p0[2]); q1 = (p1[0] - s * off * 0.3, p1[1] + c * off * 0.3, p1[2])
        mb.seg(q0, q1, 0.35, "crane_red")
    mb.seg(p1, (p1[0], p1[1], 14), 0.06, "dark")


def mixer(mb, x, y, ang):
    mb.obox(x, y, 0.6, 9, 2.5, 1.0, ang, "paint_white")
    c, s = math.cos(ang), math.sin(ang)
    mb.obox(x + c * 3.5, y + s * 3.5, 1.6, 2.2, 2.4, 2.0, ang, "paint_white")
    mb.obox(x - c * 1.2, y - s * 1.2, 1.6, 5.5, 2.3, 2.3, ang, "crane_red")


# ----------------------------------------------------------------------------- build
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make_materials()
    root = bpy.context.scene.collection
    env = coll("ENV")
    C = {p: coll(p) for p in PHASES}

    # shadow catcher ground
    bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, 0))
    g = bpy.context.active_object; g.name = "ShadowCatcher_Ground"
    for c in g.users_collection: c.objects.unlink(g)
    env.objects.link(g); g.is_shadow_catcher = True
    g.data.materials.append(MATS["gravel"])

    # sun + sky
    sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(4)
    sun.color = (1.0, 0.96, 0.9)
    so = bpy.data.objects.new("Sun", sun); env.objects.link(so)
    so.rotation_euler = (math.radians(90 - 28), 0, math.radians(180 - 200))   # elev 28 deg, from SSW (ESTIMATED from photo shadows)
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.62, 0.68, 0.78, 1); bg.inputs[1].default_value = 0.9

    equip = MB()
    for idx, b in enumerate(S.BUILDINGS):
        name, X, Y, L, W, rot = bldg_frame(b)
        tag = name.replace("Building ", "B")
        foundations(L, W).build(f"{tag}_foundation", C["P3_Foundations"], (X, Y, 0), rot)
        structure(L, W).build(f"{tag}_steel", C["P4_Structure"], (X, Y, 0), rot)
        enclosure(L, W).build(f"{tag}_enclosure", C["P5_Enclosure"], (X, Y, 0), rot)
        mep(L, W).build(f"{tag}_mep", C["P6_MEP"], (X, Y, 0), rot)
        site_dev(L, W).build(f"{tag}_sitework", C["P7_SiteDevelopment"], (X, Y, 0), rot)
        landscaping(L, W).build(f"{tag}_landscape_cars", C["P8_Completed"], (X, Y, 0), rot)
        # construction equipment
        cx, cy = local_to_world(X, Y, rot, W / 2 + 8, -L / 4 + idx * 7)
        crawler_crane(equip, cx, cy, rot + math.pi / 2 + 0.4 * (idx % 2), 58 + 6 * (idx % 3), 50)
    equip.build("Cranes", C["P4_Structure"])
    mx = MB()
    for idx, b in enumerate(S.BUILDINGS):
        name, X, Y, L, W, rot = bldg_frame(b)
        for k in range(2):
            x, y = local_to_world(X, Y, rot, -W / 2 - 8, -L / 3 + k * L / 2.5)
            mixer(mx, x, y, rot + math.pi / 2)
    mx.build("Concrete_trucks", C["P3_Foundations"])

    # fuel tank farm west of D-1 north end (from aerial rendering, ESTIMATED position)
    name, X, Y, L, W, rot = bldg_frame(S.BUILDINGS[0])
    tx, ty = local_to_world(X, Y, rot, -W / 2 - 70, L / 2 - 30)
    tanks(tx, ty, rot).build("Fuel_tank_farm", C["P6_MEP"], (tx, ty, 0), rot)

    campus_lawn().build("Campus_lawn", C["P7_SiteDevelopment"])
    # main access road into campus (map green route, last part) + east perimeter road
    road = MB()
    for key in ("Main Access (green route)", "East Perimeter Road"):
        pl, wd, kind = S.ROADS[key]
        road.ribbon([S.px(*p) for p in pl], wd, 0.06, "asphalt")
    road.build("Access_roads", C["P7_SiteDevelopment"])

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = 64; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 4
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    cam = bpy.data.cameras.new("PhotoCam"); co = bpy.data.objects.new("PhotoCam", cam); env.objects.link(co); sc.camera = co
    cam.clip_end = 20000; cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36


def set_phase(n):
    """show collections up to phase n (3..8). Phase 2 = nothing (raw photo)."""
    for i, p in enumerate(PHASES):
        c = bpy.data.collections[p]
        vis = (i + 3) <= n
        # steel is hidden once walls exist, foundations formwork too (keeps render light)
        if p == "P4_Structure" and n >= 5: vis = False
        c.hide_render = not vis; c.hide_viewport = not vis
    for o in bpy.data.collections["P3_Foundations"].objects:
        if o.name == "Concrete_trucks": o.hide_render = n != 3
    for o in bpy.data.collections["P4_Structure"].objects:
        if o.name == "Cranes": o.hide_render = n not in (4,)


if __name__ == "__main__":
    out = sys.argv[-1] if sys.argv[-1].endswith(".blend") else os.path.join(os.path.dirname(__file__), "..", "blend", "datacenter_campus.blend")
    build()
    set_phase(8)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print("saved", os.path.abspath(out))
