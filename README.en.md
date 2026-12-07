# SV-Agent-Plugins

A Claude Code plugin I use to make Synthesizer V covers. [中文](README.md)

You give it a song and its lyrics. It pulls out the vocal, transcribes the melody, fixes the words against your lyrics, puts the notes on the beat, and hands you a project you can open in SV and start tuning. All 16 covers on my Bilibili channel started from its first draft.

<p align="center">
  <img src="docs/images/pv-frame.jpg" width="49%" alt="A frame from the lyric video for 傍晚">
  <img src="docs/images/spectro-bars.jpg" width="49%" alt="The same lyric line in the spectrogram view">
</p>
<p align="center"><sub>The same line from 傍晚 (Evening), one of my own songs. Left: the lyric video the plugin made. Right: the spectrogram view, where the yellow boxes are the transcribed notes and the cyan line is the original singer's pitch.</sub></p>

A few things to know first. It's built around Mandarin songs. Japanese and English lyrics go through a simpler path that I've only tried on a handful of songs. I've only run it on Windows 10 and 11, and the tools print their messages in Chinese. I talk to it in Chinese myself; asking in English should work, since Claude is the one picking the tool, but I haven't tested that much. You'll also need your own copy of Synthesizer V Studio 2 and a voicebank.

## What it does

The main part is sv-cover, the transcription. Tell Claude something like "cover this with Stardust" and give it a link or an audio file. It separates the vocal, transcribes the melody, corrects misheard words using your lyrics, picks the octave and snaps everything to the beat. The project comes with the backing track and the original vocal as reference tracks, and at the end it tells you which lines are worth a listen. On my laptop (RTX 5070 Ti) a song usually takes 10 to 20 minutes; the fastest was 8 and the slowest 26.

Once you've edited and exported, sv-after-edit helps with a few small things. If the mix clips, it works out how many dB to take off every track and saves a lowered copy of the project. It can add octave harmony to the chorus, one track above and one below, with one of them muted so you can compare. It can also move echoes and spoken lines onto a quieter track of their own, or split a duet into one track per singer.

There are two more. sv-spectro draws one spectrogram per bar so you can line each syllable up with the original singer; that's how I fixed the timing in the second half of 在云端提着花洒的女孩. sv-pv turns one 16:9 illustration and your mix into a lyric video with per-character subtitles, about 20 MB.

None of the tools overwrite anything. Each version goes into its own `rNN` folder.

If you only want the smaller tools (clipping check, side tracks, harmony, spectrograms and a Bilibili upload checklist) without the whole transcription setup, I put them in a free skill pack on Agensi: [SynthV Cover Toolkit](https://www.agensi.io/skills/synthv-cover-toolkit). It needs Python and a few common packages, and the source is in [`agensi/`](agensi/).

The full creative workbench (the agent itself) lives in another repo, [SV-Agent-Lab/SV-Agent](https://github.com/SV-Agent-Lab/SV-Agent). This one only has the parts you can install on their own.

## Covers made with it

All on my Bilibili. "First draft" is how long the plugin took to go from the audio to the first project.

| Song | Voice | First draft | Bilibili |
|---|---|---|---|
| PAON | Stardust | 13 min | [BV14i1Ez8Eaf](https://www.bilibili.com/video/BV14i1Ez8Eaf) |
| 自噬怪物 | Haiyi | 13 min | [BV18Wst6oEVi](https://www.bilibili.com/video/BV18Wst6oEVi) |
| 在云端提着花洒的女孩 | Stardust | 8 min | [BV1sCsC6FEqs](https://www.bilibili.com/video/BV1sCsC6FEqs) |
| 白夜梦 (duet) | Stardust, Haiyi | 19 min | [BV11Hsy6AEQU](https://www.bilibili.com/video/BV11Hsy6AEQU) |
| 五重空洞 (duet) | Stardust, Haiyi | 11 min | [BV1KLsM6aE1V](https://www.bilibili.com/video/BV1KLsM6aE1V) |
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

The header images are from 傍晚, a song of mine. Its lyric video was made with the same renderer as sv-pv: [BV1EepT6kE7p](https://www.bilibili.com/video/BV1EepT6kE7p).

## Install

In Claude Code:

```
/plugin marketplace add SV-Agent-Lab/SV-Agent-Plugins
/plugin install sv-agent@sv-agent-lab
```

Then ask Claude to set it up. It shows you what it's going to download, how big it is and where it goes, and waits for your OK. It comes to about 11 GB, so anywhere from 20 minutes to an hour depending on your connection. Every file is checked against its official checksum, an interrupted download picks up where it left off, and it won't touch anything that's already there.

You can also run the installer yourself:

```
python "<plugin dir>/setup/install.py" --plan
python "<plugin dir>/setup/install.py" --yes --signature "Your Name"
```

No Python on the machine? Run `powershell -ExecutionPolicy Bypass -File "<plugin dir>/setup/install.ps1" -Yes`. It downloads uv first and uses uv's Python to run the same installer.

The last step is yours. Save a .svp in SV with your voicebank, then run

```
python "<plugin dir>/worker/run.py" voice_template --name Solaria --from <that .svp> --write-config
```

Whatever you pass as `--name` is what you say when you ask for a cover ("cover this with Solaria"). The plugin lives under `~/.claude/plugins/cache/`, or you can just ask Claude where the sv-agent plugin is installed.

Besides SV Studio 2 and a voicebank, the lyric video needs Google Chrome. The installer takes care of the rest: [audio-separator](https://github.com/nomadkaraoke/python-audio-separator) for separation, [Vocal2Midi](https://github.com/Xiantaidu/Vocal2Midi) for transcription and lyric dictation (I use commit 839155c), [basic-pitch](https://github.com/spotify/basic-pitch) as a second opinion on octaves, [anime-seg](https://huggingface.co/skytnt/anime-seg) to cut the character out of the illustration, plus ffmpeg, Node.js and the fonts.

You don't have to use Claude Code at all. Every tool is a command-line program, `python worker/run.py <tool>`, and the tools are doctor, new_project, cover, export_check, side_track, harmony, pv, spectro and voice_template. Usage is at the top of each file (in Chinese).

## Copyright

If you cover someone else's song, it's up to you to check whether you're allowed to publish it. The original audio is only used locally for transcription; if you download it from a video site, follow that site's rules. The vocal is synthesized, and if your illustration is AI-generated too, say so when you post. This project isn't affiliated with Dreamtonics, Bilibili or any voicebank vendor.

The code is Apache-2.0 (see [LICENSE](LICENSE)). Third-party components are listed in [NOTICE](NOTICE).
