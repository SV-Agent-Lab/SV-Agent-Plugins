# -*- coding: utf-8 -*-
r"""主唱以外的轨：对唱按角色拆轨、回声 / 念白搬到单独的弱轨、照语谱图量好的念白加成新轨（12-06 创作者「都选上」）。

以前每首都是项目里的临时脚本（《五重空洞》《白夜梦》分两条轨.py、《在云端提着花洒的女孩》make_r06.py 回声轨、《PAON》make_r02.py 念白轨），
这里收成一个工具；**只写新文件**，原来的音一个不改（只是分到 / 搬到别的轨），每次都读回来自检。

  roles  对唱按角色拆轨（萌娘百科按颜色标的角色）：
         python side_track.py roles <进.svp> <出.svp> --lines <rNN\歌词_放进主唱的行.txt> --roles <素材\歌词_萌娘百科_分角色.json>
                --map 洛天依=星尘 --map 乐正绫=海伊 [--chorus 合唱]
         每个带字的音按时间顺序和放进主唱的行的拼音对齐（difflib），拖音 / 韵母跟着前一个字；每句是谁唱的照分角色歌词（去标点比字）；
         合唱的音每条轨各一份；声库照 cover_config.json 里那个声库的模板
  move   把一些音从主唱搬到新的弱轨（回声、叠唱的念白……；创作者 11-17：回声单独一轨、比主唱小约 5 dB）：
         python side_track.py move <进.svp> <出.svp> --name "星尘 · 回声（弱）" [--db -5] (--at 1:23.40 ...)|(--range 82.2-85.2 ...)
         --at：起点在这个时间 ±0.03 秒的音（连着它后面的拖音一起搬）；--range：起点落在这段里的音
  add    照语谱图 / 分轨听写量好的音加成新的弱轨（《PAON》念白：主唱分轨那几秒没声、只在叠唱分轨里）：
         python side_track.py add <进.svp> <出.svp> --name "星尘 · 念白（弱）" [--db -5] --notes <音.json>
         音.json：[[开始秒, 结束秒, "字", MIDI 音高], ...]，起止吸到 32 分格；字转成拼音

--db 是相对主唱的（主唱 +3.5 dB、--db -5 → 新轨 −1.5 dB）；新轨不静音、不带参数曲线。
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

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
B = 705600000                                             # SV 一拍的 blick
CONT = {"-", "+", "a", "o", "e", "i", "u", "v", "n", "ng", "ai", "ei", "ao", "ou", "an", "en", "in", "un"}
han = lambda s: "".join(re.findall(r"[一-鿿]", s))   # noqa: E731
fresh = lambda: uuid.uuid4().hex[:16]                          # noqa: E731


def load(p: pathlib.Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8").rstrip("\x00"))


class Clock:
    """blick ↔ 秒（照工程的速度表，分段变速也对）。"""

    def __init__(self, svp: dict):
        self.tl = sorted(svp["time"]["tempo"], key=lambda x: x["position"])
        self.t0 = []
        t = 0.0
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
        return int(x["position"] + round((s - self.t0[i]) * x["bpm"] / 60 * B / grid) * grid)   # 格子从这个速度段的起点算（散板开头不是整拍）


def main_track(svp: dict, name: str | None) -> dict:
    lib = {g["uuid"]: g for g in svp.get("library", [])}
    count = lambda t: len(t["mainGroup"]["notes"]) + sum(len(lib.get(r["groupID"], {}).get("notes", [])) for r in t.get("groups", []))  # noqa: E731
    c = [t for t in svp["tracks"] if (name is None or t["name"] == name) and count(t) and not t["mixer"].get("mute")]
    if not c:
        raise SystemExit(f"找不到主唱轨（{name or '没静音、音最多的音符轨'}）：{[t['name'] for t in svp['tracks']]}")
    return max(c, key=count)


def flat_notes(svp: dict, t: dict) -> list[tuple[dict, dict | None, int]]:
    """(音, 它在哪个音符组（None = 主组）, 组的偏移)；按绝对起点排。"""
    lib = {g["uuid"]: g for g in svp.get("library", [])}
    out = [(n, None, 0) for n in t["mainGroup"]["notes"]]
    for r in t.get("groups", []):
        g = lib[r["groupID"]]
        out += [(n, g, r.get("blickOffset", 0)) for n in g["notes"]]
    return sorted(out, key=lambda x: x[0]["onset"] + x[2])


def shared_groups(svp: dict, t: dict) -> list[str]:
    ids = {r["groupID"] for r in t.get("groups", [])}
    return [g for g in ids if sum(1 for x in svp["tracks"] for r in x.get("groups", []) if r["groupID"] == g) > 1]


def new_track(svp: dict, like: dict, name: str, db: float, database: dict | None = None) -> dict:
    """照主唱轨复制一条空轨（新 uuid、不带参数曲线、不带音符组、不静音），插在主唱下面。"""
    t = copy.deepcopy(like)
    t["name"] = name
    t["groups"] = []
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


def write(svp: dict, out: pathlib.Path, src: pathlib.Path) -> None:
    if out.exists():
        raise SystemExit(f"{out} 已经有了 —— 只写新文件")
    rc = svp.setdefault("renderConfig", {})
    rc.update(destination=str(out.parent / "render").replace("\\", "/"), filename=out.stem, numChannels=2)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(svp, ensure_ascii=False), encoding="utf-8")


def voice_db(voice: str) -> dict:
    cfg = json.loads((HERE / "cover_config.json").read_text(encoding="utf-8"))
    v = cfg["voices"].get(voice)
    if v is None:
        raise SystemExit(f"cover_config.json 里没有声库「{voice}」：{list(cfg['voices'])}")
    tpl = load(pathlib.Path(v["base"]))
    t = [x for x in tpl["tracks"] if x["name"] == v["voice_track"]]
    return t[0]["mainRef"]["database"]


# ------------------------------------------------------------------ roles

def cmd_roles(a) -> int:
    from pypinyin import lazy_pinyin
    src, out = pathlib.Path(a.inp), pathlib.Path(a.out)
    svp = load(src)
    main = main_track(svp, a.track)
    if main.get("groups"):
        raise SystemExit("主唱轨里有音符组：roles 只拆主组里的音（先在 SV 里把组解开，或者用刚扒出来的那版）")
    notes = sorted(main["mainGroup"]["notes"], key=lambda n: n["onset"])
    kept = [han(x) for x in pathlib.Path(a.lines).read_text(encoding="utf-8").splitlines() if han(x)]
    roles_all = [(r["角色"], han(r["词"])) for r in json.loads(pathlib.Path(a.roles).read_text(encoding="utf-8"))["行"] if han(r["词"])]
    line_role, j = [], 0
    for k in kept:
        while j < len(roles_all) and roles_all[j][1] != k:
            j += 1
        if j == len(roles_all):
            raise SystemExit(f"放进主唱的第 {len(line_role) + 1} 行「{k}」对不回分角色歌词")
        line_role.append(roles_all[j][0])
        j += 1
    mp = dict(x.split("=", 1) for x in a.map)
    unknown = sorted({r for r in line_role if r not in mp and r != a.chorus})
    if unknown:
        raise SystemExit(f"这些角色没说给谁唱：{unknown}（用 --map 角色=声库）")
    chars = [(li, py) for li, k in enumerate(kept) for py in lazy_pinyin(k)]
    seq = [n["lyrics"].strip().lower() for n in notes]
    sm = difflib.SequenceMatcher(None, [c[1] for c in chars], seq, autojunk=False)
    note_line: list[int | None] = [None] * len(notes)
    for x, y, size in sm.get_matching_blocks():
        for t in range(size):
            note_line[y + t] = chars[x + t][0]
    matched = sum(1 for v in note_line if v is not None)
    odd = 0
    for i in range(len(notes)):
        if note_line[i] is None:
            odd += seq[i] not in CONT
            note_line[i] = note_line[i - 1] if i else 0
    role_of = [line_role[li] for li in note_line]
    singers = list(dict.fromkeys(mp.values()))
    tracks = {}
    for k, voice in enumerate(singers):
        roles = [r for r, v in mp.items() if v == voice]
        ns = [n for n, r in zip(notes, role_of) if r in roles or r == a.chorus]
        name = f"{voice} · {'、'.join(roles)}声部" + (f"（+ {a.chorus}）" if a.chorus in line_role else "")
        if k == 0:
            main["name"], main["mainGroup"]["notes"] = name, ns
            main["mainRef"]["database"] = dict(voice_db(voice))
            tracks[name] = main
        else:
            t = new_track(svp, list(tracks.values())[-1], name, 0.0, voice_db(voice))
            t["mainGroup"]["notes"] = [dict(copy.deepcopy(n), uuid=fresh()) for n in ns]
            tracks[name] = t
    write(svp, out, src)
    back = load(out)
    tr = {t["name"]: t for t in back["tracks"]}
    fails = []
    union = set()
    for name in tracks:
        ns = tr[name]["mainGroup"]["notes"]
        union |= {key(n) for n in ns}
        if not no_overlap(ns):
            fails.append(f"{name} 里有重叠的音")
    if union != {key(n) for n in notes}:
        fails.append("拆出来的音和原来的对不上")
    n_ch = sum(1 for r in role_of if r == a.chorus)
    print(f"放进主唱的 {len(kept)} 行：" + "、".join(f"{r} {line_role.count(r)} 行" for r in dict.fromkeys(line_role)))
    print("轨：" + "；".join(f"{n} {len(tr[n]['mainGroup']['notes'])} 个音" for n in tracks) + f"（{a.chorus} {n_ch} 个每条都有）")
    print(f"字对上的 {matched}/{len(notes)} 个音；没对上又不像拖音的 {odd} 个（跟着前一个音分）")
    print("自检：", "通过" if not fails else fails)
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
        raise SystemExit("主唱轨的音符组还被别的轨用着：搬走会连那条轨一起改 —— 先在 SV 里解开")
    before = [key(n, off) for n, _, off in flat_notes(svp, main)]
    allnotes = flat_notes(svp, main)
    pick: list[int] = []
    for t in (parse_t(x) for x in a.at or []):
        hit = [i for i, (n, _, off) in enumerate(allnotes) if abs(clk.sec(n["onset"] + off) - t) < 0.03 and n["lyrics"] not in ("-", "")]
        if len(hit) != 1:
            raise SystemExit(f"{t:.2f} 秒附近有 {len(hit)} 个带字的音（要正好 1 个）")
        i = hit[0]
        pick.append(i)
        end = allnotes[i][0]["onset"] + allnotes[i][2] + allnotes[i][0]["duration"]
        for j in range(i + 1, len(allnotes)):                   # 紧跟着的拖音一起
            n, _, off = allnotes[j]
            if n["lyrics"] != "-" or abs(n["onset"] + off - end) > B // 32:
                break
            pick.append(j)
            end = n["onset"] + off + n["duration"]
    for r in a.range or []:
        x, y = (parse_t(v) for v in r.split("-", 1)) if r.count("-") == 1 else map(parse_t, r.split("~"))
        pick += [i for i, (n, _, off) in enumerate(allnotes) if x <= clk.sec(n["onset"] + off) < y]
    pick = sorted(set(pick))
    if not pick:
        raise SystemExit("一个音都没选上")
    t = new_track(svp, main, a.name, a.db)
    moved = []
    for i in pick:
        n, g, off = allnotes[i]
        (g["notes"] if g is not None else main["mainGroup"]["notes"]).remove(n)
        m = copy.deepcopy(n)
        m["onset"] = n["onset"] + off
        m.get("attributes", {}).pop("muted", None)              # 以前写成「字 + 静音」的回声：搬过去就不静音了
        t["mainGroup"]["notes"].append(m)
        moved.append(f"{clk.sec(m['onset']):.2f}「{m['lyrics']}」")
    t["mainGroup"]["notes"].sort(key=lambda n: n["onset"])
    write(svp, out, src)
    back = load(out)
    bm = [x for x in back["tracks"] if x["name"] == main["name"]][0]
    bt = [x for x in back["tracks"] if x["name"] == a.name][0]
    after = {key(n, off) for n, _, off in flat_notes(back, bm)} | {key(n) for n in bt["mainGroup"]["notes"]}
    fails = [] if after == set(before) else ["搬完以后两条轨的音合起来和原来对不上"]
    if not no_overlap(bt["mainGroup"]["notes"]):
        fails.append("新轨里有重叠的音")
    print(f"搬到「{a.name}」（比主唱 {a.db:+g} dB → {bt['mixer']['gainDecibel']:+.1f} dB）{len(moved)} 个音：" + "、".join(moved))
    print("自检：", "通过" if not fails else fails)
    return 1 if fails else 0


# ------------------------------------------------------------------ add

def cmd_add(a) -> int:
    from pypinyin import lazy_pinyin
    src, out = pathlib.Path(a.inp), pathlib.Path(a.out)
    svp = load(src)
    clk = Clock(svp)
    main = main_track(svp, a.track)
    spec = json.loads(pathlib.Path(a.notes).read_text(encoding="utf-8"))
    like = flat_notes(svp, main)[0][0]
    t = new_track(svp, main, a.name, a.db)
    for t0, t1, ch, p in spec:
        o, e = clk.blick(float(t0)), clk.blick(float(t1))
        if e <= o:
            raise SystemExit(f"{t0}–{t1}「{ch}」吸到格子以后没有长度")
        n = copy.deepcopy(like)
        n.update(uuid=fresh(), onset=o, duration=e - o, lyrics=ch if ch in CONT else lazy_pinyin(ch)[0], pitch=int(p), phonemes="")
        n.get("attributes", {}).pop("muted", None)
        t["mainGroup"]["notes"].append(n)
    write(svp, out, src)
    back = load(out)
    bt = [x for x in back["tracks"] if x["name"] == a.name][0]
    fails = [] if no_overlap(bt["mainGroup"]["notes"]) else ["新轨里有重叠的音"]
    bm = [x for x in back["tracks"] if x["name"] == main["name"]][0]
    if [key(n, off) for n, _, off in flat_notes(back, bm)] != [key(n, off) for n, _, off in flat_notes(svp, main)]:
        fails.append("主唱轨被改了")
    print(f"新轨「{a.name}」（比主唱 {a.db:+g} dB → {bt['mixer']['gainDecibel']:+.1f} dB）{len(spec)} 个音")
    print("自检：", "通过" if not fails else fails)
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("roles", "move", "add"):
        p = sub.add_parser(name)
        p.add_argument("inp")
        p.add_argument("out")
        p.add_argument("--track", help="主唱轨的名字（默认：没静音、音最多的那条）")
        if name == "roles":
            p.add_argument("--lines", required=True)
            p.add_argument("--roles", required=True)
            p.add_argument("--map", action="append", required=True, help="角色=声库，例如 洛天依=星尘")
            p.add_argument("--chorus", default="合唱")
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
