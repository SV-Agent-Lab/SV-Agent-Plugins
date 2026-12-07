# -*- coding: utf-8 -*-
"""Side tracks for a Synthesizer V cover project: split a duet by role, move echoes / whispered lines to a quieter track,
or add measured spoken-word notes as a new track. Always writes a NEW .svp; existing notes are only moved or copied, never edited;
the result is read back and checked.

  roles  Split the main track by singer (roles as marked in the lyrics, e.g. by colour on a lyrics wiki):
         python side_track.py roles <in.svp> <out.svp> --lines <sung_lines.txt> --roles <roles.json>
                --map RoleA=VoiceA --map RoleB=VoiceB [--chorus Chorus] [--voice-from VoiceB=<a project using that voice>.svp]
         sung_lines.txt: the lyric lines that are actually on the track, one per line, in order.
         roles.json: {"lines": [{"role": "RoleA", "text": "..."}, ...]} in song order (extra lines are skipped).
         Each note with a syllable is matched to the lyric syllables (pinyin for Chinese) in order; held notes ("-") follow
         the previous syllable. Chorus notes go to every singer's track. --voice-from copies the voice database settings from a
         project where that voice is already set (otherwise the new track keeps the original voice; switch it in SV).
  move   Move some notes from the main track to a new, quieter track (echoes, layered spoken lines):
         python side_track.py move <in.svp> <out.svp> --name "Echo (soft)" [--db -5] (--at 1:23.40 ...) | (--range 82.2-85.2 ...)
         --at: the note starting within 0.03 s of that time, plus the held notes right after it; --range: notes starting inside.
  add    Add measured notes as a new track (e.g. whispered lines that are only on the backing vocal):
         python side_track.py add <in.svp> <out.svp> --name "Spoken (soft)" [--db -5] --notes <notes.json>
         notes.json: [[start_seconds, end_seconds, "syllable or character", midi_pitch], ...]; times snap to the 32nd-note grid.
--db is relative to the main track's gain (-5 dB is a good start for echoes and whispers). New tracks are unmuted and carry no
parameter curves. Requires: Python 3.10+, pypinyin (for Chinese lyrics in roles / add).
"""
from __future__ import annotations

import argparse
import copy
import difflib
import json
import pathlib
import re
import sys
import uuid

B = 705600000                                            # blicks per quarter note in Synthesizer V
CONT = {"-", "+", "a", "o", "e", "i", "u", "v", "n", "ng", "ai", "ei", "ao", "ou", "an", "en", "in", "un"}
han = lambda s: "".join(re.findall(r"[一-鿿]", s))   # noqa: E731
fresh = lambda: uuid.uuid4().hex[:16]                          # noqa: E731


def load(p: pathlib.Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8").rstrip("\x00"))


def syllables(text: str) -> list[str]:
    try:
        from pypinyin import lazy_pinyin
    except ImportError:
        raise SystemExit("pypinyin is needed for Chinese lyrics: pip install pypinyin")
    return lazy_pinyin(text)


class Clock:
    """blick <-> seconds through the project's tempo map (works with tempo changes)."""

    def __init__(self, svp: dict):
        self.tl = sorted(svp["time"]["tempo"], key=lambda x: x["position"])
        self.t0, t = [], 0.0
        for i, x in enumerate(self.tl):
            self.t0.append(t)
            if i + 1 < len(self.tl):
                t += (self.tl[i + 1]["position"] - x["position"]) / B * 60 / x["bpm"]

    def sec(self, b: int) -> float:
        i = max(k for k, x in enumerate(self.tl) if x["position"] <= b or k == 0)
        x = self.tl[i]
        return self.t0[i] + (b - x["position"]) / B * 60 / x["bpm"]

    def blick(self, s: float, grid: int = B // 8) -> int:
        i = max(k for k in range(len(self.tl)) if self.t0[k] <= s or k == 0)
        x = self.tl[i]
        return int(x["position"] + round((s - self.t0[i]) * x["bpm"] / 60 * B / grid) * grid)   # grid starts at the tempo segment


def main_track(svp: dict, name: str | None) -> dict:
    lib = {g["uuid"]: g for g in svp.get("library", [])}
    count = lambda t: len(t["mainGroup"]["notes"]) + sum(len(lib.get(r["groupID"], {}).get("notes", [])) for r in t.get("groups", []))  # noqa: E731
    c = [t for t in svp["tracks"] if (name is None or t["name"] == name) and count(t) and not t["mixer"].get("mute")]
    if not c:
        raise SystemExit(f"No main track found ({name or 'the unmuted note track with the most notes'}): {[t['name'] for t in svp['tracks']]}")
    return max(c, key=count)


def flat_notes(svp: dict, t: dict) -> list[tuple[dict, dict | None, int]]:
    """(note, the note group it lives in or None for the main group, group offset), sorted by absolute onset."""
    lib = {g["uuid"]: g for g in svp.get("library", [])}
    out = [(n, None, 0) for n in t["mainGroup"]["notes"]]
    for r in t.get("groups", []):
        out += [(n, lib[r["groupID"]], r.get("blickOffset", 0)) for n in lib[r["groupID"]]["notes"]]
    return sorted(out, key=lambda x: x[0]["onset"] + x[2])


def shared_groups(svp: dict, t: dict) -> list[str]:
    ids = {r["groupID"] for r in t.get("groups", [])}
    return [g for g in ids if sum(1 for x in svp["tracks"] for r in x.get("groups", []) if r["groupID"] == g) > 1]


def new_track(svp: dict, like: dict, name: str, db: float, database: dict | None = None) -> dict:
    """An empty copy of `like` (new ids, no parameter curves, no note groups, unmuted), inserted right below it."""
    t = copy.deepcopy(like)
    t["name"], t["groups"] = name, []
    t["mainGroup"]["uuid"] = fresh()
    t["mainGroup"]["notes"] = []
    t["mainRef"]["groupID"] = t["mainGroup"]["uuid"]
    if database:
        t["mainRef"]["database"] = dict(database)
    for p in t["mainGroup"].get("parameters", {}).values():
        if isinstance(p, dict) and "points" in p:
            p["points"] = []
    t["mixer"]["gainDecibel"] = round(like["mixer"].get("gainDecibel", 0.0) + db, 3)
    t["mixer"]["mute"] = False
    t["dispOrder"] = like.get("dispOrder", 0) + 1
    for x in svp["tracks"]:
        if x.get("dispOrder", 0) >= t["dispOrder"]:
            x["dispOrder"] = x.get("dispOrder", 0) + 1
    svp["tracks"].insert(svp["tracks"].index(like) + 1, t)
    return t


def key(n: dict, off: int = 0) -> tuple:
    return (n["onset"] + off, n["duration"], n["pitch"], n["lyrics"])


def no_overlap(notes: list[dict]) -> bool:
    s = sorted(notes, key=lambda n: n["onset"])
    return all(a["onset"] + a["duration"] <= b["onset"] for a, b in zip(s, s[1:]))


def write(svp: dict, out: pathlib.Path) -> None:
    if out.exists():
        raise SystemExit(f"{out} already exists; this script only writes new files.")
    svp.setdefault("renderConfig", {}).update(filename=out.stem, numChannels=2)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(svp, ensure_ascii=False), encoding="utf-8")


def voice_db_from(spec: str) -> tuple[str, dict]:
    """VOICE=path.svp or VOICE=path.svp::Track name -> the database settings of that track."""
    voice, _, rest = spec.partition("=")
    path, _, track = rest.partition("::")
    s = load(pathlib.Path(path))
    c = [t for t in s["tracks"] if (not track or t["name"] == track) and (t["mainRef"].get("database") or {}).get("name")]
    if not c:
        raise SystemExit(f"--voice-from {spec}: no track with a voice database in {path}")
    return voice, c[0]["mainRef"]["database"]


# ------------------------------------------------------------------ roles

def cmd_roles(a) -> int:
    src, out = pathlib.Path(a.inp), pathlib.Path(a.out)
    svp = load(src)
    main = main_track(svp, a.track)
    if main.get("groups"):
        raise SystemExit("The main track uses note groups; roles only splits notes in the main group (ungroup them in SV first).")
    notes = sorted(main["mainGroup"]["notes"], key=lambda n: n["onset"])
    kept = [han(x) for x in pathlib.Path(a.lines).read_text(encoding="utf-8").splitlines() if han(x)]
    rj = json.loads(pathlib.Path(a.roles).read_text(encoding="utf-8"))
    rows = rj.get("lines") or rj.get("行") or []
    roles_all = [(r.get("role") or r.get("角色"), han(r.get("text") or r.get("词") or "")) for r in rows]
    roles_all = [(r, t) for r, t in roles_all if t]
    line_role, j = [], 0
    for k in kept:
        while j < len(roles_all) and roles_all[j][1] != k:
            j += 1
        if j == len(roles_all):
            raise SystemExit(f"Sung line {len(line_role) + 1} ('{k}') was not found in the roles file (in order).")
        line_role.append(roles_all[j][0])
        j += 1
    mp = dict(x.split("=", 1) for x in a.map)
    unknown = sorted({r for r in line_role if r not in mp and r != a.chorus})
    if unknown:
        raise SystemExit(f"No voice given for these roles: {unknown} (use --map Role=Voice)")
    dbs = dict(voice_db_from(s) for s in a.voice_from or [])
    chars = [(li, py) for li, k in enumerate(kept) for py in syllables(k)]
    seq = [n["lyrics"].strip().lower() for n in notes]
    sm = difflib.SequenceMatcher(None, [c[1] for c in chars], seq, autojunk=False)
    note_line: list[int | None] = [None] * len(notes)
    for x, y, size in sm.get_matching_blocks():
        for t in range(size):
            note_line[y + t] = chars[x + t][0]
    matched, odd = sum(1 for v in note_line if v is not None), 0
    for i in range(len(notes)):
        if note_line[i] is None:
            odd += seq[i] not in CONT
            note_line[i] = note_line[i - 1] if i else 0
    role_of = [line_role[li] for li in note_line]
    tracks = {}
    for k, voice in enumerate(dict.fromkeys(mp.values())):
        roles = [r for r, v in mp.items() if v == voice]
        ns = [n for n, r in zip(notes, role_of) if r in roles or r == a.chorus]
        name = f"{voice} · {', '.join(roles)}" + (f" (+ {a.chorus})" if a.chorus in line_role else "")
        if k == 0:
            main["name"], main["mainGroup"]["notes"] = name, ns
            if voice in dbs:
                main["mainRef"]["database"] = dict(dbs[voice])
            tracks[name] = main
        else:
            t = new_track(svp, list(tracks.values())[-1], name, 0.0, dbs.get(voice))
            t["mainGroup"]["notes"] = [dict(copy.deepcopy(n), uuid=fresh()) for n in ns]
            tracks[name] = t
    write(svp, out)
    back = {t["name"]: t for t in load(out)["tracks"]}
    fails, union = [], set()
    for name in tracks:
        ns = back[name]["mainGroup"]["notes"]
        union |= {key(n) for n in ns}
        if not no_overlap(ns):
            fails.append(f"overlapping notes in {name}")
    if union != {key(n) for n in notes}:
        fails.append("split notes do not add up to the original notes")
    print(f"Sung lines: {len(kept)} ({', '.join(f'{r}: {line_role.count(r)}' for r in dict.fromkeys(line_role))})")
    print("Tracks: " + "; ".join(f"{n}: {len(back[n]['mainGroup']['notes'])} notes" for n in tracks) + f" (chorus notes on every track: {sum(1 for r in role_of if r == a.chorus)})")
    print(f"Syllables matched: {matched}/{len(notes)} notes; unmatched non-held notes: {odd} (they follow the previous note)")
    missing = [v for v in dict.fromkeys(mp.values()) if v not in dbs]
    if missing:
        print(f"Kept the original voice on: {missing} (switch the voice in Synthesizer V, or pass --voice-from Voice=project.svp)")
    print("Self-check:", "passed" if not fails else fails)
    return 1 if fails else 0


# ------------------------------------------------------------------ move

def parse_t(s: str) -> float:
    if ":" in s:
        m, x = s.split(":")
        return int(m) * 60 + float(x)
    return float(s)


def cmd_move(a) -> int:
    src, out = pathlib.Path(a.inp), pathlib.Path(a.out)
    svp = load(src)
    clk = Clock(svp)
    main = main_track(svp, a.track)
    if shared_groups(svp, main):
        raise SystemExit("A note group on the main track is also used by another track; moving notes would change both. Ungroup it in SV first.")
    allnotes = flat_notes(svp, main)
    before = {key(n, off) for n, _, off in allnotes}
    pick: list[int] = []
    for t in (parse_t(x) for x in a.at or []):
        hit = [i for i, (n, _, off) in enumerate(allnotes) if abs(clk.sec(n["onset"] + off) - t) < 0.03 and n["lyrics"] not in ("-", "")]
        if len(hit) != 1:
            raise SystemExit(f"{len(hit)} notes with a syllable start near {t:.2f} s (need exactly 1)")
        i = hit[0]
        pick.append(i)
        end = allnotes[i][0]["onset"] + allnotes[i][2] + allnotes[i][0]["duration"]
        for j in range(i + 1, len(allnotes)):                    # held notes right after it go along
            n, _, off = allnotes[j]
            if n["lyrics"] != "-" or abs(n["onset"] + off - end) > B // 32:
                break
            pick.append(j)
            end = n["onset"] + off + n["duration"]
    for r in a.range or []:
        lo, hi = (parse_t(v) for v in (r.split("-", 1) if r.count("-") == 1 else r.split("~")))
        pick += [i for i, (n, _, off) in enumerate(allnotes) if lo <= clk.sec(n["onset"] + off) < hi]
    pick = sorted(set(pick))
    if not pick:
        raise SystemExit("No notes selected.")
    t = new_track(svp, main, a.name, a.db)
    moved = []
    for i in pick:
        n, g, off = allnotes[i]
        (g["notes"] if g is not None else main["mainGroup"]["notes"]).remove(n)
        m = copy.deepcopy(n)
        m["onset"] = n["onset"] + off
        m.get("attributes", {}).pop("muted", None)                 # echoes that were written as muted notes become audible
        t["mainGroup"]["notes"].append(m)
        moved.append(f"{clk.sec(m['onset']):.2f}s '{m['lyrics']}'")
    t["mainGroup"]["notes"].sort(key=lambda n: n["onset"])
    write(svp, out)
    back = load(out)
    bm = [x for x in back["tracks"] if x["name"] == main["name"]][0]
    bt = [x for x in back["tracks"] if x["name"] == a.name][0]
    after = {key(n, off) for n, _, off in flat_notes(back, bm)} | {key(n) for n in bt["mainGroup"]["notes"]}
    fails = [] if after == before else ["the two tracks together no longer match the original notes"]
    if not no_overlap(bt["mainGroup"]["notes"]):
        fails.append("overlapping notes on the new track")
    print(f"Moved {len(moved)} notes to '{a.name}' ({a.db:+g} dB vs main -> {bt['mixer']['gainDecibel']:+.1f} dB): " + ", ".join(moved))
    print("Self-check:", "passed" if not fails else fails)
    return 1 if fails else 0


# ------------------------------------------------------------------ add

def cmd_add(a) -> int:
    src, out = pathlib.Path(a.inp), pathlib.Path(a.out)
    svp = load(src)
    clk = Clock(svp)
    main = main_track(svp, a.track)
    spec = json.loads(pathlib.Path(a.notes).read_text(encoding="utf-8"))
    like = flat_notes(svp, main)[0][0]
    before = [key(n, off) for n, _, off in flat_notes(svp, main)]
    t = new_track(svp, main, a.name, a.db)
    for t0, t1, ch, p in spec:
        o, e = clk.blick(float(t0)), clk.blick(float(t1))
        if e <= o:
            raise SystemExit(f"{t0}-{t1} '{ch}' has no length after snapping to the grid")
        n = copy.deepcopy(like)
        lyric = ch if (ch in CONT or not han(ch)) else syllables(ch)[0]
        n.update(uuid=fresh(), onset=o, duration=e - o, lyrics=lyric, pitch=int(p), phonemes="")
        n.get("attributes", {}).pop("muted", None)
        t["mainGroup"]["notes"].append(n)
    write(svp, out)
    back = load(out)
    bt = [x for x in back["tracks"] if x["name"] == a.name][0]
    bm = [x for x in back["tracks"] if x["name"] == main["name"]][0]
    fails = [] if no_overlap(bt["mainGroup"]["notes"]) else ["overlapping notes on the new track"]
    if [key(n, off) for n, _, off in flat_notes(back, bm)] != before:
        fails.append("the main track changed")
    print(f"New track '{a.name}' ({a.db:+g} dB vs main -> {bt['mixer']['gainDecibel']:+.1f} dB): {len(spec)} notes")
    print("Self-check:", "passed" if not fails else fails)
    return 1 if fails else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Side tracks for a Synthesizer V project: roles / move / add (always writes a new .svp)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("roles", "move", "add"):
        p = sub.add_parser(name)
        p.add_argument("inp")
        p.add_argument("out")
        p.add_argument("--track", help="main track name (default: the unmuted note track with the most notes)")
        if name == "roles":
            p.add_argument("--lines", required=True)
            p.add_argument("--roles", required=True)
            p.add_argument("--map", action="append", required=True, help="Role=Voice, e.g. Luo Tianyi=Stardust")
            p.add_argument("--chorus", default="Chorus")
            p.add_argument("--voice-from", action="append", help="Voice=project.svp[::Track]: copy that voice's database settings")
        else:
            p.add_argument("--name", required=True)
            p.add_argument("--db", type=float, default=-5.0)
        if name == "move":
            p.add_argument("--at", action="append")
            p.add_argument("--range", action="append")
        if name == "add":
            p.add_argument("--notes", required=True)
    a = ap.parse_args()
    return {"roles": cmd_roles, "move": cmd_move, "add": cmd_add}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
