---
name: bilibili-synthv-cover-publish
description: Prepares and publishes a Synthesizer V (vocal synth) cover on Bilibili (B站). It makes the 16:9 and 4:3 covers from one illustration, drafts the title, tags, description, credits and AI disclosure, and walks the user through the upload form the way experienced V圈 creators do. Use when the user says "发布 bilibili", "投稿 B站", "上传视频", or asks how to title, tag and credit a vocal-synth cover.
summary: Covers in both Bilibili sizes plus a ready-to-paste title, tags, credits and AI disclosure for a vocal-synth cover, and a safe upload checklist.
version: 1.0.0
tags: [bilibili, synthesizer-v, vocal-synth, cover, publishing, chinese]
---

# Publish a vocal-synth cover on Bilibili

The user uploads with their own account and clicks the final publish button. You prepare everything and help fill the form.

## 1. Covers

Bilibili shows a 4:3 cover in the home feed and a 16:9 cover on the profile. From one 16:9 illustration:

```
python scripts/make_covers.py "<art_16x9.png>" "<out_dir>" --name "<song>"
```

- **16:9**: written at 1920×1080.
- **4:3**: written at 1440×1080 with the whole picture kept on a blurred, darkened background.
- **Check the art before using it**: look closely for wrong characters in titles (image models often miswrite rare characters), wrong finger counts and watermarks.

## 2. Draft the form (show it to the user before filling anything)

- **Title**: `【<voice>】<song>（Cover <original singer>）`, e.g. `【星尘】<歌名>（Cover 洛天依）`. A duet: `【星尘×海伊】…（Cover A × B）`.
- **Category**: 音乐.
- **Tags**: up to 10, for example:
  - the voice
  - the original singer
  - `Synthesizer V`
  - the song title
  - the composer
  - `翻唱`
  - `虚拟歌手`

  The page may add its own tags first; remove some if there is no room. The tag box sometimes rejects a typed mixed Chinese-English tag. Typing it, waiting a second and pressing Enter usually works, then check it was added.
- **Description**, credits first:
  ```
  原曲：《<song>》（演唱：<original singer>）
  原曲 作词：…　作曲：…　编曲：…　（from the original video's description or a lyrics wiki; leave out what you can't find, never invent)
  演唱：<voice>（Synthesizer V）
  扒谱·调校·混音：<the user's name>
  伴奏：从原曲分离（if the backing was separated from the original）
  曲绘：…（say if it is AI-generated）
  ```
- **Creation declaration**: 含AI生成内容, because the vocal is synthesized and the art may be AI-made.
- **Rights**: a cover of someone else's song, a backing separated from the original, and art derived from the original cover all need the rights holder's OK. Remind the user that this is their decision.

## 3. Upload safely

- **During upload**: don't switch away from or close the upload page until the video finishes uploading. Leaving it can cancel the upload and lose the form.
- **File size**: large files upload slowly. A mostly still lyric video re-encoded at CRF 20 (x264, `-tune animation`) is usually tens of MB without visible loss.
- **After publishing**: the user clicks publish. Then look up the new video's BV id in the creator center and note it.

## Notes

- **Needs**: Python 3.10+ with `Pillow` (`pip install pillow`) for the covers. Everything else is guidance.
- **Safety**: the script reads one image and writes two JPEGs, and never overwrites. No network access. Filling the web form is done with the user watching, and they publish themselves.
