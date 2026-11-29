# Style bible — high-end TV-anime action for 9:16 shorts

Rules for every preset, set and story in `blender/presets/stories.json`. Techniques only: never copy a franchise's characters, costumes, logos, forms or plots. `[n]` = source list at the end. "Rule of thumb" = our working rule, not a measured fact.

## 1. The look in one paragraph
Hand-drawn (here: cel-shaded VRM/procedural) characters with **thick ink lines** stand inside **3-D sets** that let the camera push, orbit and track; everything is then **composited** (撮影 *satsuei*): colour grade, light passes, glow, 3-D smoke/rain, lens effects [1][2][3][4]. The 3-D gives the fight a real geography and a moving camera [4]. Characters keep the emotion; 3-D, light and FX only accentuate it [5][6].

## 2. Compositing stack (per shot, bottom → top)
| # | Layer | Rule | ak3 |
|---|---|---|---|
| 1 | 3-D set | Thick-line, low-detail toon set; push the backgrounds toward the thick-line character look, not the other way round [7] | `C.toon(shade_amt=.5–.65)`, `C.outline(thick=.008–.015)` |
| 2 | Characters | 2 tones + 1 deep tone, hard terminator, no smooth gradient on skin/cloth; 3-D faking 2-D needs hand-tuned shadows and stepped (held) poses [27] | `C.toon(soft=.03–.06)` |
| 3 | Ink | Outer contour thicker than inner lines; lines must survive the FX on top — re-check line visibility after every glow pass [3] | VRM actor .0045, face .0018 |
| 4 | Rim / kick | Rim from the strongest light in frame (screen, blade, demon eyes); kick light from the opposite side in the enemy colour | `C.point(..., energy=…)` behind the subject |
| 5 | Element FX | Hand-made-looking ribbons over 3-D; each appearance is designed for *that* cut, never a reused bank [7] | emissive ribbons, `C.emissive` |
| 6 | Transmitted light (透過光) | Glints, light shapes, blade flash, sparks [5][8] | emissive cards, bloom |
| 7 | Atmosphere | 3-D smoke, rain, embers, dust *after* the characters [1] | particles / cards |
| 8 | Para + grade | Gradient (multiply) toward the frame edge; split-tone shadow/highlight per beat; ufotable treats grading as its own craft [8] | compositor |
| 9 | Lens | Blur/defocus, wide-angle distortion, telephoto compression, flare are deliberate "virtual lens" choices [9] | `C.camera(lens, dof)` |
| 10 | Finish | Light bloom, halation, mild chroma at edges, grain, vignette | compositor |

## 3. Light-colour code
- One hue per actor, so "who does what" reads without understanding the choreography: sword/hero light, enemy light and spark colour are different hues [5].
- Two attacks of the same colour family must still differ (e.g. "sun-red" vs "purple-red" vs "blood-red") [7].
- Flashback / memory = the warmest, brightest grade of the film; present-day night = cold [7].

## 4. Palettes (original, hex)
Ink line everywhere: `#0a0710`.

| Name | Use | Shadow → light |
|---|---|---|
| `NIGHT_NEON` | city, stream screens, setup | `#0b0d1c` `#1d2142` `#2ee6ff` `#ff3d9a` `#ffb347` |
| `RAIN_BLUE` | wet nights, sadness, lonely viewer | `#060b14` `#13243b` `#2f5f8a` `#8fc7e8` `#e6f6ff` |
| `OBLIVION` | demons of oblivion, dead screens | `#07070a` `#23222b` `#5b5966` `#6b4c9a` `#b98cff` |
| `CUT_LIGHT` | hunter element: clip light | `#2a0d08` `#c2361a` `#ff7a1f` `#ffc24a` `#fff4d6` |
| `CHAT_GLYPH` | chat spirits, Mika's element | `#0d5f8a` `#1fb5d8` `#7af0ff` `#e8fbff` |
| `BLOOD_MOON` | climax, rage, red domain | `#12040a` `#4a0b1a` `#b3122e` `#ff3b30` `#ffd0c2` |
| `MEMORY_WARM` | flashback, first stream | `#4a2a2e` `#b8644a` `#f2a46b` `#ffd29a` `#fff1d8` |
| `DAWN_PAYOFF` | win, upload, CTA | `#2b3a67` `#6f6fb0` `#f6a6b2` `#ffd27a` `#fff6e5` |
| `GLITCH` | impact frames only | `#000000` `#ffffff` `#ff00a8` `#00f0ff` `#f5ff3a` |

**Colour script** (every story, written as `palette_script` in stories.json): cold setup (`NIGHT_NEON`/`RAIN_BLUE`) → desaturation when Oblivion arrives (`OBLIVION`) → hot charge/climax (`CUT_LIGHT`/`BLOOD_MOON`) → warm payoff (`DAWN_PAYOFF`/`MEMORY_WARM`). Plan it as an emotion curve over the timeline first, then pick one key frame per beat [10][11].

## 5. Motion and frames (24 fps)
- Base action on 2s (12 drawings/s); rotations and slow motion on 1s; holds on 3s or longer [5][12].
- The strike itself is ~1 frame with a brutal pose change; anticipation and follow-through are held a long time [5].
- Camera shake is animated on 1s on top of 2s action and bumps **in the direction of the strike** [5].
- Smear: 1 (rarely 2) frames between extremes [13].
- Impact frames: 1–4 frames of high-contrast colour/shape/silhouette, different from the frames around them [14][15]. Rule of thumb: 2 frames (bw, then red/inv), never more than 2 flash frames in a row; 1 impact flash per 2–3 s of action, the climax may stack 3 hits.
- Photosensitivity: ≤ 3 full-frame flashes per second; TV broadcasts of the reference show were re-graded for flash safety (Harding check) [7][16].
- Keep the action near frame centre so the eye does not travel during fast cutting [5]. In 9:16 that is the band y ≈ 600–1300.

## 6. Shot grammar (codes used in stories.json)
| Code | ekonte term [17] | 9:16 rule |
|---|---|---|
| `EST` | L.S. / 引き | City or set with the figure ≤ 1/4 of frame height; use height (towers, stairs, rain). |
| `FS` | F.S. | Head to toe; silhouette check as a black fill. |
| `MS` | W.S. | Waist up; hands and weapon in frame. |
| `BU` | B.S. | Chest and shoulders; eyes on the upper third (y ≈ 640). |
| `CU` | UP | Face fills width; hard cel terminator across the face. |
| `ECU_EYE` | 大アップ | One or both eyes, letterbox bars allowed; iris catch-lights + reflected element colour. |
| `INSERT` | — | Hand on hilt, foot in dash, finger on the clip button, chat line, timecode. |
| `OTS` | なめ | Foreground shoulder/blade/screen edge in focus or defocus. |
| `LOW` / `HIGH` / `TOP` | アオリ / 俯瞰 | Low for power, top-down for rings and falls. |
| `DUTCH` | — | Roll ±5–10° on tension, never two in a row. |
| `PUSH` / `PULL` | T.U. / T.B. | Slow push over a hold; fast pull to reveal scale. |
| `TRACK` / `ORBIT` | フォロー / 回り込み | Only possible because the set is 3-D [4]; orbit ≥ 3.6 m from a big demon. |
| `PAN_V` | PAN (vertical) | Native 9:16 move: tilt down a tower, up a falling body. |
| `WHIP` | — | Whip pan as a cut on motion (8 frames max). |
| `POV_SCREEN` | — | The stream/chat/phone UI as the frame itself. |
| `SPLIT` | — | Two stacked 9:16 halves (1080×960) for duels/collabs. |
| `SMASH` | — | Flat colour + focus/speed lines, thick outline, 2–3 frames. |
| `IMPACT` | — | Impact frame (§5). |
| `SLOWMO` | — | One per film, its own slow orbit. |
| `TITLE` | — | Form title card during the wind-up only. |
| `EMPTY` | 空舞台 | Set without people: aftermath, quiet, loop point. |
| `CTA` | — | Final card / phone with the clip. |

Sequences that always work:
- **Attack**: `CU` (face, anger) → `ECU_EYE` → `TITLE` over `LOW` wind-up → `SMASH` → `IMPACT` → new angle (`TOP`/`ORBIT`) follow-through.
- **Threat reveal**: `INSERT` (detail of the demon) → `OTS` (hero shoulder) → `PULL` to `EST` to show scale.
- **Payoff**: `EMPTY` → one light comes back → `BU` smile/exhale → `CTA`.

## 7. Cut pacing (shot-length stats)
| Reference | Avg shot length | Source |
|---|---|---|
| Japanese TV episode | ~300 cuts per episode ≈ 4–5 s per cut; fights much faster, many cuts < 2 s | [18][19] |
| Modern Hollywood ("intensified continuity") | 2–4 s, dialogue included | [20] |
| Measured anime action short (peaks) | 0.6–1.2 s at the battle peak, 2.5–3.5 s in breathers, 3–15 s in narrated frames (rule of thumb from one measured film) | [21] |
| Our engine's shorts | cut every 0.5–1.2 s; ≈ 50 shots per 30 s in fights | `techniques.md` |

Targets for our shorts (rule of thumb, derived from the above):
| Length | Cuts | Avg | Hook | Breather | Peak |
|---|---|---|---|---|---|
| 20 s | 18–28 | 0.8–1.1 s | ≤ 1 s | 1–2 s | 0.3–0.6 s |
| 30 s | 28–45 | 0.7–1.0 s | ≤ 1 s | 1.5–2.5 s | 0.3–0.6 s |
| 45 s | 40–60 | 0.8–1.1 s | ≤ 1 s | 2–3 s | 0.3–0.7 s |
| 60 s | 50–75 | 0.8–1.2 s | ≤ 1 s | 2–3.5 s | 0.3–0.7 s |
Never hold a static frame > 0.5 s without camera drift or cloth/hair motion.

## 8. Vertical-short structure
- **Hook in the first second** — the strongest image or the question, no logo, no slow fade [22][23].
- 15–30 s gets the highest completion; > 45 s only for stories with a clear payoff (vendor data, treat as guidance) [24]. Our stories: 20–60 s, most 25–35 s.
- **Loop**: the last frame should lead back into the first (same object, same framing, or the line completes the opening line); replays count [24].
- Edit trend that reads as "anime edit": flash-white cuts, rapid zooms and shake timed to the music drop (velocity flash-cut) [25]. Use it on the climax only; the rest stays storyboarded TV grammar.
- One story = one moment. Mini-story "bits" beat explanation [22].

## 9. 9:16 safe zones (1080×1920)
| Platform | Keep clear | Source |
|---|---|---|
| TikTok in-feed template | top 240, bottom 660, sides 120, right 180 from y 840 down | [26] |
| Instagram Reels | top 269, bottom 672, sides 65 | [26] |
| All three (TikTok/Reels/Shorts) | captions inside x 120–780, y 288–1248 | [26] |
- Faces and eyes: y 400–1100. Titles/form names: y 300–700. Captions: y 1000–1250 when publishing to TikTok/Reels.
- **Conflict:** `SKILL.md` puts captions at y ≈ 1600–1700 — that is inside TikTok's bottom UI (y > 1260). Keep 1600–1700 only for YouTube-only renders; move captions up for TikTok/Reels.

## 10. Do / Don't
**Do**
- Plan the colour script and cut list before modelling a set.
- Give every attack a face shot before it and a new angle after it.
- Keep the hero's element colour unique in the frame; enemy light in a different hue.
- Make the 3-D camera move (push/orbit/track) in every wide shot; 2s character motion, 1s camera.
- Use height: vertical pans, falling, towers, stairs, rain lines — 9:16 is a tall frame.
- Show the stream theme physically: screens, chat glyphs, timecodes, clip cards — the stakes are moments.
- One preset = one reusable piece (cast role, location, palette, beat template).

**Don't**
- No franchise look-alikes: no checkered/patterned haori from a known show, no named breathing styles, no water-wave forms in a famous-print style, no existing demon designs or names.
- No smooth gradients on characters; no detailed, thin-line 3-D next to thick-line characters.
- No crossfades; hard cuts (2-frame dip allowed between scenes).
- No random particles: every effect is caused by an action.
- No more than 2 flash frames in a row, no > 3 flashes per second.
- No text outside the safe zone; no text over a face.
- No same framing twice in a row; no dutch twice in a row.

## Sources
1. Crunchyroll — Sotozaki & Terao interview (DP composites characters, BG, 3-D; adds colour, light, smoke, rain): https://www.crunchyroll.com/news/interviews/2025/7/27/demon-slayer-kimetsu-no-yaiba-infinity-castle-staff-interview-climax-and-working-as-one
2. Deadline — Terao on 2-D characters in 3-D spaces, colour script for the film: https://deadline.com/2025/12/demon-slayer-infinity-castle-yuichi-terao-cinematography-1236651864/
3. Popverse — Sotozaki & Terao on the water forms (ukiyo-e motif, 2-D over 3-D) and line thickness under FX: https://www.thepopverse.com/movies-demon-slayer-kimetsu-no-yaiba-infinity-castle-ufotable-dynamic-anime-honors-koyoharu-gotouge
4. Crunchyroll — "The Digital Arenas of Demon Slayer's Battles" (CG gives geography and a moving camera): https://www.crunchyroll.com/news/features/2019/5/6/the-digital-arenas-of-demon-slayers-battles
5. J.-B. Siraudin — "The visual design of Demon Slayer's combats" (on twos, 1-frame strike, 24 fps shake, light colours, impact frames, centre framing): https://jbsiraudin.github.io/blog/demon-slayer-visual-grammar/
6. Autodesk AREA Japan — Terao & Nishiwaki (3ds Max, Pencil+, tyFlow; previs mocks; "drawing carries the emotion"): https://area.autodesk.jp/case/animation/kimetsu-01/ and https://area.autodesk.jp/case/animation/kimetsu-02/
7. Otalog — Terao interview notes (thick lines, BG pushed toward them; per-cut "haute couture" effects; warm flashbacks; three different reds; Harding check): https://www.otalog.jp/entry/2019/11/28/%E3%82%A2%E3%83%8B%E3%83%A1%E3%83%AC%E3%83%93%E3%83%A5%E3%83%BC%E8%A6%9A%E6%9B%B8%EF%BC%9A%E3%80%8E%E9%AC%BC%E6%BB%85%E3%81%AE%E5%88%83%E3%80%8F%E6%92%AE%E5%BD%B1%E7%9B%A3%E7%9D%A3%E3%83%BB%E5%AF%BA%E5%B0%BE
8. note.com/morikai33 — ufotable Digital Department (satsuei, transmitted light, gradients, colour grading): https://note.com/morikai33/n/nec657a68642f
9. Media Arts Current Contents — "How animation has been imitating the effects of lenses": https://mediag.bunka.go.jp/article/article-20173/
10. CGWORLD — *Amedama* emotional chart + colour script: https://cgworld.jp/article/cgw320-amedama01.html
11. ANN — Yuma Takahashi interview (water forms mostly hand-drawn, little CG): https://www.animenewsnetwork.com/feature/2019-08-28/interview-demon-slayer-producer-yuma-takahashi/.149177
12. Anime.SE — "on ones / twos / threes": https://anime.stackexchange.com/questions/15567/
13. Animation Cel glossary — smear frame: https://animation-cel.com/glossary/smear-frame
14. 327 Robots — "Impact frames": https://327robots.wordpress.com/2020/10/03/impact-frames/
15. Acid Bones — "Sakuga Animation Study: Impact Frames": https://acidbones.co.uk/sakuga-animation-study-impact-frames/
16. W3C WCAG 2.1 — Three Flashes or Below Threshold: https://www.w3.org/WAI/WCAG21/Understanding/three-flashes-or-below-threshold.html
17. note.com/shindo_animeai — ekonte vocabulary (L.S., B.S., UP, 大アップ, なめ, T.U., 空舞台): https://note.com/shindo_animeai/n/n457bc70ffc6d
18. Anilec — planned cut count and fixed runtime in TV storyboards: http://www.anilec.net/2021/08/9.html
19. getziztu — anime storyboard (≈300 cuts per TV episode): https://getziztu.com/anime-scenes/anime-storyboard
20. David Bordwell — "Intensified continuity revisited": https://www.davidbordwell.net/blog/2007/05/27/intensified-continuity-revisited/
21. Slopcannon wiki — "Cutting an anime battle at full speed": https://slop.cc/wiki/anime-battle-cutting
22. YouTube Blog — Shorts deep dive (hook in one second, "bits"): https://blog.youtube/creator-and-artist-stories/youtube-shorts-deep-dive/
23. YouTube Help — performance signals (hooks in the first seconds): https://support.google.com/youtube/answer/16559650
24. Opus Clip — ideal Shorts length & loops: https://www.opus.pro/blog/ideal-youtube-shorts-length-format-retention
25. ScriptHooks — velocity flash-cut fan edit trend: https://scripthooks.ai/blog/weekly-trends-september-13-2026
26. ClipSDK — TikTok / Reels / Shorts safe zones in px: https://clipsdk.com/guides/tiktok-safe-zones
27. Junya C. Motomura, GDC 2015 — Guilty Gear Xrd art style (3-D faking 2-D): https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf
