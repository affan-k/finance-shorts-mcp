# Paisa Simple: daily video playbook

The step-by-step recipe Claude follows every day to research, make and hand over one finished video
for the **Paisa Simple** YouTube channel (personal finance, English, Indian audience).
The channel manager uploads it by hand (about 2 minutes), so Claude never uploads or publishes.

## 0. Set up the workspace
```
git clone https://github.com/affan-k/finance-shorts-mcp ~/fsm
pip install --break-system-packages -q kokoro-onnx soundfile pillow requests cairocffi numpy
```
`make_video.py` downloads the free voice model (about 350 MB) on first use.
Check the vidIQ credit balance (`vidiq_balance`, free) before spending any credits.

## 1. Research (choose ONE topic)
- Use web search first (free): Indian personal-finance news of the last few days (RBI rates, tax rules,
  budget, inflation, salary/savings trends, famous investors in the news) plus evergreen saving topics.
- Use vidIQ keyword research or trending tools (5 credits each) only when the balance is above 60.
- Good topics: saving, budgeting, emergency funds, debt, compounding, side income, money habits,
  explainers of a news event in plain words. Avoid any topic already in `videos/` in the repo.
- Never: stock, fund or crypto tips, "get rich quick", guaranteed returns, fear-bait, misleading thumbnails/titles.
- A death or tragedy in the news gets a respectful tribute only, never clickbait.

## 2. Facts and script
- Check every number, date and claim with a web search; keep sources in the run summary.
- No invented quotes. Describe what famous people said or did in your own words, only when well documented.
- **Short:** 35–55 seconds, 6–8 scenes, one spoken line each, strong 3-second hook, end with "Follow for…".
- **Long video:** 3–5 minutes, 15–30 scenes, intro hook → clear sections → recap → subscribe ask.
- Rupee amounts: realistic for Indian salaries (e.g. ₹25,000–₹60,000 a month), say numbers in words in "say".

### Keep people watching (retention rules — apply to every video)
- **Hook in the first 1.5 seconds:** open with the viewer's problem or a surprising number, as a question
  ("Your EMI is going up?"). Never open with "Hi" or the channel name.
- **Open loop:** in scene 2 or 3 promise something at the end ("stay till the end, there's one way this helps you")
  and pay it off in the second-last scene.
- **Short scenes:** 3–7 seconds each; a new visual (scene) at least every 6 seconds. Split long lines into two scenes.
- **Talk to "you", use real rupee numbers, one idea per scene.** No filler words, no long intros.
- **Voice speed:** `"speed": 1.1` for news and tips; `1.0` for calm or tribute videos.
- **Music:** `"music_style": "upbeat"` (default) for most videos; `"calm"` for tributes or serious/sad news.
- The engine adds the rest automatically: punch-in and slow zoom on footage, big word-by-word captions,
  a progress bar at the top, and sound effects (whoosh on cuts, pop on text, "ching" on money counters).

### Look: ALWAYS use the sketch style
The channel owner chose the hand-drawn sketch style (real moving hand, marker drawings) for every video.
Put `"style": "sketch"` in every spec. Do not use the footage or 3D styles unless the owner asks.
No footage searches are needed, so vidIQ credits are only for research or a studio voice.

### Other looks (only if the owner asks)
- **Footage style** (default, no `style` key): real Pexels clips with animated numbers on top.
- **Sketch style** (`"style": "sketch"`): a marker hand-draws text, doodle icons and charts on paper, (no scribble sound by default; add `"scribble": true` to turn it on). No footage needed (saves vidIQ credits). Optional per scene `"icon"`: house, coin, piggy,
  arrow_up, arrow_down, bank, clock, calendar, wallet, document, person, chart, bulb, warning, phone
  (otherwise picked from the words). Works for Shorts and landscape videos.
  A real hand filmed from above (21 video frames cut out of a Pexels clip, played back and forth so the fingers move) holds the marker; icons get coloured in, key lines get a highlighter
  swash, the camera slides to each new page and slowly pushes in. In the description's footage credits add:
  "Hand: KATRIN BOLOVTSOVA – https://www.pexels.com/video/take-a-break-message-6177472/".

- **3D style** (`"style": "3d"`): glossy 3D coin stacks (gold/silver) on a glowing grid floor, floating particles,
  one continuous camera that flies between shots, coins raining onto growing stacks and counters on top.
  Best for comparisons and compounding (two people, two choices, before/after). Spec format: see the top of
  `threed.py` and `examples/spec_3d_start_early.json`. No footage needed.

## 3. Footage (vidIQ `vidiq_find_broll`, 1 credit per search, free Pexels clips)
- Shorts: `orientation: portrait`. Long videos: `orientation: landscape`.
- 3–5 searches per Short, 6–10 per long video; reuse clips across scenes where it fits.
- Never show a real public figure, or a lookalike (for example an old man in a Buffett video), never logos,
  never crypto/bitcoin screens unless the topic is crypto. Credit every clip in the description.

## 4. Voice (Claude chooses)
- Default (free): Kokoro `af_heart` (clear female, best quality) or `am_michael` (male). Set in spec `"voice"`.
- Studio voice through vidIQ (`vidiq_voiceover_generate` with `scriptLines`, ~28 credits per 1,000 characters)
  only if at least 40 credits stay left for footage afterwards: "Bill" `pqHfZKP75CvOlQylNhV4` (serious/tribute),
  "Raju" `zT03pEAEi0VHKciJODfn` (Indian English). Put the returned line URLs in spec `"voice_files"`.

## 5. Build
Write `spec.json` (see `examples/`). Shorts: no `format` key. Long videos: `"format": "landscape"`.
Scene types: `headline`, `counter`, `split`, `growth`, `list`, `cta`. Music is added automatically
(`"music": true`, volume 0.13). Then:
```
python ~/fsm/make_video.py spec.json "<Title>.mp4"
```

## 6. Check before handing over
- Pull 4–6 frames with ffmpeg and look at them: text readable, nothing overlapping, footage fits the words.
- Check the duration with ffprobe (Shorts at most 60 s). Fix and re-render if anything is off.

## 7. Hand over (send to the user)
1. The MP4 file.
2. A text file "<Title> - Upload and SEO.txt" with: TITLE (with #shorts for Shorts), DESCRIPTION
   (hook, key points, subscribe line, "Educational content only, not financial advice", "Voice and visuals
   created with AI tools", Pexels credits, 4–6 hashtags incl. #PaisaSimple), TAGS (12–15), SETTINGS
   (Not made for kids, Altered content: Yes, Education, English, Public), PINNED COMMENT (a question),
   BEST TIME TO POST (6–9 PM India time unless the topic is time-sensitive).
3. A short message: topic and why it was chosen, voice used, credits used/left, and the facts' sources.

## 8. Log
Save the spec to `videos/<YYYY-MM-DD>/spec.json` in the repo, commit and push, so topics are never repeated.


## STYLE UPDATE (24 Dec 2026): use "toon" for everything
The hand-drawn sketch style is retired (low views). Every video now uses `"style": "toon"`: flat cartoon characters on bright pastel scenes with bold motion graphics.
- Shorts: leave out "format" (vertical 1080x1920). Long videos: `"format": "landscape"`.
- Characters (use the same ones every time so viewers recognise them): `ravi` (orange shirt, makes the money mistakes), `arjun` (green shirt, beard, does it right), `priya` (pink), `kabir` (blue).
- Scene types: `story` (caption, figures [{char, face h/s/o/n, arms down/up/wave/hold/shrug/point/head, name, walk, anim:"jump"}], props [{kind, x, y, s, fall, float, in_hand, label}], tagline), `title` (lines, highlight, color, optional char/pose/expr in Shorts), `stat` (label, value, sub, color, char or icon), `list`, `versus` (landscape only), `chart` (landscape only), `cta`.
- Props: note, coin, bag, phone, car, house, coffee, calendar, piggy, document, laptop, chat.
- Build at least half the scenes as `story` scenes with characters: a little story (Ravi makes a mistake, Arjun shows the fix) keeps people watching.
- Portrait coordinates: canvas 1080x1920, floor at y=1330; keep important things between y=200 and y=1450 (the YouTube buttons cover the bottom right).
- Examples: examples/spec_toon_short_itr.json (Short), examples/spec_toon_long_lifestyle.json (long). No hand credit is needed for toon videos.
- ALWAYS open with a `hook` scene (first 2-3 s): `{"type":"hook","word":"STOP!","line":"...","stamp":"₹5,000","char":"ravi","pose":"head"}` with a punchy first line ("Stop!", "Wait!", "Don't do this!"), a shocking number or loss as the stamp, and a panicking character. It is visible from the very first frame, which is what people see while scrolling.
