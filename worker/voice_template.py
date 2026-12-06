# -*- coding: utf-8 -*-
r"""给一个声库生成翻唱用的模板工程（人声轨 + 伴奏轨 + 原曲人声参考轨，没有音符），可以顺手写进本机配置的 voices。

最稳的做法：在 SV 里用这个声库随便建一条轨、存一个 .svp，从它抄声库设置（声库名、语言、版本、唱法参数都照你电脑上的）：
    python worker/voice_template.py --name 海伊 --from <你存的.svp> [--track <那条轨的名字>] --write-config
也可以直接写声库名（不确定版本号就用上面那种）：
    python worker/voice_template.py --name 星尘 --db "MEDIUM5·Stardust" --language mandarin --backend SVR3 --version 110 --write-config

模板默认写到 ~/.sv-agent/templates/<名字>.svp；骨架是 worker/templates/skeleton.svp（SV Studio 2 的工程格式，没有任何歌的信息）。
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys
import uuid

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sv_config  # noqa: E402

SKELETON = HERE / "templates" / "skeleton.svp"
ACCOMP, REF = "伴奏", "原曲人声（分离，参考，静音）"
COPY_KEYS = ("database", "dictionary", "voice", "voicePresetName")


def load(p: pathlib.Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8").rstrip("\x00"))


def main() -> int:
    ap = argparse.ArgumentParser(description="给一个声库生成翻唱模板")
    ap.add_argument("--name", required=True, help="你叫它什么（翻唱时 --voice 用这个名字），例如 星尘")
    ap.add_argument("--from", dest="src", help="你用这个声库存过的 .svp（推荐）")
    ap.add_argument("--track", help="--from 那个工程里用这个声库的轨名（不给：第一条有声库的轨）")
    ap.add_argument("--db", help="声库名（SV 工程里 database.name），例如 MEDIUM5·Stardust")
    ap.add_argument("--language", default="mandarin")
    ap.add_argument("--backend", default="SVR3")
    ap.add_argument("--version", default="100", help="声库版本号（database.version）")
    ap.add_argument("--out", help="模板写到哪（默认 ~/.sv-agent/templates/<名字>.svp）")
    ap.add_argument("--write-config", action="store_true", help="把这个声库写进本机配置的 voices（已有同名的就停）")
    a = ap.parse_args()
    sk = load(SKELETON)
    voice = sk["tracks"][0]
    if a.src:
        src = load(pathlib.Path(a.src))
        cands = [t for t in src["tracks"] if (a.track is None or t["name"] == a.track) and t["mainRef"].get("database", {}).get("name")]
        if not cands:
            raise SystemExit(f"{a.src} 里找不到{'轨「' + a.track + '」' if a.track else '用了声库的轨'}：{[t['name'] for t in src['tracks']]}")
        for k in COPY_KEYS:
            if k in cands[0]["mainRef"]:
                voice["mainRef"][k] = copy.deepcopy(cands[0]["mainRef"][k])
    elif a.db:
        voice["mainRef"]["database"].update(name=a.db, language=a.language, backendType=a.backend, version=str(a.version))
    else:
        raise SystemExit("要给 --from <工程.svp>（推荐）或 --db <声库名>")
    db = voice["mainRef"]["database"]["name"]
    voice["name"] = f"人声（{db}，模板）"
    sk["uuid"] = str(uuid.uuid4())
    for t in sk["tracks"]:
        t["mainGroup"]["uuid"] = str(uuid.uuid4())
        t["mainRef"]["groupID"] = t["mainGroup"]["uuid"]
        t["mainRef"]["uuid"] = str(uuid.uuid4())
    out = pathlib.Path(a.out) if a.out else sv_config.USER_FILE.parent / "templates" / f"{a.name}.svp"
    if out.exists():
        raise SystemExit(f"{out} 已经有了 —— 换个 --out，或者先把旧的挪走")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sk, ensure_ascii=False), encoding="utf-8")
    entry = {"base": out.as_posix(), "voice_track": voice["name"], "accomp_track": ACCOMP, "ref_track": REF}
    print(f"模板：{out}\n  人声轨「{voice['name']}」· 声库 {db}（{voice['mainRef']['database'].get('language')}、"
          f"{voice['mainRef']['database'].get('backendType')} {voice['mainRef']['database'].get('version')}）")
    if a.write_config:
        p = sv_config.path()
        if p is None:
            raise SystemExit("还没有本机配置：先跑 python worker/doctor.py --init")
        cfg = json.loads(p.read_text(encoding="utf-8"))
        if a.name in cfg.setdefault("voices", {}):
            raise SystemExit(f"{p} 里已经有声库「{a.name}」：没改（要换就先删掉那一项）")
        cfg["voices"][a.name] = entry
        p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"写进了 {p} 的 voices：翻唱时用 --voice {a.name}")
    else:
        print("要用它就把这段加进本机配置的 voices：\n" + json.dumps({a.name: entry}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
