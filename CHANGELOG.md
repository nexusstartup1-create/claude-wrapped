# Changelog

## 1.2.0

- Four new slides: your biggest month (with twelve bars for the year), your longest streak, your manners (every "please" and "thank you", in English, Italian, Spanish, French, German and Portuguese), and your latest prompt of the year, typed out like the first one.
- Export a 15-second vertical video of your year (MP4 where the browser can record it, WebM otherwise), with the soundtrack if the sound is on.
- Square 1:1 share card next to the 9:16 one.
- You vs a friend: swap a short code (headline numbers only, no prompts or project names) and see both years side by side, with a score.
- The whole story in Italian too. It follows the browser's language; `--lang it|en` or `?lang=` picks one.
- Light theme, switched from the cover or with `?theme=light`.
- Every personality gets its own soundtrack: tempo, chords and bass line.
- The mascot hops on the personality reveal and waves on the breakdown.
- Windows: the page opens with Explorer (safe with spaces in the path), and projects from Windows paths are named right on any system.

## 1.1.0

- Liquid chrome finish on big numbers, the cover title, your personality name, tape bands, progress bars and buttons: a real environment reflection that bends around every letter and mirrors the slide's own colour on its lower half, a bevel with a studio highlight, a dark polished outline and real depth. No sliding sheen: the metal holds still, and the tapes and bars lean their reflection with your mouse or the tilt of your phone. Each slide's colour stays on as a glow.
- Chrome lettering alternates: one slide in chrome, the next in plain colour. The dots on the "How you stack up" slide no longer pulse.
- Smoother story: chrome slides no longer freeze on entry (up to 1.3 s before, now one frame at most), slide changes drop the full-screen blur, and chrome numbers land on their value at once.
- New chrome share-card theme, now the default, with the same extruded, outlined metal lettering.
- UI/UX pass: swipe left/right on phones, a glow on the side you tap, a one-time "tap / left / hold" hint, a keyboard legend on desktop (plus Home/End).
- Text stays readable over the moving visuals; long project and skill names shrink or wrap instead of being cut off.
- Bigger genre and clock labels, larger personality bars, and a "you vs the average developer" bar on the value slide.
- Save and Share confirm with a toast; Share copies the image where sharing isn't available.
- Accessibility: larger touch targets, visible focus rings, inactive slides hidden from screen readers, and a calmer version for people who turn on Reduce Motion.
- New slide: your word of the year, your next four most-typed words, and the short line you sent most often. Counted on your computer from prompts you typed (pasted logs and code are skipped); shown on the page only, never on the share card.

## 1.0.0

First release.

- Wrapped-style story of your year with Claude, built from local Claude Code history (and an optional claude.ai export).
- Neon visual system with live topographic canvas visuals that pulse with the music.
- 12 Claude personalities, each with its own costumed 3D voxel Clawd rendered in Blender (`tools/mascots.py`): silhouette tease, reveal, breakdown.
- Album-art covers for projects and skills; top-5 skills count down from 5 to 1.
- Kinetic word-by-word headlines, echo numbers, tape bands, flash-and-shake reveals.
- 1080×1920 share card in four colors with your mascot as cover art.
- URL options: `?demo=1`, `?mute=1`, `?slide=<id>`, `?still=1`.
- Live demo in `docs/demo/`, built by `scripts/build-demo.mjs` from sample data.
