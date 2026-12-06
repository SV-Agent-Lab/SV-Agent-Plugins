# -*- coding: utf-8 -*-
r"""按小节画语谱图，对着原唱改「字长 / 吐字 / 节拍」（11-17《在云端提着花洒的女孩》，创作者说「这次特别完美、以后一直用」）。

一小节一张图：
    上：原唱主唱分轨的语谱图（对数频率 80–8000 Hz）+ pyin 音高线（青）+ 工程里的音（字 = 黄框、拖音 = 白框、静音的 = 灰框；
        框的高度 = 音高；不在十六分格上的字后面带 *）+ 小节 / 拍 / 十六分格线
    下：2.5–9 kHz（辅音）和 150–1500 Hz（元音）的能量曲线 + 每个音的起点（红虚线 = 字、灰虚线 = 拖音）
怎么看（照创作者改的定的）：
    - 字的起点放在**元音开始**的地方（SV 自己把辅音放在音符前面）；差不到半个十六分不用动
    - 字长看元音一直唱到哪；句尾原唱还在唱、工程里空着 → 拉长
    - 一个字拖很长、中间原唱又有一下咬字（辅音的竖条）→ 多半是另一个字或回声，别当拖音
    - 句尾很轻的重复（比主唱轻约 10 dB、音高照原句、看得到辅音）= 回声 → 写成字，放进单独的「回声」轨（比主唱小约 5 dB，创作者定的）
    - 重复的段（第二遍副歌）先和创作者改过的第一遍比，一样就不动
    - 自动起音检测别用（拿创作者改的当答案 0/11）

    G:/miniconda/python.exe spectro_bars.py <工程.svp> <起始小节> <结束小节> <输出目录> [--vocal <原唱主唱.wav>]
    （--vocal 默认：工程所在项目的 分离\主唱_缺的段用整条人声补.wav）
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

import librosa
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
sys.stdout.reconfigure(encoding="utf-8")
B = 705600000
S16 = B // 4


def load(svp: pathlib.Path):
    s = json.loads(svp.read_text(encoding="utf-8").rstrip("\x00"))
    tl = s["time"]["tempo"]

    def b2s(b):
        t = 0.0
        for i, x in enumerate(tl):
            nxt = tl[i + 1]["position"] if i + 1 < len(tl) else None
            if nxt is None or b < nxt:
                return t + (b - x["position"]) / B * 60 / x["bpm"]
            t += (nxt - x["position"]) / B * 60 / x["bpm"]
    lib = {g["uuid"]: g for g in s.get("library", [])}
    notes = []
    for t in s["tracks"]:
        ns = [dict(n) for n in t["mainGroup"]["notes"]]
        for r in t.get("groups", []):
            ns += [dict(n, onset=n["onset"] + r.get("blickOffset", 0), pitch=n["pitch"] + r.get("pitchOffset", 0)) for n in lib[r["groupID"]]["notes"]]
        for n in ns:
            n["_muted"] = bool(t["mixer"]["mute"] or n.get("attributes", {}).get("muted"))
        notes += ns
    return sorted(notes, key=lambda n: n["onset"]), b2s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("svp"); ap.add_argument("bar_from", type=int); ap.add_argument("bar_to", type=int); ap.add_argument("out")
    ap.add_argument("--vocal")
    ap.add_argument("--per", type=int, default=1, help="一张图几小节（快歌可以 2）")
    ap.add_argument("--ref", help="第二条参考人声（比如另一次演唱的主唱分轨）：音高线画成橙色")
    a = ap.parse_args()
    svp = pathlib.Path(a.svp)
    vocal = pathlib.Path(a.vocal) if a.vocal else next(p for p in svp.resolve().parents if (p / "分离").is_dir()) / "分离" / "主唱_缺的段用整条人声补.wav"
    os.makedirs(a.out, exist_ok=True)
    notes, b2s = load(svp)
    t_lo = max(0.0, b2s((a.bar_from - 1) * 16 * S16) - 0.3)
    t_hi = b2s(a.bar_to * 16 * S16) + 0.3
    sr, HOP = 22050, 128
    y, _ = librosa.load(vocal, sr=sr, mono=True, offset=t_lo, duration=t_hi - t_lo)
    D = librosa.amplitude_to_db(np.abs(librosa.stft(y, n_fft=2048, hop_length=HOP)), ref=np.max)
    f0, _, _ = librosa.pyin(y, fmin=110, fmax=1000, sr=sr, frame_length=2048, hop_length=HOP)
    TT = t_lo + np.arange(D.shape[1]) * HOP / sr
    FF = librosa.fft_frequencies(sr=sr, n_fft=2048)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    f0r = None
    if a.ref:
        yr, _ = librosa.load(a.ref, sr=sr, mono=True, offset=t_lo, duration=t_hi - t_lo)
        f0r, _, _ = librosa.pyin(yr, fmin=110, fmax=1000, sr=sr, frame_length=2048, hop_length=HOP)
        f0r = np.concatenate([f0r, np.full(max(0, len(TT) - len(f0r)), np.nan)])[:len(TT)]
    for bar in range(a.bar_from, a.bar_to + 1, a.per):
        bar2 = min(bar + a.per - 1, a.bar_to)
        lo, hi = b2s((bar - 1) * 16 * S16) - 0.15, b2s(bar2 * 16 * S16) + 0.15
        m = (TT >= lo) & (TT <= hi)
        if not m.any():
            continue
        fig, (ax, ax2) = plt.subplots(2, 1, figsize=(22, 10), dpi=80, sharex=True, gridspec_kw=dict(height_ratios=[4, 1]))
        ax.pcolormesh(TT[m], FF[1:], D[1:, m], shading="auto", cmap="magma", vmin=-70, vmax=0)
        ax.set_yscale("log"); ax.set_ylim(80, 8000); ax.set_xlim(lo, hi)
        ax.plot(TT[m], f0[m], color="cyan", lw=2)
        if f0r is not None:
            ax.plot(TT[m], f0r[m], color="orange", lw=1.2, ls="--")
        for k in range((bar - 1) * 16, bar2 * 16 + 1):
            x = b2s(k * S16)
            lw, col = (2.5, "white") if k % 16 == 0 else (1.2, "#bbbbbb") if k % 4 == 0 else (0.5, "#777777")
            ax.axvline(x, color=col, lw=lw, alpha=0.8)
            ax2.axvline(x, color="black" if k % 4 == 0 else "#888888", lw=1.5 if k % 4 == 0 else 0.6)
            if k % 16 == 0:
                ax.text(x + 0.01, 7000, f"{k // 16 + 1}", color="white", fontsize=16, weight="bold")
            elif k % 4 == 0:
                ax.text(x + 0.01, 6000, f".{k % 16 // 4 + 1}", color="#dddddd", fontsize=11)
        for n in notes:
            x0, x1 = b2s(n["onset"]), b2s(n["onset"] + n["duration"])
            if x1 < lo or x0 > hi:
                continue
            cont = n["lyrics"] in ("-", "+")
            col = "#888888" if n["_muted"] else "white" if cont else "yellow"
            f = hz(n["pitch"])
            ax.add_patch(plt.Rectangle((x0, f / 1.03), x1 - x0, f * 0.06, fill=False, ec=col, lw=2.5))
            p = n["onset"] / S16
            ax.text(x0, f * 1.07, n["lyrics"] + ("" if p == int(p) else "*"), color=col, fontsize=13, weight="bold")
            if lo <= x0 <= hi:
                ax2.axvline(x0, color="gray" if cont or n["_muted"] else "red", lw=2, ls="--")
        hb = D[(FF > 2500) & (FF < 9000)][:, m].mean(0)
        lb = D[(FF > 150) & (FF < 1500)][:, m].mean(0)
        ax2.plot(TT[m], hb, color="orange", label="2.5–9 kHz（辅音）")
        ax2.plot(TT[m], lb, color="cyan", label="150–1500 Hz（元音）")
        ax2.legend(loc="upper right")
        ax.set_title(f"{bar}" + (f"–{bar2}" if bar2 > bar else "") + " 小节（原唱主唱语谱图；黄 = 字、白 = 拖音、灰 = 静音；* = 不在十六分格上；青线 = 原唱音高" + ("；橙虚线 = 参考人声音高" if f0r is not None else "") + "）", fontsize=15)
        fig.tight_layout(); fig.savefig(os.path.join(a.out, f"bar{bar:03d}.png")); plt.close(fig)
    print(f"写到 {a.out}（{a.bar_from}–{a.bar_to} 小节，一张 {a.per} 小节）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
