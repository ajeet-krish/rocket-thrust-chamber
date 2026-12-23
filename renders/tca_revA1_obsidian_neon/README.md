# TCA Rev A.1 portfolio render set: LPBF Gunmetal + Stealth-Red

Render-only Baku (headless Blender 5.3, Cycles Metal) stills of the locked Rev A.1 thrust chamber assembly.
No locked CAD, STEP, injector, design spec or drawing file was modified. All geometry comes from the locked
STEP exports and is built by `scripts/prep_tca_render_meshes.py`.

## Colorway

- **LPBF Gunmetal + Stealth-Red** on a graphite cyclorama, one palette across all four stills.
- LPBF Inconel 625 jacket (`lpbf_inconel_gunmetal`): `#363b42`, Metallic 0.85, Roughness 0.55, scale-800
  micro-grain bump (strength 0.04).
- CNC-machined jacket interfaces (`cnc_inconel_machined`, `#b8c0c8`, Metallic 0.92, Roughness 0.22):
  head-end flange rim and mating faces, forward/aft diamond port faces, TVC clevis lug faces and pin bores,
  sensor boss faces and bores, exit stiffening ring chamfer.
- 316L polished stainless (`ss316l_polished`, `#d6dce2`, Metallic 0.96, Roughness 0.16): injector dome,
  faceplate, baffle, transfer tubes, reducer cap, lower flange; dome and faceplate carry 0.25 brushed anisotropy.
- Bellows (`ss316l_bellows_heattint`, `#e2e7ed`, Metallic 0.98, Roughness 0.10) with TIG weld heat-tint bands
  at both collars (straw `#d4b475` to amber `#b86b3a` to faint violet `#5a4b78`, about 2.5 mm wide).
- Stealth-red anodized accent hardware (`anodized_crimson_stealth_red`, `#9e1318`, Metallic 0.85, Roughness 0.26):
  P-clamp ring, upper clamp ring, lower union collar.
- P-clamp cushion matte charcoal elastomer (`#1c1f24`, Roughness 0.82); bracket arm/shoe black-oxide steel
  (`#20242a`, Metallic 0.80, Roughness 0.42); 12x M8 flange bolts black-oxide steel (`#1c1f24`, Metallic 0.82,
  Roughness 0.42).
- GRCop-42 liner (`grcop42_satin_copper`, `#c46d45`, Metallic 0.96, Roughness 0.25): rose-copper internal
  chamber and 60-channel closeout.
- Fiber-laser annealed marking on the Ø186 flange rim, reading `Ajeet Krishnasamy`: `#262a30`, Metallic 0.65,
  Roughness 0.32, flush (0.03 mm offset) with subtle 0.02 bump.

## Studio

- Large seamless dark graphite cyclorama (`#111419`, Roughness 0.58, Specular IOR Level 0.18), 32 m wide.
- Neutral-white 5500K large softbox key (low peak radiance so polished steel stays unclipped), cool-white
  6500K edge rims on the stainless/Inconel profile, restrained warm 3800K fill rim for the copper and TIG
  heat tint, low neutral front fill. No colored floor pool, no pink/purple rims, no blue bounce.
- AgX view transform, Medium High Contrast look, Cycles 256 samples, OpenImageDenoise with
  Albedo + Normal passes.

## Per-shot notes

- `02_exploded`: liner at the origin, jacket +520 mm, injector stack separated axially, 12 bolts floating above
  the faceplate, transfer line offset radially +175 mm and axially +520 mm at 15 deg.
- `03_cutaway`: Y = 0 half section at 116 deg with a larger, softer key; the copper throat keeps rich shading
  with no white hotspot and zero blue bounce inside the Rao bell.
- `04_macro`: 105 mm framing, key reduced about 35 percent plus -0.18 EV exposure, depth of field disabled
  (f/22 equivalent full sharpness) so bellows, crimson P-clamp, engraving, dome, bolts, sensor boss and
  reducer cap hold focus together.

## Fast look-dev gate

`checks/check_hero_64s.png` and `checks/check_macro_64s.png` are the 64-sample 2400 x 3000 gate passes.
Both report 0.00 percent clipped pixels; the final 256-sample masters report max luma 0.996 (hero),
1.000 with 0.01 percent clipped glint pixels (exploded), 0.987 (cutaway), 0.987 (macro).

## Outputs

- `masters/0N_<scene>_master.png`: 2400 x 3000, 4:5 portrait, 8-bit sRGB PNG, 256 samples + OIDN.
- `social/0N_<scene>_1080x1350.jpg`: 1080 x 1350 sRGB JPEG (quality 92).
- `square/0N_<scene>_1080x1080.jpg`: 1080 x 1080 sRGB JPEG (quality 92), center crop.
- `source/build_scene.js`: Baku Psychoscript scene builder (materials, cyclorama, light rig, props, cameras, render settings).
- `source/<scene>.blend` and `source/mesh/`: saved scenes and derived buffers (not committed; large binaries).

## Reproduce

```sh
.venv/bin/python scripts/prep_tca_render_meshes.py
cd renders/tca_revA1_obsidian_neon/source
i=1
for sc in hero exploded cutaway macro; do
  n=$(printf "%02d" $i)
  ba --session tca_render script build_scene.js --root . --params "{\"scene\":\"$sc\",\"save\":\"$PWD/$sc.blend\"}"
  ba --session tca_render session.open --path "$PWD/$sc.blend"
  ba --session tca_render render.frame --path "../../masters/${n}_${sc}_master.png" --device GPU
  i=$((i+1))
done
```
