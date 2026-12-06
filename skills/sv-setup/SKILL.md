---
name: sv-setup
description: 一键装好 sv-agent 插件要的全部环境和模型：四个 Python 环境、Vocal2Midi 和它的听写 / 切音 / 对齐模型、分离模型、ffmpeg、Node、字体、抠图模型，写好本机配置、跑体检，最后带用户生成声库模板。用户说「装一下」「安装环境」「第一次用」「体检不过 / 缺东西」「换了电脑」时用；其他 sv- skill 体检不过时也先用它。
license: Apache-2.0
---

# 一键安装

装完以后，`sv-cover`、`sv-after-edit`、`sv-pv`、`sv-spectro` 四个 skill 都能用。工具都用 `python "${CLAUDE_PLUGIN_ROOT}/worker/run.py" <工具> …` 调，Windows 上没有 `python` 就用 `py -3`。

## 1. 先给用户看计划（不下载）

```
python "${CLAUDE_PLUGIN_ROOT}/worker/run.py" install --plan [--root <装到哪>]
```

把要装什么、一共约 11 GB、装到哪、那块盘还剩多少空间告诉用户。另外问清两件事：
- **装到哪**：默认 `~/.sv-agent`。C 盘空间不够就换个盘，用 `--root D:/sv-agent`。
- **署名**：片尾和投稿简介里「调教」那一栏写什么，用 `--signature`。

**用户明确说装，才往下走。**

## 2. 装（后台跑，大约 20–60 分钟，看网速）

```
python "${CLAUDE_PLUGIN_ROOT}/worker/run.py" install --yes [--root …] [--signature …] [--gpu auto|cuda|cpu]
```

- **能重跑**：做完的步会跳过，大文件断了会接着下。失败了就把最后几行原样告诉用户，修好以后再跑同一条命令。
- **有校验**：每个下载都核对官方校验码，对不上会停下来。不要自己去别处下文件替代。
- **已有的东西不覆盖**：比如 Vocal2Midi 目录里有改动，它会停下来说明。这时让用户决定怎么处理，不要自己删。
- **显卡**：有支持 CUDA 13 的 NVIDIA 显卡，分离就用显卡。驱动太老会自动用 CPU，并提示升级驱动。
- **只补某几步**：用 `--only`，比如 `--only fonts,anime-seg`。步骤名有 uv、envs、vocal2midi、models、separation-models、ffmpeg、node、npm、fonts、anime-seg、config、doctor。
- **装完**：最后会自动跑体检，把结果给用户看。

## 3. 声库模板（只能用户自己来一步）

请用户在 Synthesizer V 里用他的声库随便建一条轨，存一个 `.svp`，然后：

```
python "${CLAUDE_PLUGIN_ROOT}/worker/run.py" voice_template --name 星尘 --from <那个.svp> --write-config
```

有几个声库就做几次（比如星尘、海伊）。最后再跑一次体检：

```
python "${CLAUDE_PLUGIN_ROOT}/worker/run.py" doctor
```

体检里四个 skill 都是 ✓ 才算装好。

## 注意

- 只在 Windows 10 / 11 上测过：Vocal2Midi 用 DirectML，只有 Windows 有。
- 要提前装好的只有 git 和 Google Chrome。Node、ffmpeg 没有的话，安装程序会自己装便携版；Python 环境都用 uv 建。
- 电脑上一个 Python 都没有（`python`、`py` 都不认）：改用引导脚本，它会先下 uv（锁版本、核对校验码），再用 uv 自带的 Python 跑同一个安装程序：
  ```
  powershell -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}/setup/install.ps1" -Plan
  powershell -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}/setup/install.ps1" -Yes [-Root D:\sv-agent] [-Signature 署名]
  ```
- 下载的模型各有各的许可证，见插件的 NOTICE。Synthesizer V 和声库要用户自己有授权。
