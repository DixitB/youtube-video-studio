# YouTube Video Studio

Unified monorepo combining all 17 video production & YouTube growth skills together with rendered video/thumbnail assets from `doc-video-assets` and `stickman-shorts-staging`.

## Structure

```
youtube-video-studio/
├── SKILL.md                        # Unified Antigravity umbrella skill router
├── skills/                         # All 17 individual skills (intact)
│   ├── ai-video-editor/
│   ├── blender-story-shorts/
│   ├── eyes/
│   ├── faceless-shorts/
│   ├── toi-histoire/
│   ├── toi-histoire-video/
│   ├── yt-audit/
│   ├── yt-chapters/
│   ├── yt-comment/
│   ├── yt-edit/
│   ├── yt-package/
│   ├── yt-plan/
│   ├── yt-retention/
│   ├── yt-script/
│   ├── yt-seo/
│   ├── yt-shorts/
│   └── yt-viral/
└── assets/
    ├── doc-video-assets/           # Merged from DixitB/doc-video-assets
    └── stickman-shorts-staging/    # Merged from DixitB/stickman-shorts-staging
└── tools/                          # Free open-source video & animation tools
    ├── ACE-Step-1.5/               # Local music generation (ACE-Music/ACE-Step-1.5)
    ├── ComfyUI/                    # Diffusion model GUI & backend (Comfy-Org/ComfyUI)
    ├── OpenMontage/                # Prompt-to-video agentic pipeline (OpenMontageInc/OpenMontage)
    ├── agents-video-editing-skills/ # FFmpeg, Remotion & Manim playbooks (iamaanahmad/agents-video-editing-skills)
    ├── agnes-video-generator/      # Free self-hosted AI video generator + TTS & subtitles (lcy362/agnes-video-generator)
    ├── archify/                    # Codebases to diagrams & story videos (tt-a1i/archify)
    ├── cinecode/                   # Code-to-film toolkit (sarpstar/cinecode)
    ├── cinetic/                    # Cinema-grade Remotion launch films + SFX (Leonxlnx/cinetic)
    ├── claude-animation-skills/    # 16 animation skills (artemnovitckii/claude-animation-skills)
    ├── claude-video-editing-god-mode/ # 34 free editing skills (F0rger123/claude-video-editing-god-mode)
    ├── colab-mcp/                  # MCP server for Google Colab (googlecolab/colab-mcp)
    ├── cpp-3d-styles/              # 630 3D animation styles (petergpt/cpp-3d-styles)
    ├── explainer-video/            # 100+ explainer channel styles (doorlessai/explainer-video)
    ├── ghost-editor/               # Best takes, captions & auto B-roll (kurbaitaev/ghost-editor)
    ├── homefield/                  # Free local/Kaggle AI studio: images, video, voice, music (toolod-glitch/homefield)
    ├── hyperframes/                # Open-source AI video editor (heygen-com/hyperframes)
    ├── line-art-animation/         # Animated line-art library & skill (JDhruv14/line-art-animation)
    ├── manim/                      # Math animation engine (3b1b/manim)
    ├── mcp-for-blender/            # Blender MCP server (ahujasid/mcp-for-blender)
    ├── neonclipping/               # Long videos to captioned Shorts (iamajmeena/neonclipping)
    ├── papercraft/                 # Pop-up paper worlds skill (xikhar/papercraft)
    ├── popost/                     # Viral post/video remaker (PopostAI/popost)
    ├── rea-video/                  # Shot-by-shot video reverse-engineering (JuneYaooo/rea-video)
    ├── scarlet/                    # AI video editor (Forward-Future/scarlet)
    ├── shorts-studio-skills/       # Cartoon & Minecraft Shorts skills (fahniazz/shorts-studio-skills)
    ├── stickman-video-director/    # Scripts to stick-figure shorts in 20 styles (doorlessai/stickman-video-director)
    ├── video-editing-skill/        # Slices silences & filler words (social-media-skills/video-editing-skill)
    └── voicebox/                   # Open-source AI voice studio (jamiepine/voicebox)
```

## Notes

- All 17 individual skills are also kept intact in Antigravity alongside the unified `youtube-video-studio` skill.
- Unrelated 2025 single-file repos (`bot.py`, `runtime.txt`, `requirements.txt`, `scheduler.py`, `flight_api.py`, `db.py`) were intentionally excluded.
- `remotion-dev/remotion` (requires paid company license for teams >3 and is ~4.5 GB), `mrdoob/three.js` (~1.6 GB; use `npm install three`), and `FFmpeg/FFmpeg` (~520 MB C source; use system `ffmpeg` binary) are not vendored in `tools/`.

