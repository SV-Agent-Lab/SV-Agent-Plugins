# Agensi 上架草稿：SynthV Cover Toolkit（免费）

> 给创作者看的草稿：提交前逐项确认。表单字段照 Agensi 的「Submit on the website」文档。
> 文字里不放任何外部链接（Agensi 规矩：连 GitHub 也不行）。示例里的数字都是作者真歌上实测的，不编。

## Name（≤ 60 字符）
SynthV Cover Toolkit

## Summary（≤ 300 字符）
Five skills for Synthesizer V cover makers: catch clipping in an export and lower the project just enough, move echoes and spoken lines to their own tracks, split duets by role, add octave harmony, fix timing against the original singer bar by bar, and publish on Bilibili.

## What it does（3–6 条，动词开头）
1. Checks a Synthesizer V export for clipping and writes a copy of the project lowered by just enough dB
2. Moves echoes and whispered lines to a quieter track and splits a duet into one track per singer
3. Adds octave harmony to the sections you pick, with the second octave muted for A/B listening
4. Draws one spectrogram per bar with your notes on top to fix syllable timing and note lengths
5. Makes 16:9 and 4:3 Bilibili covers and drafts the title, tags, credits and AI disclosure

## Who it's for（可选）
| Who | What they get | A request to try |
|---|---|---|
| Vocal-synth cover makers | A clean, balanced project ready to export | "My SynthV export sounds distorted. Does it clip?" |
| Creators publishing on Bilibili | Covers in both sizes and a ready-to-paste form | "Prepare my cover for Bilibili: title, tags and covers" |
| People tuning SynthV vocals | Bar-by-bar spectrograms to place syllables like the original | "The second verse feels late. Show me bars 34 to 40" |

## Description（Markdown，About this skill）
Making a Synthesizer V cover doesn't end when the melody is in the project. The export clips, echoes and whispered lines are buried in the lead track, duets need splitting between two voices, the chorus wants harmony, and some lines still sit a little off the original singer. Then the video needs covers and a properly credited upload. This pack turns each of those chores into one request.

### How it works
Each skill runs a small Python script on files you already have: the .svp project, your exported mix, the separated vocal of the original song, or a 16:9 illustration. Every script writes a new file instead of changing your project. It then reads the result back and checks that only the intended things changed: gains only, notes only moved or copied, nothing overlapping.

### Frameworks & tools
Synthesizer V Studio projects (.svp), Python with numpy, scipy, soundfile, librosa (pyin pitch tracking), matplotlib, pypinyin and Pillow. No network access and no accounts.

### Why this beats prompting it yourself
- The clipping estimate adds your backing tracks to the vocal envelope, so the suggested cut is never too small. On a real cover it said 5 dB, and the re-export peaked at 0.90 without clipping.
- Track edits keep every note's exact position, lyric and attributes, and a self-check proves the split adds up to the original.
- The timing method was shaped while making real covers: syllables go on vowel onsets, echoes get their own quieter track, and repeated sections follow the chorus you already fixed.

### Use cases
- Fix a distorted SynthV export before making the video
- Put the echoes at the ends of lines on a separate track about 5 dB under the lead
- Split a two-singer song between Stardust and Haiyi by the colour-coded lyrics
- Double the choruses an octave down
- Line up a verse with the original singer, bar by bar
- Publish a vocal-synth cover on Bilibili with the right title format and credits

### Known limitations
- It doesn't transcribe a song into Synthesizer V. It works on a project you already have.
- The spectrogram and echo work need the original lead vocal as a separated stem, aligned with the project.
- Bars are counted in 4/4 from the start of the project.
- Duet splitting matches Chinese lyrics by pinyin. Other languages need the lyrics to match the note syllables as written.
- Tested on Windows 10/11 with Synthesizer V Studio 2 projects.

## Technical details（可选，给开发者）
- Python 3.10+.
- Packages per skill:
  - clipping fix: numpy, scipy, soundfile
  - side tracks: pypinyin (for Chinese lyrics)
  - octave harmony: standard library only
  - spectrogram: numpy, librosa, matplotlib, soundfile
  - covers: Pillow
- Files written: a new .svp next to the original (or where you say); PNG images for the spectrograms; two JPEG covers. Nothing is overwritten.
- No network calls, no environment variables read, no subprocesses.

## See it in action（700+ 字符；作者《PAON》实测）
**Request:** "I exported my Synthesizer V cover and it sounds a bit distorted in the chorus. Can you check it?"

**What happens:** The agent asks for the .svp project and the exported mix, then runs the clipping check. It reports:
- 5,805 samples clip, between 14.7 s and 197.5 s.
- The backing track alone peaks at 1.095 with its +1.7 dB track gain.
- Backing plus the vocal envelope gives a conservative true peak of 1.697.
- Suggested fix: lower every track by 5 dB.

The user agrees. The agent runs it again with `--apply` and writes a new project next to the original, with every track 5 dB lower: the backing from +1.7 to -3.3 dB, the lead from +3.5 to -1.5 dB, and the spoken-word track from -1.5 to -6.5 dB. It confirms nothing else changed. The user opens the new project in Synthesizer V and exports again. On the second check the export peaks at 0.90 with no clipped samples, ready for the video. The agent notes that loudness can be brought back with a limiter when the video is made.

## Compatibility note
Requires Python 3.10+ (and numpy / scipy / soundfile / librosa / matplotlib / pypinyin / Pillow depending on the skill) and Synthesizer V Studio projects (.svp). Tested on Windows.

## Pricing
Free

## Categories（最多 3 个，提交时照表单的选项选）
Music & Audio（或最接近的）· Content Creation · Video

## Tags and use cases
synthesizer v, synthv, vocal synth, vocal synthesis, song cover, music production, mixing, clipping, harmony, spectrogram, bilibili, 翻唱, 虚拟歌手, 调教

## Permissions（表单会从 ZIP 读出来，核对）
Requires: Python 3.10+; Synthesizer V Studio projects. Files: reads the files you give it, writes new files only. Network: none.

## FAQ
- **Does it change my project?** No. Every script writes a new file and never overwrites.
- **Does it need the internet or an account?** No.
- **Which agents can use it?** Any agent that can run Python scripts.
