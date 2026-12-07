# SynthV Cover Toolkit

Five skills for people who make Synthesizer V (vocal synth) covers. They cover the after-transcription part of the job: fixing the mix, splitting tracks, adding harmony, tightening timing against the original singer, and publishing the result on Bilibili.

| Skill | What it does |
|---|---|
| `synthv-export-clipping-fix` | Checks a SynthV export for clipping; writes a copy of the project with every track lowered by just enough dB |
| `synthv-side-tracks` | Moves echoes / whispered lines to a quieter track, adds measured spoken-word notes, splits a duet by role |
| `synthv-octave-harmony` | Copies the lead an octave below and above for chosen sections, as two new tracks (one muted for A/B) |
| `synthv-spectrogram-timing` | One spectrogram per bar with the project's notes on top, plus a checklist for fixing syllable timing and lengths |
| `bilibili-synthv-cover-publish` | Makes 16:9 and 4:3 Bilibili covers and drafts the title, tags, credits and AI disclosure |

Every script writes new files only (never overwrites the user's project) and reads its own output back to check it. None of them uses the network.

Requirements: Python 3.10+ and, depending on the skill, `numpy`, `scipy`, `soundfile`, `librosa`, `matplotlib`, `pypinyin`, `Pillow`. Synthesizer V Studio itself and any voice databases are the user's own.

Made by 小鳄鱼aligator from the workflow behind a series of published Synthesizer V covers.
