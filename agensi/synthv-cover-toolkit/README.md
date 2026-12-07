# SynthV Cover Toolkit

I make Mandarin covers with Synthesizer V. Once the melody is in the project there's still a pile of small jobs before I can post: the export clips, echoes and whispers are stuck in the lead track, duets need splitting, the chorus could use some harmony, a few lines sit slightly off the original singer, and the video needs covers and credits. These five skills are those jobs, written down so an agent can do them.

- `synthv-export-clipping-fix` checks your export for clipping and saves a copy of the project with every track turned down by just enough.
- `synthv-side-tracks` moves echoes and whispered lines to a quieter track, adds spoken-word notes you've measured, and splits a duet into one track per singer.
- `synthv-octave-harmony` copies the lead an octave up and an octave down for the sections you pick, on two new tracks with one of them muted.
- `synthv-spectrogram-timing` draws a spectrogram for each bar with your notes on top, so you can see where each syllable should start and how long it should last.
- `bilibili-synthv-cover-publish` makes the 16:9 and 4:3 covers from one illustration and drafts the title, tags, credits and AI note for a Bilibili upload.

None of the scripts touch your project. Each one writes a new file, reads it back and checks that only the intended things changed. Nothing uses the network.

You need Python 3.10 or newer, plus a few packages depending on the skill: numpy, scipy, soundfile, librosa, matplotlib, pypinyin or Pillow. Synthesizer V Studio and the voicebanks are your own.

These came out of the covers I've published as 小鳄鱼aligator.
