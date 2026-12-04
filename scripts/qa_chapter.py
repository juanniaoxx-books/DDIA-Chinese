#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""章节译稿体检：残留英文、图、脚注、标题与空行。用法：python scripts/qa_chapter.py 1"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    n = int(sys.argv[1])
    path = ROOT / ("c%d.md" % n)
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    in_fence = False
    suspicious, figs, heads = [], [], []
    cjk = 0
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("§§§"[:3]) or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        cjk += len(re.findall(r"[\u4e00-\u9fff]", line))
        if re.match(r"^#{1,4} ", s):
            heads.append((i, s))
        for m in re.finditer(r"!\[[^\n]*?\]\(([^)\s]+)\)", line):
            figs.append(m.group(1))
        if not s or s.startswith((">", "|", "!", "<!--", "<")):
            continue
        if re.match(r"^[-*] \[.\]", s):
            continue
        letters = len(re.findall(r"[A-Za-z]{2,}", s))
        cj = len(re.findall(r"[\u4e00-\u9fff]", s))
        if letters >= 14 and cj <= 4:
            suspicious.append((i, s[:100]))

    missing = [f for f in figs if not (ROOT / f).exists()]
    refs = set(re.findall(r"\[\^([^\]]+)\](?!:)", text))
    defs = set(re.findall(r"^\[\^([^\]]+)\]:", text, re.M))
    print("章：", n, "| 汉字：", cjk, "| 标题：", len(heads), "| 图：", len(figs), "| 缺失图：", missing)
    print("脚注引用：", sorted(refs), "定义：", sorted(defs), "差集：", sorted(refs ^ defs))
    blanks = sum(1 for a, b in zip(lines, lines[1:]) if not a.strip() and not b.strip())
    print("连续空行：", blanks)
    if suspicious:
        print("可疑未译行：", len(suspicious))
        for i, s in suspicious[:15]:
            print("  %d: %s" % (i, s))
    else:
        print("可疑未译行：0")


if __name__ == "__main__":
    main()
