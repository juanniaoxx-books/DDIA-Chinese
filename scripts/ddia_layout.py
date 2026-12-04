#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DDIA（O'Reilly 版 PDF）版面解析辅助。

这版 PDF 与套件默认假设的教材版式不同：
- 目录为 \"Part I. … / Chapter 1. …\"（章在二级）；
- 页脚在 y≈634，形如 \"10 | Chapter 1: …\" 或 \"Scalability | 11\"；
- 正文 10.5pt MinionPro，节标题 18.9pt、子节 15.8pt MyriadPro-SemiboldCond；
- 脚注 8pt，位于页面底部，正文中以 6.3pt 上标引用；
- 代码 8.9pt UbuntuMono；图题形如 \"Figure 1-1. …\"。
"""
from __future__ import annotations

import re

import pymupdf

CH_RE = re.compile(r"^Chapter\s+(\d+)\.?\s+(.*)$")
CAP_RE = re.compile(r"^(Figure|Table)\s+(\d+)-(\d+)\.?\s*(.*)$")
ROMAN_RE = re.compile(r"^[ivxlc]+\.?$")
FOOTER_ZONE = 80          # 距页面底部多少 pt 内视为页脚
FIG_LABEL = re.compile(r"^\[\[(FIGURE|TABLE)\s+(\d+)-(\d+)\]\]")


def load(path):
    return pymupdf.open(str(path))


def chapters(doc):
    """按目录识别章，返回 num/en/start/end（start、end 为 0 基页号，end 不含）。"""
    chs = []
    for _level, title, page in doc.get_toc():
        m = CH_RE.match((title or "").strip())
        if m:
            chs.append({"num": int(m.group(1)), "en": m.group(2).strip(), "start": page - 1})
    for i, c in enumerate(chs):
        c["end"] = chs[i + 1]["start"] if i + 1 < len(chs) else doc.page_count
    return chs


def blocks(page):
    """把一页拆成文本块（按 y、x 排序），保留 span 的字体/字号/上标信息。"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        lines = []
        for ln in b["lines"]:
            spans = [s for s in ln["spans"] if s.get("text")]
            if spans:
                lines.append(spans)
        if not lines:
            continue
        spans = [s for ln in lines for s in ln]
        out.append({
            "bbox": pymupdf.Rect(b["bbox"]),
            "lines": lines,
            "spans": spans,
            "size": max(s["size"] for s in spans),
            "font": " ".join(s["font"].lower() for s in spans),
        })
    out.sort(key=lambda b: (round(b["bbox"].y0), round(b["bbox"].x0)))
    return out


def plain(block):
    return "".join(s["text"] for ln in block["lines"] for s in ln).strip()


def line_text(spans):
    return "".join(s["text"] for s in spans).replace("\u2010", "-").replace("\u2011", "-")


def is_footer(block, page):
    return block["bbox"].y0 > page.rect.height - FOOTER_ZONE


def is_heading(block):
    return "semiboldcond" in block["font"] and block["size"] >= 12.5


def heading_level(block):
    return 2 if block["size"] >= 17.5 else 3


def is_code(block):
    mono = sum(len(s["text"]) for s in block["spans"] if "mono" in s["font"].lower())
    total = sum(len(s["text"]) for s in block["spans"])
    return total > 0 and mono / total > 0.75


def is_footnote(block, page):
    if block["size"] > 8.6 or block["bbox"].y0 < page.rect.height * 0.68:
        return False
    first = block["spans"][0]["text"].strip()
    return bool(ROMAN_RE.match(first)) or bool(re.match(r"^(i|ii|iii|iv|v|vi|vii|viii|ix|x)\.\s", plain(block)))


def is_caption(block):
    txt = plain(block)
    if not CAP_RE.match(txt):
        return False
    # 正文里的 "Figure 2-4 illustrates ..." 也是以图号开头，但它用正文字号
    if len(txt) > 240:
        return False
    return block["size"] < 10.2 or re.search(r"(^|[-_])it", block["font"])


def prose_above(blocks_, cap, page):
    """图题上方最近的正文段落下边界，用于圈定插图区域、剔除图内文字。"""
    top = page.rect.y0 + 66
    for b in blocks_:
        if b is cap or b["bbox"].y1 > cap["bbox"].y0 - 1:
            continue
        if is_footer(b, page) or is_caption(b) or is_heading(b):
            continue
        txt = plain(b)
        if b["bbox"].width < 0.5 * page.rect.width or len(txt) < 30:
            continue
        if b["size"] < 9.6 or b["size"] > 11.4:
            continue
        top = max(top, b["bbox"].y1 + 3)
    return top


def figure_zones(page):
    """返回 [(no, rect, caption, kind)]：每幅图/表的截图区域与题注。"""
    bs = blocks(page)
    caps = [b for b in bs if is_caption(b) and not is_footer(b, page)]
    zones = []
    prev_bottom = page.rect.y0 + 66
    for cap in caps:
        m = CAP_RE.match(plain(cap))
        no = "%s-%s" % (m.group(2), m.group(3))
        top = max(prev_bottom, prose_above(bs, cap, page))
        rect = pymupdf.Rect(page.rect.x0 + 30, top, page.rect.x1 - 30, cap["bbox"].y0 - 2)
        zones.append({
            "no": no,
            "kind": m.group(1).lower(),
            "rect": rect,
            "caption": m.group(4).strip(),
            "cap_rect": cap["bbox"],
        })
        prev_bottom = cap["bbox"].y1 + 2
    return zones


def tight_figure_rect(page, zone):
    """在图区内收紧到实际绘图/图片/小字标签，避免带入大块空白。"""
    rect = zone["rect"]
    items = []
    for d in page.get_drawings():
        r = d["rect"]
        if r.y1 <= rect.y1 + 2 and r.y0 >= rect.y0 - 2 and r.width > 1 and r.height > 1:
            items.append(r)
    for img in page.get_images(full=True):
        for r in page.get_image_rects(img[0]):
            if r.y1 <= rect.y1 + 2 and r.y0 >= rect.y0 - 2:
                items.append(r)
    for b in blocks(page):
        r = b["bbox"]
        if r.y0 >= rect.y0 and r.y1 <= rect.y1 and b["size"] < 10.2:
            items.append(r)
    if not items:
        return rect
    out = items[0]
    for r in items[1:]:
        out |= r
    out = pymupdf.Rect(out.x0 - 6, out.y0 - 6, out.x1 + 6, out.y1 + 6) & page.rect
    return out
