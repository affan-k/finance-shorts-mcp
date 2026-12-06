# Paisa Simple: daily video playbook

The step-by-step recipe Claude follows every day to research, make and hand over one finished video
for the **Paisa Simple** YouTube channel (personal finance, English, Indian audience).
The channel manager uploads it by hand (about 2 minutes), so Claude never uploads or publishes.

## 0. Set up the workspace
```
git clone https://github.com/affan-k/finance-shorts-mcp ~/fsm
pip install --break-system-packages -q kokoro-onnx soundfile pillow requests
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
