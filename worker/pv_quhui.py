# -*- coding: utf-8 -*-
r"""曲绘 PV 一条命令（「花骨朵那种」，12-06 创作者「都选上」）：一张 16:9 曲绘 + 他导出的混音 → 投 B 站的小文件 + 两张封面 + 投稿信息草稿。

以前每首我手动一步步拼（《花骨朵》《白夜梦》《五重空洞》《在云端》《自噬怪物》《PAON》……），步骤和参数照那几首定死：
  1. 混音：默认用最新那版工程的导出（export_check 找的那份）；削顶了就停（先 export_check --apply、他重导）
  2. 字幕：主唱 + 念白 / 对唱的别的声部（名字里带 回声 / 和声 / 八度 / 叠唱 的轨不出；和主唱重叠的音不出）合成一条只给字幕用的工程
  3. mv/analysis/prepare_song.py 算逐字时间；**对上的字 ≤ 30% 的行不出字幕**（《PAON》最后一句他删了、只对上 1/7），去掉以后重算一次
     （不然那行会抢走上一行最后一个字的音）；lyrics_自动.json 留着第一次的
  4. 曲绘拷进 MV\曲绘\ → prepare_art.py 抠图；mv.json 照《花骨朵》：整张缩 0.8 贴上边、底下模糊暗底放楷体字幕（区域 [836,587.8,0.8,right]）、
     开头 / 正文 / 结尾三段不切图、最后一句唱完出署名「原唱 X · 演唱 Y · 调教 小鳄鱼aligator」
  5. 先出静帧（开头、第一句、中间、最后一句、署名）给你看，--stage stills 到这里停
  6. 渲染（quhui 场景，直接出小文件：crf 20、-tune animation —— 曲绘 PV 画面几乎不动；默认的 -tune grain 会大 5 倍，《自噬怪物》1.17 GB 传太慢以后定的）
  7. 响度：拉到约 −10.5 LUFS（+N dB 再过限幅器，上限 0.85、latency=1 补延迟），核对长度一样、没偏移
  8. 合声音（视频不重编码）→ 发布\<歌名>_PV_<声库>翻唱_vNN_小文件.mp4；封面 16:9（1920×1080）、4:3（1440×1080 模糊底）；发布信息.md 草稿

    python pv_quhui.py <项目文件夹> --art <16:9 曲绘.png> --orig 洛天依 [--voice 星尘] [--mix 导出.wav] [--svp 工程.svp]
                       [--credit "原曲 词曲编调：JUSF周存　绘·PV：乜"] [--stage stills|all]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import sv_config  # noqa: E402
CFG = sv_config.load()
import export_check as EC  # noqa: E402
import side_track as ST    # noqa: E402

SKIP_TRACK = re.compile(r"回声|和声|八度|叠唱|参考|原曲")
LINE_MIN = 0.3            # 对上的字不到这么多的行不出字幕
TARGET_LUFS, LIMIT = -10.5, 0.85
SIGN = CFG.get("signature") or "（本机配置里写 signature）"


def low_priority() -> None:
    """低于正常（在创作者的电脑上跑重活的规矩）；之后起的子进程（node、ffmpeg）跟着低。"""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE      # 不设 restype，64 位上伪句柄会被截断、静默失败
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x00004000)


def run(cmd: list, cwd=None, env=None) -> str:
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"失败：{' '.join(map(str, cmd[:3]))}…\n{(r.stdout + r.stderr)[-1500:]}")
    return r.stdout + r.stderr


def subtitle_svp(svp_path: pathlib.Path, out: pathlib.Path) -> list[str]:
    """主唱 + 别的出字幕的声部（不和主唱重叠的音）合成一条轨，写成只给字幕用的 .svp（不进 SV、不是交付）。"""
    s = EC.load_svp(svp_path)
    main = ST.main_track(s, None)
    A = [dict(n, onset=n["onset"] + o) for n, _, o in ST.flat_notes(s, main)]
    used = [f"{main['name']}（{len(A)}）"]
    for t in s["tracks"]:
        if t is main or t["mixer"].get("mute") or SKIP_TRACK.search(t["name"]):
            continue
        ns = [dict(n, onset=n["onset"] + o) for n, _, o in ST.flat_notes(s, t)]
        if not ns:
            continue
        spans = [(n["onset"], n["onset"] + n["duration"]) for n in A]
        keep = [n for n in ns if not any(a < n["onset"] + n["duration"] and n["onset"] < b for a, b in spans)]
        if sum(1 for n in keep if n["lyrics"] not in ("-", "")) < 3:   # 和主唱几乎全重叠 = 叠唱 / 和声
            continue
        A += keep
        used.append(f"{t['name']}（{len(keep)} / {len(ns)}）")
    main["mainGroup"]["notes"] = sorted(A, key=lambda n: n["onset"])
    main["groups"] = []
    s["tracks"] = [x for x in s["tracks"] if x is main or not ST.flat_notes(s, x)]
    out.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    return used


def lufs(ff: str, wav: pathlib.Path) -> tuple[float, float]:
    o = run([ff, "-hide_banner", "-i", wav, "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = o[o.rfind("Summary"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    p = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    return i, p


def covers(art: pathlib.Path, pub: pathlib.Path, name: str) -> list[pathlib.Path]:
    from PIL import Image, ImageEnhance, ImageFilter
    im = Image.open(art).convert("RGB")
    a = pub / f"{name}_封面_16比9.jpg"
    im.resize((1920, 1080), Image.LANCZOS).save(a, quality=93)
    W, H = 1440, 1080
    bg = im.resize((int(im.width * H / im.height), H), Image.LANCZOS)
    left = (bg.width - W) // 2
    bg = ImageEnhance.Brightness(bg.crop((left, 0, left + W, H)).filter(ImageFilter.GaussianBlur(40))).enhance(0.7)
    fg = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
    bg.paste(fg, (0, (H - fg.height) // 2))
    b = pub / f"{name}_封面_4比3.jpg"
    bg.save(b, quality=93)
    return [b, a]


def mv_json(lines: list[dict], orig: str, voice: str, art_name: str) -> dict:
    last = lines[-1]["end"]
    return {
        "说明": f"曲绘 PV 配置（pv_quhui.py 照《花骨朵》生成，{dt.date.today():%m-%d}）。q01 = {art_name}；整张缩到 0.8 倍贴上边，底下模糊暗底放楷体字幕；"
                "开头 / 正文 / 结尾三段、不切图；最后一句唱完出署名",
        "分段": [{"slot": "intro", "kind": "intro", "from": 0, "art": 0, "tin": "cut"},
                 {"slot": "v1a", "kind": "verse", "from": "line:1", "art": 0, "tin": "cut"},
                 {"slot": "outro", "kind": "outro", "from": round(last + 0.35, 2), "art": 0, "tin": "cut"}],
        "视差": {"q01": 0}, "区域": {"q01": {"全": [836, 587.8, 0.8, "right"]}},
        "镜头": {k: [["start", "全"]] for k in ("intro", "v1a", "outro")},
        "credits": [], "尾声金字": False, "金缮": False,
        "片尾署名": {"text": f"原唱 {orig}　·　演唱 {voice}　·　调教 {SIGN}", "x": 960, "y": 975, "size": 34, "halo": 0.9},
        "字幕样式": "A", "字幕字体": "kai", "字幕暗边": 0.85,
    }


def publish_md(proj: pathlib.Path, name: str, voice: str, orig: str, credit: str, video: pathlib.Path, cov: list, info: dict, src: str) -> str:
    title = f"【{voice}】{name}（Cover {orig}）"
    tags = [voice, orig, "Synthesizer V", name, "翻唱", "虚拟歌手"]
    return "\n".join([
        f"# 《{name}》投稿 B 站：稿件信息（pv_quhui.py {dt.datetime.now():%m-%d %H:%M} 出的草稿）", "",
        f"- 视频（**投这个**）：`{video}`",
        f"  - 画面：曲绘 `{info['曲绘']}`，全曲只用这一张；整张缩到 0.8 倍贴上边，底下一条模糊暗底放楷体逐字字幕；最后一句唱完出署名",
        f"  - 字幕：{'；'.join(info['字幕轨'])}；不出字幕的行：{info['不出的行'] or '没有'}",
        f"  - 音频：`{info['混音']}`（峰值 {info['峰值']}、没削顶）；+{info['加']:.1f} dB 再过限幅器（上限 {LIMIT}、补了延迟、不偏移）"
        f"→ {info['响度前']:.1f} → {info['响度后']:.1f} LUFS，峰值 {info['峰值后']:.1f} dB",
        "- 封面（**投稿前先传**）：", f"  - 首页推荐 4:3：`{cov[0]}`", f"  - 个人空间 16:9：`{cov[1]}`",
        f"- 标题：{title}", "- 分区：音乐", f"- 标签：{'、'.join(tags)}（页面自动带的不够位置就删；标签框不收中英混写的）", "- 简介：", "",
        "```", f"原曲：《{name}》（演唱：{orig}）", *([credit] if credit else ["（原曲作词作曲：投稿前从原视频简介 / 萌娘百科补上）"]),
        f"演唱：{voice}（Synthesizer V）", f"扒谱·调校·混音：{SIGN}", "伴奏：从原曲分离", f"曲绘：照原曲视频封面用 AI 生成（{voice}）", "```", "",
        "- 创作声明：含AI生成内容（人声是 SynthV 合成的；曲绘是 AI 生成的）",
        "- 「内容为自制：未经作者允许，禁止转载」：你定", "- 什么时候发：立即投稿（你自己点）", "",
        f"来源：{src or '（见 sv-project.json）'}。伴奏是从原作音频分离的、曲绘照原作封面二创：授权由你确认。",
        "传视频时别切走 / 关掉投稿页，传完再填表；投好后在同一页查稿件（member.bilibili.com/x/web/archives）记下 BV。", ""])


def main() -> int:
    ap = argparse.ArgumentParser(description="曲绘 PV 一条命令")
    ap.add_argument("project")
    ap.add_argument("--art", required=True, help="16:9 曲绘（GPT 照原封面画的那张）")
    ap.add_argument("--orig", required=True, help="原唱（署名、标题用）")
    ap.add_argument("--voice", default=CFG.get("default_voice", "星尘"), help="演唱的声库（可以写「星尘×海伊」）")
    ap.add_argument("--svp")
    ap.add_argument("--mix")
    ap.add_argument("--credit", default="", help="简介里原曲署名那一行")
    ap.add_argument("--stage", default="all", choices=["stills", "all"])
    a = ap.parse_args()
    low_priority()
    proj = pathlib.Path(a.project).resolve()
    name = proj.name
    svp_path = pathlib.Path(a.svp) if a.svp else EC.latest_svp(proj)
    mix = pathlib.Path(a.mix) if a.mix else EC.find_mix(svp_path, EC.load_svp(svp_path))
    if mix is None:
        raise SystemExit(f"找不到 {svp_path.stem}_MixDown.wav；用 --mix 指一下")
    x, sr = sf.read(str(mix), always_2d=True)
    peak, nclip = float(np.abs(x).max()), int((np.abs(x) >= EC.CLIP).sum())
    if nclip:
        raise SystemExit(f"{mix} 削顶 {nclip} 个采样：先 python export_check.py \"{proj}\" --apply、在 SV 里重导，再来做 PV")
    mvd, pub = proj / "MV", proj / "发布"
    for d in (mvd, mvd / "曲绘", mvd / "out", pub):
        d.mkdir(parents=True, exist_ok=True)
    rnd = svp_path.parent.name
    mix_copy = mvd / f"成品混音_{rnd}（{EC.mmss(mix)}导）.wav"
    if not mix_copy.exists():
        shutil.copy2(mix, mix_copy)
    print(f"工程：{svp_path}\n混音：{mix}（峰值 {peak:.2f}，没削顶）")

    # 2–3 字幕
    sub = mvd / "字幕用.svp"
    used = subtitle_svp(svp_path, sub)
    print("字幕轨：" + "；".join(used))
    prep = [CFG["python"], REPO / "mv" / "analysis" / "prepare_song.py", "--project", proj, "--svp", sub, "--mix", mix_copy]
    run(prep)
    T = json.loads((mvd / "逐字时间.json").read_text(encoding="utf-8"))
    weak = [r for r in T["行"] if r["总"] and r["对上"] / r["总"] <= LINE_MIN]
    dropped = [f"第 {r['行']} 行「{r['文字']}」（对上 {r['对上']}/{r['总']}）" for r in weak]
    shutil.copy2(mvd / "lyrics.json", mvd / "lyrics_自动.json")
    if weak:
        src_l = (proj / "素材" / "歌词_要唱的字.txt").read_text(encoding="utf-8").splitlines()
        drop_text = {r["文字"] for r in weak}
        kept = [l for l in src_l if l.strip() and re.sub(r"\s", "", l) not in {re.sub(r"\s", "", d) for d in drop_text}]
        lt = mvd / "歌词_出字幕的行.txt"
        lt.write_text("\n".join(kept) + "\n", encoding="utf-8")
        run(prep + ["--lyrics", lt])
        T = json.loads((mvd / "逐字时间.json").read_text(encoding="utf-8"))
        print("不出字幕的行：" + "；".join(dropped))
    lines = json.loads((mvd / "lyrics.json").read_text(encoding="utf-8"))["lines"]
    short = [f"第 {r['行']} 行 {r['对上']}/{r['总']}" for r in T["行"] if r["对上"] < r["总"]]
    print(f"字幕 {len(lines)} 行（{lines[0]['start']:.2f}–{lines[-1]['end']:.2f} 秒）" + (f"；有字没对上的行：{'、'.join(short)}" if short else ""))

    # 4 曲绘 + mv.json
    for old in (mvd / "曲绘").glob("*.png"):
        if old.name != f"{name}_曲绘_16比9.png":
            (mvd / "曲绘" / "_不进PV").mkdir(exist_ok=True)
            shutil.move(str(old), mvd / "曲绘" / "_不进PV" / old.name)
    art = mvd / "曲绘" / f"{name}_曲绘_16比9.png"
    shutil.copy2(a.art, art)
    print("曲绘：" + run([CFG["python"], REPO / "mv" / "analysis" / "prepare_art.py", "--project", proj, "--src", mvd / "曲绘"]).strip().splitlines()[0])
    (mvd / "mv.json").write_text(json.dumps(mv_json(lines, a.orig, a.voice, pathlib.Path(a.art).name), ensure_ascii=False, indent=1), encoding="utf-8")

    # 5 静帧
    env = dict(os.environ, VITE_MV_SCENE="quhui")
    mid = lines[len(lines) // 2]
    ts = [3.0, (lines[0]["start"] + lines[0]["end"]) / 2, (mid["start"] + mid["end"]) / 2, (lines[-1]["start"] + lines[-1]["end"]) / 2,
          min(lines[-1]["end"] + 4, len(x) / sr - 0.5)]
    node = CFG.get("node") or "node"                         # 安装程序装的便携版 Node 写在配置里
    run([node, "scripts/render.ts", "stills", "--song", mvd, "--t", ",".join(f"{t:.2f}" for t in ts)], cwd=REPO / "mv", env=env)
    stills = [mvd / "out" / "stills" / f"f_{t:07.2f}.png" for t in ts]
    print("静帧（先看字压不压人、念白 / 署名对不对）：\n" + "\n".join(f"  {p}" for p in stills))
    if a.stage == "stills":
        return 0

    # 6 渲染（直接出小文件）
    vno = 1
    while (pub / f"{name}_PV_{a.voice}翻唱_v{vno:02d}_小文件.mp4").exists():
        vno += 1
    silent = mvd / "out" / f"画面_v{vno:02d}_无声.mp4"
    print(f"渲染（{len(x) / sr:.0f} 秒的歌大约要 {len(x) / sr * 3.6 / 60:.0f} 分钟）…", flush=True)
    log = run([node, "scripts/render.ts", "video", "--song", mvd, "--noaudio", "--crf", "20", "--preset", "medium", "--tune", "animation", "--out", silent],
              cwd=REPO / "mv", env=env)
    (mvd / "out" / f"render_v{vno:02d}.log").write_text(log[-20000:], encoding="utf-8")

    # 7 响度
    ff = CFG["ffmpeg"]
    i0, _ = lufs(ff, mix_copy)
    gain = max(0.0, round(TARGET_LUFS - i0, 1))
    loud = mvd / "out" / f"混音_{rnd}_响度拉回.wav"
    run([ff, "-hide_banner", "-y", "-v", "error", "-i", mix_copy, "-af", f"volume={gain}dB,alimiter=limit={LIMIT}:level=disabled:latency=1",
         "-c:a", "pcm_s16le", loud])
    i1, p1 = lufs(ff, loud)
    y, _ = sf.read(str(loud), always_2d=True)
    if len(y) != len(x):
        raise SystemExit(f"响度拉回以后长度变了：{len(x)} → {len(y)}")
    a0, b0 = x[sr * 30:sr * 32, 0], y[sr * 30 - 2000:sr * 32 + 2000, 0]
    lag = int(np.correlate(b0, a0, "valid").argmax()) - 2000
    if lag:
        raise SystemExit(f"响度拉回以后偏了 {lag} 个采样")
    print(f"响度：{i0:.1f} → {i1:.1f} LUFS（+{gain} dB、限幅 {LIMIT}），峰值 {p1:.1f} dB，没偏移")

    # 8 合声音、封面、发布信息
    final = pub / f"{name}_PV_{a.voice}翻唱_v{vno:02d}_小文件.mp4"
    run([ff, "-hide_banner", "-y", "-v", "error", "-i", silent, "-i", loud, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "320k", "-ac", "2", "-shortest", "-movflags", "+faststart", final])
    run([ff, "-v", "error", "-i", final, "-f", "null", "-"])                       # 整片解码一遍，有错就停
    cov = covers(art, pub, name)
    src = json.loads((proj / "sv-project.json").read_text(encoding="utf-8")).get("source", "")
    info = {"曲绘": art, "字幕轨": used, "不出的行": "；".join(dropped), "混音": mix_copy, "峰值": f"{peak:.2f}", "加": gain,
            "响度前": i0, "响度后": i1, "峰值后": p1}
    md = pub / "发布信息.md"
    if md.exists():
        md = pub / f"发布信息_v{vno:02d}.md"
    md.write_text(publish_md(proj, name, a.voice, a.orig, a.credit, final, cov, info, src), encoding="utf-8")
    print(f"视频：{final}（{final.stat().st_size / 1e6:.1f} MB）\n封面：{cov[0]}\n      {cov[1]}\n投稿信息：{md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
