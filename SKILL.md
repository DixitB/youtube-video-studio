---
name: youtube-video-studio
description: "Unified all-in-one YouTube video creation, animation, editing, analysis, and channel growth studio. Combines 17 specialized skills under one roof: animated story videos (toi-histoire, toi-histoire-video, blender-story-shorts, faceless-shorts), talking-head editing and video analysis (ai-video-editor, eyes), and the full YouTube creator suite (yt-viral, yt-plan, yt-script, yt-package, yt-edit, yt-chapters, yt-seo, yt-shorts, yt-retention, yt-comment, yt-audit). Use for any request to ideate, script, animate, edit, analyze, package, publish, or grow YouTube videos or Shorts."
---

# YouTube Video Studio (Unified Skill)

This umbrella skill brings together all 17 video production and YouTube growth skills in one place. Each original skill lives intact inside `skills/<name>/SKILL.md` alongside its own `references/`, `scripts/`, `assets/`, and `examples/`.

**Language preference:** Communicate with the user in **English** by default (unless they ask for Hindi/Hinglish/Devanagari for a specific message or video script).

## How to use this skill

1. Identify which sub-skill(s) match the user's request from the routing table below.
2. Read the full instructions at `skills/<name>/SKILL.md` before executing that workflow (and any referenced files inside `skills/<name>/`).
3. Follow the sub-skill's rules, scripts, and quality checks faithfully. You can chain multiple sub-skills in a single pipeline (e.g., `yt-viral` → `yt-script` → `toi-histoire` / `faceless-shorts` → `yt-package` → `yt-seo` → `yt-chapters`).

## Included skills

### 1. Video Production & Animation
| Skill | Path | Best for |
|---|---|---|
| **toi-histoire** | `skills/toi-histoire/SKILL.md` | Complete 16:9 (1080p/4K) animated story videos in the `@toi-histoire` visual language (flat dark-indigo ink-line ball-head characters in bright 3D toy-like sets, Python/C engine, Kokoro voice, composed raag music, balanced SFX). |
| **toi-histoire-video** | `skills/toi-histoire-video/SKILL.md` | Long-form animated "What If" story blueprint — second-person POV scripts, viral thumbnail packaging, and outlier-ranked topic selection. |
| **faceless-shorts** | `skills/faceless-shorts/SKILL.md` | Narrated faceless Shorts/Reels/TikToks rendered fully in code ($0): Deep Dive 3D, Night File 3D, Inside Out, Stick Story, Paper Atlas, Tall Tale 3D. |
| **blender-story-shorts** | `skills/blender-story-shorts/SKILL.md` | Narrated 3D animated story videos (9:16, 16:9, square) rendered automatically in Blender with voiceover, word timings, rigs, CC0 animations, effects, music, and SFX. |
| **ai-video-editor** | `skills/ai-video-editor/SKILL.md` | End-to-end talking-head video editing with local Whisper cuts (silence, retakes, false starts), 7 Nafay 3D motion-graphic styles, and final MP4 render (English & Hindi). |
| **eyes** | `skills/eyes/SKILL.md` | Local video watching/analysis: index videos, skim contact sheets, search speech/visuals with word-exact timestamps, and measure editing DNA. |

### 2. YouTube Strategy, Scripting, Packaging & Growth
| Skill | Path | Best for |
|---|---|---|
| **yt-viral** | `skills/yt-viral/SKILL.md` | Niche viral/outlier video research and formula extraction. |
| **yt-plan** | `skills/yt-plan/SKILL.md` | Weekly/monthly upload calendar sized to capacity. |
| **yt-script** | `skills/yt-script/SKILL.md` | Hook generation (21 formulas, scored) and full spoken scripts with retention beats. |
| **yt-package** | `skills/yt-package/SKILL.md` | Title + thumbnail pairing and linting (truncation, duplication, vagueness). |
| **yt-edit** | `skills/yt-edit/SKILL.md` | Transcript-based edit decision list (dead air, fillers, retakes, timecodes). |
| **yt-chapters** | `skills/yt-chapters/SKILL.md` | Validated YouTube chapters and timestamps from a transcript. |
| **yt-seo** | `skills/yt-seo/SKILL.md` | Search-facing descriptions, tags, and metadata. |
| **yt-shorts** | `skills/yt-shorts/SKILL.md` | Extracting and scripting Shorts clips from long-form transcripts. |
| **yt-retention** | `skills/yt-retention/SKILL.md` | Diagnosing retention exports/charts to fix drop-offs and pacing. |
| **yt-comment** | `skills/yt-comment/SKILL.md` | Triaging and drafting creator-voice replies to comments. |
| **yt-audit** | `skills/yt-audit/SKILL.md` | End-to-end channel audit and prioritized fixes. |

## Paired Asset Repository

All rendered video assets, documentary masters, thumbnails, and episode staging files are stored in the unified GitHub repository **`DixitB/youtube-video-studio`**:
- `assets/doc-video-assets/` — Documentaries, `ewu_episodes/`, `toi_episodes/`, stickman Shorts, thumbnails
- `assets/stickman-shorts-staging/` — Staged stickman Shorts and thumbnail frames
