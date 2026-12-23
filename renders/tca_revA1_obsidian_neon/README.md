# TCA Rev A.1 portfolio render set: Obsidian Neon

Render-only Baku (headless Blender 5.3, Cycles Metal) stills of the locked Rev A.1 thrust chamber assembly.
No locked CAD, STEP, injector, design spec or drawing file was modified. All geometry comes from the locked
STEP exports and is tool-generated in `scripts/prep_tca_render_meshes.py`.

## Art direction

- Obsidian Neon: obsidian cyclorama, deep violet floor pool, warm 3200 K copper rim, violet `#8E63FF`
  and electric magenta `#FF3E9D` rim lights, pale lilac frosted laser etch. One palette across all four scenes.
- SpaceX-clean material finishes: clean satin 316L stainless steel, dark grey bead-blasted Inconel 625,
  clean satin GRCop-42 copper, matte black EPDM seals and P-clamp cushion, dark satin A-286 M8 SHCS hardware.
- Clean photographic stills: soft seamless studio key, soft contact shadows, no overlay graphics, no bloom,
  no haze, no lens flare. AgX view transform, Medium High Contrast look.
- Physical laser etch on the Ø186 injector flange rim: `Ajeet Krishnasamy`.

## Render-only props

- 12x M8 socket-head cap screws on the Ø162.00 mm BCD, 30 deg pitch, head up on the flange land.
- P-clamp elastomer cushion inside the opened bracket bore on the vertical riser.
- Subtle heat-tinted weld beads at the bellows collars (Z = 39.7 and 85.3 mm).
- Flange etch decal wrapped on the flange rim (physical color, no screen typography).

## Scenes

| # | Scene | Framing | Notes |
|---|-------|---------|-------|
| 01 | hero | 85 mm, 3/4 view, slightly upward, f/11 | Full mated assembly, all props, etch facing camera |
| 02 | exploded | 85 mm, 3/4 view, f/14 | Liner at the origin, jacket +520 mm, injector stack separated axially, 12 floating bolts above the faceplate, transfer line offset radially +175 mm and axially +520 mm at 15 deg |
| 03 | cutaway | 85 mm, f/11 | Y = 0 half section at 116 deg azimuth: copper chamber, jacket, injector section, orings |
| 04 | macro | 105 mm, f/4.5 | Bellows, P-clamp and cushion, outlet pad, flange bolts, etch, shallow depth of field |

## Outputs

- `masters/0N_<scene>_master.png`: 2400 x 3000, 4:5 portrait, 8-bit sRGB PNG, 200 Cycles samples + OIDN.
- `social/0N_<scene>_1080x1350.jpg`: 1080 x 1350 sRGB JPEG (quality 92), resampled from the master.
- `square/0N_<scene>_1080x1080.jpg`: 1080 x 1080 sRGB JPEG (quality 92), center crop of the master.
- `source/build_scene.js`: Baku Psychoscript scene builder (materials, cyclorama, light rig, props, cameras, render settings).
- `source/<scene>.blend`: saved Baku scene per shot (not committed; large binary).
- `source/mesh/`: derived triangle buffers and `manifest.json` (not committed; rebuild with the prep script).

## Reproduce

```sh
.venv/bin/python scripts/prep_tca_render_meshes.py
cd renders/tca_revA1_obsidian_neon/source
for sc in hero exploded cutaway macro; do
  ba --session tca_render script build_scene.js --root . --params "{\"scene\":\"$sc\",\"save\":\"$PWD/$sc.blend\"}"
  ba --session tca_render session.open --path "$PWD/$sc.blend"
  ba --session tca_render render.frame --path "../../masters/0N_${sc}_master.png" --samples 200 --device GPU
done
```
