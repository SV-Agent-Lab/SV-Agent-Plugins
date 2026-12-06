# -*- coding: utf-8 -*-
r"""统一入口：用本机配置里写的 Python 跑某个工具（skill 里都这样调，不用管哪个工具要哪个环境）。

    python worker/run.py <工具> [参数…]
    工具：install（一键安装）· doctor · new_project · cover（翻唱扒谱）· export_check · side_track · harmony（八度和声）
          · pv（曲绘 PV）· spectro（语谱图）· voice_template
只用 Python 自带模块；随便哪个 Python 3.10+ 都能起它，它再换成配置里的那个。
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sv_config  # noqa: E402

TOOLS = {
    "install": "../setup/install.py", "doctor": "doctor.py", "new_project": "new_project.py", "cover": "cover_run.py", "export_check": "export_check.py",
    "side_track": "side_track.py", "harmony": "add_octave_harmony.py", "pv": "pv_quhui.py", "spectro": "spectro_bars.py",
    "voice_template": "voice_template.py",
}
STDLIB_ONLY = {"install", "doctor", "new_project", "voice_template"}      # 这几个不用第三方包：没配置也能跑


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in TOOLS:
        print(__doc__)
        return 2
    tool, args = sys.argv[1], sys.argv[2:]
    script = (HERE / TOOLS[tool]).resolve()
    if tool in STDLIB_ONLY:
        py = sys.executable
    else:
        cfg = sv_config.load()
        py = cfg.get("python") or sys.executable
        if not pathlib.Path(py).exists():
            raise SystemExit(f"本机配置里的 python 不存在：{py}（先跑 python worker/doctor.py）")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.call([py, str(script), *args], env=env)


if __name__ == "__main__":
    raise SystemExit(main())
