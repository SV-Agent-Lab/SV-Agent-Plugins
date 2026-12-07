---
name: synthv-octave-harmony
description: Adds octave harmony to chosen sections of a Synthesizer V (SynthV) project. The main melody is copied one octave below and one octave above onto two new tracks, one on and one muted for A/B listening, a few dB under the lead. Use when the user asks to "add harmony to the chorus", "加和声，副歌段", "double the chorus an octave down", or wants a quick fuller chorus in a cover.
summary: Copies the lead melody an octave below and above for the sections you choose, as two new tracks (one muted to compare), without changing the original.
version: 1.0.0
tags: [synthesizer-v, synthv, harmony, vocal-synth, cover, chorus]
---

# SynthV octave harmony

## Find the sections

Harmony usually goes on the choruses. You need start and end times in seconds:
- **Lyrics in the project**: find the chorus lines (the lines that repeat). Read their first and last note times from the .svp. The project's tempo map converts note positions to seconds.
- **No lyrics**: ask the user for the times, for example "0:45 to 1:17".

Tell the user which lines or times you picked before writing anything.

## Write the new project

```
python scripts/octave_harmony.py "<in.svp>" "<out.svp>" --section 45.4-77.7 --section 165.4-196.2 [--on below|above] [--gain -6]
```

- **What gets copied**: notes whose start falls inside a section, copied one octave down and one octave up onto two new tracks. Start, length, lyrics, phonemes and attributes are kept. The original tracks are untouched.
- **Which track plays**: `--on below` (default) leaves the lower octave on and the upper muted. The user can unmute the other in SV to compare.
- **Volume**: harmony gain = lead gain + `--gain` (default -6 dB).
- **Edges**: the output lists, for every section, the first and last copied note and the neighbours that were left out. Show these to the user so they can catch a section that starts one note too early or late.

## After

- **Clipping**: harmony adds level. Before the user exports, suggest lowering all tracks together, often 4–6 dB, or check the export with the clipping-fix skill.
- **Tuning**: the harmony copies the lead's timing exactly. If the user wants it looser or more breathy, that is tuning work in SV.
- **Needs**: Python 3.10+ (standard library only).
- **Safety**: reads one .svp and writes one new .svp. No network access.
