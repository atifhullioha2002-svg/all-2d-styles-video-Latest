---
name: story-video-agent
description: End-to-end agent for The Untold Pakistan: research which topic pulls views, write a Roman Urdu 2D story script, make the Gemini voiceover in one go, then build a 5-8 min paper-cutout 2D story video with a subscribe outro. Use for 'Story Video Agent' or topic-to-video runs.
---

# Story Video Agent — The Untold Pakistan (Topic → Script → Gemini Voice → 2D Video)

One agent, four stages, for Atif's channel **The Untold Pakistan**. Talk to him in Roman Urdu. Everything runs in the cloud workspace (he has no Windows PC). All code is in this folder, so nothing depends on other skills' files being present.

Proven on 16 Dec 2026: "The Petrol Pump Trick That Steals From Every Tank" (5:14, 82 shots). Its script, timing and shot plan are in `examples/petrol-pump-chip-fraud/`.

## Fixed settings (don't ask)

- **Channel:** The Untold Pakistan. Lane "aam aadmi ki jeb" first. Avoid party politics, sectarian topics, military operations, India-vs-Pakistan bait. Never re-suggest a made topic (read `/areas/youtube-channel.md` in memory).
- **Language:** Roman Urdu script and voiceover. On-screen words: short Roman Urdu / English on tape stickers, signs, badges.
- **Length:** 5 to 8 minutes, by topic: a simple one-chain story ~5 min, many steps/cases up to 8 min. **Words per minute:** Gemini Ludo reads Roman Urdu at ~170 wpm, and pause tightening cuts ~10%. So the final runs about **1 minute per 190 script words**. For 5:00+ write **at least ~1,000 words**; check the length after Stage 4 and add material before building the video if it is short (the first draft of the example was 790 words = only 4:40 and had to be redone).
- **Ending (always):** the last voiceover line is
  `[calm, confident] Is tarah ki aur sab baatein jaanne ke liye, The Untold Pakistan ko subscribe karein.`
  and the last shot is `s_outro` (that line written on screen + "THE UNTOLD PAKISTAN" card + "SUBSCRIBE KAREIN" button).
- **Mid-video:** one short subscribe line at the end of chapter 1.

## Stage 0: inputs (ask once)

- Gemini API key (AI Studio). Save only to `/home/claude/.env` as `export GEMINI_API_KEY=...`; never to memory or this skill. Test: `curl -s -o /dev/null -w '%{http_code}' "https://generativelanguage.googleapis.com/v1beta/models?key=$GEMINI_API_KEY"` → 200.
- Research mode: **Full** (Docs report) or **Quick** (top 5 only). Default Full.
- If he already gave a topic, skip Stages 1–2.

Setup once per session: `bash setup.sh` (packages, fonts, local speech model).

Set up a task list: Research · Topic pick · Script · Voiceover · Stills · Render & mix · Verify & deliver.

## Stage 1: research (free, no vidIQ credits)

Follow the `topic-researcher` method; its scripts are copied here:
- `scripts/ysearch.py "query"` → this month's videos sorted by views (JSON lines). Run 60–80 Roman Urdu + English queries with `xargs -P 6` into `srch.jsonl`.
- `scripts/subs.sh CHANNEL_ID` → subscriber count. Run one by one with `sleep 1–3`; retry blanks.
- Keep 8+ min, last 30 days; drop TV clips, dramas, Indian bait, AI slideshow channels. Views/day = views ÷ days; outlier = views ÷ subs.
- News: WebSearch (Dawn, Tribune, Geo, ARY, Business Recorder, ProPakistani, PBS SPI).
- Write the Docs report (skeleton first, then one section per call): at a glance, table sorted by views/day, clusters, top 10 (mark **2D story: strong / OK**), 5 gap topics, patterns.
- What worked in Dec 2026: small-channel "how it works / seed to shop" and hidden-system stories beat their size by 100–900×.

## Stage 2: topic pick (the only planned stop)

AskUserQuestion with the top 3 story-friendly topics (views/day + one key number each). If he is away or says "khud chuno", take #1 and say so.

## Stage 3: script (Roman Urdu, write to `script.txt`)

- Fetch the 2–4 key news pages (WebFetch) for exact facts. Allegations stay allegations: "NCCIA ke mutabiq", "ilzaam". No invented quotes from real people.
- Structure: 2–3 chapters (`CHAPTER 1: <title>` lines), hook in the first line (shocking number), a turn every 2–3 lines, follow the money ("is chain mein kaun kya kama raha tha?"), what it means for the common man (rupees per litre, per month), practical tips, open question, then the fixed ending line.
- Short spoken sentences. Numbers as words ("teen sau terah rupay", "do hazaar chhabbees"). Consistent Roman Urdu spelling.
- **One tag per line**, English tone tags only: `[serious] [curious] [dramatic] [building tension] [shocked] [calm, confident] [matter-of-fact] [worried] [chuckles] [short pause]`. **Never `[whispers]` or `[long pause]`.**
- **No speaker labels** like `Narrator:` / `Biker:` (Gemini reads them aloud). One skit per chapter, written for one narrator: `[worried] Bike wala kehta hai: Bhai, ...`.
- Publish the script as a Docs artifact with a Sources list, then continue without waiting.

## Stage 4: voiceover (Gemini, whole script in ONE request)

```bash
. /home/claude/.env
python3 scripts/tts.py script.txt vo.wav          # gemini-3.8-flash-tts, voice Ludo, Roman-Urdu pronunciation prompt; strips CHAPTER lines
```
- Never split the script into parts (Atif's rule). If the script changes later (even one line), regenerate the whole script in one request again, so the voice stays the same.
- Free tier = 10 TTS requests/day (resets ~13:00 PKT). On 429, schedule a retry with `send_later` and keep going.
- **Self-check:** `python3 scripts/transcribe.py vo.mp3 > transcript.txt` (uses `TMODEL`, default gemini-3.8-flash) and diff against the script (difflib). Ignore digits-vs-words and Roman spelling variants (hai/hay, toh/to, kyunki/kyun ke). Look for tags read aloud ("Matter of fact", "Serious"), repeats ("lekin ye lekin"), skipped lines.
- **Gemini text models are often 503/429.** `scripts/gem.py` `ask(parts)` retries across `gemini-flash-latest`, `gemini-3.8-flash`, `gemini-3.5-flash`, `gemini-2.5-flash`. Confirm any suspect on a 2–5 s clip before fixing (the full-file transcript mishears, e.g. it wrote "2024" where the clip clearly said "do hazaar chhabbees").
- **Fixes:** a tag read aloud or a repeated word → cut that span with numpy between word gaps (`silencedetect n=-38dB:d=0.05`), 10 ms fades; test cut variants on a short clip first (cutting at the wrong gap ate "re-" of "report").
- Export `ffmpeg -i vo.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 44100 -b:a 192k <Topic>_Voiceover_Ludo.mp3`, send it with a 1-line Roman Urdu note, keep going.

## Stage 5: video (paper-cutout 2D, drawn in skia)

Project folder: `export VID_PROJECT=~/vid/project` (holds `vo.wav`, `script.txt`, `spec.py` and all outputs). Engine files are in `engine/` (run them from that folder).

1. **Tighten pauses:** `python3 scripts/tighten_vo.py vo.wav vo_tight.wav 0.34`.
2. **Line timings (Roman Urdu, no Gemini needed):** in `$VID_PROJECT`, `python3 <skill>/scripts/align.py` → `lines.json` (start time of every script line) + `timing.json` (`TIGHT` length, `SPLIT` = gap before chapter 2). It aligns lines to silence gaps by character count (dynamic programming). **Cross-check** with the local English ASR: `python3 <skill>/scripts/asr_ts.py vo_tight.wav ts.json` and compare anchors it does hear (National, Johar Town, inspector, Islamabad, FIA, Home Load, Untold Pakistan) with `lines.json` — in the example they matched within ~0.2 s.
3. **Shot plan:** write `$VID_PROJECT/spec.py`: `SPEC = {line_index: [(shot_fn, kwargs[, offset_sec])]}` and `CARDS = {line indices that are black typed cards}`. One shot per script line (merge very short lines with `[]`), a second entry with an offset for lines over ~5 s. Start from `examples/petrol-pump-chip-fraud/spec.py`. A chapter card (2.2 s, music silent) is inserted automatically at `SPLIT`. Last entry: `s_outro`.
4. **Shot functions** live in `engine/shots.py` (add new ones there; reuse props from `engine/kit.py`): dispenser + digital meter, tank cutaway, jugs, chip, phone + app screen, Lahore map + pins, Pakistan map (real outline, dots inside), calendar flip, van + agents, SEALED tape, stamps, ticks/crosses, question marks, chalkboard maths, gauge, bike, car, coins/notes, chain of characters, skits with speech bubbles and mouth movement, tips cards, letter, night lamp scenes, typed black cards, outro. Characters: round head, pill body, stick limbs, dot eyes, blink, one identifier each (helmet, pump cap, NCCIA cap, glasses + clipboard).
5. **Stills first:** `python3 render.py stills 0.8` → `sheet_*.jpg`; Read every sheet. Check: badges not cropped by the push-in (keep them at x ≥ 190, y ≥ 120), counters reach their final number before the shot ends, text not over faces, maps whole. `python3 render.py one <shot> <pos>` for a full-size frame.
6. **Render** (fast: ~82 shots in ~4 min on 2 cores): `python3 render.py render 0 2 & python3 render.py render 1 2 & wait`. Finished shots are skipped on re-run; delete one `shots/NNN.mp4` to redo it.
7. **Mix:** `python3 mix.py` (voice + inserted card silence + synth pad/pluck music ducked ~55% under speech + whoosh on cuts, pop on pop-ins, thud on stamps, boom and music silence on cards).
8. **Join:**
```bash
cd $VID_PROJECT && N=$(ls shots/*.mp4 | wc -l); for i in $(seq -f %03g 0 $((N-1))); do echo "file '$PWD/shots/$i.mp4'"; done > list.txt
ffmpeg -y -f concat -safe 0 -i list.txt -c copy video.mp4
ffmpeg -y -i mix_raw.wav -af loudnorm=I=-14:TP=-1.5:LRA=7 -ar 48000 mix.wav
ffmpeg -y -i video.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest final.mp4
```

Keep working through every stage and shot without asking Atif to say "Continue".

## Stage 6: verify and deliver

- Contact sheet of the final (one frame every 4 s; note `fps=1/4` labels are offset ~2 s) and Read it.
- Local ASR on the last 15 s and around the chapter card to confirm picture/voice sync.
- Send the MP4 with SendUserFile. Reply in 4–6 Roman Urdu lines: topic and why (one number), length, voice, what could not be checked (he should watch once for timing), offer a thumbnail. Remind him once to rotate the Gemini key.

## Rules across all stages

- Every number in the script comes from a fetched page with a link, or is left out. Worked-out numbers (e.g. 30% of Rs313) are labelled as such in the Sources.
- Politically neutral; systems and facts, not parties or people.
- Original characters only; real people never drawn as caricatures.
- Keep working files until Atif approves the final video.

## Files

- `scripts/`: `ysearch.py`, `subs.sh` (research) · `tts.py`, `transcribe.py`, `gem.py` (Gemini) · `tighten_vo.py`, `align.py`, `asr_ts.py` (timing)
- `engine/`: `kit.py` (drawing kit), `shots.py` (shot library), `render.py` (stills/render), `mix.py` (audio)
- `examples/petrol-pump-chip-fraud/`: `script.txt`, `spec.py`, `lines.json`, `timing.json`
- `setup.sh`: one-time setup
