# Cartoon reels generator

Builds vertical 1080x1920 cartoon-style reels (about 20–35 s) for the Instagram account
@mviperson_us: an original cartoon trucker character presents tips on cards over an
animated road scene, with original generated music and sound effects.

## Build one video

```bash
python3 build.py specs/<name>.json <out_dir>
```

Output: `<out_dir>/<slug>.mp4` and `<out_dir>/<slug>_muqova.jpg` (cover).
Needs ffmpeg, Node with Playwright (Chromium), Python 3 with numpy and scipy,
and the Noto Color Emoji font for emoji. One video takes about a minute to render.

## Spec format

```json
{
  "slug": "d01-1-pul-topish-5-yol",
  "handle": "@mviperson_us",
  "music_seed": 1,
  "cover_t": 2.2,
  "scenes": [
    {"type": "hook", "dur": 3.6, "kicker": "...", "big": "...", "accent": "...", "small": "...", "coins": true},
    {"type": "tip", "dur": 4.6, "n": 1, "icon": "🧪", "title": "...", "text": "...", "sticker": "+20%"},
    {"type": "list", "dur": 8.0, "title": "...", "rows": [["🚗", "Car hauler", "$80–120k"]], "note": "..."},
    {"type": "cta", "dur": 5.0, "big": "...", "accent": "...", "small": "...", "pill": "...", "note": "sources"}
  ]
}
```

Keep tip texts to about 80 characters, titles to about 18, and list rows to 6 so
everything fits. Use ’ for Uzbek o’ and g’. Put sources in the CTA note.

## Files

- `template.html` – scene, character and animation engine (`renderAt(t)`).
- `build.py` – timeline, sound effects, music, rendering and muxing.
- `render.js` – renders frames with Playwright and pipes them to ffmpeg.
- `synth.py` – synthesized instruments and sound effects.
- `fonts/` – Fredoka (SIL Open Font License, see `OFL-LICENSE.txt`).
