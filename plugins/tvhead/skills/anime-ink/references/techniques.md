# Techniques — what makes a code-drawn frame look like TV anime

## Drawing
- **Ink line = ribbon, not stroke.** `Cel.line(P, w, taper=(a,b), press, tremor)`: width tapers at both ends, pressure noise along the line, 0.2–0.4 px tremor. Outer contour 1.5–2× thicker than inner lines.
- **Cel shading in 2–3 flat tones.** Fill the shape, `clip` to it, fill the shadow shape (light from one side), add one light shape; then `outline`. Never a smooth gradient on a character.
- **Rim light** (`fx.rim`) from the strongest light in the scene (screen glow, fire, aura); `fx.para` = soft overall gradient (multiply) to set the depth.
- **Faces at 2.5-D.** Shift features with `look` (−1…1) instead of drawing new views; eyes carry the emotion — large iris gradient, dark pupil, two highlights, thick upper lid line, lashes at the outer corner.
- **Silhouette first.** Check every pose as a black fill: arms and weapons away from the body, cloak/scarf trailing opposite to motion. Full figures at 150–200 px per 100 units in 1080×1920; bigger ones turn into blobs.
- **Texture by tone, not noise.** `screentone` (dots), `hatch` (shadow areas), light paper grain from `finish`.

## Poses and costume
- Full figures come from the rig: author key poses (anticipation `ready` → `dash` → `wind` → `follow` → `land` → `hero`) and interpolate with `pose_keys`; add `breathe` on holds.
- Costume gives the silhouette: cloak streaming opposite to motion (`flow`), lining colour on the hem, a single bright accent (red sash/scarf), metal and gold only on a few spots (pauldron, clasp, bracer band, boot trim).
- Enemies use the same rig with another palette and head (horned helm) so the fight reads at a glance.

## 3-D fight staging (film/fight3d.py)
- Build fighters with `hero3d.char` and render with `g3d.Scene`: a real camera gives honest perspective, foreshortening and occlusion, so every beat can have its own lens instead of a flipped 2-D layer.
- One camera per beat: wide low establishing → extreme close on eyes → side tracking on the dash → over-the-shoulder, orbit, top-down, low close, 3/4 wide for the five hits → low orbit for the final pose.
- Each hit = 3 frames anticipation, 1 impact frame (`fx.impact`), shards + shock ring at the projected hit point, enemy `stagger → fall` pushed away, blade trail from projected blade-tip history.
- Hide geometry closer than ~2.4 m to the lens (enemies, pillars) or it fills the frame with a blob.
- Cloak, tunic flaps, scarf and banners are cloth sheets offset by `-vel` and `wind` and a travelling sine, so they lag and flutter on their own.

## Angles
- 2–3 framings per shot: wide establishing, close-up, low angle (`rig.lowangle`), dutch tilt (`cam` rot ±0.08–0.16), from behind (mirror the frame), extreme close-up on the eyes or the blade.
- Each strike in a combo gets a new angle; never repeat the same framing twice in a row.

## Motion
- 24 fps; ordinary motion on 2s (`held(f, 2)`), impacts and shake on 1s.
- Key poses + easing (`eo`, `back`, `spring`), not linear lerp. Anticipation → action → follow-through.
- **Smear** (`fx.smear`) on the 2–3 fastest frames; **speed lines** in the direction of travel; **focus lines** to pull the eye to the subject.
- Cloth, hair, scarf move all the time (`sin(f·k − i)` along the chain), so even a still pose lives.
- Camera: slow push (`cam` zoom 1.0→1.1 over the shot) + rotational drift; `fx.shake(f, amp, seed, decay, t0)` started exactly on the hit.

## Impact grammar (the peak of a film)
1. Charge 8–12 frames: darker, focus lines closing in, aura growing.
2. Hit: 1 frame `impact('bw')`, 1 frame `impact('red')` or `'inv'` — max two in a row.
3. Follow-through 6–12 frames: `crack_web` growing (`t` 0→1), `shards`, `shock_ring`, `chroma_split` decaying, shake decaying.
4. Title slam: scale 2.5→1 with `spring`, ink stroke 10–12 px, slight rotation (−0.06 rad), hold ≥ 12 frames.

## Composition (9:16)
- Safe text width 960 px; captions bottom (y 1600–1700), titles in the upper third, CTA y 1250–1500.
- One focal point per shot; UI elements (kill feed, chat, counters) at the edges.

## Finish
`finish(img, f, bloom, grade=(shadow_tint, highlight_tint, amount))`: diffusion + bloom on highlights, warm halation, light chromatic aberration at the edges, vignette, split-tone grade per shot, deterministic grain. Grade per shot keeps the colour script: cold blue for the boring stream, red/black for the fight, gold for the payoff.

## QA checklist
- Sheet of every shot + each impact frame viewed by eye.
- `scripts/qa.sh`: 1080×1920, 24 fps, yuv420p, duration, no frozen stretch > 0.5 s outside of holds.
- Text not cropped, captions not over the CTA, every word readable on a phone.
- After audio: voice and captions in sync, SFX on impact frames, −14 LUFS.

## Volume and shot density (v5)
- `g3d.Scene.render(..., hatch=.42)` draws screen-space ink hatching in shadow (cross-hatch in deep shadow) and a bright band on the lit side — this, not smooth gradients, is what makes 3-D read as anime volume.
- Cut every 0.5–1.2 s: a 4-s shot holds 4–6 camera set-ups. In a fight, give every hit two cuts: a close anticipation on the attacker's face, then the strike from a new angle.
- Smash frames: on the 2–3 frames of each hit replace the set with a flat colour + focus lines (or speed lines for a dash) and thicken the outline (`lw` 4+).
- Characters must face the camera in close-ups: with `orbit(yaw=180)` the eye sits on +z, so a figure must have heading ≈ 0 to show its face.

## Anime faces, breath forms, demon fights (film/hunter.py, v7)
- **Close-ups are 2-D, wides are 3-D.** `ak/face2d.bust()` draws a turnable head (yaw/pitch/roll) with a hard cel terminator across half the face, layered eyes (sclera, iris gradient, radial iris strokes, pupil, two catch-lights, heavy upper lid with lash flicks), brows, mouth states (`set`, `smile`, `shout`), sweat, tears, spiky hair with warm tips, a rim light and a key/shade colour wash. `eye_ecu()` is the extreme eye close-up for "eyes open" beats. Keep line width at `u * .5` (thicker reads as felt-tip).
- Cut 3-D wide → 2-D face → 3-D hit. Every attack has a face shot before it (anger, shout, sweat).
- **Breath forms** (`ak/breath`): `flame(c, path, w, t)` is a 4-layer ribbon (dark red → orange → yellow → cream) with scalloped tongues, curling spirals and an ink edge; drive the path from the real blade tip over the last 6–8 frames (`tip_path`). `ring()` wraps a flame around an orbit for spin attacks. `embers()` on every flame. `rain()` and `splashes()` for wet nights.
- Each form gets a title bar (`form_title`: small number line + big name), shown only during the wind-up.
- **Characters** (`hero3d.char(kind=...)`): `hunter` (no hood, 3-D hair spikes with orange tips, haori, white leg wraps), `demon` (`s=1.85`, six emissive eyes, glowing maw, claws, big horns). Light the demon with a violet kick light and keep its cloak mid-tone — a dark demon on a dark street disappears.
- **Fight cameras with a big enemy:** stay 7–9 m away on the side (yaw 70–110 from the line of action). Closer than 5 m the demon fills the frame as a black wall.
- **Set** (`ak/street3d`): neon street of stream screens; `alive(i)` per screen lets the demon "eat" screens (grey) and the ending relight them.
- Story beat that ties anime to the stream theme: the enemy eats moments, the finisher turns it into flying clip cards that fly back into the screens.

## Drawing density without changing fps (film/hunter.py, v8)
- 24 fps already gives 240 frames per 10 s. "More frames" from a viewer means **more drawings and more cuts**: cut every 0.5–0.8 s (≈50 shots / 30 s), and give every strike 4 key poses (anticipation, turn, strike, follow-through).
- Build each shot as sub-shots inside one `sh_*` function (`if f < a: … elif f < b: …`). List every sub-cut in `CUTS`; `SHEET` is derived from `CUTS`, so the contact sheet always shows one still per cut. Darken only at `SHOTS` starts, not at every sub-cut.
- Insert shots between strikes: hand on the hilt, foot in the dash, the enemy's head and claws, a sparks close-up on the block, the eye before the next form, a top-down ring, the landing, cards flying past the lens, a single screen coming back on.
- `face_pass(im, J, cam, f, pb=street.last, **bust_kw)` puts a `face2d.bust` face on a 3-D hunter head when the head is ≥70 px and turned toward the camera; it reads yaw, pitch and roll from the head bone. Pass `face=dict(...)` to `fight_frame`. Without it, the 3-D medium shots look faceless next to the 2-D close-ups.
- `ghosts(im, cam, q, f)`: 2 orange-tinted afterimages at q-3 and q-6 for dashes and wind-ups (`fight_frame(..., ghost=True)`).
- Keep the final hit bright: a 700 px warm glow plus a 260 px white core on the contact point, sparks, a crack web, and alternating bw/red impact frames.
- `street3d.reflections()`: each lit screen is mirrored in the road as a blurred, depth-tested color streak. Wet asphalt reads only with these streaks.
- Camera gotchas: a close orbit (<2.5 units) on the big demon, or on a 3 m screen, fills the frame with a flat blob; use 3.6–5.6 units. Smoke near the lens must have a small radius and alpha ≤ .5.

## Cut-for-cut remake of a reference (film/remake.py, v9)
When the user says “сделай как в референсе / точь-в-точь”, copy the **edit and the visual grammar**, not the characters:
1. Scene-detect the reference (`ffmpeg -vf "select='gt(scene,0.3)',showinfo"`), merge cuts shorter than 5 frames, write the cut times to a table (`REF` list in seconds). `CUTS = round(t*24)`; keep every shot's duration, even 1-frame flashes and 10 s holds.
2. For each shot note: type (face CU, hand insert, eye ECU, wide with monster, smash/void, domain, aftermath), palette, light direction, camera move. Write one `sNN(lf, n, f)` function per shot with the same type and palette.
3. Make a **side-by-side sheet first** (reference mid-frame above, our mid-frame below, label with times) and send it before the full render.
4. Recast with original people: `face2d` styles `hunter, mentor (visor=1), girl, brute, villain (marks=1, slit=True)`; 3-D variants are the hunter mesh with another palette (`VIL3, MEN3, WHT3, BRU3`).
5. Inserts: `ak/hand2d.hand(c, cx, cy, sc, pose)` with poses `open, reach, sign, fist, point, pinch, claw, flat`; blend poses with `hand2d.pose(a, b, t)`. Keep a hand at sc≈250–420 when it is next to a face, or it covers the face.
6. Plates in `ak/plates.py`: `corridor, alley_eyes, city_night, blackhole, box_room, beach, red_domain, burning, rain_floor, warm_floor`; FX `orb, black_flash, aura_bolts`.
Gotchas: an enemy with heading 180 faces the camera at orbit yaw≈180; `fx.bolt` needs numpy points, not tuples; a 3-D figure on a painted plate needs `figs(..., shadow=0)` when the plate has no matching ground.
