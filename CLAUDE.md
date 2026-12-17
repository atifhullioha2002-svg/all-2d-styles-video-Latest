# The Studio: manual for Claude Code

This folder turns a `script.json` into a finished, narrated 1080p YouTube documentary.
Everything is drawn with code (pycairo), voiced by the free offline Kokoro voice, scored with
synthesised music, mixed to -14 LUFS. No API keys, no paid voice, no stock footage.

The user writes to you in Roman Urdu. Reply in Roman Urdu, keep it short, and do the work.

## Commands
```
bash install.sh                                   # one-time setup in a new chat (packages, map data, voice, fonts)
python studio.py all      films/<name>            # voice -> stills -> render -> assemble
python studio.py voice    films/<name>            # narration only
python studio.py stills   films/<name>            # one frame per scene + build/contact_sheet.png
python studio.py render   films/<name> --only 3   # re-render one scene (or 2,5 or 4-7)
python studio.py assemble films/<name>            # join, music, captions, chapters, thumbnail
python studio.py scenes                           # list scene types per style
```
Every step skips work that is already done (hash per scene), so editing one scene re-voices
and re-renders only that scene.

## Output (in the film folder)
`<slug>.mp4`, `<slug>.srt` (upload as YouTube captions), `<slug>_chapters.txt` (paste into the
description), `<slug>_thumbnail.png` (1280x720).

## The workflow (always in this order)
1. **Brief**: topic, channel, length, style, angle. Ask only if the style or topic is unclear.
2. **Research**: every number and date gets a source. Write sources in `films/<name>/sources.md`.
   Never invent figures. If unsure, leave the number out of the script.
3. **Outline**: chapters with one line each. Get the user's OK for films longer than 3 minutes.
4. **Script**: write `script.json` (format below). Writing rules below.
5. **Voice**, then **stills**. OPEN `build/contact_sheet.png` and look at it. Fix overlapping text,
   empty frames and wrong map views BEFORE rendering. Open single stills full size when in doubt.
6. **Render**, then **assemble**. Check the final with a frame tile:
   `ffmpeg -i x.mp4 -vf "fps=12/DUR,scale=480:-1,tile=4x3" -frames:v 1 tile.jpg`

## script.json
```json
{
  "title": "How Dubai Built a City From Sand",
  "slug": "dubai",
  "style": "isometric",            // isometric | atlas | empire | casefile | archive | cosmos | toon | warfront  (a scene may override with "style")
  "voice": "am_michael",           // Kokoro voice, see below
  "speed": 1.0,
  "music": "bright",               // calm | tense | bright | epic | none
  "music_volume": 0.32,
  "fix": {"Jebel Ali": "Jebel Aali"},   // pronunciation fixes (spoken only, captions keep the real word)
  "thumbnail": {"scene": 4, "text": "SAND TO\n4.5 MILLION", "color": "#FFD23F"},
  "scenes": [
    {"type": "iso_title", "title": "...", "kicker": "...", "say": "Narration for this scene."},
    {"type": "iso_city", "chapter": "The boom", "say": "...", "year_from": 1975, "year_to": 2025}
  ]
}
```
Per scene: `type`, `say` (narration), optional `chapter` (starts a YouTube chapter),
`audio` (path to the user's own recorded line instead of Kokoro), `min` (minimum seconds),
`pad` (silence after the line, default 0.5), `still_at` (seconds for the contact-sheet frame).
Many params accept `at`: a word from `say`. The animation fires when that word is spoken.

Voices: `am_michael` (warm US male, default), `am_adam`, `am_onyx` (deep), `bm_george`
(British documentary), `bm_lewis`, `af_heart`, `af_bella`, `bf_emma` (British female).
`speed` 0.9 = calm, 1.05 = punchy.

## Styles and scene types
Read the docstring at the top of each style file for every parameter.

**isometric** (`engine/styles/isometric.py`): cities, systems, scale. Light sky, pastel blocks.
`iso_title`, `iso_city` (city grows, year + population counters, `"curve":"exp"` for realistic
growth), `iso_stack` (block columns compare numbers), `iso_port` (ships + containers),
`iso_tower` (tower grows next to comparison towers), `iso_statement`.

**atlas** (`engine/styles/atlas.py`): history on maps. Parchment land, dark sea, gold cartouches.
Camera `view` = `[lon, lat, span]` where span = degrees of longitude across the screen
(Pakistan fits in ~22, South Asia ~45, a city ~1). `view_end` drifts the camera.
`map_title`, `map_fly` (from/to views + highlight), `map_route` (route or `"kind":"river"`, auto
fits the view, pins at named points), `map_lines` (several rivers/routes + legend),
`map_pins`, `map_arrows` (thick battle arrows), `map_stat` (big number card).
Country names follow Natural Earth: "Pakistan", "India", "United States of America", ...
`highlight` fills countries; `labels` places text at lon/lat.

**empire** (`engine/styles/empire.py`): business and money. Cream paper, thick ink outlines,
hard shadows. `emp_title`, `emp_bars` (`"bars":"building"` towers or `"block"`), `emp_line`,
`emp_number`, `emp_versus`, `emp_timeline`, `emp_statement`.

**casefile** (`engine/styles/casefile.py`): mysteries and true crime. Cork board, polaroids, red
string, typed reports, stamps, desk lamp. `case_title` (manila folder + stamp), `case_board`
(items: photo / note / doc placed at x, y in 0..1; `links` join them with red string),
`case_document` (lines type out, `stamp` slams on `stamp_at`), `case_timeline`, `case_clue`
(one polaroid, circled detail, sticky note), `case_question` (typed question, blinking cursor).
Photo icons: person, ship, boat, lighthouse, island, house, door, clock, barrel, letter, key, map,
footprints, question.

**archive** (`engine/styles/archive.py`): old photos, newspapers, dates. Sepia, film flicker,
scratches, dust. `arc_title` (newsreel card), `arc_newspaper` (spins in; masthead, headline,
optional photo), `arc_photo` (drawn sepia photo + Ken Burns `kb`), `arc_year` (calendar flips
through `years`), `arc_quote`, `arc_stat`. Photo presets: city, river, street, crowd, factory,
tunnel, portrait, ship. Use a fictional masthead, never a real newspaper's name.

**cosmos** (`engine/styles/cosmos.py`): space. Starfield + nebula, lit planets, a rotating Earth
drawn from real map data. `cos_title` (planet rises), `cos_globe` (`spin`, optional `mark`),
`cos_scale` (true relative sizes, `km` = diameter), `cos_gap` (all planets between Earth and
Moon), `cos_distance` (warp streaks + distance counter), `cos_fact`. Planet kinds: earth, moon,
mercury, venus, mars, jupiter, saturn, uranus, neptune, sun.

**toon** (`engine/styles/toon.py`): a recurring cartoon cast. Ali (orange shirt, glasses), Zoya
(teal top, ponytail) and Dodo (small yellow bird). Full bodies always on screen. `toon_title`,
`toon_talk` (cast with `pose`, `face`, `bubble`, `tears`; `speaks: true` animates the mouth
while the narration plays), `toon_steps` (props joined by arrows), `toon_board` (chalkboard),
`toon_reveal` (cheer + confetti). Poses: idle, wave, point, think, cheer, shrug, cry, walk, talk.
Faces: happy, sad, surprised. Backgrounds: park, kitchen, room, city, classroom. Props: onion,
onion_cut, gas, eye, tear, fridge, knife, lightbulb, question, clock, globe, coin, heart, book.

**warfront** (`engine/styles/warfront.py`): drawn newsreel war scenes, sepia + film flicker,
lower-third `kicker` / `caption` and a `date` top-right. `war_tanks` (tank columns over a burning
landscape; `dir` 1|-1, `snow`), `war_planes` (bombers, searchlights, flak, burning skyline;
`count`), `war_ruins` (ruined city in smoke; `snow` for winter, else fires and embers),
`war_landing` (landing craft run in to a defended beach). Mix with atlas and archive scenes.

**Mixing styles**: set the film's main `style`, then give any scene `"style": "<name>"`.
See `films/german-war-mixed/script.json` (atlas + warfront + archive).

Param names that clash with film settings: never use `speed` or `voice` as a scene parameter
(they set the narration speed and voice for that scene); `style` on a scene picks that scene's style.

## Writing rules (narration is for the ear)
- Hook in the first 10 seconds: a surprising number, a question, a turning point.
- One idea per scene, 1 to 3 sentences, 15 to 45 words.
- Write numbers the way they are spoken in `say` ("four and a half million"), and the exact
  figure on screen ("4.58M" via `display`).
- Open loops: end chapters with a question the next chapter answers.
- Read every line aloud in your head; cut words that trip.
- Neutral and factual on politics. Say who said what. No guessing.

## Visual rules (the user insists on these)
- Text must never go outside the frame. `core.text()` clamps to the safe area; keep `max_w` set.
- Show things whole (whole buildings, whole countries), not cropped fragments.
- Check the contact sheet every time before a long render.

## Building a new scene or a new style
A scene is a function registered with `@scene('name')` that draws one frame:
`def my_scene(ctx, t, S)` where `ctx` is a pycairo context (1920x1080), `t` is seconds into
the scene, `S.D` the scene length, `S.get('param')` reads script params, `S.cue('word')` gives
the time a word is spoken, `S.stagger(n)` spreads n start times over the narration.
Use helpers from `engine/core.py`: `text`, `text_block`, `rrect`, `prog`, `ease_out`,
`ease_back`, `fmt_num`, `interp`, `grain`, `vignette`.
The one rule: a frame depends only on `t` and params (no state between frames), so any
frame can be rendered alone and scenes can render in parallel.
New style: copy a style file to `engine/styles/<name>.py`, add the name to `STYLES` in
`studio.py`, draw a test still, look at it, then iterate.

## Speed
On a 2-core cloud machine a 1.5-minute isometric film renders in about 40 s, an atlas film in
about 3 min (maps are heavier). Use `--workers` = CPU cores minus one. A 60-minute film is the
same steps, just more scenes; run render overnight, it resumes if stopped.
