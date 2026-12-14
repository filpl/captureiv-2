# Data Center Campus: construction photomontage (Buildings B, C, D)

The 6 building footprints from the site map are built in Blender. They are rendered through cameras matched to the real drone photos, and composited into the photos as construction phases.

```
reference/    client inputs (site map, orthophoto, drone photos, renderings, isometric)
scripts/      site_data.py          digitized site geometry (map px -> metres, scale ESTIMATED)
              build_scene.py        builds blend/datacenter_campus.blend (phase collections P3..P8)
              camsolve.py           solves drone camera from control points/lines
              camrefine.py          refines camera against the georeferenced orthophoto
              rectify.py / photomatch_check.py / qc_overlay.py   QC tools
              render_photomatch.py  renders phases through a matched camera + composites onto the photo
              make_video.py         dissolve sequence with push-in and captions -> MP4
photomatch/   solved cameras (IMG_0364.json, IMG_0371.json)
renders/      outputs (stills per phase, MP4)
docs/ASSUMPTIONS.md   verified vs estimated values, QC results
```

## Rebuild
```bash
python -m venv bv && bv/bin/pip install bpy==5.3.1 scipy pillow shapely   # Python 3.13
bv/bin/python scripts/build_scene.py
bv/bin/python scripts/render_photomatch.py photomatch/IMG_0371.json renders/photomontage 1.0 48
bv/bin/python scripts/make_video.py renders/construction_photomontage.mp4 renders/photomontage IMG_0371 IMG_0364
```
To change the scale, edit `SCALE_M_PER_PX` in `site_data.py`. Then re-solve the cameras (`camsolve.py`, `camrefine.py`) and rebuild.

The `.blend` file opens in Blender 5.3. Each phase is a collection (`P3_Foundations` … `P8_Completed`). The camera is `PhotoCam`; `render_photomatch.py` sets it from the json files.
