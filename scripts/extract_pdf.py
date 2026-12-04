#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从原书 PDF 抽取某一章英文正文（DDIA / O'Reilly 版式）。

用法：
    python scripts/extract_pdf.py --chapter 1 --pdf "/path/book.pdf"
    python scripts/extract_pdf.py --list

输出（默认 work/src/）：
    chNN.en.txt        正文（Markdown，含 <!-- pNNN --> 页标记、标题、脚注、图题占位）
    chNN.figures.json  插图/表格题注清单
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PDF = os.environ.get("BOOK_PDF", "")
sys.path.insert(0, str(ROOT / "scripts"))

import ddia_layout as L  # noqa: E402

STOP_HEADINGS = {"references", "bibliography", "index", "glossary", "colophon"}


def style_of(span):
    font = span["font"].lower()
    size = span["size"]
    flags = span.get("flags", 0)
    if size < 8.6 and (flags & 1 or L.ROMAN_RE.match(span["text"].strip() or "")):
        return "sup"
    if "mono" in font:
        return "mono"
    if "bold" in font or "semibold" in font:
        return "bold"
    if re.search(r"(^|[-_])it$", font) or "italic" in font:
        return "italic"
    return "normal"


def line_groups(spans):
    groups = []
    for s in spans:
        t = s["text"]
        if not t:
            continue
        cat = style_of(s)
        if cat == "sup":
            label = t.strip()
            if label:
                groups.append(["normal", "[^%s]" % label])
            continue
        if groups and groups[-1][0] == cat:
            groups[-1][1] += t
        else:
            groups.append([cat, t])
    return groups


def render_groups(groups):
    out = []
    for cat, t in groups:
        core = t.strip()
        if not core:
            out.append(t)
            continue
        lead = t[:1] if t[:1].isspace() else ""
        trail = t[-1:] if t[-1:].isspace() else ""
        if cat == "mono":
            out.append(lead + "`" + core + "`" + trail)
        elif cat == "italic":
            out.append(lead + "*" + core + "*" + trail)
        elif cat == "bold":
            out.append(lead + "**" + core + "**" + trail)
        else:
            out.append(t)
    return "".join(out)


def join_lines(lines):
    """把 PDF 的视觉行拼成段落；行尾 U+2010/U+00AD/ASCII 连字符视为断词。"""
    seq = []
    prev_tail = ""
    for spans in lines:
        raw = "".join(s["text"] for s in spans)
        if not raw.strip():
            continue
        groups = line_groups(spans)
        if not groups:
            continue
        if not seq:
            seq = [list(g) for g in groups]
            prev_tail = raw.rstrip()
            continue
        if prev_tail.endswith(("\u2010", "\u00ad")):
            seq[-1][1] = seq[-1][1].rstrip("-\u2010\u2011\u00ad")
            sep = ""
        elif prev_tail.endswith("-"):
            sep = ""
        else:
            sep = " "
        for cat, t in groups:
            if seq[-1][0] == cat:
                seq[-1][1] += sep + t
            else:
                seq.append([cat, sep + t])
        prev_tail = raw.rstrip()
    return render_groups(seq).replace("\u2010", "-").replace("\u2011", "-")


def render_code(block):
    first_x = block["bbox"].x0
    rows = []
    for spans in block["lines"]:
        raw = "".join(s["text"] for s in spans).rstrip()
        if not raw.strip():
            rows.append("")
            continue
        x0 = min(s["bbox"][0] for s in spans)
        size = max(s["size"] for s in spans)
        indent = max(0, int(round((x0 - first_x) / (size * 0.60))))
        rows.append(" " * indent + raw)
    text = "\n".join(rows).strip("\n")
    lang = "sql" if re.search(r"\b(SELECT|FROM|WHERE|JOIN|CREATE|INSERT|UPDATE|DELETE|BEGIN|COMMIT)\b", text) else "text"
    return "```" + lang + "\n" + text + "\n```"


def render_footnote(block):
    out = ""
    for spans in block["lines"]:
        raw = "".join(s["text"] for s in spans)
        if not raw.strip():
            continue
        if not out:
            out = raw.strip()
        elif out.endswith(("\u2010", "\u00ad")):
            out = out[:-1] + raw.strip()
        elif out.endswith("-"):
            out = out[:-1] + raw.strip()
        else:
            out = out + " " + raw.strip()
    out = out.replace("\u2010", "-").replace("\u2011", "-")
    m = re.match(r"^([ivxlc]+)\.\s*(.*)$", out)
    if m:
        return "[^%s]: %s" % (m.group(1), m.group(2))
    return out


def chapter_body(doc, ch, out_dir):
    import pymupdf

    pages = []
    figures = []
    stop = False
    for pno in range(ch["start"], ch["end"]):
        if stop:
            break
        page = doc[pno]
        bs = L.blocks(page)
        zones = L.figure_zones(page)
        for z in zones:
            figures.append({"no": z["no"], "kind": z["kind"], "caption": z["caption"], "page": pno + 1})
        zone_rects = [z["rect"] for z in zones]

        def in_zone(b):
            c = pymupdf.Point((b["bbox"].x0 + b["bbox"].x1) / 2, (b["bbox"].y0 + b["bbox"].y1) / 2)
            return any(r.contains(c) for r in zone_rects)

        parts = ["<!-- p%d -->" % (pno + 1)]
        for b in bs:
            if L.is_footer(b, page):
                continue
            if pno == ch["start"] and b["bbox"].y1 < 265:
                continue
            if in_zone(b):
                continue
            if L.is_caption(b):
                m = L.CAP_RE.match(L.plain(b))
                kind = "FIGURE" if m.group(1) == "Figure" else "TABLE"
                cap = join_lines(b["lines"]).strip("*_ ")
                cap = re.sub(r"^(Figure|Table)\s+\d+-\d+\.\s*", "", cap)
                parts.append("\n[[%s %s-%s]] %s\n" % (kind, m.group(2), m.group(3), cap))
                continue
            if L.is_heading(b):
                title = L.plain(b).replace("\u2010", "-")
                if title.strip().lower() in STOP_HEADINGS:
                    stop = True
                    break
                parts.append("\n%s %s\n" % ("#" * L.heading_level(b), title))
                continue
            if L.is_footnote(b, page):
                parts.append("\n" + render_footnote(b) + "\n")
                continue
            if L.is_code(b):
                parts.append("\n" + render_code(b) + "\n")
                continue
            text = join_lines(b["lines"])
            if not text.strip():
                continue
            first = b["spans"][0]["text"].strip()
            if first == "•":
                text = "- " + text.lstrip("• ").strip()
            elif re.match(r"^\d+\.$", first):
                text = first + " " + text[len(first):].strip()
            parts.append("\n" + text + "\n")
        pages.append("\n".join(parts).strip())

    header = "# Chapter %d — %s\n\nSource: p%d–p%d\n\n" % (
        ch["num"], ch["en"], ch["start"] + 1, ch["end"])
    body = header + "\n\n".join(pages)
    (out_dir / ("ch%02d.en.txt" % ch["num"])).write_text(body, encoding="utf-8")
    (out_dir / ("ch%02d.figures.json" % ch["num"])).write_text(
        json.dumps(figures, ensure_ascii=False, indent=1), encoding="utf-8")
    return body, figures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", default=DEFAULT_PDF, help="原书 PDF 路径")
    ap.add_argument("--chapter", type=int, help="章号")
    ap.add_argument("--out", default=str(ROOT / "work" / "src"), help="输出目录")
    ap.add_argument("--list", action="store_true", help="列出章节")
    args = ap.parse_args()

    if not args.pdf:
        print("请用 --pdf 指定 PDF，或设置环境变量 BOOK_PDF")
        return 2
    pdf = Path(args.pdf)
    if not pdf.exists():
        print("找不到 PDF：", pdf)
        return 2
    doc = L.load(pdf)
    chs = L.chapters(doc)
    if args.list:
        for c in chs:
            print("%-2d %-52s p%d-p%d" % (c["num"], c["en"], c["start"] + 1, c["end"]))
        return 0
    if not args.chapter:
        print("请用 --chapter 指定章号")
        return 2
    ch = next((c for c in chs if c["num"] == args.chapter), None)
    if not ch:
        print("未找到第 %d 章" % args.chapter)
        return 2
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    body, figures = chapter_body(doc, ch, out_dir)
    print("章节：Chapter %d %s  p%d-p%d" % (ch["num"], ch["en"], ch["start"] + 1, ch["end"]))
    print("正文：%s（%d 字符）" % (out_dir / ("ch%02d.en.txt" % ch["num"]), len(body)))
    print("图题：%d 条" % len(figures))
    for f in figures:
        print("   %-6s %-6s p%-4s %s" % (f["no"], f["kind"], f["page"], f["caption"][:60]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
