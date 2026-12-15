# Issue format (Grasshopper -> portal)

Grasshopper writes ONE file per issue: `issue.json`. Everything the site shows (marking plans,
cutting list, xlsx, QA, later the 3D preview) is derived from it by `build/build.py`.
Grasshopper never lays anything out; it only supplies numbers and coordinates.

```jsonc
{
  "format": 1,
  "project": { "code": "PESP-PAV", "name": "PESP Pavilion roof", "client": "BlueScope / Fielders" },
  "issue":   { "id": "A", "date": "2026-12-20", "note": "free text shown on the drawing" },
  "product": "FreeForm",
  "rules": {                       // all mm
    "max_width_mm": 400, "min_width_mm": 220,
    "clip_spacing_mm": 900,        // clips per sheet = ceil(length / spacing)
    "type_tolerance_mm": 1         // sheets share a cut type if length, End 1, End 2 all agree within this
  },
  "zones":  [ { "id": "A", "name": "Outer ring" } ],
  "guides": [ { "id": "IR9", "after": "A", "before": "B", "profile": "SHS150*150*9.0" } ],   // optional: fixed seams (interim rafters)
                                   // between two zones. The seam shared by zone `after` (its last) and zone `before` (its first) is the guide;
                                   // the build draws it dashed orange on the marking plans and as a tube on the 3D page
  "sheets": [
    { "id": "A001", "zone": "A",
      "length_mm": 3030.0,         // true length along the roof surface (3D)
      "w1_mm": 399.8, "w2_mm": 335.2,   // true widths at End 1 / End 2 (3D)
      "end1": [[x,y],[x,y]],       // plan coordinates (model mm) of the two corners at End 1
      "end2": [[x,y],[x,y]] }      // corners at End 2, same order (corner 0 joins corner 0)
  ]
}
```

Rules of the road
- Lengths and widths are 3D true values from the roof surface. Plan coordinates are only for drawing.
- Sheet `id` is `<zone letter><3 digits>` and must be unique. The build derives `type` (`TA01`...) and `clips`.
- Optional `"synthetic": true` stamps TEST DATA on every output.
- Model units are millimetres. Do not rescale.
- Not yet in the format: roof context for the 50 mm gutter/apex-purlin checks, 3D mesh (`model.glb`), background linework.

Build: `portal/.venv/Scripts/python.exe portal/build/build.py <issue_dir>` -> `portal/site/`.
Test data: `python portal/sample/make_sample.py` (synthetic, labelled as such).
