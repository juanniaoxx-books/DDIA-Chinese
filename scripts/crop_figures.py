#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 PDF 裁切插图（DDIA / O'Reilly 单栏版式）。

用法：
    python scripts/crop_figures.py --pdf "/path/book.pdf" --chapter 1 [--only 1.1,1.3]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ddia_layout as L  # noqa: E402

DPI = 300


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--chapter", type=int, required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--dpi", type=int, default=DPI)
    args = ap.parse_args()

    doc = L.load(args.pdf)
    ch = next((c for c in L.chapters(doc) if c["num"] == args.chapter), None)
    if not ch:
        raise SystemExit("未找到第 %d 章" % args.chapter)
    out_dir = Path(args.out) if args.out else ROOT / "images" / ("ch%02d" % args.chapter)
    out_dir.mkdir(parents=True, exist_ok=True)
    only = set(x.strip() for x in args.only.split(",") if x.strip())

    done = set()
    count = 0
    for pno in range(ch["start"], ch["end"]):
        page = doc[pno]
        for zone in L.figure_zones(page):
            no = zone["no"]
            if only and no not in only:
                continue
            if no in done:
                continue
            rect = L.tight_figure_rect(page, zone)
            if rect.width < 30 or rect.height < 20:
                print("!! 区域过小", no, "p%d" % (pno + 1), rect)
                continue
            prefix = "fig" if zone["kind"] == "figure" else "tab"
            out = out_dir / ("%s-%s-%s.png" % (prefix, no.split("-")[0], no.split("-")[1]))
            pix = page.get_pixmap(clip=rect, dpi=args.dpi)
            pix.save(out)
            done.add(no)
            count += 1
            print("%-6s p%-4d -> %-18s %dx%d" % (no, pno + 1, out.name, pix.width, pix.height))
    print("完成", count, "张；未裁：", sorted(set(only) - done) if only else [])


if __name__ == "__main__":
    main()
