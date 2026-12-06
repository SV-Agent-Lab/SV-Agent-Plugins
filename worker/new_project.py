# -*- coding: utf-8 -*-
r"""建一首歌的项目文件夹（翻唱、PV 都往里写；一版一个 rNN\ 子文件夹，交付过的版本不覆盖）。

    python worker/run.py new_project <工作区文件夹> <歌名> [--source "原曲出处、作者署名"] [--note "一句话"]

写 <工作区>\<歌名>\sv-project.json（和 DSH 里 sv-project 插件建的是同一个格式），再建 素材\（歌词、原曲放这里）。
已经有了就不动，只打印在哪。只用 Python 自带模块。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def main() -> int:
    ap = argparse.ArgumentParser(description="建一首歌的项目文件夹")
    ap.add_argument("workspace")
    ap.add_argument("name")
    ap.add_argument("--source", default="", help="原曲出处、作者署名（投稿简介要用）")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    name = a.name.strip()
    if not name or BAD.search(name) or name.strip(". ") != name:
        raise SystemExit(f"歌名不能当文件夹名：{a.name!r}（去掉 < > : \" / \\ | ? * 和首尾的点、空格）")
    d = pathlib.Path(a.workspace) / name
    f = d / "sv-project.json"
    if f.exists():
        print(f"已经有了：{d}")
        return 0
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    (d / "素材").mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"schema": "sv-agent/project@1", "name": name, "kind": "cover", "created": now, "updated": now,
                             "source": a.source, "status": "刚建", "external": [],
                             "notes": [f"{now}：{a.note}"] if a.note else []}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"建好了：{d}\n  歌词放 {d / '素材'}（一行一句，纯文本）；原曲可以给链接，也可以放本地音频")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
