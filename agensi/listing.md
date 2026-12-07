# Agensi 上架记录：SynthV Cover Toolkit（免费）

> 上线地址：https://www.agensi.io/skills/synthv-cover-toolkit（12-06 提交，当天审核通过）。
> 12-06 晚按「去 AI 味」把上架页的文字整个重写了一遍（改文字不用重新审核，保存就生效）；包里的 README 也重写了，打成 1.0.1 版的 ZIP 等传。
> 下面是现在上架页上的文字，以后改照这份改。文字里不放外部链接（Agensi 规矩）；数字都是真歌上实测的。

## Name
SynthV Cover Toolkit

## Summary
Five small tools I use after the melody is already in my Synthesizer V project: check the export for clipping, move echoes and spoken lines to their own tracks, split duets, add octave harmony, line syllables up with the original singer bar by bar, and get a cover ready for Bilibili.

## What it does
1. Checks your export for clipping and saves a copy of the project turned down by just enough
2. Moves echoes and whispered lines to a quieter track, and splits a duet into one track per singer
3. Adds octave harmony to the sections you pick, one octave up and one down, with one of them muted
4. Draws a spectrogram for each bar with your notes on top, so you can fix where syllables land
5. Makes 16:9 and 4:3 Bilibili covers and drafts the title, tags, credits and AI note
6. Saves every change as a new project file, so your own edits are never overwritten

## Who it's for
| Who | What they get | A request to try |
|---|---|---|
| Synthesizer V cover makers | An export that doesn't clip, with the extra tracks sorted out | "My SynthV export sounds distorted. Does it clip?" |
| People posting covers on Bilibili | Both cover sizes and the upload text, ready to paste | "Get my cover ready for Bilibili: title, tags and covers" |
| Anyone fixing timing by ear | A picture of each bar to line syllables up with the original | "The second verse feels late. Show me bars 34 to 40" |

## Description（About this skill）
I make Mandarin covers with Synthesizer V. Once the melody is in the project there's still a pile of small jobs before I can post: the export clips, echoes and whispers are stuck in the lead track, duets need splitting, the chorus could use some harmony, a few lines sit slightly off the original singer, and the video needs covers and credits. These five skills are those jobs, written down so an agent can do them.

Each skill runs a short Python script on files you already have: the .svp project, your exported mix, the separated vocal of the original song, or a 16:9 illustration. The scripts never change your project. They write a new file next to it, read it back and check that only the intended things changed (only gains, only notes moved or copied, nothing overlapping).

I kept running into clipped exports, especially after adding harmony, so the clipping check adds your backing tracks to the vocal's envelope and errs on the safe side. On one of my covers it suggested 5 dB, and the re-export peaked at 0.90.

The timing method came out of fixing my own covers: a syllable goes where its vowel starts, echoes get their own quieter track instead of being muted, and a repeated chorus follows the one you already fixed.

Some limits: it doesn't transcribe songs, it works on a project you already have. The spectrogram and echo work need the original lead vocal as a separated file that lines up with the project. Bars are counted in 4/4 from the start. Duet splitting matches Chinese lyrics by pinyin, so for other languages the lyrics need to match the notes as written. I've only used it on Windows with Synthesizer V Studio 2 projects.

## Technical details
Python 3.10 or newer. The clipping check needs numpy, scipy and soundfile; side tracks needs pypinyin for Chinese lyrics; octave harmony only uses the standard library; the spectrogram needs numpy, librosa, matplotlib and soundfile; the covers need Pillow. The scripts write a new .svp next to the original (or wherever you say), PNG spectrograms, or two JPEG covers, and never overwrite anything. They make no network calls, read no environment variables and start no subprocesses. Duet splitting matches note syllables to lyric syllables (pinyin for Chinese) with a sequence matcher, and held notes follow the syllable before them.

## See it in action（作者《PAON》实测，没改）
**Request:** "I exported my Synthesizer V cover and it sounds a bit distorted in the chorus. Can you check it?"

**Result:** 示例里 agent 的回答（Summary + 前后对比表 + 怎么算出 5 dB + 新工程里各轨的增益 + 下一步），数字：5,805 个采样削顶（14.7–197.5 秒），伴奏单独峰值 1.095（轨增益 +1.7 dB），伴奏 + 人声包络的保守峰值 1.697，压到 0.97 以下要 5 dB；伴奏 +1.7 → −3.3、主唱 +3.5 → −1.5、念白 −1.5 → −6.5；重导峰值 0.90、不削顶。

## Compatibility note
Needs Python 3.10+ and, depending on the skill, numpy, scipy, soundfile, librosa, matplotlib, pypinyin or Pillow. Works on Synthesizer V Studio project files (.svp). Only tested on Windows so far.

## Pricing
Free。Agensi tools（买家按次付费的工具）一个没加；提交、保存时弹窗都选「Continue without tools」。

## Categories / Tags / Use cases
- 分类：Image & Video（主）、Social Media、Workflow Automation（网站没有音乐类）
- 标签：image, social-media, automation（选分类后网站自动加的）, bilibili, synthesizer-v, vocal-synth, cover, publishing, chinese, synthv, mixing, clipping, harmony, chorus, duet, spectrogram
- 使用场景（只用于搜索）：Fix distorted exports by lowering all track gains at once / Align vocal timing to an original singer using visual spectrograms / Publish a vocal-synth cover on Bilibili with the right title format and credits / Split a two-singer song into one track per singer / Put the echoes at the ends of lines on a separate, quieter track

## Permissions
- 网站从 ZIP 自动识别：Terminal、Read、Write 开；Browser、Network、Env 关。
- Notes：It runs the Python scripts that come with it. They only read the files you point them to (the .svp, your mix, a vocal file, a picture) and write new files next to them, never over them. No network, no environment variables. The Bilibili skill can walk your agent through the upload page if your agent has a browser; the scripts themselves never open one.

## Known limitations
It doesn't transcribe songs; it works on a project you already have. The spectrogram and echo work need the original lead vocal as a separated file that lines up with the project. Bars are counted in 4/4 from the start. Duet splitting matches Chinese lyrics by pinyin. Timing edits are made by your agent from the pictures, so listen to the result. Only tested on Windows 10/11 with Synthesizer V Studio 2 projects.

## FAQ
**What does it actually do?**
The jobs after the melody is already in your Synthesizer V project: checking the export for clipping, moving echoes and whispers to a quieter track, splitting duets, adding octave harmony, lining syllables up with the original singer bar by bar, and getting covers and upload text ready for Bilibili. It doesn't transcribe songs.

**What do I need to have?**
Your .svp project. For the clipping check, also the mix you exported. For the spectrograms, the original singer's vocal separated out and lined up with the project. For duet splitting, the lyrics with who sings which line. For the covers, one 16:9 picture.

**What do I get back?**
Only new files: a new .svp next to yours for any change to the project, one PNG spectrogram per bar, and two JPEG covers (1920x1080 and 1440x1080). The title, tags and credits come back as text in the chat.

**Will it upload to Bilibili for me?**
No. You log in and press publish yourself. It makes the covers and drafts the text first, and if your agent can use a browser it can help fill in the form while you watch.

**How do I ask for things?**
Just say what you want, in English or Chinese, for example "check my export for clipping", "put the echoes in verse two on their own track", "add octave harmony to the choruses" or "show me bars 34 to 40 against the original".

**How does the timing part work?**
For each bar it draws the original singer's spectrogram and pitch, with your notes on top. Syllables go where the vowels start and notes stretch to match how long they're held. Echoes at the ends of lines are easy to spot, so they can go on their own track. Your agent makes the edits in a new project and lists anything it isn't sure about, so you can check by ear.

**Does it need internet or an account?**
No. It only works on local files and never goes online.

**Which agents can use it?**
Anything that reads SKILL.md skills and can run Python 3.10+, Claude Code for example.
