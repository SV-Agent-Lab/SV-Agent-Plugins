# -*- coding: utf-8 -*-
"""本机配置：程序、模型、声库模板、字体放在哪（每台电脑不一样，所以不放进仓库 / 插件里）。

找配置的顺序：
  1. 环境变量 SV_AGENT_CONFIG 指的文件
  2. ~/.sv-agent/config.json        ← 装插件的人放这里（插件更新不会覆盖、也不会被提交）
  3. worker/cover_config.json        ← 老位置，只给开发机兼容
都没有 → 提示先跑 doctor.py（会照 config.example.json 生成一份、逐项检查）。

没写的项用默认值：线程数 8 / 4；声库默认星尘。spikes 永远是和这份代码一起的那份。
Python 和 Node（mv/scripts/render.ts、mv/vite.config.ts）用的是同一个找法。
"""
from __future__ import annotations

import json
import os
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
EXAMPLE = REPO / "config.example.json"
USER_FILE = pathlib.Path.home() / ".sv-agent" / "config.json"
DEFAULTS = {"default_voice": "星尘", "separation_threads": 8, "basic_pitch_threads": 4, "sv_export_dirs": [], "voices": {}}


def path() -> pathlib.Path | None:
    env = os.environ.get("SV_AGENT_CONFIG")
    for p in ([pathlib.Path(env)] if env else []) + [USER_FILE, HERE / "cover_config.json"]:
        if p.is_file():
            return p
    return None


def load(required: bool = True) -> dict:
    p = path()
    if p is None:
        if required:
            raise SystemExit(f"没有本机配置：先跑  python \"{HERE / 'doctor.py'}\"  （会生成 {USER_FILE} 并逐项检查）")
        return dict(DEFAULTS, spikes=str(REPO / "spikes"))
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg = {**DEFAULTS, **{k: v for k, v in cfg.items() if not k.startswith("_")}}
    cfg["spikes"] = str(REPO / "spikes")                  # 永远用和这份代码一起的那份（不认配置里写的）
    cfg["_file"] = str(p)
    return cfg


def get(key: str, default=None):
    return load(required=False).get(key, default)
