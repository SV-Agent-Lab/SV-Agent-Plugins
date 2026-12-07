# -*- coding: utf-8 -*-
"""Check a Synthesizer V mixdown for clipping and, if it clips, write a copy of the project with every track lowered by N dB.

Usage:
    python export_check.py <project.svp> <exported_mix.wav>                 # report only
    python export_check.py <project.svp> <exported_mix.wav> --apply [--db N] [--out new.svp]

How the estimate works:
  - clipped samples = samples with |x| >= 0.999 in the exported mix
  - the backing = every unmuted audio track in the project (instrumental, reference stems) times its own track gain
  - the vocals   = mix - backing (samples within 10 ms of a clipped sample are ignored; the max over 50 ms windows is used)
  - conservative true peak = |backing| + vocal envelope (phase ignored, so it is never lower than the real peak)
  - suggested cut = ceil(20 * log10(peak / 0.97)) dB, at least 3 dB
--apply writes a NEW project file (never overwrites): all track gains minus N dB, relative balance unchanged, nothing else touched.
Requires: Python 3.10+, numpy, scipy, soundfile.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

import numpy as np
import soundfile as sf

CLIP, TARGET, MIN_DB = 0.999, 0.97, 3


def load_svp(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8").rstrip("\x00"))


def backing_of(svp: dict, n: int, sr: int, base: pathlib.Path) -> tuple[np.ndarray, list[str]]:
    out, used = np.zeros((n, 2)), []
    for t in svp["tracks"]:
        audio = (t.get("mainRef") or {}).get("audio") or {}
        name = audio.get("filename")
        if not name or t["mixer"].get("mute"):
            continue
        p = pathlib.Path(name)
        if not p.is_absolute():
            p = base / p
        if not p.exists():
            used.append(f"{t['name']}: audio file not found ({p}), skipped")
            continue
        x, sr2 = sf.read(str(p), always_2d=True)
        if sr2 != sr:
            raise SystemExit(f"Track '{t['name']}' audio is {sr2} Hz but the mix is {sr} Hz; resample one of them first.")
        x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)
        m = min(n, len(x))
        out[:m] += x[:m] * 10 ** (t["mixer"].get("gainDecibel", 0.0) / 20)
        used.append(f"{t['name']}: {t['mixer'].get('gainDecibel', 0.0):+.1f} dB")
    return out, used


def estimate(mix: np.ndarray, sr: int, svp: dict, base: pathlib.Path) -> dict:
    from scipy.ndimage import maximum_filter1d
    a = np.abs(mix)
    clip = a >= CLIP
    info = {"peak": round(float(a.max()), 3), "clipped_samples": int(clip.sum())}
    if not clip.any():
        return info
    backing, used = backing_of(svp, len(mix), sr, base)
    vocal = mix - backing
    near = np.convolve(clip.any(1), np.ones(max(1, int(0.01 * sr))), "same") > 0
    env = maximum_filter1d(np.abs(vocal) * (~near)[:, None], max(1, int(0.05 * sr)), axis=0)
    est = float((np.abs(backing) + env).max())
    t = np.where(clip.any(1))[0] / sr
    info.update({"backing_tracks": used, "backing_peak": round(float(np.abs(backing).max()), 3),
                 "conservative_true_peak": round(est, 3), "clipping_between_s": [round(float(t.min()), 1), round(float(t.max()), 1)],
                 "suggested_cut_db": max(MIN_DB, math.ceil(20 * math.log10(est / TARGET)))})
    return info


def apply_cut(src: pathlib.Path, out: pathlib.Path, db: float) -> list[str]:
    if out.exists():
        raise SystemExit(f"{out} already exists; choose another --out (this script never overwrites).")
    raw = src.read_text(encoding="utf-8")
    svp = json.loads(raw.rstrip("\x00"))
    lines = []
    for t in svp["tracks"]:
        g0 = t["mixer"].get("gainDecibel", 0.0)
        t["mixer"]["gainDecibel"] = round(g0 - db, 3)
        lines.append(f"{t['name']}: {g0:+.1f} -> {t['mixer']['gainDecibel']:+.1f} dB" + (" (muted)" if t["mixer"].get("mute") else ""))
    rc = svp.setdefault("renderConfig", {})
    rc.update(filename=out.stem, numChannels=2)
    out.write_text(json.dumps(svp, ensure_ascii=False), encoding="utf-8")
    a, b = json.loads(raw.rstrip("\x00")), load_svp(out)          # self-check: identical once gains and export settings are ignored
    for x in (a, b):
        x.pop("renderConfig", None)
        for t in x["tracks"]:
            t["mixer"]["gainDecibel"] = 0
    if a != b:
        raise SystemExit("Self-check failed: something other than track gains changed. The new file was written but should not be used.")
    return lines


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Check a Synthesizer V mixdown for clipping; optionally write a gain-lowered copy of the project.")
    ap.add_argument("svp", help="the .svp project the mix was exported from")
    ap.add_argument("mix", help="the exported mixdown (.wav)")
    ap.add_argument("--apply", action="store_true", help="if it clips, write a copy with all tracks lowered")
    ap.add_argument("--db", type=float, help="how many dB to lower (default: the suggested cut)")
    ap.add_argument("--out", help="new project path (default: <project>_minus<N>dB.svp next to the original)")
    a = ap.parse_args()
    svp_path, mix_path = pathlib.Path(a.svp), pathlib.Path(a.mix)
    svp = load_svp(svp_path)
    x, sr = sf.read(str(mix_path), always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    info = estimate(x[:, :2], sr, svp, svp_path.parent)
    info.update(project=str(svp_path), mix=str(mix_path), seconds=round(len(x) / sr, 1))
    if not info["clipped_samples"]:
        info["verdict"] = "no clipping: the mix can be used as is"
        print(json.dumps(info, ensure_ascii=False, indent=1))
        return 0
    db = a.db if a.db is not None else info["suggested_cut_db"]
    if not a.apply:
        info["verdict"] = f"clips: lower all tracks by {db:g} dB (run again with --apply to write the new project), then re-export"
        print(json.dumps(info, ensure_ascii=False, indent=1))
        return 2
    out = pathlib.Path(a.out) if a.out else svp_path.with_name(f"{svp_path.stem}_minus{db:g}dB.svp")
    info["gains"] = apply_cut(svp_path, out, db)
    info.update(new_project=str(out), verdict=f"wrote {out.name}: all tracks -{db:g} dB; open it in Synthesizer V and export again")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
