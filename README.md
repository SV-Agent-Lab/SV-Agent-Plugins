# SV-Agent-Plugins

给 Synthesizer V 翻唱用的 Claude Code 插件。[English](README.en.md)

把一首歌和歌词交给它，它会把人声分出来，扒出主旋律，按歌词把字对上，再吸到拍子上，最后给你一个能直接用 SV 打开的工程，你接着在里面调就行。我在 B 站发的 16 首翻唱，第一版谱都是它扒的。

<p align="center">
  <img src="docs/images/pv-frame.jpg" width="49%" alt="《傍晚》PV 里的一帧">
  <img src="docs/images/spectro-bars.jpg" width="49%" alt="同一句歌词的语谱图">
</p>
<p align="center"><sub>我自己的歌《傍晚》里的同一句。左边是插件做的 PV，右边是语谱图，黄框是扒出来的音和字，青线是原唱的音高。</sub></p>

## 它能做什么

最主要的是扒谱，也就是 sv-cover。在 Claude Code 里说一句「用星尘翻唱这首」，再给个链接或者音频，它会自己跑完：分离人声、扒旋律、用你给的歌词改掉听错的字、挑八度、对拍子。出来的工程里带着伴奏轨和原唱参考轨，跑完它还会告诉你哪几句最好去听一下。我的笔记本是 RTX 5070 Ti，一首歌一般十几分钟，最快的 8 分钟，最慢的一首 26 分钟。

在 SV 里改完、导出以后，sv-after-edit 还能帮几个小忙。混音削顶了，它会算出所有轨一起降几 dB 正好，另存一份工程。副歌想加八度和声，它在上下各加一条轨，其中一条先静音，方便对比着听。回声和念白可以挪到单独的小声轨，对唱可以按角色拆成两条轨。

另外还有两个。sv-spectro 一小节画一张语谱图，对着原唱改每个字的长短和位置，《在云端提着花洒的女孩》后半段的字长和吐字就是这样一小节一小节对出来的。sv-pv 用一张 16:9 的曲绘和你的混音做一个带逐字字幕的 PV，文件二十来 MB，可以直接拿去投稿。

这些工具都只写新文件，每一版单独放一个 `rNN` 文件夹，你改过的东西不会被覆盖。

只想要削顶检查、拆轨、和声、语谱图、B 站投稿这几样，不想装扒谱那一大套的话，我单独做了一个免费的 skill 包放在 Agensi 上：[SynthV Cover Toolkit](https://www.agensi.io/skills/synthv-cover-toolkit)，只要 Python 和几个常见的库，源码在 [`agensi/`](agensi/)。

完整的创作工作台（agent 本体）在另一个仓库 [SV-Agent-Lab/SV-Agent](https://github.com/SV-Agent-Lab/SV-Agent)，这里只放能单独装的部分。

## 用它做的歌

都发在我的 B 站。「第一版」是插件从拿到音频到出第一版工程花的时间。

| 歌 | 声库 | 第一版 | B 站 |
|---|---|---|---|
| PAON | 星尘 | 13 分钟 | [BV14i1Ez8Eaf](https://www.bilibili.com/video/BV14i1Ez8Eaf) |
| 自噬怪物 | 海伊 | 13 分钟 | [BV18Wst6oEVi](https://www.bilibili.com/video/BV18Wst6oEVi) |
| 在云端提着花洒的女孩 | 星尘 | 8 分钟 | [BV1sCsC6FEqs](https://www.bilibili.com/video/BV1sCsC6FEqs) |
| 白夜梦（对唱） | 星尘、海伊 | 19 分钟 | [BV11Hsy6AEQU](https://www.bilibili.com/video/BV11Hsy6AEQU) |
| 五重空洞（对唱） | 星尘、海伊 | 11 分钟 | [BV1KLsM6aE1V](https://www.bilibili.com/video/BV1KLsM6aE1V) |
| 正传颂的未来 | 星尘 | 19 分钟 | [BV195Wk6KEmx](https://www.bilibili.com/video/BV195Wk6KEmx) |
| 花骨朵 | 星尘 | 12 分钟 | [BV1AYW66jEL6](https://www.bilibili.com/video/BV1AYW66jEL6) |
| 欲泪海 | 星尘 | 8 分钟 | [BV12nWB61Eft](https://www.bilibili.com/video/BV12nWB61Eft) |
| 深海回响 | 星尘 | 10 分钟 | [BV1Z1xC6DEqY](https://www.bilibili.com/video/BV1Z1xC6DEqY) |
| 我奉陪 | 星尘 | 16 分钟 | [BV1wwJQ6aE55](https://www.bilibili.com/video/BV1wwJQ6aE55) |
| 弈 | 星尘 | 26 分钟 | [BV1a4WA6RERg](https://www.bilibili.com/video/BV1a4WA6RERg) |
| 影子小姐 | 星尘 | 16 分钟 | [BV1Sppi6kEBK](https://www.bilibili.com/video/BV1Sppi6kEBK) |
| 那些我恐惧至极的事 | 星尘 | 18 分钟 | [BV1ucpW6gE9b](https://www.bilibili.com/video/BV1ucpW6gE9b) |
| 公主 | 星尘 | 12 分钟 | [BV1mwHS66Ehk](https://www.bilibili.com/video/BV1mwHS66Ehk) |
| 逃跑的天使 | 星尘 | 11 分钟 | [BV17NHz6fEGA](https://www.bilibili.com/video/BV17NHz6fEGA) |
| 怪物（日语） | 星尘 | 15 分钟 | [BV1swHe6xEK5](https://www.bilibili.com/video/BV1swHe6xEK5) |

头图里的《傍晚》是我的原创，PV 也是用 sv-pv 这套渲染做的：[BV1EepT6kE7p](https://www.bilibili.com/video/BV1EepT6kE7p)。

## 安装

在 Claude Code 里运行：

```
/plugin marketplace add SV-Agent-Lab/SV-Agent-Plugins
/plugin install sv-agent@sv-agent-lab
```

装好插件后跟 Claude 说一句「装一下」。它会先列出要下载什么、多大、放在哪，等你同意了才开始。全部下来大约 11 GB，看网速要二十分钟到一个小时。每个文件都会核对官方的校验码，中途断了重新跑会接着下，已经有的东西不会动。

想自己跑也可以：

```
python "<插件目录>/setup/install.py" --plan
python "<插件目录>/setup/install.py" --yes --signature 你的署名
```

电脑上没有 Python 的话，用 `powershell -ExecutionPolicy Bypass -File "<插件目录>/setup/install.ps1" -Yes`，它会先下一个 uv，再用 uv 带的 Python 跑同一个安装程序。

最后有一步得你自己来：在 SV 里用你的声库存一个 .svp，然后运行

```
python "<插件目录>/worker/run.py" voice_template --name 星尘 --from <那个.svp> --write-config
```

`--name` 填什么，翻唱的时候就说「用什么翻唱」。插件装在 `~/.claude/plugins/cache/` 下面，记不住的话直接问 Claude「sv-agent 插件装在哪」。

Synthesizer V Studio 2 和声库要你自己有，做 PV 还要电脑上装着 Google Chrome。别的东西安装程序都会装好：分离人声用的 [audio-separator](https://github.com/nomadkaraoke/python-audio-separator)，扒谱和听写歌词用的 [Vocal2Midi](https://github.com/Xiantaidu/Vocal2Midi)（我用的是 839155c 这个版本），挑八度时拿来复核的 [basic-pitch](https://github.com/spotify/basic-pitch)，曲绘抠图用的 [anime-seg](https://huggingface.co/skytnt/anime-seg)，还有 ffmpeg、Node.js 和字体。目前只在 Windows 10 和 11 上用过，macOS 和 Linux 没试过。

不用 Claude Code 也行，所有工具都能在命令行里跑：`python worker/run.py <工具>`，有 doctor、new_project、cover、export_check、side_track、harmony、pv、spectro、voice_template 这几个，每个文件开头写了用法。

## 版权

翻唱别人的歌，发之前要自己确认授权。插件只在本地用原曲扒谱，从视频网站下载原曲的话请遵守那个网站的规则。人声是合成的，曲绘要是 AI 画的，发布时记得声明含 AI 生成内容。这个项目和 Dreamtonics、B 站、各家声库厂商都没有关系。

代码用 Apache-2.0 许可（见 [LICENSE](LICENSE)），第三方组件见 [NOTICE](NOTICE)。
