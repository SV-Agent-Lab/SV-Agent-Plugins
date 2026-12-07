# Agensi 上架记录：SynthV Cover Toolkit（免费）

> 12-06 提交，当天审核通过、上线：https://www.agensi.io/skills/synthv-cover-toolkit（安全扫描通过）。下面是实际提交的表单内容，以后改上架页照这份改。
> 文字里不放任何外部链接（Agensi 规矩：连 GitHub 也不行）。示例里的数字都是作者真歌上实测的，不编。
> 表单有不少栏是网站用 AI 自动填的，提交前逐条对过脚本，不对的都改了（见文末「改过的自动填写」）。

## Name
SynthV Cover Toolkit

## Version
1.0.0（包：dist/synthv-cover-toolkit-1.0.0.zip，网站识别出 5 个 skill）

## Summary
Five skills for Synthesizer V cover makers: catch clipping in an export and lower the project just enough, move echoes and spoken lines to their own tracks, split duets by role, add octave harmony, fix timing against the original singer bar by bar, and publish on Bilibili.

## What it does
1. Checks a Synthesizer V export for clipping and writes a copy of the project lowered by just enough dB
2. Moves echoes and whispered lines to a quieter track and splits a duet into one track per singer
3. Adds octave harmony to the sections you pick, with the second octave muted for A/B listening
4. Draws one spectrogram per bar with your notes on top to fix syllable timing and note lengths
5. Makes 16:9 and 4:3 Bilibili covers and drafts the title, tags, credits and AI disclosure
6. Writes every change to a new project file and checks it, never overwriting your work

## Who it's for
| Who | What they get | A request to try |
|---|---|---|
| Vocal-synth cover makers | A clean, balanced project ready to export | "My SynthV export sounds distorted. Does it clip?" |
| Creators publishing on Bilibili | Covers in both sizes and a ready-to-paste upload form | "Prepare my cover for Bilibili: title, tags and covers" |
| People tuning SynthV vocals | Bar-by-bar spectrograms to place syllables like the original singer | "The second verse feels late. Show me bars 34 to 40" |

## Description（About this skill）
Making a Synthesizer V cover doesn't end when the melody is in the project. The export clips, echoes and whispered lines are buried in the lead track, duets need splitting between two voices, the chorus wants harmony, some lines still sit a little off the original singer, and the video needs covers and a properly credited upload. This pack turns each of those chores into one request.

### How it works
Each skill runs a small Python script on files you already have: the .svp project, your exported mix, the separated vocal of the original song, or a 16:9 illustration. Every script writes a new file instead of changing your project, then reads the result back and checks that only the intended things changed (gains only; notes only moved or copied; nothing overlapping).

### Frameworks & tools
Synthesizer V Studio projects (.svp), Python with numpy, scipy, soundfile, librosa (pyin pitch tracking), matplotlib, pypinyin and Pillow. No network access, no accounts.

### Why this beats prompting it yourself
- The clipping estimate adds your backing tracks to the vocal envelope, so the suggested cut is never too small. On a real cover it suggested 5 dB and the re-export peaked at 0.90 with no clipping.
- Track edits keep every note's exact position, lyric and attributes, and a self-check proves the split adds up to the original.
- The timing method was shaped on real covers: syllables go on vowel onsets, echoes get their own quieter track, repeated sections follow the chorus you already fixed.

### Use cases
- Fix a distorted SynthV export before making the video
- Put the echoes at the ends of lines on a separate track about 5 dB under the lead
- Split a two-singer song between two voices by the colour-coded lyrics
- Double the choruses an octave down
- Line up a verse with the original singer, bar by bar
- Publish a vocal-synth cover on Bilibili with the right title format and credits

### Known limitations
- It does not transcribe a song into Synthesizer V; it works on a project you already have.
- The spectrogram and echo work need the original lead vocal as a separated stem, aligned with the project.
- Bars are counted in 4/4 from the start of the project.
- Duet splitting matches Chinese lyrics by pinyin; other languages need the lyrics to match the note syllables as written.
- Tested on Windows 10/11 with Synthesizer V Studio 2 projects.

## Technical details
Python 3.10+. Packages per skill: clipping fix needs numpy, scipy, soundfile; side tracks needs pypinyin for Chinese lyrics; octave harmony uses the standard library only; spectrogram needs numpy, librosa, matplotlib, soundfile; covers need Pillow. Files written: a new .svp next to the original (or where you say), PNG images for spectrograms, two JPEG covers. Nothing is overwritten. No network calls, no environment variables read, no subprocesses. Duet splitting aligns note syllables to the lyric syllables (pinyin for Chinese) with a sequence matcher; held notes follow the previous syllable.

## See it in action（作者《PAON》实测）
**Request:** "I exported my Synthesizer V cover and it sounds a bit distorted in the chorus. Can you check it?"

**Result:**

> ## Summary
> Your export clips: 5,805 samples between 14.7 s and 197.5 s. I wrote a copy of the project with every track 5 dB lower; after you exported that copy, the second check found no clipping.
>
> | Check | First export | After the 5 dB cut |
> | --- | --- | --- |
> | Clipped samples | 5,805 | 0 |
> | Peak | 1.00 (clipped) | 0.90 |
>
> **How the cut was sized**
> - The backing track alone peaks at 1.095 with its +1.7 dB track gain.
> - Backing plus the vocal envelope gives a conservative true peak of 1.697.
> - Bringing that under 0.97 needs 5 dB.
>
> **Gains in the new project** (written next to the original; only gains changed, self-check passed)
> - Backing: +1.7 to -3.3 dB
> - Lead vocal: +3.5 to -1.5 dB
> - Spoken-word track: -1.5 to -6.5 dB
>
> **Next steps**
> - Use the new export for the video.
> - Bring the loudness back up with a limiter when you make the video, so the upload is not quiet.

## Compatibility note
Requires Python 3.10+ (numpy, scipy, soundfile, librosa, matplotlib, pypinyin or Pillow, depending on the skill) and Synthesizer V Studio projects (.svp). Tested on Windows.

## Pricing
Free。Agensi tools（付费工具）一个没加；提交时弹窗问要不要加，选了「Continue without tools」。

## Categories（最多 3 个；网站没有音乐类，选最接近的）
1. Image & Video（主分类）
2. Social Media
3. Workflow Automation

## Tags
image, social-media, automation（这三个是选分类后网站自动加的）, bilibili, synthesizer-v, vocal-synth, cover, publishing, chinese, synthv, mixing, clipping, harmony, chorus, duet, spectrogram

## Use cases（只用于搜索，不在页面上单独显示）
- Fix distorted exports by lowering all track gains at once
- Align vocal timing to an original singer using visual spectrograms
- Publish a vocal-synth cover on Bilibili with the right title format and credits
- Split a two-singer song into one track per singer
- Put the echoes at the ends of lines on a separate, quieter track

## Requires
Python, Synthesizer V Studio

## Permissions
- 网站从 ZIP 自动识别：Terminal、Read、Write 开；Browser、Network、Env 关。
- Notes：Runs the included Python scripts in a terminal. Reads only the files you point it to (the .svp project, your exported mix, a vocal stem, an image) and writes new files next to them; it never overwrites. No network access and no environment variables. The Bilibili skill can guide your agent through the upload page if your agent has a browser; the scripts themselves never use one.

## Known limitations（Extra Details 一栏）
Doesn't transcribe a song into Synthesizer V; it works on a project you already have. The spectrogram timing work needs the original singer's lead vocal as a separated audio file, lined up with the project. Bars are counted in 4/4 from the project start. Duet splitting matches Chinese lyrics by pinyin; other languages need the lyrics to match the note syllables as written. Timing edits are made by your agent from the images, so listen to the result. Tested on Windows 10/11 with Synthesizer V Studio 2 projects.

## FAQ
**What specific parts of the music production process does this skill help with?**
The steps after the melody is already in your Synthesizer V project: checking an export for clipping and lowering every track by just enough, moving echoes and whispered lines to a quieter track, splitting a duet into one track per singer, adding octave harmony to the sections you pick, lining up syllables and note lengths with the original singer one bar at a time, and preparing the covers and upload text for Bilibili. It doesn't transcribe a song into Synthesizer V.

**What files do I need to provide to get started?**
Always your Synthesizer V project (.svp). The clipping check also needs the mix you exported (.wav). The spectrogram timing work needs the original singer's lead vocal as a separated audio file, lined up with the project. Splitting a duet needs the sung lyric lines and which singer sings each one. The Bilibili covers need one 16:9 illustration.

**What kind of files will I receive after the skill runs?**
A new .svp next to your original for every project change; your original is never overwritten. The timing skill writes one PNG spectrogram per bar, and the Bilibili skill writes two JPEG covers (16:9 at 1920x1080 and 4:3 at 1440x1080). The title, tags, description and credits come as text in the chat, ready to paste.

**Can this skill automatically upload my video to Bilibili for me?**
No. You upload with your own account and click the final publish button yourself. The skill makes the covers and drafts the title, tags, description, credits and AI-content declaration, and shows you the draft first. If your agent can use a browser, it can help fill in the upload form while you watch.

**How should I tell my AI agent to use these tools?**
Ask in plain words, in English or Chinese, for example: "Check my export for clipping", "Put the echoes in the second verse on their own quieter track", "Add octave harmony to the choruses", "Show me bars 34 to 40 against the original singer" or "Prepare my Bilibili upload". The agent picks the matching skill and asks for any file it still needs.

**How does it help me fix the timing of my vocals?**
For each bar it draws the spectrogram and pitch line of the original singer's vocal, with your project's notes on top on a 16th-note grid. Syllables go where the original's vowels start, note lengths follow how long each vowel is held, and quiet echoes at line ends show up clearly so they can go on their own track. Your agent makes the edits in a new project version and lists anything it is unsure about for you to check by ear.

**Does it need the internet or an account?**
No. The scripts work only on the local files you give them and make no network calls.

**Which agents can use it?**
Any agent that supports SKILL.md skills and can run Python 3.10+ scripts, such as Claude Code. Each skill lists the Python packages it needs.

## 改过的自动填写（提交前对过脚本）
- **使用场景**：「Prepare professional Bilibili credits and covers in seconds」太夸张 → 改成平实说法；「Split a single-track vocal project into a multi-singer duet track」→「Split a two-singer song into one track per singer」；另加一条回声轨。
- **FAQ**：自动生成的 6 条答案照脚本实际行为重写（原来有「自动修节奏」、上传那条答非所问、混进 Python 依赖）；另加两条（要不要联网 / 账号、哪些 agent 能用）。
- **Known limitations**：原来写「提供一个脚本让你批准」，没有这回事 → 换成实际限制。
- **权限 Notes**：原来空着，补上。
