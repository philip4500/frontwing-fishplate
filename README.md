# Front wing: fishplate flap adjustment showcase

Open: double-click `start.command` (it starts a local server and opens http://localhost:8765). Needs internet for three.js (CDN).

- `wing.glb`: all solids tessellated from `fishplatetestasm_asm.stp` (mm, x forward, z up)
- `mech.json`: pivot, vernier holes and plate outlines; the viewer works out the valid flap angles from these
- `tools/convert.py <step> <outdir>`: STEP → `wing.glb` + `info.json` (needs `cadquery-ocp`, `numpy`)
- `tools/outline.py <step> <out.json>`: plate outlines for the 2D section

- `skins.glb`: wing skins from `er27-0501a-0110_asmsurfaces.stp`. Built with
  `tools/skins.py <surfaces.stp> skins.glb ER27-0501P-0827,ER27-0501P-0828,ER27-0501P-0829 350,600`,
  which cuts those flap-element skins at y = ±350 and ±600. The pieces between the cuts are the moving flap segments.

## Rev B parts
`wing.glb` has the ±6° rev C fishplates (0981-C, 0982-C, 0984-C, 0985-C) and rib 0892-B / support 0894-B from `ER27_FW_fishplates_midrib_PM6_0p5deg.stp` (pivot at x 425, z 200), merged with
`tools/merge.py old.glb new.glb wing.glb "OLD=NEW:SRC,..."`. The middle rib 0892-B now turns on the flap pivot (425, 200),
so it is listed in `extraMoving`; its support 0894-B is in `extraFixed`. Hole patterns and outlines come from `tools/wires.py`.

After changing `wing.glb`, `skins.glb` or `mech.json`, bump `ASSET_V` in `index.html` so browsers don't show a cached copy.
