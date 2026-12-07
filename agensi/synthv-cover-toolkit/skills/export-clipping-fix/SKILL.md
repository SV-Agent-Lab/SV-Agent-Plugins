---
name: synthv-export-clipping-fix
description: Checks a Synthesizer V (SynthV) mixdown for clipping and, if it clips, writes a copy of the .svp project with every track lowered by just enough dB, keeping the relative balance. Use when the user has exported a song from Synthesizer V and asks whether it clips, says the export sounds distorted, or wants the project lowered before re-exporting (导出削顶、爆音、全轨降增益、会不会削顶).
summary: Finds clipping in a Synthesizer V export and writes a gain-lowered copy of the project, sized from a conservative true-peak estimate.
version: 1.0.0
tags: [synthesizer-v, synthv, mixing, clipping, vocal-synth, cover]
---

# SynthV export clipping fix

The user exported a mix from Synthesizer V and you need to answer: does it clip, and if so, how much lower should every track be?

## Run the check

Ask for two paths if you don't have them:
- **The .svp project** the mix was exported from. If the user edited and saved the project after exporting, ask them to export again first.
- **The exported mixdown** (.wav).

Then run:

```
python scripts/export_check.py "<project.svp>" "<mix.wav>"
```

It prints JSON. Read it out in plain words:

- **`clipped_samples` is 0**: the mix is fine; nothing else to do.
- **It clips**: report how many samples clip, the time range, the conservative true peak and the suggested cut.
  - The estimate adds the instrumental / backing audio tracks in the project (with their track gains) to the vocal envelope. It ignores phase, so the real peak is never higher.
  - The cut brings that estimate under 0.97, and is at least 3 dB.

## Write the lowered copy (only after the user agrees)

```
python scripts/export_check.py "<project.svp>" "<mix.wav>" --apply [--db N] [--out "<new.svp>"]
```

- **Output**: a new file next to the original (`<name>_minus<N>dB.svp` unless `--out` is given). Every track gain goes down by N dB and nothing else changes. It refuses to overwrite.
- **Self-check**: it confirms the only difference is the gains. If the self-check fails, tell the user and don't use the file.
- **Next**: tell the user to open the new project in Synthesizer V and export again. Run the check once more on the new export.
- **Loudness**: lowering all tracks makes the export quieter. It can be brought back afterwards with a limiter during video or mastering, so the final upload need not be quiet.

## Notes

- **Needs**: Python 3.10+ with `numpy`, `scipy` and `soundfile` (`pip install numpy scipy soundfile`).
- **Audio tracks**: track audio paths are read from the project. If an audio file has moved, that track is skipped and listed. The estimate is then lower, so suggest a slightly larger cut.
- **Sample rate**: the mix and the audio tracks must share a sample rate. If they don't, the script stops and says so.
- **Safety**: reads the two files you give it and writes one new .svp. No network access.
