# -*- coding: utf-8 -*-
"""One spectrogram per bar, to fix note lengths, syllable placement and timing in a Synthesizer V cover against the original singer.

    python spectro_bars.py <project.svp> <first_bar> <last_bar> <out_dir> --vocal <original_lead_vocal.wav> [--per 2] [--ref <second_vocal.wav>]

Each image (out_dir/barNNN.png):
  top     spectrogram of the original lead vocal (log frequency 80-8000 Hz), its pyin pitch line (cyan), the project's notes drawn
          on top (yellow box = note with a syllable, white = held note "-", grey = muted; box height = pitch; a syllable not on
          the 16th grid gets a "*"), bar / beat / 16th grid lines
  bottom  energy of 2.5-9 kHz (consonants, orange) and 150-1500 Hz (vowels, cyan), with each note start (red = syllable,
          grey = held / muted)
--ref adds a second vocal's pitch line (orange, dashed), e.g. another take or a backing vocal. --per 2 puts two bars per image.
Bars are counted in 4/4 from the start of the project. The vocal must be aligned with the project timeline (same start).
Requires: Python 3.10+, numpy, librosa, matplotlib, soundfile.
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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]   # shows Chinese lyrics if one is installed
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
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="One spectrogram per bar with the project's notes on top")
    ap.add_argument("svp"); ap.add_argument("bar_from", type=int); ap.add_argument("bar_to", type=int); ap.add_argument("out")
    ap.add_argument("--vocal", required=True, help="the original lead vocal (separated stem), aligned with the project")
    ap.add_argument("--per", type=int, default=1, help="bars per image (2 for fast songs)")
    ap.add_argument("--ref", help="a second vocal whose pitch line is drawn in orange")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    notes, b2s = load(pathlib.Path(a.svp))
    t_lo = max(0.0, b2s((a.bar_from - 1) * 16 * S16) - 0.3)
    t_hi = b2s(a.bar_to * 16 * S16) + 0.3
    sr, HOP = 22050, 128
    y, _ = librosa.load(a.vocal, sr=sr, mono=True, offset=t_lo, duration=t_hi - t_lo)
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
    written = 0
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
        ax2.plot(TT[m], hb, color="orange", label="2.5-9 kHz (consonants)")
        ax2.plot(TT[m], lb, color="cyan", label="150-1500 Hz (vowels)")
        ax2.legend(loc="upper right")
        ax.set_title(f"Bar {bar}" + (f"-{bar2}" if bar2 > bar else "") + " (original vocal; yellow = syllable, white = held, grey = muted;"
                     " * = off the 16th grid; cyan = original pitch" + ("; orange dashed = reference pitch" if f0r is not None else "") + ")", fontsize=15)
        fig.tight_layout(); fig.savefig(os.path.join(a.out, f"bar{bar:03d}.png")); plt.close(fig)
        written += 1
    print(f"Wrote {written} images to {a.out} (bars {a.bar_from}-{a.bar_to}, {a.per} per image)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
