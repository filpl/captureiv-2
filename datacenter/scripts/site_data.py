"""
Site geometry digitized from reference/site_map_annotated_IMG_0362.png (661 x 682 px).

All source coordinates are MAP PIXELS (x right, y down) read off a gridded
enlargement of that image.  They are converted to metres with SCALE_M_PER_PX.

VERIFIED vs ESTIMATED
---------------------
* Relative positions, orientations and footprint proportions come straight
  from the map (VERIFIED against the drawing, to roughly +/-2 px).
* SCALE_M_PER_PX is ESTIMATED (no scale bar or dimension was supplied).  It was
  chosen from vehicle sizes in the drone photos and residential lot sizes on
  the base map.  Change it here and rebuild to rescale the whole project.
* Building height (12 m), admin block, yard widths, rooftop equipment layout,
  internal road alignment, parking and terrain relief are ESTIMATED.
"""
import math

SCALE_M_PER_PX = 3.4          # ESTIMATED
ORIGIN_PX = (340.0, 330.0)    # map pixel that becomes world (0,0)
MAP_NORTH_UP = True           # ASSUMED: base map is north-up


def px(x, y):
    """map pixel -> world metres (X east, Y north)"""
    return ((x - ORIGIN_PX[0]) * SCALE_M_PER_PX, (ORIGIN_PX[1] - y) * SCALE_M_PER_PX)


def pts(lst):
    return [px(x, y) for x, y in lst]


# ---------------------------------------------------------------------------
# Building footprints (dark-blue outlines).  Long axis is rotated 21.5 deg
# clockwise from map north (measured from 6 footprints: 20-23 deg).
# ---------------------------------------------------------------------------
BLDG_ROT_DEG = 21.5            # VERIFIED (measured)
BLDG_WIDTH_PX = 20.0           # VERIFIED proportion (measured 19-23 px)
BUILDINGS = [
    # name,          centre px,        length px
    ("Building D-1", (311.3, 224.3), 92.0),
    ("Building D-2", (344.2, 213.9), 92.0),
    ("Building C-1", (318.7, 319.0), 59.0),
    ("Building C-2", (352.5, 322.8), 92.0),
    ("Building C-3", (389.6, 309.6), 92.0),   # labelled 'ACB' area on map
    ("Building B",   (343.0, 383.0), 56.0),
]
BLDG_HEIGHT = 12.0             # ESTIMATED per client answer (single storey)
ADMIN_HEIGHT = 16.0            # ESTIMATED
YARD_WIDTH = 22.0              # ESTIMATED (fits cyan pad outline width ~33 px)

# ---------------------------------------------------------------------------
# Property boundary (edge of the orthophoto / site map aerial)
# ---------------------------------------------------------------------------
BOUNDARY_PX = [
    (300, 5), (330, 5), (380, 15), (405, 40), (415, 90), (420, 150), (425, 200),
    (440, 240), (455, 270), (465, 300), (485, 330), (520, 346), (545, 372),
    (560, 421), (570, 471), (560, 541), (540, 581), (515, 631), (500, 642),
    (450, 656), (400, 666), (340, 668), (300, 662), (250, 641), (200, 610),
    (165, 581), (130, 548), (95, 541), (65, 500), (80, 451), (110, 411),
    (150, 371), (200, 345), (235, 280), (250, 230), (262, 140), (265, 80),
    (280, 40),
]

# Limits of disturbance (graded area) traced from the orthophoto / map aerial
LOD_PX = [
    (272, 45), (330, 38), (350, 105), (398, 140), (418, 250), (428, 330),
    (448, 372), (500, 420), (528, 470), (522, 525), (498, 600), (470, 628),
    (400, 645), (340, 652), (298, 642), (282, 600), (272, 540), (282, 470),
    (248, 405), (233, 350), (252, 300), (262, 200), (266, 110),
]

# ---------------------------------------------------------------------------
# Creek / river (light-blue band on the base map)
# ---------------------------------------------------------------------------
CREEK_WEST_PX = [(235, -40), (235, 50), (240, 100), (235, 165), (220, 250),
                 (205, 300), (190, 340), (150, 352), (80, 406), (0, 486), (-80, 560)]
CREEK_EAST_PX = [(395, -40), (415, 50), (440, 100), (450, 150), (460, 190),
                 (478, 245), (500, 318), (550, 350), (600, 370), (661, 388), (740, 400)]
CREEK_WIDTH_M = 22.0           # ESTIMATED from map band width

# ---------------------------------------------------------------------------
# Labelled areas
# ---------------------------------------------------------------------------
PPL_SUBSTATION_PX = [(390, 498), (497, 446), (517, 486), (428, 563), (390, 518)]
AUBREY_LAYDOWN_PX = [(360, 458), (410, 438), (428, 463), (372, 501)]
EXIT_LAYDOWN_PX = [(347, 453), (380, 441), (388, 456), (353, 466)]   # magenta
PPL_LAYDOWN_PX = [(435, 578), (462, 568), (475, 594), (452, 611)]
PPL_ACCESS_YARD_C = (362.5, 563.5)   # dark-green octagon, radius px
PPL_ACCESS_YARD_R = 27.0
CHECKPOINT_PX = (340.0, 633.0)
CHECKPOINT_YARD_PX = [(310, 627), (322, 617), (332, 630), (320, 640)]  # orange

BASINS = {   # name: polygon px   (depressions, ESTIMATED depth 3 m)
    "K1 Basin": [(282, 62), (318, 58), (332, 100), (288, 106)],
    "K1 Cells": [(279, 112), (338, 108), (346, 146), (281, 152)],
    "R1 Basin": [(240, 330), (268, 325), (275, 372), (246, 380)],
    "F1 Basin": [(420, 350), (442, 346), (450, 368), (426, 372)],
    "D1 Basin": [(412, 386), (440, 381), (446, 398), (416, 403)],
    "A1 Basin": [(480, 556), (510, 548), (518, 570), (488, 580)],
}

# ---------------------------------------------------------------------------
# Roads (centre-lines, px) -- from coloured routes and grey roads on the map
# ---------------------------------------------------------------------------
ROADS = {
    # name: (polyline px, width m, kind)
    "Country Road": ([(-60, 700), (120, 672), (260, 668), (343, 668), (460, 660), (560, 650), (720, 632)], 9.0, "public"),
    "Main Access (green route)": ([(343, 668), (343, 640), (372, 632), (380, 612), (390, 592), (397, 570),
                                    (396, 548), (386, 530), (372, 505), (360, 480), (350, 455), (342, 432),
                                    (336, 414)], 9.0, "site"),
    "Exit Route (red route)": ([(336, 424), (318, 418), (305, 430), (294, 458), (296, 492), (305, 520),
                                (299, 545), (292, 568), (318, 574), (342, 588), (346, 610), (340, 633)], 8.0, "site"),
    "East Perimeter Road": ([(372, 410), (400, 400), (418, 372), (416, 330), (410, 260), (402, 190), (394, 150)], 8.0, "site"),
    "Substation Access": ([(386, 530), (410, 520), (440, 506)], 7.0, "site"),
}
