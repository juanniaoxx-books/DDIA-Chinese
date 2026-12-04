#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并某章的译文分片：脚注全局编号、译者注重排、分片断句拼接。

约定（均可按需调整）：
    work/drafts/chNN.partA.md …        译文分片（从 ## N.x 起笔）
    work/chNN_abstract.md              本章导读正文（不含 !!! abstract 行）
    work/chNN_intro.md                 章首总述段
输出：cN.md（不含术语表，术语统一放 data/glossary.tsv）

用法：
    python scripts/assemble_chapter.py --chapter 5 --parts A,B,C
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
SENT_END = "。！？；：…）】”」』\"'"
BLOCK_START = ("#", "-", "*", ">", "|", "!", chr(96), "~",
               "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.")


def renumber_footnotes(text, start):
    defs = re.findall(r"^\[\^([^\]]+)\]:", text, flags=re.M)
    mapping, n = {}, start
    for label in defs:
        if label not in mapping:
            mapping[label] = n
            n += 1
    return re.sub(r"\[\^([^\]]+)\]", lambda m: "[^%s]" % mapping.get(m.group(1), m.group(1)), text), n


def extract_footnotes(text):
    lines = text.splitlines()
    out, defs, i = [], [], 0
    while i < len(lines):
        if re.match(r"^\[\^[^\]]+\]:", lines[i]):
            block = [lines[i]]
            i += 1
            while i < len(lines) and lines[i].strip() and re.match(r"^(\s{2,}|\t)", lines[i]):
                block.append(lines[i])
                i += 1
            defs.append("\n".join(block))
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out).strip(), defs


def join_pieces(pieces):
    text = pieces[0].rstrip()
    for nxt in pieces[1:]:
        nxt = nxt.lstrip()
        last = text.splitlines()[-1].strip() if text.strip() else ""
        if last and last[-1] not in SENT_END and not nxt.startswith(BLOCK_START):
            sep = " " if re.match(r"[A-Za-z0-9\)\]\x60]", last[-1]) else ""
            text = text + sep + nxt
        else:
            text = text + "\n\n" + nxt
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", type=int, required=True)
    ap.add_argument("--parts", default="A,B,C")
    ap.add_argument("--title", default="")
    ap.add_argument("--en-title", default="")
    args = ap.parse_args()

    book = yaml.safe_load((ROOT / "book.yml").read_text(encoding="utf-8"))
    meta = next(c for c in book["chapters"] if c["num"] == args.chapter)
    title = args.title or meta["zh"]
    en_title = args.en_title or meta["en"]

    pieces, footnotes = [], []
    for key in [p.strip() for p in args.parts.split(",") if p.strip()]:
        p = WORK / "drafts" / ("ch%02d.part%s.md" % (args.chapter, key))
        if not p.exists():
            raise SystemExit("缺少分片：" + str(p))
        text = p.read_text(encoding="utf-8").strip()
        text, defs = extract_footnotes(text)
        footnotes.extend(defs)
        pieces.append(text)

    body = join_pieces(pieces)
    body = re.sub(r"^#\s+第\s*\d+\s*章.*\n", "", body, flags=re.M)
    body = re.sub(r"^!!! abstract.*(?:\n(?:[ \t]{4,}.*|[ \t]*)\n)+", "", body, flags=re.M)
    body = re.sub(r"^## 术语表[\s\S]*$", "", body, flags=re.M)

    def _fix_alt(m):
        alt = m.group(1).replace("[", "").replace("]", "")
        return "![%s](%s)" % (alt, m.group(2))

    body = re.sub(r"!\[([^\n]*?)\]\((images/[^)\s]+)\)", _fix_alt, body)
    body = re.sub(r"示例\s*(\d+-\d+)", r"例 \1", body)
    body = re.sub(r"^## 总结\s*$", "## 小结", body, flags=re.M)

    section_zh = {
        "Handling Node Outages": "处理节点停机",
        "Knowledge, Truth, and Lies": "知识、真相与谎言",
        "Reliability": "可靠性",
        "Problems with Replication Lag": "复制延迟引发的问题",
        "Weak Isolation Levels": "弱隔离级别",
        "Unreliable Networks": "不可靠的网络",
        "Unreliable Clocks": "不可靠的时钟",
        "The end-to-end argument": "端到端论证",
        "Process Pauses": "进程暂停",
        "Response time guarantees": "响应时间保证",
        "Byzantine Faults": "拜占庭故障",
        "Fencing tokens": "隔离令牌",
        "Quorums for reading and writing": "读与写的法定人数",
    }
    for en, zh in section_zh.items():
        body = body.replace("「%s」" % en, "「%s」" % zh)
    body = re.sub(r"^[ \t]*•[ \t]+", "- ", body, flags=re.M)
    body = re.sub(r"^[ \t]*•[ \t]+", "- ", body, flags=re.M)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()

    # 脚注全局重编号：按正文首次引用顺序，跨分片统一（含引用与定义分离的情况）
    labels = [m.group(1) for m in re.finditer(r"\[\^([^\]]+)\](?!:)", body)]
    labels += [re.match(r"^\[\^([^\]]+)\]", d).group(1) for d in footnotes if re.match(r"^\[\^([^\]]+)\]", d)]
    mapping = {}
    for lab in labels:
        if lab not in mapping:
            mapping[lab] = str(len(mapping) + 1)
    body = re.sub(r"\[\^([^\]]+)\]", lambda m: "[^%s]" % mapping.get(m.group(1), m.group(1)), body)
    footnotes = [
        re.sub(r"^\[\^([^\]]+)\]", lambda m: "[^%s]" % mapping.get(m.group(1), m.group(1)), d)
        for d in footnotes
    ]

    counter = [0]

    def renum(m):
        counter[0] += 1
        return '!!! note "注 %d.%d　' % (args.chapter, counter[0])

    body = re.sub(r'!!! note "注 \d+\.\d+　', renum, body)

    abstract_path = WORK / ("ch%d_abstract.md" % args.chapter)
    intro_path = WORK / ("ch%d_intro.md" % args.chapter)
    abstract = abstract_path.read_text(encoding="utf-8").strip() if abstract_path.exists() else ""
    intro = intro_path.read_text(encoding="utf-8").strip() if intro_path.exists() else ""

    abstract_block = ""
    if abstract:
        abstract_block = "!!! abstract \"本章导读\"\n" + "\n".join(
            ("    " + line) if line.strip() else "" for line in abstract.splitlines()
        ) + "\n\n"

    edition = (book.get("book", {}).get("edition") or "").strip()
    edition_note = ("（原书 %s）" % edition) if edition else ""
    text = (
        "# 第%d章 %s\n\n" % (args.chapter, title)
        + "> 原书章节：第 %d 章 %s%s\n" % (args.chapter, en_title, edition_note)
        + "> 术语约定：专业术语首次出现时以「中文（English）」标注，其后按附录术语表统一；SQL、伪代码、变量名、系统名保留原文。\n\n"
        + abstract_block
        + (intro + "\n\n" if intro else "")
        + body
        + "\n\n"
        + "\n\n".join(footnotes)
        + "\n"
    )

    out = ROOT / ("c%d.md" % args.chapter)
    out.write_text(text, encoding="utf-8")
    figs = re.findall(r"!\[[^\n]*\]\((images/ch%02d/[^)\s]+)\)" % args.chapter, text)
    missing = [f for f in figs if not (ROOT / f).exists()]
    print("写入", out, len(text), "字符；脚注", len(footnotes), "图", len(figs), "缺失", missing)


if __name__ == "__main__":
    main()
