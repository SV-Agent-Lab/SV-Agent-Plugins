# SV-Agent-Plugins

**虚拟歌手（Synthesizer V）翻唱的 Claude Code 插件**：给一首歌，出一个带歌词、对好拍子的 SV 工程；你在 SV 里改完，它帮你查削顶、拆轨、加和声，再出一个能直接投 B 站的曲绘 PV。

*Claude Code plugin for Synthesizer V covers: song audio + lyrics → a timed, lyric-aligned .svp; post-edit clipping check, side tracks, octave harmony; a Bilibili-ready lyric PV from one illustration.* **[English README](README.en.md)**

<p align="center">
  <img src="docs/images/pv-frame.jpg" width="49%" alt="sv-pv 做的曲绘 PV：一张曲绘加逐字楷体字幕">
  <img src="docs/images/spectro-bars.jpg" width="49%" alt="sv-spectro 的语谱图：原唱的语谱图上叠着工程里的音和字">
</p>
<p align="center"><sub>同一句歌词（作者自己的歌《傍晚》）。左：曲绘 PV（sv-pv 的渲染）。右：sv-spectro 的语谱图，黄框是自动扒出来的音和字，青线是原唱的音高。</sub></p>

作者用这一套翻唱、投稿了 16 首：星尘、海伊，单人、对唱、带念白和回声的都有，见下面的[用它做出来的](#用它做出来的)。整套 agent（个人创作工作台）在 [SV-Agent-Lab/SV-Agent](https://github.com/SV-Agent-Lab/SV-Agent)；这个仓库只放可以单独装的工具和 skill。

## 四个 skill

| skill | 你说 | 它做 |
|---|---|---|
| **sv-cover** 翻唱扒谱 | 「翻唱这首 + 链接 / 音频，用星尘」 | 分离人声 → 扒主旋律 → 按你给的歌词修字 → 挑八度 → 对拍子 → 出 `rNN\<歌名>_扒谱_rNN.svp`，带伴奏轨和原唱参考轨；跑完核对拍子、歌词、八度，把要你听的地方列出来 |
| **sv-after-edit** 改完以后 | 「已导出」「加和声，副歌段」「回声单独一轨」「按角色拆」 | 查导出削顶，出「所有轨一起降 N dB」的新版；副歌八度和声；念白、回声搬到弱轨；对唱按角色拆成每个声库一条轨 |
| **sv-pv** 曲绘 PV | 「做 PV」「发布 bilibili」 | 一张 16:9 曲绘 + 混音 → 楷体逐字字幕的 1080p60 小文件（约 20 MB）、两张封面、投稿信息草稿 |
| **sv-spectro** 语谱图对节拍 | 「字长 / 吐字 / 节拍不对」「用语谱图看」 | 一小节一张语谱图，对着原唱逐字改字长、吐字位置；回声单独一轨 |

每个工具都**只写新文件**：一版一个 `rNN\` 文件夹，交给你的版本不覆盖，你改过的不动。

### 一首歌怎么走

```mermaid
flowchart LR
  A["原曲音频 + 歌词"] --> B["sv-cover<br/>分离 · 扒谱 · 修字 · 挑八度 · 对拍子"]
  B --> C["rNN.svp<br/>带伴奏轨和原唱参考轨"]
  C --> D{"你在 SV 里改"}
  D <--> E["sv-spectro<br/>语谱图对字长、吐字"]
  D --> F["sv-after-edit<br/>查削顶 · 和声 · 拆轨"]
  F --> G["sv-pv<br/>曲绘 PV · 封面 · 投稿信息"]
```

### 只要后半程？

查削顶、拆轨、八度和声、语谱图、B 站投稿这五件事，也单独做成了一个免费 skill 包：不用装扒谱那一大套环境，只要 Python 和几个常见的包。上架在 Agensi：[SynthV Cover Toolkit](https://www.agensi.io/skills/synthv-cover-toolkit)，源码在本仓库的 [`agensi/`](agensi/)。

## 用它做出来的

下面 16 首都是插件先出第一版 SV 工程，作者在 SV 里按需要改过、导出后投稿的。「第一版」是插件从原曲音频跑到第一版工程的时间，在作者的笔记本上（RTX 5070 Ti Laptop，12 GB 显存），中位数 13 分钟。

| 歌 | 声库 | 第一版 | B 站 |
|---|---|---|---|
| PAON | 星尘 | 13 分钟 | [BV14i1Ez8Eaf](https://www.bilibili.com/video/BV14i1Ez8Eaf) |
| 自噬怪物 | 海伊 | 13 分钟 | [BV18Wst6oEVi](https://www.bilibili.com/video/BV18Wst6oEVi) |
| 在云端提着花洒的女孩 | 星尘 | 8 分钟 | [BV1sCsC6FEqs](https://www.bilibili.com/video/BV1sCsC6FEqs) |
| 白夜梦（对唱） | 星尘 × 海伊 | 19 分钟 | [BV11Hsy6AEQU](https://www.bilibili.com/video/BV11Hsy6AEQU) |
| 五重空洞（对唱） | 星尘 × 海伊 | 11 分钟 | [BV1KLsM6aE1V](https://www.bilibili.com/video/BV1KLsM6aE1V) |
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

上面的头图来自作者的原创《傍晚》，它的 PV 用的也是 sv-pv 这套渲染：[BV1EepT6kE7p](https://www.bilibili.com/video/BV1EepT6kE7p)。

## 安装

在 Claude Code 里：

```
/plugin marketplace add SV-Agent-Lab/SV-Agent-Plugins
/plugin install sv-agent@sv-agent-lab
```

然后一键装环境和模型。在 Claude Code 里说「装一下」就行（`sv-setup` skill 会先给你看计划，你点头才装）。也可以自己跑：

```
python "<插件目录>/setup/install.py" --plan                        # 先看要下什么、多大、放哪
python "<插件目录>/setup/install.py" --yes --signature 你的署名      # 装到 ~/.sv-agent（--root 换地方）
```

- **装什么**：四个 Python 环境（用 uv 建、版本锁死）、Vocal2Midi 和它的模型、分离模型、字体、抠图模型；没有 ffmpeg、Node 的话装便携版；最后写好本机配置、跑体检。
- **多大多久**：一共约 11 GB，20–60 分钟，看网速。
- **安全**：每个下载都核对官方校验码；断了再跑会接着下；已有的东西不覆盖。
- **电脑上没有 Python**：用 `powershell -ExecutionPolicy Bypass -File "<插件目录>/setup/install.ps1" -Yes`。它会先下 uv，再用 uv 自带的 Python 跑同一个安装程序。

装完只剩一步要你自己来：在 SV 里用你的声库存一个 .svp，再跑 `python "<插件目录>/worker/run.py" voice_template --name 星尘 --from <那个.svp> --write-config`。

之后直接用中文说要做什么，Claude 会自己选对应的 skill。插件目录在 `~/.claude/plugins/cache/` 下面，也可以在 Claude Code 里问一句「sv-agent 插件装在哪」。

### 要的东西

| | 哪个 skill 要 | 说明 |
|---|---|---|
| Synthesizer V Studio 2 + 你的声库 | 全部 | 你自己的授权；工具只读写 .svp 工程文件 |
| [audio-separator](https://github.com/nomadkaraoke/python-audio-separator) | sv-cover | 分人声 / 伴奏 / 主唱；有显卡快很多；两个模型第一次用时自动下载，约 1.7 GB |
| [Vocal2Midi](https://github.com/Xiantaidu/Vocal2Midi) | sv-cover、sv-pv | 扒主旋律 + 听写歌词；我们测过的是 839155c |
| [basic-pitch](https://github.com/spotify/basic-pitch) | sv-cover | 挑八度的第二个裁判；要 Python ≤ 3.11 的环境 |
| ffmpeg | sv-cover、sv-pv | |
| Node.js ≥ 22 + Google Chrome | sv-pv | 渲染 PV；Node 依赖用 `doctor --npm` 装 |
| 字体：站酷快乐体、马善政（OFL）+ 系统楷体 | sv-pv | `doctor` 里有下载地址 |
| [anime-seg](https://huggingface.co/skytnt/anime-seg) isnetis.onnx | sv-pv | 曲绘抠图 |
| 声库模板 | sv-cover | 在 SV 里用你的声库存一个 .svp，再跑 `run.py voice_template --name 星尘 --from <那个.svp> --write-config` |

只在 **Windows 10 / 11** 上实际跑过；macOS / Linux 没测。

## 不用 Claude Code 也能用

所有工具都是命令行：`python worker/run.py <工具> …`。工具有 `doctor`、`new_project`、`cover`、`export_check`、`side_track`、`harmony`、`pv`、`spectro`、`voice_template`。每个工具文件开头都写了用法和例子。

## 版权和投稿

- **原曲授权**：翻唱别人的歌，发布前要确认授权，这件事由你自己决定。原曲只用来在本地扒谱；从视频网站下载要遵守那个平台的规则。
- **AI 声明**：人声是合成的，曲绘如果是 AI 画的，投稿时选「含AI生成内容」。
- **无关联**：本项目和 Dreamtonics、Bilibili、各声库厂商没有关系。

## 许可证

Apache-2.0，见 [LICENSE](LICENSE)。第三方组件见 [NOTICE](NOTICE)。
