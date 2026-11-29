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

## Library (one entry point: `ak3/library.py`)

```python
from ak3 import core as C, library as L, cast
C.reset(1080, 1920, 16)
S = L.location('city.neon_street', seed=2)   # anchors, cameras, lights
hero = cast.spawn('kaito', pose='slash')      # VRoid-based original cast
L.prop('katana', variant=3)
print(L.catalog())
```

| Area | Module | Presets |
|---|---|---|
| City sets | `ak3/sets/city.py` | neon_street, alley, rooftop, burning, corridor |
| Supernatural sets | `ak3/sets/domain.py` | red_domain, black_hole, white_room, sky_islands, abyss, streamer_room, screen_lair |
| Nature sets | `ak3/sets/nature.py` | shrine, forest, cliff, beach, snow, interior |
| Urban sets 2 | `ak3/sets/urban2.py` | subway, train, market, bridge, fortress, warehouse, rooftop, arena (arena builds slowly, ~5 min CPU) |
| Cast | `ak3/cast.py` | kaito, ren, oboro, hana, yui, gorou, vesper, lumi, mod7, pip, saya + creatures husk, glitch, wraith; poses stance, dash, slash, block, jump_strike, hit_reaction |
| VFX | `ak3/fx.py` | 28: water/fire/thunder/wind/flower/ice/void breath trails, slash arcs, impact flash, shockwave, cracks, debris, sparks, embers, smoke, dust, rain, speed lines, aura, afterimages |
| Cameras + fight animation | `ak3/cams.py`, `ak3/anim.py` | shot types and moves (push-in, whip pan, orbit, crash zoom, shake), fight moves + combo sequencer, stepped on-twos timing |
| Lighting + grading | `ak3/look.py` | lighting rigs and colour grades per mood |
| Faces / eyes / hair | `ak3/faces.py`, `tex/` | layered anime eyes, skin and hair texture painters, 7 expressions |
| Props | `ak3/props.py` | 43: 17 weapons, 9 street, 8 interior, 9 fantasy |
| Extra models | `models.json` | 77 CC0/CC-BY low-poly characters and creatures (credit lines in `attribution`) |
| Stories | `presets/stories.json` | 30 original 20–60 s story templates |
| Style | `../references/style-bible.md` | palettes, shot grammar, safe zones (captions inside x 120–780, y 288–1248) |
| Audio | `../audio/catalog.json` | 1033 SFX + 940 music tracks (CC0/CC-BY), `fetch_audio.sh` writes CREDITS.txt |

## Windows PC (GPU) setup
1. Install Blender 5.2 from blender.org and Git for Windows.
2. In Blender: Edit → Preferences → Get Extensions → install "VRM format" (or install the VRM_Addon_for_Blender extension zip).
3. In Git Bash: `bash fetch_models.sh` (models go to `blender/vrm/`, not committed), `bash ../audio/fetch_audio.sh` for sounds.
4. Render: `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b -P examples\cast_contact.py`.
   With a GPU, EEVEE renders 1080×1920 frames in seconds; keep storyboard → contact sheet → full render order.
