---
name: toi-histoire-video
description: Create long-form YouTube animated "What If" story videos (16:9, 2 long videos per day) matching the @TOI-Histoire style blueprint — 2D cel-shaded white round-head protagonist in a blue hoodie over bright stylized 3D diorama environments, second-person POV scripts, viral thumbnail packaging, and outlier-ranked topic selection.
---
# TOI-Histoire Style Long Video Pipeline

Use this skill whenever producing daily long-form animated "What If" story videos modeled on `https://www.youtube.com/@TOI-Histoire` (specifically matching real articulated animation motion like `https://www.youtube.com/watch?v=PLCLZe3Wdm4`).

> **CRITICAL RULE — NO STATIC SLIDESHOWS:** Never deliver Ken Burns pan/zoom over still images. Every video MUST use **true 24 fps articulated character animation** (using `/home/antigravity/toi_engine/` HTML5 Canvas rigs streamed via 4 parallel headless-Chrome Playwright workers into `ffmpeg` stdin), with real frame-by-frame motion: walk/run cycles, blinking, eyebrows, speech-RMS lip-sync mouths, swaying hoodie drawstrings, swinging limbs/props, animated backgrounds, particles/effects, and dynamic wide/medium/close-up camera cuts every ~4–8 seconds.

## 1. Topic Selection (Always Data-Backed)

Before choosing stories for the day, verify current high-performing angles (pulling fresh `@TOI-Histoire` views when possible via `uvx yt-dlp --flat-playlist -J`) and pair **two complementary archetypes** each day:

- **Slot 1 (High-Ceiling Outlier):**
  - *Secret Training / Hidden OP* (benchmark: 41.8M views — 13.23× median; repeat winner: Mom 11M)
  - *Controllable Physical Superpower* (benchmark: Speed 25M — 8.06× median; High Jump 8.1M)
  - *Underestimated / Secret Identity* (benchmark: Weak -> Strongest 10M; Mafia Student 9.4M)
- **Slot 2 (High-Floor Consistency):**
  - *Dystopian City Rule* — `"In This City, It's ILLEGAL/FORBIDDEN to..."` (5/5 hits: 5.5M–7.3M)
  - *Communication / Perception Power* (benchmark: Every Language 13M; Animals 8.4M; Babies 4.5M)
  - *Extreme Premise / Body-Swap* (benchmark: Body Swap 7.7M; No One Seen Face 7.6M)

Avoid low-performing niche romance/school-crush setups.

## 2. Title & Thumbnail Packaging (One Pairing)

- **Title pattern:** Second-person POV (`You` / `Your`) + ONE impossible physical/social rule + 1–2 ALL-CAPS anchor words + curiosity gap (`...` or `?`).
- **Thumbnail pattern (1280×720, 16:9):** Pure white round-head cobalt-blue-hoodie protagonist, thick black outline, 2-character contrast, high-saturation cartoon scene, 0–4 bold outlined words + arrow/VS cue.

## 3. True Motion & Visual DNA (`PLCLZe3Wdm4` Standard)

- **Character rigs:** Articulated two-bone limbs, blinking eyes, tracking pupils, expressive brows, speech-RMS lip-sync mouths (`vo_env.json` extracted at 24 fps from the narration MP3), physics-lag teal hoodie drawstrings, walk/run/squat/lift/catch/balance/knead poses, grounded contact shadows.
- **Environments:** Bright, saturated, textured 2.5D/3D-perspective stylized sets (stone courses, terracotta roofs, drifting clouds, moving vehicles, swimming koi, bouncing crowd bleachers, pouring rain, dust motes, glowing lanterns).
- **Camera editing:** Cut every 4–8 seconds across wide establishing, medium 2-shot, tight reaction close-up, and prop/counter inserts (`+1 $`, `850 KG`, `4.18 s`, etc.). **Always clamp camera pan `cx/cy`** inside `[W/(2z), W-W/(2z)]` so zoomed shots stay 100% edge-to-edge.
- **Audio:** Natural English storytelling voiceover (`en-US-AndrewNeural` or similar) + mood-matched procedural underscore + SFX, normalized to **`-16.0 LUFS`** (2-pass EBU R128).
- **Captions:** Weighted phrase-timed bold white subtitles with thick dark outline burned in via ASS (don't rely on `edge-tts` WordBoundary returning non-empty SRTs — verify caption count > 0!).

## 4. Production & Verification Gate

- Produce **complete episode package**: `script.txt` (~2,900–3,200 words, 18–22 min), `thumbnail.png` (1280×720), rendered 24 fps animated 16:9 MP4 (`<85 MB` for GitHub), and `metadata.md` (titles, description, validated chapters, tags, pinned comment).
- **Mandatory motion verification:** Extract BOTH a 6-scene contact sheet AND a **4-consecutive-frame motion strip** from the final MP4 and inspect both visually to prove genuine limb/face/prop animation, zero edge slivers, and crisp captions.
- Check `ffprobe` (duration 18–22 min, 1280×720, 24 fps) and `ebur128` (`-16 LUFS`).
- Stage outputs into `DixitB/doc-video-assets/toi_episodes/<YYYY-MM-DD>_slot<1|2>_<slug>/`, commit, and push. Never claim direct YouTube upload unless actually uploaded.