# SV-Agent-Plugins

**A Claude Code plugin for Synthesizer V covers.** Give it a song (audio + lyrics) and it builds a Synthesizer V project with the melody transcribed, the lyrics placed and the notes on the beat. After you edit it in SV, it checks your export for clipping, adds octave harmony, moves echoes, spoken lines and duet parts onto their own tracks, and turns one illustration into a lyric video.

[中文说明](README.md)

<p align="center">
  <img src="docs/images/pv-frame.jpg" width="49%" alt="A lyric video made with sv-pv: one illustration and per-character subtitles">
  <img src="docs/images/spectro-bars.jpg" width="49%" alt="sv-spectro: the original vocal's spectrogram with the project's notes and syllables on top">
</p>
<p align="center"><sub>The same lyric line from the author's own song 傍晚 (Evening). Left: the lyric video (sv-pv's renderer). Right: sv-spectro, where yellow boxes are the transcribed notes and syllables and the cyan line is the original singer's pitch.</sub></p>

> **Before you try it**
> - **Languages**: built and tested on **Mandarin** songs (all 16 covers below). Japanese and English lyrics go through a simpler path and have only been tried on a few songs.
> - **Windows 10/11 only** so far. macOS and Linux are untested.
> - The tools' messages and output folder names are in Chinese. You can still talk to Claude in English.
> - You need your own **Synthesizer V Studio 2** and voicebank. The plugin only reads and writes `.svp` project files.

## Four skills

| skill | you say | it does |
|---|---|---|
| **sv-cover** | "Cover this song with Stardust: \<link or audio file\>" | separates the vocals → transcribes the melody → fixes the words from your lyrics → picks octaves → snaps to the beat → writes `rNN\<song>_扒谱_rNN.svp` with the backing and the original vocal as reference tracks, then checks timing, lyrics and octaves and lists the spots you should listen to |
| **sv-after-edit** | "I exported it", "add octave harmony to the chorus", "put the echoes on their own track", "split the duet" | checks your export for clipping and writes a copy with every track lowered by just enough; octave harmony; echoes and spoken lines moved to a quieter track; duets split into one track per voice |
| **sv-pv** | "make the lyric video" | one 16:9 illustration + your mix → a 1080p60 lyric video with per-character subtitles (about 20 MB), two covers, and upload text |
| **sv-spectro** | "the timing feels off", "use the spectrogram" | one spectrogram per bar against the original singer, to fix note lengths and where each syllable lands |

Every tool **only writes new files**: each version gets its own `rNN\` folder, and nothing you have edited is overwritten.

### How a song goes through it

```mermaid
flowchart LR
  A["Song audio + lyrics"] --> B["sv-cover<br/>separate · transcribe · fix words · octaves · beat"]
  B --> C["rNN.svp<br/>with backing and original-vocal tracks"]
  C --> D{"You edit in SV"}
  D <--> E["sv-spectro<br/>syllable timing by spectrogram"]
  D --> F["sv-after-edit<br/>clipping · harmony · side tracks"]
  F --> G["sv-pv<br/>lyric video · covers · upload text"]
```

### Only want the post-edit tools?

Clipping check, side tracks, octave harmony, spectrograms and the Bilibili checklist are also a free, English skill pack that needs only Python and a few common packages, no transcription setup: [SynthV Cover Toolkit on Agensi](https://www.agensi.io/skills/synthv-cover-toolkit). The source is in [`agensi/`](agensi/).

## Made with it

Each of these 16 covers started as the plugin's first draft; the author edited it in SV as needed, exported and published it. "First draft" is how long the plugin took from the song audio to the first project, on the author's laptop (RTX 5070 Ti Laptop, 12 GB VRAM). The median is 13 minutes.

| Song | Voice | First draft | Bilibili |
|---|---|---|---|
| PAON | Stardust | 13 min | [BV14i1Ez8Eaf](https://www.bilibili.com/video/BV14i1Ez8Eaf) |
| 自噬怪物 | Haiyi | 13 min | [BV18Wst6oEVi](https://www.bilibili.com/video/BV18Wst6oEVi) |
| 在云端提着花洒的女孩 | Stardust | 8 min | [BV1sCsC6FEqs](https://www.bilibili.com/video/BV1sCsC6FEqs) |
| 白夜梦 (duet) | Stardust × Haiyi | 19 min | [BV11Hsy6AEQU](https://www.bilibili.com/video/BV11Hsy6AEQU) |
| 五重空洞 (duet) | Stardust × Haiyi | 11 min | [BV1KLsM6aE1V](https://www.bilibili.com/video/BV1KLsM6aE1V) |
| 正传颂的未来 | Stardust | 19 min | [BV195Wk6KEmx](https://www.bilibili.com/video/BV195Wk6KEmx) |
| 花骨朵 | Stardust | 12 min | [BV1AYW66jEL6](https://www.bilibili.com/video/BV1AYW66jEL6) |
| 欲泪海 | Stardust | 8 min | [BV12nWB61Eft](https://www.bilibili.com/video/BV12nWB61Eft) |
| 深海回响 | Stardust | 10 min | [BV1Z1xC6DEqY](https://www.bilibili.com/video/BV1Z1xC6DEqY) |
| 我奉陪 | Stardust | 16 min | [BV1wwJQ6aE55](https://www.bilibili.com/video/BV1wwJQ6aE55) |
| 弈 | Stardust | 26 min | [BV1a4WA6RERg](https://www.bilibili.com/video/BV1a4WA6RERg) |
| 影子小姐 | Stardust | 16 min | [BV1Sppi6kEBK](https://www.bilibili.com/video/BV1Sppi6kEBK) |
| 那些我恐惧至极的事 | Stardust | 18 min | [BV1ucpW6gE9b](https://www.bilibili.com/video/BV1ucpW6gE9b) |
| 公主 | Stardust | 12 min | [BV1mwHS66Ehk](https://www.bilibili.com/video/BV1mwHS66Ehk) |
| 逃跑的天使 | Stardust | 11 min | [BV17NHz6fEGA](https://www.bilibili.com/video/BV17NHz6fEGA) |
| 怪物 (Japanese) | Stardust | 15 min | [BV1swHe6xEK5](https://www.bilibili.com/video/BV1swHe6xEK5) |

The header images come from the author's original song 傍晚 (Evening); its lyric video uses the same renderer as sv-pv: [BV1EepT6kE7p](https://www.bilibili.com/video/BV1EepT6kE7p).

## Install

In Claude Code:

```
/plugin marketplace add SV-Agent-Lab/SV-Agent-Plugins
/plugin install sv-agent@sv-agent-lab
```

Then install the environments and models in one step. Ask Claude to set it up (the `sv-setup` skill shows you the plan first and waits for your OK), or run it yourself:

```
python "<plugin dir>/setup/install.py" --plan                           # what it will download, how big, where
python "<plugin dir>/setup/install.py" --yes --signature "Your Name"    # installs to ~/.sv-agent (--root to change)
```

- **What it installs**: four Python environments (built with uv, versions pinned), Vocal2Midi and its models, the separation models, fonts and the illustration cut-out model; portable ffmpeg and Node if you don't have them. It then writes your local config and runs a health check.
- **Size and time**: about 11 GB, 20–60 minutes depending on your connection.
- **Safety**: every download is checked against its official checksum, interrupted downloads resume, and nothing that already exists is overwritten.
- **No Python on the machine**: run `powershell -ExecutionPolicy Bypass -File "<plugin dir>/setup/install.ps1" -Yes`. It downloads uv first and runs the same installer with uv's Python.

One step is left for you: in SV, save a `.svp` that uses your voicebank, then run `python "<plugin dir>/worker/run.py" voice_template --name <a name for it> --from <that .svp> --write-config`. Use that name when you ask for a cover ("…with Solaria").

The plugin lives under `~/.claude/plugins/cache/`; you can also ask Claude where the sv-agent plugin is installed.

### What it uses

| | needed by | notes |
|---|---|---|
| Synthesizer V Studio 2 + your voicebank | all | your own license; the tools only read and write `.svp` files |
| [audio-separator](https://github.com/nomadkaraoke/python-audio-separator) | sv-cover | vocal / backing / lead separation; much faster with a GPU; its two models (about 1.7 GB) download on first use |
| [Vocal2Midi](https://github.com/Xiantaidu/Vocal2Midi) | sv-cover, sv-pv | melody transcription and lyric dictation; tested at commit 839155c |
| [basic-pitch](https://github.com/spotify/basic-pitch) | sv-cover | a second opinion when picking octaves; needs a Python ≤ 3.11 environment |
| ffmpeg | sv-cover, sv-pv | |
| Node.js ≥ 22 + Google Chrome | sv-pv | renders the lyric video; install the Node packages with `doctor --npm` |
| Fonts: ZCOOL KuaiLe, Ma Shan Zheng (OFL) + the system KaiTi | sv-pv | `doctor` lists where to get them |
| [anime-seg](https://huggingface.co/skytnt/anime-seg) isnetis.onnx | sv-pv | cuts the character out of the illustration |

## Without Claude Code

Every tool is a command-line program: `python worker/run.py <tool> …`, with `doctor`, `new_project`, `cover`, `export_check`, `side_track`, `harmony`, `pv`, `spectro` and `voice_template`. The top of each tool's file shows its usage with examples (in Chinese).

## Copyright and publishing

- **Covering someone else's song**: whether you have permission to publish is your decision. The original is only used locally for transcription; follow the rules of any site you download from.
- **AI disclosure**: the vocal is synthesized; if the illustration is AI-made too, say so when you publish.
- **Not affiliated** with Dreamtonics, Bilibili or any voicebank vendor.

## License

Apache-2.0, see [LICENSE](LICENSE). Third-party components are listed in [NOTICE](NOTICE).
