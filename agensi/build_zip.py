# -*- coding: utf-8 -*-
r"""Agensi 上架包：检查 + 打 ZIP（12-06，创作者「Agensi 免费技能包」）。

照 Agensi 的规矩先自己查一遍（docs/packaging、review-and-approval）：
  - 每个 SKILL.md 有 frontmatter、name、description
  - 没有可执行文件、没有打包依赖（node_modules / site-packages / 虚拟环境）
  - 脚本里没有 os.system / shell=True / eval / exec / base64 / 网络调用 / 读环境变量
  - 给人看的文字里（README、SKILL.md）没有外部链接
  - 没有「ignore previous instructions」「secretly」这类提示注入的话
  - 每个脚本 < 20 KB；ZIP < 50 MB、文件 < 1000 个
都过了才打包：dist/synthv-cover-toolkit-<版本>.zip（dist 不进仓库）。

    python agensi/build_zip.py
"""
from __future__ import annotations

import pathlib
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
PACK = HERE / "synthv-cover-toolkit"
DIST = HERE.parent / "dist"
BAD_EXT = {".exe", ".dll", ".so", ".dylib", ".bin", ".app", ".dmg", ".msi", ".deb", ".rpm", ".wasm", ".class", ".jar", ".war"}
BAD_CODE = [r"\bos\.system\b", r"shell\s*=\s*True", r"\beval\(", r"\bexec\(", r"\bbase64\b", r"\burllib\b", r"\brequests\b",
            r"\bhttp\.client\b", r"\bsocket\b", r"os\.environ", r"\bsubprocess\b", r"chmod\s+777"]
BAD_TEXT = [r"https?://", r"www\.", r"ignore (all |any )?previous instructions", r"do not tell the user", r"\bsecretly\b"]


def check() -> list[str]:
    fails = []
    files = [p for p in PACK.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    for p in files:
        rel = p.relative_to(PACK).as_posix()
        if p.suffix.lower() in BAD_EXT:
            fails.append(f"{rel}: 可执行文件")
        if any(x in p.parts for x in ("node_modules", "site-packages", ".venv", "venv")):
            fails.append(f"{rel}: 打包了依赖")
        text = p.read_text(encoding="utf-8", errors="replace")
        if p.suffix == ".py":
            if p.stat().st_size > 20000:
                fails.append(f"{rel}: {p.stat().st_size} 字节，超过 20 KB")
            for pat in BAD_CODE:
                if re.search(pat, text):
                    fails.append(f"{rel}: 用了 {pat}")
        if p.suffix in (".md", ".txt", ".json"):
            for pat in BAD_TEXT:
                for m in re.finditer(pat, text, re.I):
                    fails.append(f"{rel}: 「{text[max(0, m.start() - 20):m.end() + 20].strip()}」")
    skills = list(PACK.rglob("SKILL.md"))
    for s in skills:
        t = s.read_text(encoding="utf-8")
        fm = re.match(r"---\n(.*?)\n---\n", t, re.S)
        if not fm or not re.search(r"^name:\s*\S", fm.group(1), re.M) or not re.search(r"^description:\s*\S", fm.group(1), re.M):
            fails.append(f"{s.relative_to(PACK).as_posix()}: frontmatter 缺 name / description")
    if len(files) > 1000:
        fails.append(f"文件太多：{len(files)}")
    print(f"检查：{len(skills)} 个 skill、{len(files)} 个文件")
    return fails


def main() -> int:
    fails = check()
    if fails:
        print("不过：\n  " + "\n  ".join(fails))
        return 1
    ver = re.search(r"^version:\s*(\S+)", (PACK / "skills/export-clipping-fix/SKILL.md").read_text(encoding="utf-8"), re.M).group(1)
    DIST.mkdir(exist_ok=True)
    out = DIST / f"synthv-cover-toolkit-{ver}.zip"
    if out.exists():
        out.unlink()                                   # dist 里自己出的包，重打一份（不进仓库）
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(PACK.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                z.write(p, pathlib.Path("synthv-cover-toolkit") / p.relative_to(PACK))
    size = out.stat().st_size
    print(f"打好：{out}（{size / 1e3:.0f} KB）" + ("" if size < 50e6 else " —— 超过 50 MB！"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
