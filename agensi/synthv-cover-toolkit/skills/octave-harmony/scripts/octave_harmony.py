# -*- coding: utf-8 -*-
"""Add octave harmony to a Synthesizer V project: the main track's notes inside the given time sections are copied one octave
below and one octave above onto two new tracks. One of them is on, the other muted (unmute it in SV to compare). The original
tracks are not changed and a NEW .svp is written.

    python octave_harmony.py <in.svp> <out.svp> --section 40.1-55.7 [--section 98-120] [--on below|above] [--gain -6] [--track "Main"]

- A note is copied when its start falls inside [start, end) in seconds (no widening, so the line before a chorus is not dragged in).
- Copies keep start, length, lyrics, phonemes and attributes; only the pitch moves by 12 semitones. New ids.
- Harmony gain = main track gain + --gain (default -6 dB). Harmony usually pushes the mix up: check the export for clipping.
- The script prints, for every section, the first and last copied note and the neighbours that were left out, so you can check
  the edges.
Requires: Python 3.10+ (standard library only).
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import secrets
import sys

BLICK = 705600000                                  # blicks per quarter note
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def blick_to_sec(svp: dict):
    pts = sorted((t["position"], t["bpm"]) for t in svp["time"]["tempo"])

    def f(b: float) -> float:
        s, lp, lb = 0.0, 0, pts[0][1]
        for p, bpm in pts:
            if p >= b:
                break
            s += (p - lp) / BLICK * 60 / lb
            lp, lb = p, bpm
        return s + (b - lp) / BLICK * 60 / lb
    return f


def main_track(svp: dict, name: str | None) -> dict:
    lib = {g["uuid"]: g for g in svp.get("library", [])}

    def count(t: dict) -> int:
        return len(t["mainGroup"].get("notes", [])) + sum(len(lib.get(r["groupID"], {}).get("notes", [])) for r in t.get("groups", []))
    tracks = [t for t in svp["tracks"] if name is None or t.get("name") == name]
    if name is not None and not tracks:
        raise SystemExit(f"No track named '{name}': {[t.get('name') for t in svp['tracks']]}")
    cands = [t for t in tracks if count(t) > 0 and not t.get("mixer", {}).get("mute")]
    if not cands:
        raise SystemExit("No unmuted note track in the project")
    return max(cands, key=count)


def track_notes(svp: dict, track: dict) -> list[dict]:
    """All notes of the track (notes inside note groups moved to absolute position, with the group's transpose)."""
    lib = {g["uuid"]: g for g in svp.get("library", [])}
    out = [copy.deepcopy(n) for n in track["mainGroup"].get("notes", [])]
    for ref in track.get("groups", []):
        for n in (lib.get(ref["groupID"]) or {}).get("notes", []):
            m = copy.deepcopy(n)
            m["onset"] = n["onset"] + ref.get("blickOffset", 0)
            m["pitch"] = n["pitch"] + ref.get("pitchOffset", 0)
            out.append(m)
    return sorted(out, key=lambda n: n["onset"])


def new_id() -> str:
    return secrets.token_hex(8)


def harmony_track(main: dict, notes: list[dict], shift: int, name: str, muted: bool, gain: float, order: int) -> dict:
    t = copy.deepcopy(main)
    t["name"], t["dispOrder"] = name, order
    t["dispColor"] = "ff7db0e8" if shift < 0 else "ffe8a07d"
    group = t["mainGroup"]
    group["uuid"], group["name"], group["notes"] = new_id(), name, []
    for n in notes:
        m = copy.deepcopy(n)
        m["uuid"] = new_id()
        m["pitch"] = n["pitch"] + shift
        group["notes"].append(m)
    t["groups"] = []                                # notes live directly on the track, no shared groups
    t["mainRef"]["uuid"] = new_id()
    t["mainRef"]["groupID"] = group["uuid"]
    t["mainRef"]["mute"] = False
    mixer = t.setdefault("mixer", {})
    mixer["gainDecibel"] = float(mixer.get("gainDecibel", 0.0)) + gain
    mixer["mute"], mixer["solo"] = muted, False
    return t


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Add octave harmony (one octave below and above) to sections of a Synthesizer V project")
    ap.add_argument("svp")
    ap.add_argument("out")
    ap.add_argument("--section", action="append", required=True, help="seconds, e.g. 40.1-55.7 (notes starting inside are copied)")
    ap.add_argument("--on", default="below", choices=["below", "above"], help="which harmony track is on (the other is muted)")
    ap.add_argument("--gain", type=float, default=-6.0, help="dB relative to the main track")
    ap.add_argument("--track", default=None, help="main track name (default: the unmuted note track with the most notes)")
    a = ap.parse_args()
    src, out = pathlib.Path(a.svp), pathlib.Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} already exists; this script never overwrites.")
    svp = json.loads(src.read_text(encoding="utf-8").rstrip("\x00"))
    sec = blick_to_sec(svp)
    sections = []
    for s in a.section:
        lo, hi = (float(x) for x in s.split("-"))
        sections.append((lo, hi))
    main_t = main_track(svp, a.track)
    notes = track_notes(svp, main_t)
    picked = [n for n in notes if any(lo <= sec(n["onset"]) < hi for lo, hi in sections)]
    if not picked:
        raise SystemExit("No notes start inside these sections.")
    say = lambda n: f"{sec(n['onset']):.3f}s '{n.get('lyrics', '')}'" if n else "(none)"   # noqa: E731
    edges = []
    for lo, hi in sections:
        inside = [n for n in notes if lo <= sec(n["onset"]) < hi]
        before = [n for n in notes if sec(n["onset"]) < lo]
        after = [n for n in notes if sec(n["onset"]) >= hi]
        edges.append({"section": [lo, hi], "left_out_before": say(before[-1] if before else None),
                      "first_copied": say(inside[0] if inside else None), "last_copied": say(inside[-1] if inside else None),
                      "left_out_after": say(after[0] if after else None), "notes": len(inside)})
    order = max(t.get("dispOrder", 0) for t in svp["tracks"]) + 1
    below = harmony_track(main_t, picked, -12, "Harmony · octave below" + ("" if a.on == "below" else " (muted)"), a.on != "below", a.gain, order)
    above = harmony_track(main_t, picked, +12, "Harmony · octave above" + ("" if a.on == "above" else " (muted)"), a.on != "above", a.gain, order + 1)
    svp["tracks"] += [below, above]
    svp.setdefault("renderConfig", {}).update(filename=out.stem, numChannels=2)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(svp, ensure_ascii=False), encoding="utf-8")
    ps = [n["pitch"] for n in picked]
    name = lambda p: NAMES[p % 12] + str(p // 12 - 1)                                     # noqa: E731
    print(json.dumps({"main_track": main_t.get("name"), "copied_notes": len(picked), "sections": edges,
                      "melody_range": f"{name(min(ps))}-{name(max(ps))}", "below": f"{name(min(ps) - 12)}-{name(max(ps) - 12)}",
                      "above": f"{name(min(ps) + 12)}-{name(max(ps) + 12)}", "on": a.on, "gain_db": a.gain, "new_project": str(out)},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
