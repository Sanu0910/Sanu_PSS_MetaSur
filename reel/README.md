# Mayuri'z — Independence Day Reel

`mayuriz_independence_day.mp4` — 21.2s, 1080×1920, H.264, 30fps, silent audio track.
Vertical format for Instagram Reels / YouTube Shorts.

## Scenes
| Time | Scene |
|------|-------|
| 0.0–4.8s  | Kargil peaks at dawn, tricolour unfurls — "FROM THE PEAKS OF KARGIL" |
| 4.8–8.4s  | Ashoka Chakra draws on spoke by spoke — "TO EVERY HOME IN INDIA" |
| 8.4–12.8s | "हर घर तिरंगा" → scrunchie lands → "तो बालों में क्यों नहीं?" |
| 12.8–16.8s| Product: branded poster + real-size in-hand shot + feature chips |
| 16.8–21.2s| Offer: ₹120 → ₹80, DM TO ORDER, Mayuri'z sign-off |

Scenes are joined by saffron/white/green band wipes.

## Re-rendering
```bash
pip install pillow numpy opencv-python-headless imageio-ffmpeg
python3 render.py --preview   # fast contact sheet of key frames
python3 render.py             # full MP4 (~2 min)
```

Edit the `CONFIG` dict at the top of `render.py` to change the price, CTA,
or add an Instagram handle — then re-render.

## Notes
- `scrunchie.png` is the alpha-cut product, segmented from the flat-lay photo.
- The "Mayuri'z" wordmark is extracted from the poster, so branding is authentic.
- Fonts are SIL Open Font License (Google Fonts).
- Video is silent by design — add trending audio in the app.
