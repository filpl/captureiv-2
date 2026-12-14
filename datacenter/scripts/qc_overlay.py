"""QC: draw digitized geometry back over the source site map."""
import sys, math
from PIL import Image, ImageDraw
sys.path.insert(0, __import__('os').path.dirname(__file__))
import site_data as S
src = sys.argv[1]; out = sys.argv[2]; z = 2
im = Image.open(src).convert('RGB'); im = im.resize((im.width*z, im.height*z))
d = ImageDraw.Draw(im, 'RGBA')
P = lambda l: [(x*z, y*z) for x, y in l]
d.line(P(S.BOUNDARY_PX + S.BOUNDARY_PX[:1]), fill=(255, 255, 255, 255), width=2)
d.line(P(S.LOD_PX + S.LOD_PX[:1]), fill=(255, 140, 0, 255), width=2)
for c in (S.CREEK_WEST_PX, S.CREEK_EAST_PX): d.line(P(c), fill=(0, 90, 255, 255), width=3)
a = math.radians(S.BLDG_ROT_DEG); u = (math.sin(a), math.cos(a)); v = (math.cos(a), -math.sin(a))
for n, (cx, cy), L in S.BUILDINGS:
    W = S.BLDG_WIDTH_PX
    cs = [(cx + su*u[0]*L/2 + sv*v[0]*W/2, cy + su*u[1]*L/2 + sv*v[1]*W/2) for su, sv in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    d.polygon(P(cs), outline=(255, 0, 255, 255), fill=(255, 0, 255, 60))
for poly in [S.PPL_SUBSTATION_PX, S.AUBREY_LAYDOWN_PX, S.EXIT_LAYDOWN_PX, S.PPL_LAYDOWN_PX, S.CHECKPOINT_YARD_PX] + list(S.BASINS.values()):
    d.polygon(P(poly), outline=(255, 255, 0, 255))
for n, (pl, w, k) in S.ROADS.items(): d.line(P(pl), fill=(0, 0, 0, 255), width=2)
im.save(out)
