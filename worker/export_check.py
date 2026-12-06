# -*- coding: utf-8 -*-
r"""创作者导出以后查削顶；削顶了就估该降几 dB，出下一版「所有轨一起降 N dB」（12-06 创作者「都选上」）。

以前每首手动做（《花骨朵》《正传颂的未来》《欲泪海》《五重空洞》《白夜梦》《PAON》…… 9 首里 8 次）：
  1. 找他导出的混音（SV 默认导到工程里写的 renderConfig 位置，也常在 cover_config.json 的 sv_export_dirs 里）
  2. 数 |x| ≥ 0.999 的采样；没削顶 → 直接说能用
  3. 削顶了：伴奏轨（工程里没静音的音频轨 × 各自增益）单独的峰值 + 人声（混音 − 伴奏，削顶附近 10 ms 不算、50 ms 里取最大）
     相加 = 保守的真峰值（不管相位，一定 ≥ 实际）→ 降到 0.97 以下要几 dB（取整、最少 3 dB）
     《PAON》：保守估 1.70 → 降 5 dB → 重导峰值 0.90；《白夜梦》估 1.2–1.4 → 降 6 dB
  4. --apply：他原地改过的工程另存一份「_你改的（MM-DD_HH.MM存）.svp」（照文件修改时间）；开下一版 rNN，
     所有轨增益一起 −N dB（相对音量不变），音、歌词、声库、参数一个都不动（自检：抹掉增益以后两份一模一样）；写说明、交付（封版）

    python export_check.py <项目文件夹> [--svp 工程.svp] [--mix 导出的.wav] [--db N] [--apply]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
CFG = json.loads((HERE / "cover_config.json").read_text(encoding="utf-8"))
CLIP, TARGET, MIN_DB = 0.999, 0.97, 3
ROUND = re.compile(r"^r(\d{2,})$")


def load_svp(p: pathlib.Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8").rstrip("\x00"))


def rounds(proj: pathlib.Path) -> list[pathlib.Path]:
    return sorted((d for d in proj.iterdir() if d.is_dir() and ROUND.match(d.name)), key=lambda d: int(d.name[1:]))


def is_copy(p: pathlib.Path) -> bool:
    return "你改的" in p.stem or "吸格线前" in p.stem or "定稿" in p.stem


def latest_svp(proj: pathlib.Path) -> pathlib.Path:
    """最新那版里的工程（不算「你改的」副本）。"""
    for d in reversed(rounds(proj)):
        c = sorted((p for p in d.glob("*.svp") if not is_copy(p)), key=lambda p: p.stat().st_mtime)
        if c:
            return c[-1]
    raise SystemExit(f"{proj} 里没有 rNN\\*.svp")


def find_mix(svp_path: pathlib.Path, svp: dict) -> pathlib.Path | None:
    """SV 导出的混音：<工程名>_MixDown.wav，在 renderConfig 的位置或 sv_export_dirs 里；取最新的。"""
    rc = svp.get("renderConfig", {})
    dirs = [pathlib.Path(rc["destination"])] if rc.get("destination") else []
    dirs += [pathlib.Path(d) for d in CFG.get("sv_export_dirs", [])]
    names = {f"{svp_path.stem}_MixDown.wav", f"{rc.get('filename', svp_path.stem)}_MixDown.wav"}
    hits = [d / n for d in dirs for n in names if (d / n).exists()]
    return max(hits, key=lambda p: p.stat().st_mtime) if hits else None


def backing_of(svp: dict, n: int, sr: int) -> np.ndarray:
    """工程里没静音的音频轨 × 各自增益，加起来（立体声）。"""
    out = np.zeros((n, 2))
    for t in svp["tracks"]:
        a = (t.get("mainRef") or {}).get("audio") or {}
        f = a.get("filename")
        if not f or t["mixer"].get("mute") or not pathlib.Path(f).exists():
            continue
        x, sr2 = sf.read(f, always_2d=True)
        if sr2 != sr:
            raise SystemExit(f"伴奏 {f} 是 {sr2} Hz、导出是 {sr} Hz：这个脚本不重采样")
        x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)
        m = min(n, len(x))
        out[:m] += x[:m] * 10 ** (t["mixer"].get("gainDecibel", 0.0) / 20)
    return out


def estimate(mix: np.ndarray, sr: int, svp: dict) -> dict:
    from scipy.ndimage import maximum_filter1d
    a = np.abs(mix)
    clip = a >= CLIP
    info = {"峰值": round(float(a.max()), 3), "削顶的采样": int(clip.sum())}
    if not clip.any():
        return info
    b = backing_of(svp, len(mix), sr)
    v = mix - b
    near = np.convolve(clip.any(1), np.ones(int(0.01 * sr)), "same") > 0
    va = np.abs(v) * (~near)[:, None]
    vm = maximum_filter1d(va, int(0.05 * sr), axis=0)
    est = float((np.abs(b) + vm).max())
    t = np.where(clip.any(1))[0] / sr
    info.update({"伴奏单独的峰值": round(float(np.abs(b).max()), 3), "保守估的真峰值": round(est, 3),
                 "削顶在": f"{t.min():.1f}–{t.max():.1f} 秒（{len(np.unique(t.astype(int)))} 个整秒里有）",
                 "建议降": max(MIN_DB, math.ceil(20 * math.log10(est / TARGET)))})
    return info


def edited_since_seal(proj: pathlib.Path, svp_path: pathlib.Path) -> bool:
    """交付时记的指纹和现在不一样 = 他改过（清单在快照库里）；没清单 / 没记这个文件 → 当改过。"""
    import hashlib
    store = CFG.get("artifact_store")
    man = pathlib.Path(store) / proj.name / "artifacts.json" if store else None
    if not man or not man.exists():
        return True
    rel = svp_path.relative_to(proj).as_posix()
    for v in json.loads(man.read_text(encoding="utf-8")).get("versions", []):
        f = (v.get("files") or {}).get(rel)
        if f:
            return hashlib.sha256(svp_path.read_bytes()).hexdigest() != f["sha256"]
    return True


def mmss(p: pathlib.Path) -> str:
    return dt.datetime.fromtimestamp(p.stat().st_mtime).strftime("%m-%d_%H.%M")


def apply(proj: pathlib.Path, svp_path: pathlib.Path, db: float, info: dict, mix: pathlib.Path, do_seal: bool = True) -> pathlib.Path:
    raw = svp_path.read_text(encoding="utf-8")
    src = svp_path
    if edited_since_seal(proj, svp_path):                    # 他原地改过的那份另存一个副本（之后的版本都照这份）
        copy = svp_path.with_name(f"{svp_path.stem}_你改的（{mmss(svp_path)}存）.svp")
        if not copy.exists():
            shutil.copy2(svp_path, copy)
            print(f"他改的这份另存：{copy}")
        src = copy
    last = rounds(proj)[-1]
    nxt = f"r{int(last.name[1:]) + 1:02d}"
    out_dir = proj / nxt
    out_dir.mkdir()
    stem = re.sub(r"_r\d{2,}$", f"_{nxt}", svp_path.stem)
    out = out_dir / f"{stem if stem != svp_path.stem else svp_path.stem + '_' + nxt}.svp"
    s = json.loads(raw.rstrip("\x00"))
    lines = []
    for t in s["tracks"]:
        g0 = t["mixer"].get("gainDecibel", 0.0)
        t["mixer"]["gainDecibel"] = round(g0 - db, 3)
        lines.append(f"{t['name']}：{g0:+.1f} → {t['mixer']['gainDecibel']:+.1f} dB{'（静音）' if t['mixer'].get('mute') else ''}")
    s.setdefault("renderConfig", {}).update(destination=str(out_dir / "render").replace("\\", "/"), filename=out.stem, numChannels=2)
    out.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    a, b = json.loads(raw.rstrip("\x00")), load_svp(out)            # 自检：抹掉增益和导出设置，两份一模一样
    for x in (a, b):
        x.pop("renderConfig", None)
        for t in x["tracks"]:
            t["mixer"]["gainDecibel"] = 0
    if a != b:
        raise SystemExit("自检不过：除了增益还有别的不一样")
    (out_dir / "说明.md").write_text(
        f"# 《{proj.name}》{nxt}\n\n"
        f"- 照你改完的 {svp_path.parent.name}（副本 `{src.relative_to(proj)}`），**所有轨一起 −{db:g} dB**，相对音量不变；"
        f"音、歌词、声库、参数一个都没动（自检通过）\n"
        f"- 原因：导出 `{mix}` 削顶 {info['削顶的采样']} 个采样（{info['削顶在']}）；伴奏单独的峰值 {info['伴奏单独的峰值']}，"
        f"伴奏 + 人声保守估 {info['保守估的真峰值']}\n"
        f"- 增益：\n" + "".join(f"  - {x}\n" for x in lines) +
        f"- 工程：`{out.name}`（导出位置默认 `{nxt}\\render`）\n- 做 PV 时响度再拉回来（限幅器），成品不会变小声\n"
        f"- 怎么出的：`python worker/export_check.py <项目> --apply`\n", encoding="utf-8")
    if do_seal:
        seal(proj, nxt, f"照创作者改的 {svp_path.parent.name}、所有轨 −{db:g} dB 防削顶")
    return out


def seal(proj: pathlib.Path, rid: str, note: str) -> None:
    store = CFG.get("artifact_store")
    if not store:
        print("（cover_config.json 没写 artifact_store：这一版没封版）")
        return
    cli = HERE.parent / "dsh" / "plugins" / "sv-artifact" / "cli.mjs"
    r = subprocess.run(["node", str(cli), "seal", str(proj), rid, note, "--store", store], capture_output=True, text=True, encoding="utf-8")
    print("封版：", (r.stdout or r.stderr).strip())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--svp")
    ap.add_argument("--mix")
    ap.add_argument("--db", type=float, help="降几 dB（不给就用估的）")
    ap.add_argument("--apply", action="store_true", help="削顶了就开下一版、所有轨一起降")
    ap.add_argument("--no-seal", action="store_true", help="不封版（测试用）")
    a = ap.parse_args()
    proj = pathlib.Path(a.project)
    svp_path = pathlib.Path(a.svp) if a.svp else latest_svp(proj)
    svp = load_svp(svp_path)
    mix = pathlib.Path(a.mix) if a.mix else find_mix(svp_path, svp)
    if mix is None:
        raise SystemExit(f"找不到 {svp_path.stem}_MixDown.wav（看了 renderConfig 的位置和 sv_export_dirs）；用 --mix 指一下")
    if mix.stat().st_mtime < svp_path.stat().st_mtime - 300:
        print(f"注意：导出（{mmss(mix)}）比工程（{mmss(svp_path)}）早 —— 可能不是最后改的那份")
    x, sr = sf.read(str(mix), always_2d=True)
    info = estimate(x, sr, svp)
    print(f"工程：{svp_path}\n导出：{mix}（{len(x) / sr:.1f} 秒）")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    if not info["削顶的采样"]:
        print("没削顶，可以直接用来做 PV")
        return 0
    db = a.db if a.db is not None else info["建议降"]
    if not a.apply:
        print(f"削顶了：建议所有轨一起降 {db:g} dB（加 --apply 出下一版）")
        return 2
    out = apply(proj, svp_path, db, info, mix, not a.no_seal)
    print(f"出了：{out}\n请在 SV 里打开它重新导出")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
