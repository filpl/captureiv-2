# Data Center Campus: inputs, assumptions and QC

## Inputs used
| File (reference/) | Used for |
|---|---|
| `site_map_annotated_IMG_0362.png` | **Primary layout source.** Building footprints (B, C, D), basins, roads, substation, laydowns |
| `orthophoto_IMG_0361.png` | Georeferenced to the site map (scale 0.81, offset 125/4 px, fitted by image correlation); used to camera-match the drone photos |
| `drone_IMG_0363…0371.jpg` | Real site photographs used as photomontage backplates (0364 and 0371 matched so far) |
| `building_isometric_IMG_0359.png` | Building massing: long hall, taller office/admin end, rooftop units, equipment yard along one long side |
| `final_*_rendering_IMG_0375…0378.png` | Final look: beige precast with joints, stone base, dark framed glass boxes, light roofs, generator "comb" yard, tank farm, lawns and trees |
| `reference_completed_IMG_0358.png` | Rooftop-unit density reference |

## Verified (from the drawings)
* Relative positions, orientation (long axis 21.5° west of north) and length/width proportions of the 6 building footprints:
  D-1, D-2, C-1, C-2, C-3 and B. Long halls are 92 map px long, short halls (C-1, B) are 56–59 px, and all are 20 px wide.
* Locations of the K1, R1, F1, D1 and A1 basins, the PPL substation, the laydown areas, the security checkpoint and the access routes. These are digitized to about ±2 map px.

## Estimated (no dimension supplied; please confirm)
| Item | Value used | Basis |
|---|---|---|
| Map scale | **3.4 m per map px** | Residential lot sizes on the base map. Cross-checked against vehicles in the matched photos: water truck 9.3 m, excavator 13.8 m (plausible) |
| Footprint size | Long halls 313 × 68 m; C-1 201 × 68 m; B 190 × 68 m | Scale × map proportions |
| Main hall height | 12 m to roof, 13.2 m parapet | Client answer ("single storey ~12 m"), consistent with the elevation rendering (car-height ratio) |
| Office/admin block | 34 m long at the south end, 18 m high, framed glass box at the SW corner | Elevation rendering |
| Generator/equipment yard | 22 m wide along the east side, gensets 12 × 3.4 × 4.4 m at 5.6 m spacing | Isometric drawing and aerial rendering ("comb"); fits the cyan pad outline width |
| Fuel tank farm | 8 tanks, Ø11 m, west of D-1's north end | Aerial rendering only (not on the site plan) |
| Ring roads, parking and lawn | 9 m ring road around each pad; parking along the office facade | Isometric drawing and renderings. Internal road geometry is not on the site plan |
| Sun | Elevation 28°, from SSW | Estimated from the late-autumn drone photos |

## Photomatch QC
* Each photo camera is solved from map control points and lines (`photomatch/*.json`), then refined by correlating the photo with the projected orthophoto (`scripts/camrefine.py`).
* Cross-check: both photos are projected onto the ground (`scripts/rectify.py`). The grey pads, haul roads and excavations land in the same map positions in both, to within about 20–30 m.
* **Known tolerance:** composited buildings may sit up to about 20–30 m off their true positions. The site map has no coordinates and the orthophoto predates the drone photos. A CAD/DWG site plan with coordinates, or one surveyed dimension, would remove most of this error.
* The ground is treated as level (z = 0) inside the graded area. Basins and slopes stay as they appear in the photo.

## Not shown / limits
* Phase 1 (existing, pre-construction) cannot be shown on these photos, because they were taken after grading. The photo itself is the Phase 2 (site preparation) state.
* Only Buildings B, C and D (the 6 footprints on the site map) are modelled. The other clusters in the aerial rendering are not on the supplied plan.
