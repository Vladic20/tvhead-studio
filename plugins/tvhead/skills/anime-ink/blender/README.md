# anime-ink / blender — 3-D toon pipeline (Blender 5.2 + VRM)

- `ak3/core.py` — cel (toon) materials, inverted-hull ink outline, lights, camera, render.
- `ak3/char.py` — fully procedural rigged character (fallback, lower quality).
- `ak3/vrm.py` — `Actor(name, kind)`: CC0 VRoid model -> recoloured original cast, cel re-shade, outline,
  IK targets (`pose(hand_R=..., foot_L=...)`), facial shape keys (`expr('angry')`), `fingers()`, `sword()`, `haori()`.
- `ak3/env.py` — sets (neon wet street, burning street) and the screen-demon creature.
- `ak3/faces.py` — `Face(actor, look)`: repaints a VRoid actor's eyes / skin at runtime from its own UVs
  (multi-ring irises, pupil shapes incl. demon slit, glow, highlight kinds, eye-white, ink line weight, blush/hatching,
  sweat, tears, scars/tattoos, hard cel shadow + ellipsoid face normals), hair recolour with gradient tips, extra hair
  pieces on the head bone (`piece('spiky'|'ponytail'|'side')`), expressions = shape keys + texture swaps
  (`expr('calm'|'rage'|'shock'|'crying'|'smirk'|'determined'|'focus')`). Presets: `IRIS`, `LOOKS`, `EXPR`.
  Close-ups: `AK3_HEAD_ONLY=1 blender -b -P examples/test_faces.py -- <cast> <look> <outdir> [size] [1] [expr,..] [samples]`
  (`AK3_HEAD_ONLY` skips haori/visor for speed).
- `tex/` — numpy texture painters used by faces.py (`paint` SDF canvas, `eyes`, `skin`; `skin.MARKS`).
- `facetex.py` — painted anime face decals for procedural heads.
- `fetch_models.sh` — downloads the CC0 models into `vrm/` (not in git).

Setup: Blender 5.2 (blender.org) + VRM Add-on for Blender extension
(`blender --command extension install-file -r user_default -e VRM_Addon_for_Blender-Extension-*.zip`).
Run scripts WITHOUT `--factory-startup` (it disables the add-on):
`blender -b -P examples/test_vrm_actor.py`.
On a CPU-only VM keep previews small, few samples, and turn shadows off on point lights (`light.data.use_shadow = False`): shadowed point lights cost minutes per frame.

Licences: VRoid sample models listed in fetch_models.sh are CC0 (VRoid Project). AvatarSample_A/B/C are NOT CC0 — do not use.
