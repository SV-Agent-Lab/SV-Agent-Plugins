# -*- coding: utf-8 -*-
r"""体检：这台电脑能用哪几个 skill、缺什么、怎么补（装完插件先跑它）。

    python worker/doctor.py            逐项检查，按 skill 分组报告
    python worker/doctor.py --init     还没有本机配置 → 照 config.example.json 生成 ~/.sv-agent/config.json（再改成你的路径）
    python worker/doctor.py --npm      mv 里还没装 Node 依赖 → 照锁文件装（npm ci）

只读检查（--init / --npm 除外）；不下载模型、不改你的文件。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import platform
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import sv_config  # noqa: E402

LINKS = {
    "audio-separator": "pip install \"audio-separator[gpu]\"（显卡）或 audio-separator[cpu]：https://github.com/nomadkaraoke/python-audio-separator",
    "Vocal2Midi": "https://github.com/Xiantaidu/Vocal2Midi（照它的 README 装环境和模型；我们测过的是 839155c）",
    "basic-pitch": "Python ≤ 3.11 的环境里 pip install basic-pitch：https://github.com/spotify/basic-pitch",
    "ffmpeg": "https://ffmpeg.org/download.html（Windows：winget install Gyan.FFmpeg）",
    "yt-dlp": "pip install yt-dlp（只有给链接让它下原曲时才要）",
    "node": "Node.js ≥ 22：https://nodejs.org（或者跑 python setup/install.py --yes --only node,npm 装便携版）",
    "chrome": "Google Chrome（渲染 PV 用本机的 Chrome）",
    "fonts": "开源字体（OFL），下到 fonts_dir：\n"
             "        https://github.com/google/fonts/raw/main/ofl/zcoolkuaile/ZCOOLKuaiLe-Regular.ttf\n"
             "        https://github.com/google/fonts/raw/main/ofl/mashanzheng/MaShanZheng-Regular.ttf",
    "anime-seg": "曲绘抠图模型（Apache-2.0）：https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx → anime_seg_model",
    "template": "python worker/voice_template.py --name <声库名> --db <SV 里的声库名>（生成这个声库的模板工程，再写进 voices）",
}


class Report:
    def __init__(self):
        self.rows: list[tuple[str, bool, str, str]] = []

    def add(self, item: str, ok: bool, detail: str = "", fix: str = "") -> bool:
        self.rows.append((item, ok, detail, fix))
        return ok

    def ok(self, item: str) -> bool:
        return any(r[0] == item and r[1] for r in self.rows)


def run(cmd: list, timeout: int = 60, stdout_only: bool = False) -> tuple[bool, str]:
    import os
    env = dict(os.environ, PYTHONIOENCODING="utf-8", TF_CPP_MIN_LOG_LEVEL="3")
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
        return r.returncode == 0, (r.stdout if stdout_only else r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)


def py_has(py: str | None, mods: list[str]) -> tuple[bool, str]:
    if not py or not pathlib.Path(py).exists():
        return False, f"没有这个 Python：{py or '（没写）'}"
    code = "import importlib, sys\nmiss = []\nfor m in %r:\n    try: importlib.import_module(m)\n    except Exception as e: miss.append(f'{m}（{type(e).__name__}）')\nprint(sys.version.split()[0], '缺：' + '、'.join(miss) if miss else '齐')" % mods
    ok, out = run([py, "-c", code], timeout=180, stdout_only=True)
    last = out.splitlines()[-1] if out else ""
    return ok and last.endswith("齐"), last or out[-200:]


def chrome_path() -> str | None:
    cands = []
    if platform.system() == "Windows":
        import os
        for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
            if base:
                cands.append(pathlib.Path(base) / "Google/Chrome/Application/chrome.exe")
    elif platform.system() == "Darwin":
        cands.append(pathlib.Path("/Applications/Google Chrome.app"))
    else:
        cands += [pathlib.Path(p) for p in (shutil.which("google-chrome") or "", shutil.which("google-chrome-stable") or "") if p]
    return next((str(p) for p in cands if p.exists()), None)


def system_kai() -> str | None:
    cands = ["C:/Windows/Fonts/simkai.ttf", "/System/Library/Fonts/Supplemental/Songti.ttc", "/Library/Fonts/Kaiti.ttc",
             "/System/Library/AssetsV2/com_apple_MobileAsset_Font7"]
    return next((c for c in cands[:3] if pathlib.Path(c).exists()), None)


def check(cfg: dict) -> Report:
    R = Report()
    # 共用
    R.add("Python（工具本身）", *py_has(cfg.get("python"), ["numpy", "scipy", "soundfile", "librosa", "pypinyin", "PIL", "matplotlib"]),
          "pip install numpy scipy soundfile librosa pypinyin pillow matplotlib opencv-python onnxruntime")
    ok, out = run([cfg.get("ffmpeg") or "ffmpeg", "-version"])
    R.add("ffmpeg", ok, out.splitlines()[0] if ok else (cfg.get("ffmpeg") or "（没写）"), LINKS["ffmpeg"])
    # 翻唱扒谱
    R.add("分离（audio-separator）", *py_has(cfg.get("separator_python"), ["audio_separator", "soundfile", "scipy"]), LINKS["audio-separator"])
    md = cfg.get("separation_models_dir")
    md_ok = bool(md) and (pathlib.Path(md).exists() or pathlib.Path(md).parent.exists())
    R.add("分离模型文件夹", md_ok, (md or "（没写）") + "（第一次分离时两个模型会自动下到这里，约 1.7 GB）", "在配置里写 separation_models_dir（上一级文件夹要存在）")
    vd = cfg.get("vocal2midi_dir")
    v_ok = bool(vd) and (pathlib.Path(vd) / "inference").exists()
    R.add("Vocal2Midi", v_ok and py_has(cfg.get("vocal2midi_python"), ["numpy", "librosa"])[0], vd or "（没写 vocal2midi_dir）", LINKS["Vocal2Midi"])
    R.add("basic-pitch（挑八度的第二个裁判）", *py_has(cfg.get("pi_audio_python"), ["basic_pitch"]), LINKS["basic-pitch"])
    voices = cfg.get("voices") or {}
    if not voices:
        R.add("声库模板", False, "配置里 voices 是空的", LINKS["template"])
    for name, v in voices.items():
        b = pathlib.Path(v.get("base", ""))
        detail = str(b)
        ok = b.is_file()
        if ok:
            try:
                s = json.loads(b.read_text(encoding="utf-8").rstrip("\x00"))
                t = [x for x in s["tracks"] if x.get("name") == v.get("voice_track")]
                ok = bool(t)
                detail = f"{b.name}：人声轨「{v.get('voice_track')}」{'→ ' + t[0]['mainRef']['database']['name'] if t else '在模板里找不到'}"
            except Exception as e:
                ok, detail = False, f"{b} 读不了（{e}）"
        R.add(f"声库模板 · {name}", ok, detail, LINKS["template"])
    ok, out = run([cfg.get("yt_dlp") or "yt-dlp", "--version"])
    R.add("yt-dlp（可选）", ok, out.splitlines()[0] if ok and out else "（只有给链接下原曲时才要）", LINKS["yt-dlp"])
    # 曲绘 PV
    ok, out = run([cfg.get("node") or "node", "--version"])
    major = int(out.lstrip("v").split(".")[0]) if ok and out.startswith("v") else 0
    R.add("Node.js", major >= 22, out or "没装", LINKS["node"])
    nm = REPO / "mv" / "node_modules"
    R.add("PV 渲染的 Node 依赖", (nm / "playwright-core").exists() and (nm / "vite").exists(), str(nm), "python worker/doctor.py --npm（照 mv/package-lock.json 装，约 20 个包）")
    c = chrome_path()
    R.add("Chrome", bool(c), c or "找不到", LINKS["chrome"])
    fd = pathlib.Path(cfg.get("fonts_dir") or pathlib.Path.home() / ".sv-agent" / "fonts")
    miss = [f for f in ("ZCOOLKuaiLe-Regular.ttf", "MaShanZheng-Regular.ttf") if not (fd / f).exists()]
    R.add("PV 字体（开源）", not miss, f"{fd}" + (f"，缺 {'、'.join(miss)}" if miss else ""), LINKS["fonts"])
    k = system_kai()
    R.add("系统楷体（字幕）", bool(k) or platform.system() == "Darwin", k or ("macOS 自带华文楷体" if platform.system() == "Darwin" else "找不到楷体"),
          "Windows 自带 KaiTi（C:/Windows/Fonts/simkai.ttf）；Linux 要自己装一个楷体并在系统里注册")
    am = cfg.get("anime_seg_model")
    R.add("曲绘抠图模型", bool(am) and pathlib.Path(am).exists(), am or "（没写 anime_seg_model）", LINKS["anime-seg"])
    ok, out = run([cfg.get("vocal2midi_python") or "python", HERE / "lyric_timing.py", "--help"], timeout=180)   # 逐字时间在 Vocal2Midi 环境里跑
    R.add("PV 用的 Python 环境（逐字时间）", ok, "lyric_timing.py 能在 vocal2midi_python 里起来" if ok else out[-200:], "先把 Vocal2Midi 装好（同一个环境）")
    sig = cfg.get("signature") or ""
    R.add("署名", bool(sig) and "你的署名" not in sig and "（" not in sig, sig or "（没写）", "在配置里写 signature（片尾和投稿简介里的「调教」署名）")
    # 改完以后（可选项）
    for d in cfg.get("sv_export_dirs") or []:
        R.add(f"SV 导出文件夹 {d}", pathlib.Path(d).exists(), "", "SV 里导出时选的文件夹；写进 sv_export_dirs，export_check 会去那里找")
    st = cfg.get("artifact_store")
    R.add("版本快照库（可选）", (not st) or pathlib.Path(st).exists(), st or "（没写：出的新版本不封版）", "写 artifact_store（要在工作区外面）")
    return R


SKILLS = {
    "sv-cover 翻唱扒谱": ["Python（工具本身）", "ffmpeg", "分离（audio-separator）", "分离模型文件夹", "Vocal2Midi", "basic-pitch（挑八度的第二个裁判）", "声库模板"],
    "sv-after-edit 改完以后": ["Python（工具本身）"],
    "sv-pv 曲绘 PV": ["Python（工具本身）", "ffmpeg", "Node.js", "PV 渲染的 Node 依赖", "Chrome", "PV 字体（开源）", "系统楷体（字幕）",
                    "曲绘抠图模型", "PV 用的 Python 环境（逐字时间）", "署名"],
    "sv-spectro 语谱图对节拍": ["Python（工具本身）"],
}


def main() -> int:
    ap = argparse.ArgumentParser(description="体检：能用哪几个 skill、缺什么")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--npm", action="store_true")
    a = ap.parse_args()
    if a.init:
        if sv_config.path():
            print(f"已经有本机配置：{sv_config.path()}（不覆盖）")
        else:
            sv_config.USER_FILE.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sv_config.EXAMPLE, sv_config.USER_FILE)
            print(f"生成了 {sv_config.USER_FILE} —— 照里面的说明改成你电脑上的路径，再跑一次 doctor.py")
            return 0
    if a.npm:
        node = sv_config.get("node")
        cand = pathlib.Path(node).parent / ("npm.cmd" if platform.system() == "Windows" else "npm") if node else None
        npm = str(cand) if cand and cand.exists() else shutil.which("npm") or shutil.which("npm.cmd")
        if not npm:
            print("找不到 npm：先装 Node.js（" + LINKS["node"] + "）")
            return 1
        r = subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=REPO / "mv")
        if r.returncode:
            return r.returncode
    cfg = sv_config.load(required=False)
    print(f"本机配置：{cfg.get('_file') or '没有（python worker/doctor.py --init）'}\n")
    R = check(cfg)
    for item, ok, detail, fix in R.rows:
        print(f"  {'✓' if ok else '✗'} {item}" + (f"：{detail}" if detail else ""))
        if not ok and fix:
            print(f"      → {fix}")
    print("\n能用的 skill：")
    ready = 0
    for sk, need in SKILLS.items():
        miss = [n for n in need if not (R.ok(n) or any(r[0].startswith(n + " · ") and r[1] for r in R.rows))]
        if n_v := [r for r in R.rows if r[0].startswith("声库模板 · ")]:
            if "声库模板" in need and any(r[1] for r in n_v):
                miss = [m for m in miss if m != "声库模板"]
        ready += not miss
        print(f"  {'✓' if not miss else '✗'} {sk}" + (f"（缺：{'、'.join(miss)}）" if miss else ""))
    return 0 if ready == len(SKILLS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
