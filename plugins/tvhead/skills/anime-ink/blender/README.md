# anime-ink / blender — 3-D toon pipeline (Blender 5.2 + VRM)

- `ak3/core.py` — cel (toon) materials, inverted-hull ink outline, lights, camera, render.
- `ak3/char.py` — fully procedural rigged character (fallback, lower quality).
- `ak3/vrm.py` — `Actor(name, kind)`: CC0 VRoid model -> recoloured original cast, cel re-shade, outline,
  IK targets (`pose(hand_R=..., foot_L=...)`), facial shape keys (`expr('angry')`), `fingers()`, `sword()`, `haori()`.
- `ak3/env.py` — sets (neon wet street, burning street) and the screen-demon creature.
- `facetex.py` — painted anime face decals for procedural heads.
- `fetch_models.sh` — downloads the CC0 models into `vrm/` (not in git).

Setup: Blender 5.2 (blender.org) + VRM Add-on for Blender extension
(`blender --command extension install-file -r user_default -e VRM_Addon_for_Blender-Extension-*.zip`).
Run scripts WITHOUT `--factory-startup` (it disables the add-on):
`blender -b -P examples/test_vrm_actor.py`.

Licences: VRoid sample models listed in fetch_models.sh are CC0 (VRoid Project). AvatarSample_A/B/C are NOT CC0 — do not use.
