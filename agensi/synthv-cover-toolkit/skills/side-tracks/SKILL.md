---
name: synthv-side-tracks
description: Splits and adds tracks in a Synthesizer V (SynthV) cover project without touching the original notes. It can split a duet into one track per singer by the roles marked in the lyrics, move echoes or layered whispered lines to a quieter track, or add measured spoken-word notes as a new track. Use when the user says things like "put the echoes on their own track, a bit quieter", "split this duet between two voices", "add the whispered lines", "按角色拆两条轨", "回声单独一轨、小一点", "念白放进去".
summary: Moves echoes and spoken lines to their own quieter track, splits duets by role, and adds measured notes, always writing a new .svp and checking it.
version: 1.0.0
tags: [synthesizer-v, synthv, vocal-synth, cover, duet, arrangement]
---

# SynthV side tracks

Three jobs, one script. Each writes a **new** .svp and never overwrites. Existing notes are only moved or copied, never edited. The result is read back and checked. Report the self-check line to the user.

## Move echoes or layered lines to a quieter track (`move`)

Typical case: the original singer has a soft echo at the end of a line. It was written into the main track (maybe muted) and should sit on its own track, about 5 dB quieter.

```
python scripts/side_track.py move "<in.svp>" "<out.svp>" --name "Echo (soft)" --db -5 --at 1:34.07 --at 1:39.07
python scripts/side_track.py move "<in.svp>" "<out.svp>" --name "Spoken (soft)" --range 82.2-85.2
```

- **`--at`**: a time (m:ss.xx or seconds) where a note with a syllable starts, within 0.03 s. The held notes ("-") right after it go along.
- **`--range`**: moves every note starting inside the range.
- **Volume**: notes that were muted become audible on the new track. Its gain is the main track gain plus `--db`.
- **Note groups**: if the main track's notes live in a note group shared with another track, the script stops. Ask the user to ungroup it in SV first.

## Add measured spoken-word notes (`add`)

When a whispered line exists only in the backing vocal, measure each syllable's start, end and pitch, for example with the spectrogram skill. Write them to a JSON file:

```json
[[82.20, 82.55, "梦", 61], [82.55, 82.84, "醒", 55]]
```

Then:

```
python scripts/side_track.py add "<in.svp>" "<out.svp>" --name "Spoken (soft)" --db -5 --notes notes.json
```

- **Grid**: times snap to the 32nd-note grid of the tempo segment they fall in.
- **Lyrics**: Chinese characters become pinyin syllables. Other text is used as written.

## Split a duet by role (`roles`)

Inputs:
- **`--lines`**: a text file with the lyric lines that are actually sung on the track, one per line, in order.
- **`--roles`**: a JSON file in song order:

  ```json
  {"lines": [{"role": "A", "text": "…"}, {"role": "B", "text": "…"}, {"role": "Chorus", "text": "…"}]}
  ```

  Lines that are not sung can stay in it; they are skipped in order.
- **`--map Role=Voice`**: for every role. Use `--chorus <name>` if the chorus role isn't called `Chorus`.
- **`--voice-from Voice=<project.svp>`** (optional): copies that voice's database settings (name, language, version) from a project where the voice is already set. Without it, the new track keeps the original voice and the user switches it in SV.

```
python scripts/side_track.py roles "<in.svp>" "<out.svp>" --lines sung_lines.txt --roles roles.json --map "RoleA=Stardust" --map "RoleB=Haiyi" --voice-from "Haiyi=<a project using Haiyi>.svp"
```

- **How notes are assigned**: each note with a syllable is matched to the lyric syllables in order. Held notes follow the previous syllable. Chorus notes go to every singer's track.
- **What to tell the user**: report how many notes matched. Ask them to listen at role changes, which is where a misplaced line would show.

## Notes

- **Needs**: Python 3.10+. Chinese lyrics need `pypinyin` (`pip install pypinyin`).
- **Track choice**: the main track is the unmuted note track with the most notes; `--track "<name>"` picks another.
- **Safety**: reads the files you give it and writes one new .svp. No network access.
