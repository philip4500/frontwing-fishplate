# Front wing: fishplate flap adjustment showcase

Open: double-click `start.command` (it starts a local server and opens http://localhost:8765). Needs internet for three.js (CDN).

- `wing.glb`: all solids tessellated from `fishplatetestasm_asm.stp` (mm, x forward, z up)
- `mech.json`: pivot, vernier holes and plate outlines; the viewer works out the valid flap angles from these
- `tools/convert.py <step> <outdir>`: STEP → `wing.glb` + `info.json` (needs `cadquery-ocp`, `numpy`)
- `tools/outline.py <step> <out.json>`: plate outlines for the 2D section

- `skins.glb`: wing skins from `er27-0501a-0110_asmsurfaces.stp`. Built with
  `tools/skins.py <surfaces.stp> skins.glb ER27-0501P-0827,ER27-0501P-0828,ER27-0501P-0829 350,600`,
  which cuts those flap-element skins at y = ±350 and ±600. The pieces between the cuts are the moving flap segments.
