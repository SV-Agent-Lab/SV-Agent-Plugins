# -*- coding: utf-8 -*-
r"""一键安装：建好四个 Python 环境、装 Vocal2Midi 和它的模型、下字体 / 抠图模型 / 分离模型 / ffmpeg / Node、装 PV 的 Node 依赖，
最后写好本机配置、跑体检。只用 Python 自带模块（随便哪个 Python 3.10+ 都能起它）；环境用 uv 建（没有就先 pip 装 uv）。

    python setup/install.py --plan                     先看要下什么、多大、放哪（不下载）
    python setup/install.py --yes [--root D:/sv-agent] [--gpu auto|cuda|cpu] [--signature 你的署名]
    python setup/install.py --yes --only fonts,anime-seg    只做某几步（步：uv envs vocal2midi models separation-models ffmpeg node npm fonts anime-seg config doctor）

规矩：
- 每一项都锁了版本：Python 包照 setup/requirements-*.txt（作者机器上实测跑通的版本），下载照 setup/manifest.json 的官方校验码，对不上就停
- 能重跑：做完的步跳过；大文件断了接着下（先写 .part，核对完才改名）；已有的东西不覆盖（版本不对就停下来说明，不删）
- 默认装到 ~/.sv-agent（约 11 GB：Python 包约 4 GB，Vocal2Midi 的听写模型 4.7 GB，分离模型 1.7 GB）；--root 换地方
- 本机配置写到 ~/.sv-agent/config.json（--config 换地方）；原来有的先备份，声库模板、署名这些你填过的不动
- 只在 Windows 上测过（Vocal2Midi 用 DirectML；分离有 NVIDIA 显卡、驱动支持 CUDA 13 就用显卡，不然用 CPU、慢很多）
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "worker"))
import sv_config  # noqa: E402

M = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
STEPS = ["uv", "envs", "vocal2midi", "models", "separation-models", "ffmpeg", "node", "npm", "fonts", "anime-seg", "config", "doctor"]
WIN = platform.system() == "Windows"
UA = {"User-Agent": "sv-agent-installer"}


class Fail(Exception):
    pass


class Ctx:
    def __init__(self, a):
        self.root = pathlib.Path(a.root).expanduser().resolve()
        self.config = pathlib.Path(a.config).expanduser() if a.config else sv_config.USER_FILE
        self.v2m = self.root / "tools" / "Vocal2Midi"
        self.gpu = a.gpu
        self.signature = a.signature
        self.log = self.root / "install.log"
        self.found: dict[str, str] = {}

    def py(self, env: str) -> pathlib.Path:
        return self.root / "envs" / env / ("Scripts/python.exe" if WIN else "bin/python")

    def fill(self, s: str) -> pathlib.Path:
        return pathlib.Path(s.replace("{root}", str(self.root)).replace("{v2m}", str(self.v2m)))

    def say(self, msg: str) -> None:
        print(msg, flush=True)
        self.root.mkdir(parents=True, exist_ok=True)
        with open(self.log, "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%m-%d %H:%M:%S} {msg}\n")


def run(c: Ctx, cmd: list, cwd=None, env=None, quiet: bool = False) -> str:
    cmd = [str(x) for x in cmd]
    c.say("  $ " + " ".join(cmd)[:300])
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    with open(c.log, "a", encoding="utf-8") as f:
        f.write((r.stdout + r.stderr)[-20000:] + "\n")
    if r.returncode != 0:
        raise Fail(f"命令失败（{r.returncode}）：{' '.join(cmd)[:200]}\n{(r.stdout + r.stderr)[-1500:]}")
    return r.stdout


def low_priority() -> None:
    if not WIN:
        return
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x00004000)


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def download(c: Ctx, url: str, dest: pathlib.Path, size: int, sha: str) -> str:
    """断了接着下；核对大小和 sha256 才改名。已经有、而且对得上 → 不下。"""
    if dest.exists():
        if (not size or dest.stat().st_size == size) and sha256(dest) == sha:
            return "已经有了"
        raise Fail(f"{dest} 已经有了，但和清单里的校验码对不上 —— 不覆盖；挪走它再跑")
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    for attempt in range(8):
        have = part.stat().st_size if part.exists() else 0
        if size and have == size:
            break
        req = urllib.request.Request(url, headers={**UA, **({"Range": f"bytes={have}-"} if have else {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                mode = "ab" if have and r.status == 206 else "wb"
                got, t0, last = (have if mode == "ab" else 0), time.time(), 0.0
                with open(part, mode) as f:
                    while chunk := r.read(1 << 20):
                        f.write(chunk)
                        got += len(chunk)
                        if size and time.time() - last > 15:
                            last = time.time()
                            print(f"    {dest.name}：{got / 1e6:,.0f} / {size / 1e6:,.0f} MB", flush=True)
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            c.say(f"    下载断了（{e}），{5 * (attempt + 1)} 秒后接着下")
            time.sleep(5 * (attempt + 1))
    else:
        raise Fail(f"下不下来：{url}")
    if size and part.stat().st_size != size:
        raise Fail(f"{dest.name} 大小不对：{part.stat().st_size} ≠ {size}（.part 留着，再跑会接着下）")
    got_sha = sha256(part)
    if got_sha != sha:
        bad = part.with_name(part.name + ".校验码不对")
        part.replace(bad)
        raise Fail(f"{dest.name} 校验码对不上：{got_sha} ≠ {sha}（下下来的挪成 {bad.name}，没用）")
    part.replace(dest)
    return "下好了、校验码对上"


def unzip(z: pathlib.Path, dest: pathlib.Path, only_dlls: bool = False) -> int:
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    n = 0
    with zipfile.ZipFile(z) as zf:
        for m in zf.infolist():
            if m.is_dir():
                continue
            if only_dlls:
                if not m.filename.lower().endswith(".dll"):
                    continue
                target = dest / pathlib.PurePosixPath(m.filename).name
            else:
                target = (dest / m.filename).resolve()
                if root not in target.parents:
                    raise Fail(f"压缩包里有往外写的路径：{m.filename}")
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(m) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
            n += 1
    return n


# ------------------------------------------------------------------ 各步

def step_uv(c: Ctx) -> None:
    u = os.environ.get("SV_AGENT_UV") or shutil.which("uv")           # install.ps1 下的 uv 从环境变量传过来
    if u:
        c.found["uv"] = u
        c.say(f"  uv：{u}")
        return
    try:
        run(c, [sys.executable, "-m", "uv", "--version"])
        c.found["uv"] = "python -m uv"
        return
    except Fail:
        pass
    run(c, [sys.executable, "-m", "pip", "install", "--user", "uv"])
    c.found["uv"] = "python -m uv"


def uv(c: Ctx) -> list[str]:
    if "uv" not in c.found:
        step_uv(c)
    return [c.found["uv"]] if c.found["uv"] != "python -m uv" else [sys.executable, "-m", "uv"]


def uv_env(c: Ctx) -> dict:
    """uv 的下载缓存默认放进安装目录（约 4 GB；和环境在同一块盘，装的时候直接硬链接，不占两份）；你自己设了 UV_CACHE_DIR 就用你的。"""
    return dict(os.environ, UV_CACHE_DIR=os.environ.get("UV_CACHE_DIR") or str(c.root / "cache" / "uv"), PYTHONIOENCODING="utf-8")


def cuda_version() -> float:
    try:
        out = subprocess.run(["nvidia-smi"], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"CUDA Version:\s*([\d.]+)", out)
        return float(m.group(1)) if m else 0.0
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return 0.0


def check_imports(c: Ctx, py: pathlib.Path, mods: list[str]) -> None:
    code = ("import importlib\nmiss = []\nfor m in %r:\n    try: importlib.import_module(m)\n    except Exception as e: miss.append(f'{m}: {e}')\n"
            "print('缺：' + '；'.join(miss) if miss else 'ok')") % mods
    out = run(c, [py, "-c", code], env=dict(os.environ, PYTHONIOENCODING="utf-8", TF_CPP_MIN_LOG_LEVEL="3")).strip().splitlines()
    if not out or out[-1] != "ok":
        raise Fail(f"{py} 里导入不了：{out[-1] if out else '（没输出）'}")


def step_envs(c: Ctx) -> None:
    for name, spec in M["envs"].items():
        py = c.py(name)
        if not py.exists():
            c.say(f"  建环境 {name}（Python {spec['python']}）")
            run(c, uv(c) + ["venv", "--python", spec["python"], c.root / "envs" / name], env=uv_env(c))
        req = HERE / spec["requirements"]
        if "torch" in spec:                                    # torch 单独从 PyTorch 的源装（显卡 / CPU 两种）
            cv = cuda_version()
            use_cuda = c.gpu == "cuda" or (c.gpu == "auto" and cv >= spec["min_cuda"])
            if c.gpu == "auto" and 0 < cv < spec["min_cuda"]:
                c.say(f"  显卡驱动只支持 CUDA {cv}（要 ≥ {spec['min_cuda']}）→ 分离先用 CPU；升级 NVIDIA 驱动后加 --gpu cuda 重装这个环境")
            idx = spec["cuda_index"] if use_cuda else spec["cpu_index"]
            c.say(f"  分离用{'显卡（CUDA）' if use_cuda else ' CPU'}")
            run(c, uv(c) + ["pip", "install", "--python", py, *spec["torch"], "--index-url", idx], env=uv_env(c))
            lines = [l for l in req.read_text(encoding="utf-8").splitlines() if not re.match(r"^(torch|torchvision)==", l)]
            tmp = pathlib.Path(tempfile.mkdtemp()) / req.name
            tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
            req = tmp
        run(c, uv(c) + ["pip", "install", "--python", py, "-r", req], env=uv_env(c))
        for extra in spec.get("extra", []):
            run(c, uv(c) + ["pip", "install", "--python", py, "-r", HERE / extra], env=uv_env(c))
        check_imports(c, py, spec["check"])
        c.say(f"  ✓ 环境 {name}：{py}")


def step_vocal2midi(c: Ctx) -> None:
    want = M["vocal2midi"]["commit"]
    if not (c.v2m / ".git").exists():
        if c.v2m.exists() and any(c.v2m.iterdir()):
            raise Fail(f"{c.v2m} 已经有东西、又不是 git 仓库 —— 不碰；挪走它再跑")
        if not shutil.which("git"):
            raise Fail("要 git 才能下 Vocal2Midi：https://git-scm.com")
        run(c, ["git", "clone", "--quiet", M["vocal2midi"]["repo"], c.v2m])
    head = run(c, ["git", "-C", c.v2m, "rev-parse", "HEAD"]).strip()
    if head != want:
        dirty = run(c, ["git", "-C", c.v2m, "status", "--porcelain", "--untracked-files=no"]).strip()
        if dirty:
            raise Fail(f"{c.v2m} 里有改动、又不是要的版本 {want[:7]} —— 不碰")
        run(c, ["git", "-C", c.v2m, "-c", "advice.detachedHead=false", "checkout", "--quiet", want])
    c.say(f"  ✓ Vocal2Midi {want[:7]}：{c.v2m}")


def do_downloads(c: Ctx, ids: list[str]) -> None:
    cache = c.root / "downloads"
    for d in M["downloads"]:
        if d["id"] not in ids:
            continue
        if "file" in d:
            r = download(c, d["url"], c.fill(d["file"]), d["size"], d["sha256"])
            c.say(f"  ✓ {d['what']}：{r}")
            continue
        if c.fill(d["done"]).exists():
            c.say(f"  ✓ {d['what']}：已经有了")
            continue
        z = cache / pathlib.PurePosixPath(d["url"]).name
        r = download(c, d["url"], z, d["size"], d["sha256"])
        n = unzip(z, c.fill(d.get("unzip") or d["unzip_dlls"]), only_dlls="unzip_dlls" in d)
        if not c.fill(d["done"]).exists():
            raise Fail(f"{d['what']}：解压完还是没有 {d['done']}")
        c.say(f"  ✓ {d['what']}：{r}，解出 {n} 个文件")


def step_models(c: Ctx) -> None:
    if not c.v2m.exists():
        step_vocal2midi(c)
    do_downloads(c, ["game", "hubertfa", "qwen-asr-backend", "qwen-asr-frontend", "qwen-asr-llm", "qwen-asr-readme", "llama-dll"])


def step_separation_models(c: Ctx) -> None:
    md = c.root / "models" / "separation"
    names = M["separation_models"]
    if all((md / n).exists() for n in names):
        c.say("  ✓ 分离模型：已经有了")
        return
    md.mkdir(parents=True, exist_ok=True)
    out = pathlib.Path(tempfile.mkdtemp())
    code = ("from audio_separator.separator import Separator\n"
            f"s = Separator(model_file_dir=r'{md}', output_dir=r'{out}')\n"
            f"for m in {names!r}:\n    s.load_model(model_filename=m)\nprint('ok')")
    run(c, [c.py("separator"), "-c", code], env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    missing = [n for n in names if not (md / n).exists()]
    if missing:
        raise Fail(f"分离模型没下全：{missing}")
    c.say(f"  ✓ 分离模型：{md}")


def node_ok(exe: str | None) -> bool:
    if not exe:
        return False
    try:
        v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
        return int(v.lstrip("v").split(".")[0]) >= 22
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def step_ffmpeg(c: Ctx) -> None:
    sysff = shutil.which("ffmpeg")
    if sysff:
        c.found["ffmpeg"] = sysff
        c.say(f"  ✓ ffmpeg：用本机已有的 {sysff}")
        return
    do_downloads(c, ["ffmpeg"])
    c.found["ffmpeg"] = str(c.fill(next(d["done"] for d in M["downloads"] if d["id"] == "ffmpeg")))


def step_node(c: Ctx) -> None:
    sysnode = shutil.which("node")
    if node_ok(sysnode):
        c.found["node"] = sysnode
        c.say(f"  ✓ Node：用本机已有的 {sysnode}")
        return
    do_downloads(c, ["node"])
    c.found["node"] = str(c.fill(next(d["done"] for d in M["downloads"] if d["id"] == "node")))


def step_npm(c: Ctx) -> None:
    nm = REPO / "mv" / "node_modules"
    if (nm / "playwright-core").exists() and (nm / "vite").exists():
        c.say("  ✓ PV 的 Node 依赖：已经有了")
        return
    if "node" not in c.found:
        step_node(c)
    node_dir = pathlib.Path(c.found["node"]).parent
    npm = node_dir / ("npm.cmd" if WIN else "npm")
    if not npm.exists():
        npm = pathlib.Path(shutil.which("npm") or shutil.which("npm.cmd") or "npm")
    env = dict(os.environ, PATH=str(node_dir) + os.pathsep + os.environ.get("PATH", ""))
    run(c, [npm, "ci", "--no-audit", "--no-fund"], cwd=REPO / "mv", env=env)
    c.say(f"  ✓ PV 的 Node 依赖：{nm}")


def step_fonts(c: Ctx) -> None:
    do_downloads(c, ["font-kuaile", "font-mashanzheng"])


def step_anime_seg(c: Ctx) -> None:
    do_downloads(c, ["anime-seg"])


def step_config(c: Ctx) -> None:
    old = json.loads(c.config.read_text(encoding="utf-8")) if c.config.exists() else {}
    if c.config.exists():
        bak = c.config.with_name(f"{c.config.stem}.bak-{dt.datetime.now():%m%d-%H%M%S}.json")
        shutil.copy2(c.config, bak)
        c.say(f"  原来的配置备份成 {bak}")
    scripts = lambda env: c.py(env).parent                                   # noqa: E731
    site = c.root / "envs" / "vocal2midi" / ("Lib/site-packages" if WIN else "lib")
    if not WIN:
        site = next(iter(sorted(site.glob("python3*/site-packages"))), site)
    if "ffmpeg" not in c.found:
        step_ffmpeg(c)
    if "node" not in c.found:
        step_node(c)
    new = {
        "_说明": f"setup/install.py 在 {dt.datetime.now():%Y-%m-%d %H:%M} 写的；改路径直接改这里",
        "python": str(c.py("tools")), "separator_python": str(c.py("separator")), "vocal2midi_python": str(c.py("vocal2midi")),
        "vocal2midi_dir": str(c.v2m), "pi_audio_python": str(c.py("basic-pitch")),
        "separation_models_dir": str(c.root / "models" / "separation"),
        "yt_dlp": str(scripts("tools") / ("yt-dlp.exe" if WIN else "yt-dlp")),
        "ffmpeg": c.found["ffmpeg"], "node": c.found["node"],
        "fonts_dir": str(c.root / "fonts"), "anime_seg_model": str(c.root / "models" / "anime-seg" / "isnetis.onnx"),
        "ja_g2p_site": str(site),
    }
    cfg = {**old, **{k: v.replace("\\", "/") if isinstance(v, str) else v for k, v in new.items()}}
    cfg.setdefault("default_voice", "星尘")
    cfg.setdefault("voices", {})
    cfg.setdefault("separation_threads", 8)
    cfg.setdefault("basic_pitch_threads", 4)
    cfg.setdefault("sv_export_dirs", [])
    if c.signature:
        cfg["signature"] = c.signature
    cfg.setdefault("signature", "你的署名")
    c.config.parent.mkdir(parents=True, exist_ok=True)
    c.config.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    c.say(f"  ✓ 本机配置：{c.config}")


def step_doctor(c: Ctx) -> None:
    env = dict(os.environ, SV_AGENT_CONFIG=str(c.config), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, str(REPO / "worker" / "doctor.py")], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stdout[-4000:])


RUN = {"uv": step_uv, "envs": step_envs, "vocal2midi": step_vocal2midi, "models": step_models, "separation-models": step_separation_models,
       "ffmpeg": step_ffmpeg, "node": step_node, "npm": step_npm, "fonts": step_fonts, "anime-seg": step_anime_seg,
       "config": step_config, "doctor": step_doctor}


def plan(c: Ctx) -> None:
    print(f"装到：{c.root}\n本机配置：{c.config}\n")
    print("Python 环境（uv 建；包的版本照 setup/requirements-*.txt）：")
    for name, spec in M["envs"].items():
        print(f"  {name:12s} Python {spec['python']}  {spec['requirements']}" + ("（torch：有支持 CUDA 13 的 NVIDIA 显卡用显卡版约 3 GB，不然 CPU 版）" if "torch" in spec else ""))
    print(f"\nVocal2Midi：{M['vocal2midi']['repo']} @ {M['vocal2midi']['commit'][:7]}（git clone）")
    print("\n下载（都核对官方校验码）：")
    for d in M["downloads"]:
        print(f"  {d['what']}：{d['size'] / 1e6:,.0f} MB  {d['url']}")
    print(f"  分离模型（audio-separator 第一次加载时下）：{'、'.join(M['separation_models'])}，约 1.7 GB")
    free = shutil.disk_usage(c.root if c.root.exists() else c.root.anchor).free / 1e9
    print(f"\n一共大约 11 GB；{c.root.anchor} 盘现在空着 {free:,.0f} GB。CUDA：{cuda_version() or '没有 NVIDIA 显卡 / 驱动'}")


def main() -> int:
    ap = argparse.ArgumentParser(description="一键安装 SV-Agent 插件要的环境和模型")
    ap.add_argument("--root", default=str(pathlib.Path.home() / ".sv-agent"))
    ap.add_argument("--config", help="本机配置写到哪（默认 ~/.sv-agent/config.json）")
    ap.add_argument("--gpu", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--signature", help="片尾、投稿简介里的「调教」署名")
    ap.add_argument("--only", help="只做这几步（逗号分开）")
    ap.add_argument("--skip", help="跳过这几步（逗号分开）")
    ap.add_argument("--plan", action="store_true", help="只看计划，不下载")
    ap.add_argument("--yes", action="store_true", help="照计划装（不加就只打印计划）")
    a = ap.parse_args()
    c = Ctx(a)
    if not WIN:
        print("注意：只在 Windows 上测过（Vocal2Midi 的 DirectML 只有 Windows 有）；别的系统可能装不上或很慢")
    if a.plan or not a.yes:
        plan(c)
        print("\n照这个装：加 --yes 再跑一次")
        return 0
    low_priority()
    steps = [s.strip() for s in a.only.split(",")] if a.only else list(STEPS)
    skip = {s.strip() for s in (a.skip or "").split(",") if s.strip()}
    bad = [s for s in steps + list(skip) if s not in STEPS]
    if bad:
        raise SystemExit(f"不认识的步：{bad}（可以用：{STEPS}）")
    c.say(f"== 开始安装 → {c.root}（步：{'、'.join(s for s in steps if s not in skip)}）")
    t0 = time.time()
    for s in steps:
        if s in skip:
            continue
        c.say(f"\n[{s}]")
        try:
            RUN[s](c)
        except Fail as e:
            c.say(f"✗ {s} 没装好：{e}\n  修好以后再跑同一条命令，做完的步会跳过")
            return 1
    c.say(f"\n== 装完了，用了 {(time.time() - t0) / 60:.0f} 分钟。还差一步要你自己来：声库模板 ——\n"
          f"   在 SV 里用你的声库建一条轨、存一个 .svp，再跑：python \"{REPO / 'worker' / 'run.py'}\" voice_template --name 星尘 --from <那个.svp> --write-config")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
