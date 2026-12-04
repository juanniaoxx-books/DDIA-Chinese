#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一章英文原文切成若干翻译分片。

两种用法：
    # 按小节自动切（推荐）：每片不超过 --max-chars 字符
    python scripts/split_chapter.py --chapter 5 --max-chars 32000

    # 按页码手工切（兼容旧用法）
    python scripts/split_chapter.py --chapter 5 --spec "A:173-190:...;B:191-205:..."

输出：work/src/chNN.partA.en.txt …
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def pages_of(text):
    ps = [int(x) for x in re.findall(r"<!-- p(\d+) -->", text)]
    return (min(ps), max(ps)) if ps else (0, 0)


def spec_parts(chapter, spec):
    src = (ROOT / "work" / "src" / ("ch%02d.en.txt" % chapter)).read_text(encoding="utf-8")
    chunks = re.split(r"\n<!-- p(\d+) -->\n", src)
    page_map = {int(chunks[i]): chunks[i + 1] for i in range(1, len(chunks) - 1, 2)}
    for item in spec.split(";"):
        item = item.strip()
        if not item:
            continue
        key, rng, desc = item.split(":", 2)
        a, b = [int(x) for x in rng.split("-")]
        body = "\n".join("\n<!-- p%d -->\n%s" % (p, page_map[p]) for p in range(a, b + 1) if p in page_map)
        text = "# Chapter %d — Part %s (%s)\n\nPages p%d–p%d.\n\n%s" % (chapter, key, desc, a, b, body)
        out = ROOT / "work" / "src" / ("ch%02d.part%s.en.txt" % (chapter, key))
        out.write_text(text, encoding="utf-8")
        print("part", key, "p%d-p%d" % (a, b), len(text), "字符")


def auto_parts(chapter, max_chars):
    path = ROOT / "work" / "src" / ("ch%02d.en.txt" % chapter)
    src = path.read_text(encoding="utf-8")
    src = re.sub(r"\A# Chapter.*?\n\nSource:.*?\n\n", "", src, flags=re.S)
    lines = src.splitlines()

    blocks, cur = [], []
    for line in lines:
        if re.match(r"^#{2,3} ", line) and cur:
            blocks.append("\n".join(cur).strip())
            cur = [line]
        else:
            cur.append(line)
    if cur:
        blocks.append("\n".join(cur).strip())

    # 过大的块再按空行（段落）切
    flat = []
    for b in blocks:
        if len(b) <= max_chars:
            flat.append(b)
            continue
        paras = re.split(r"\n\s*\n", b)
        buf = ""
        for p in paras:
            if buf and len(buf) + len(p) > max_chars:
                flat.append(buf.strip())
                buf = p
            else:
                buf = (buf + "\n\n" + p) if buf else p
        if buf.strip():
            flat.append(buf.strip())

    parts, buf = [], ""
    for b in flat:
        if buf and len(buf) + len(b) + 2 > max_chars:
            parts.append(buf.strip())
            buf = b
        else:
            buf = (buf + "\n\n" + b) if buf else b
    if buf.strip():
        parts.append(buf.strip())

    keys = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for i, body in enumerate(parts):
        key = keys[i] if i < len(keys) else "P%d" % (i + 1)
        a, b = pages_of(body)
        secs = [ln.lstrip("# ").strip() for ln in body.splitlines() if re.match(r"^## ", ln)]
        head = "# Chapter %d — Part %s\n\nPages p%d–p%d. Sections: %s\n\n" % (
            chapter, key, a, b, " / ".join(secs) or "（接续）")
        out = ROOT / "work" / "src" / ("ch%02d.part%s.en.txt" % (chapter, key))
        out.write_text(head + body + "\n", encoding="utf-8")
        print("part", key, "p%d-p%d" % (a, b), len(body), "字符", "|", " / ".join(secs)[:80])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", type=int, required=True)
    ap.add_argument("--spec", default="")
    ap.add_argument("--max-chars", type=int, default=32000)
    args = ap.parse_args()
    if args.spec:
        spec_parts(args.chapter, args.spec)
    else:
        auto_parts(args.chapter, args.max_chars)


if __name__ == "__main__":
    main()
