---
name: synthv-spectrogram-timing
description: Fixes note lengths, syllable placement and rhythm in a Synthesizer V (SynthV) cover by looking at the original singer one bar at a time. For each bar it draws the original vocal's spectrogram, pitch line and the project's notes on a 16th-note grid, then guides precise edits in a new project version. Use when the user says the timing, note lengths or syllable placement are off, "字长 / 吐字 / 节拍不对", "按原唱对齐", "用语谱图看", or wants a line to sit like the original.
summary: One spectrogram per bar with your SynthV notes on top, plus a proven checklist for moving syllables to vowel onsets, fixing lengths and spotting echoes.
version: 1.0.0
tags: [synthesizer-v, synthv, tuning, timing, spectrogram, vocal-synth, cover]
---

# Spectrogram timing for SynthV covers

Work one bar at a time, comparing the project with the original singer, and edit place by place. This method came out of real covers. Automatic onset detection was tested on them and did not match what a careful human chose, so don't use it.

## Make the images

You need:
- the .svp project
- the original lead vocal as a separated stem, aligned with the project (same start time)
- the bar range to look at

```
python scripts/spectro_bars.py "<project.svp>" 34 56 "<out_dir>" --vocal "<lead_vocal.wav>" [--per 2] [--ref "<second_vocal.wav>"]
```

Open each `barNNN.png` and look at it:
- **Top**: the spectrogram. The cyan line is the original pitch. Yellow boxes are notes with syllables, white are held notes, grey are muted. A `*` marks a syllable off the 16th grid.
- **Bottom**: consonant energy (orange) and vowel energy (cyan), with red dashed lines at note starts.
- **`--ref`**: overlays another take's pitch line, useful when two takes disagree.

## How to read it

- **Syllable start**: put it where the **vowel** starts. Synthesizer V places the consonant before the note by itself. Differences under half a 16th don't need moving.
- **Note length**: follows how long the vowel actually sounds. If the singer is still singing at the end of a line and the project is silent, extend the note.
- **A long held note with a fresh consonant in the middle** (a vertical stripe in the 2.5–9 kHz band) is another syllable or an echo, not a held note.
- **Echoes**: a quiet repeat at the end of a line, about 10 dB under the lead, same pitch shape, consonants visible. Write them as syllables and put them on their own track about 5 dB under the lead (see the side-tracks skill). Don't just mute them.
- **Repeated sections**: compare the second chorus with the first one the user already fixed. If they match, leave the second alone.
- **What not to touch**: anything the user already edited. List what you're unsure about and ask them to listen instead of forcing it.

## Make the new version

1. **Write the edits as a script** that produces a NEW .svp. Never edit the user's file in place. List each change with its time, syllable, old value and new value.
2. **Read the result back and check**:
   - the parts the user edited are unchanged
   - sounding notes don't overlap
   - the sung syllables are still in order
3. **Write a short note for the user**: what changed, why (what the spectrogram showed), and what to listen to.

## Notes

- **Needs**: Python 3.10+ with `numpy`, `librosa`, `matplotlib`, `soundfile` (`pip install numpy librosa matplotlib soundfile`).
- **Bars**: counted in 4/4 from the project start.
- **Speed**: about 2 seconds per bar plus the pitch analysis.
- **Safety**: reads the project and the audio, writes PNG images. No network access.
