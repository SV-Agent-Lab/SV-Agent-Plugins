# -*- coding: utf-8 -*-
"""basic-pitch 在人声分轨上的原样输出（多声部）—— 挑八度（pick_octave）拿它当第二个裁判：同一时刻听到了哪几个音高。
直接调 basic-pitch（Spotify，Apache-2.0）的 predict：音符事件 (起, 止, 音高, 强度, 弯音) → [{pitch, start, end, velocity}]，
起止取到毫秒、强度 × 127 取整、按起点排（12-06：以前借 SynthVCopilot pi-audio 的同一个包装，换成直接调，输出逐个一样）。
低优先级 + 限制 TensorFlow 线程（09-30 创作者说过「好卡啊」）；已有就不写。

    <装了 basic-pitch 的 python> bp_raw.py <人声.wav> <输出.json> [线程数，默认 4]
"""
from __future__ import annotations

import contextlib
import ctypes
import json
import os
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8")


def extract_notes(path: str) -> list[dict]:
    from basic_pitch.inference import predict
    with contextlib.redirect_stdout(sys.stderr):          # basic-pitch 往 stdout 打进度
        _, _, events = predict(path)
    notes = [{"pitch": int(p), "start": round(float(s), 3), "end": round(float(e), 3), "velocity": int(a * 127)}
             for (s, e, p, a, _bends) in events]
    notes.sort(key=lambda n: n["start"])
    return notes


def main(src: str, dst: str, threads: str = "4") -> int:
    if pathlib.Path(dst).exists():
        raise SystemExit(f"{dst} 已经有了")
    if sys.platform == "win32":
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        k32.SetPriorityClass(k32.GetCurrentProcess(), 0x00004000)   # BELOW_NORMAL_PRIORITY_CLASS
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
    os.environ["TF_NUM_INTRAOP_THREADS"] = threads
    os.environ["TF_NUM_INTEROP_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = threads
    keep = extract_notes(src)
    pathlib.Path(dst).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(dst).write_text(json.dumps(keep, ensure_ascii=False), encoding="utf-8")
    print(f"basic-pitch 原样输出 {len(keep)} 个音 → {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:4]))
