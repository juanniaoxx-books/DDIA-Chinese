#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 DDIA 正文里的自然语言引用变成可点击的站内链接。

本书译文里的引用多写作「第 9 章」「第 251 页「可串行化」」「图 7-5」
「例 7-1」「表 3-1」，并保留了许多用粗体写的四层小标题。这个脚本在
build_site.py 和 split_sections.py 之后运行：

* 把独立的 ``**小标题**`` 变成带显式 id 的小标题，补出可定位锚点；
* 给图、表、例的题注加 id；
* 把章、节、图、表、例的自然语言引用改写为 Markdown 站内链接。

它是幂等的构建后处理，只改 docs/chapters 下的生成文件，不改原稿。
"""
from __future__ import annotations

import posixpath
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHAPTERS = DOCS / "chapters"

PSEUDO_HEADING_RE = re.compile(r"^\*\*(?=\S)([^\n]*?\S)\*\*[ \t]*$")
HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]+\{#([^}\s]+)\}[ \t]*$", re.M)
FIGURE_RE = re.compile(r"<figure\b[^>]*>.*?</figure>", re.S)
FIGURE_CAPTION_RE = re.compile(
    r"<figcaption\b[^>]*>\s*图\s*(\d+)\s*[-–—]\s*(\d+)"
)
TABLE_CAPTION_RE = re.compile(r"^\*(?P<text>表\s*(\d+)\s*[-–—]\s*(\d+)[^*\n]*)\*[ \t]*$")
EXAMPLE_CAPTION_RE = re.compile(r"^\*(?P<text>例\s*(\d+)\s*[-–—]\s*(\d+)[^*\n]*)\*[ \t]*$")

PAGE_TITLE_AFTER_RE = re.compile(
    r"第\s*(\d+)\s*页\s*(?:的\s*)?[「“\"](?P<title>[^」”\"\n]+)[」”\"]"
)
PAGE_REF_RE = re.compile(r"第\s*(\d+)\s*页")
CHAPTER_RE = re.compile(r"第\s*(\d+)\s*章")
FIGURE_REF_RE = re.compile(r"图\s*(\d+)\s*[-–—]\s*(\d+)")
TABLE_REF_RE = re.compile(r"表\s*(\d+)\s*[-–—]\s*(\d+)")
EXAMPLE_REF_RE = re.compile(r"例\s*(\d+)\s*[-–—]\s*(\d+)")

# 页面内需要保护、不参与自然语言引用匹配的片段：行内代码、既有链接、
# 原始 HTML 标签和脚注标记。
PROTECT_RE = re.compile(
    r"`+[^`\n]*`+|!?\[[^\]\n]*\]\([^)\n]*\)|<[^>]+>|\[\^[^\]]+\]"
)


# 译文在不同位置使用过略有差异的称呼。键和值都是原始标题（不含引号）。
REFERENCE_ALIASES = {
    "没有脏写": "不会出现脏写",
    "最后写入者胜（丢弃并发写入）": "最后写入者胜（丢弃并发写）",
    "把所有数据都保存在内存中": "把一切放在内存中",
    "实现快照隔离": "快照隔离的实现",
    "幻读导致的写倾斜": "造成写倾斜的幻读",
    "复制延迟带来的问题": "复制延迟引发的问题",
    "让 B 树变得可靠": "让 B 树可靠",
    "处理节点宕机": "处理节点停机",
    "处理节点故障": "处理节点停机",
    "复制延迟问题": "复制延迟引发的问题",
    "复制延迟导致的问题": "复制延迟引发的问题",
    "复制延迟的问题": "复制延迟引发的问题",
    "用于排序事件的时间戳": "为事件排序的时间戳",
    "当今的关系数据库与文档数据库": "关系数据库与文档数据库的现状",
    "数据库的端到端论点": "数据库的端到端论证",
    "单对象与多对象操作": "单对象操作与多对象操作",
    "跨渠道的时序依赖": "跨信道的时序依赖",
    "分布式事务实践": "分布式事务在实践中",
    "实践中的分布式事务": "分布式事务在实践中",
    "分布式事务的实践": "分布式事务在实践中",
    "为应用演化重新处理数据": "为应用演化而重新处理数据",
    "派生数据与分布式事务": "派生数据与分布式事务之别",
    "流-表连接（用流补充数据）": "流-表连接（流充实）",
    "重新审视原子提交": "再谈原子提交",
    "支持离线操作的客户端": "客户端离线运行",
    "为捕获因果性而对事件排序": "为事件排序以捕获因果性",
    "比较 Hadoop 与分布式数据库": "Hadoop 与分布式数据库的比较",
    "设置新从节点": "建立新的从节点",
    "设置新的从节点": "建立新的从节点",
    "星形与雪花形：分析用模式": "星形与雪花：面向分析的模式",
    "用全序广播实现线性一致存储": "用全序广播实现线性一致的存储",
    "实际的串行执行": "实际串行执行",
    "消息传递数据流": "经由消息传递的数据流",
    "消息传递的数据流": "经由消息传递的数据流",
    "不可靠网络": "不可靠的网络",
    "示例：分析用户活动事件": "示例：用户活动事件的分析",
    "SSTable 与 LSM 树": "SSTable 与 LSM-Tree",
    "Byzantine Faults": "拜占庭故障",
    "比较 B 树与 LSM-Tree": "比较 B 树与 LSM 树",
    "文档数据库是否在重蹈历史覆辙？": "文档数据库是否在重蹈历史？",
    "最后写入者胜": "最后写入者胜（丢弃并发写）",
    "从事件日志派生当前状态": "从事件日志导出当前状态",
    "保持系统同步": "让系统保持同步",
    "幂等": "幂等性",
    "连接的时间依赖性": "连接对时间的依赖",
    "序号排序": "序列号排序",
    "读也是事件": "读取也是事件",
    "实时": "实时真的名副其实吗？",
    "TCP 与 UDP 之别": "TCP 与 UDP",
}

# 有些标题在书里出现不止一次。按原书页码/章节确认后的消歧结果。
# 值是 (章节目录名, 该章内第几个候选，从 0 起)。
PAGE_DISAMBIGUATION = {
    ("容错", "422"): ("ch10", 0),
    ("容错", "476"): ("ch11", 0),
    ("多数据中心运行", "168"): ("ch05", 0),
}


def normalize_title(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    for mark in "『』「」“”":
        text = text.replace(mark, "")
    return re.sub(r"[\s\W_]+", "", text)


def plain_heading(text: str) -> str:
    text = re.sub(r"\\(.)", r"\1", text)
    text = re.sub(r"[`*_]", "", text)
    return text.strip()


def slugify(text: str, used: set[str]) -> str:
    """与 build_site.py 的 make_slug 保持同一种中文友好片段风格。"""
    slug = text.lower().strip()
    slug = re.sub(r"\s+", "-", slug)
    slug = re.sub(r"[^\w\-]", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-") or "section"
    candidate = slug
    number = 2
    while candidate in used:
        candidate = "%s-%d" % (slug, number)
        number += 1
    used.add(candidate)
    return candidate


def fence_toggle(line: str, fence: str | None):
    stripped = line.lstrip()
    if stripped.startswith("```") or stripped.startswith("~~~"):
        marker = stripped[0]
        if fence is None:
            return marker
        if fence == marker:
            return None
    return fence


def id_set(text: str) -> set[str]:
    return set(re.findall(r"\{#([^}\s]+)\}", text)) | set(
        re.findall(r'\bid="([^"]+)"', text)
    )


def chapter_slug(path: Path) -> str:
    rel = path.relative_to(CHAPTERS)
    if len(rel.parts) == 1:
        return path.stem
    return rel.parts[0]


def convert_pseudo_headings(path: Path, text: str):
    """把独立的粗体小标题转成小标题并返回 (新文本, 自动锚点集合)。"""
    is_split_page = path.parent != CHAPTERS
    level = "###" if is_split_page else "####"
    used = id_set(text)
    lines = text.splitlines(keepends=True)
    out = []
    anchors = set()
    fence = None
    for line in lines:
        fence = fence_toggle(line, fence)
        if fence is None:
            body = line.rstrip("\r\n")
            match = PSEUDO_HEADING_RE.match(body)
            if match:
                title = match.group(1).strip()
                anchor = slugify(title, used)
                out.append("%s %s {#%s}%s" % (level, title, anchor, line[len(body):]))
                anchors.add(anchor)
                continue
        out.append(line)
    return "".join(out), anchors


def add_figure_ids(path: Path, text: str):
    """给所有 <figure> 加 id，返回新文本和 (数字键(a,b), 锚点) 列表。"""
    used = id_set(text)
    targets = []

    def update(match):
        block = match.group(0)
        caption = FIGURE_CAPTION_RE.search(block)
        if not caption:
            return block
        a, b = caption.group(1), caption.group(2)
        opening = re.match(r"<figure\b[^>]*>", block)
        if not opening:
            return block
        tag = opening.group(0)
        existing = re.search(r'\bid="([^"]+)"', tag)
        if existing:
            anchor = existing.group(1)
        else:
            anchor = "fig-%s-%s" % (a, b)
            if anchor in used:
                anchor = slugify(anchor, used)
            else:
                used.add(anchor)
            tag = tag[:-1] + ' id="%s">' % anchor
            block = tag + block[opening.end():]
        targets.append(((a, b), anchor))
        return block

    return FIGURE_RE.sub(update, text), targets


def add_caption_anchors(path: Path, text: str):
    """给 *表 …* / *例 …* 题注前加独立锚点。"""
    used = id_set(text)
    pattern = TABLE_CAPTION_RE
    kind = "tbl"
    lines = text.splitlines(keepends=True)
    out = []
    targets = []
    for line in lines:
        body = line.rstrip("\r\n")
        match = pattern.match(body)
        if not match:
            out.append(line)
            continue
        a, b = match.group(2), match.group(3)
        anchor = "%s-%s-%s" % (kind, a, b)
        if anchor in used:
            out.append(line)
            targets.append(((a, b), anchor))
            continue
        used.add(anchor)
        ending = line[len(body):]
        out.append('<a id="%s"></a>%s%s' % (anchor, ending or "\n", line))
        targets.append(((a, b), anchor))
    if kind == "tbl":
        # 例的题注与表题注形式相同，用同一遍扫描接着处理（避免重复插入）。
        text2 = "".join(out)
        used2 = id_set(text2)
        out = []
        example_targets = []
        for line in text2.splitlines(keepends=True):
            body = line.rstrip("\r\n")
            match = EXAMPLE_CAPTION_RE.match(body)
            if not match:
                out.append(line)
                continue
            a, b = match.group(2), match.group(3)
            anchor = "ex-%s-%s" % (a, b)
            if anchor in used2:
                out.append(line)
                example_targets.append(((a, b), anchor))
                continue
            used2.add(anchor)
            ending = line[len(body):]
            out.append('<a id="%s"></a>%s%s' % (anchor, ending or "\n", line))
            example_targets.append(((a, b), anchor))
        return "".join(out), targets, example_targets
    return "".join(out), targets, []


def relative_link(current: Path, target: Path, anchor: str = "") -> str:
    current_rel = current.relative_to(DOCS).as_posix()
    target_rel = target.relative_to(DOCS).as_posix()
    rel = posixpath.relpath(target_rel, posixpath.dirname(current_rel) or ".")
    return rel + (("#" + anchor) if anchor else "")


def markdown_link(label: str, href: str) -> str:
    label = label.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
    return "[%s](%s)" % (label, href)


def resolve_title(title: str, page: str, current_chapter: str, by_title):
    key = normalize_title(REFERENCE_ALIASES.get(title, title))
    candidates = by_title.get(key, [])
    if not candidates:
        return None
    disambiguate = PAGE_DISAMBIGUATION.get((title, str(page)))
    if disambiguate is not None:
        chapter, occurrence = disambiguate
        scoped = [c for c in candidates if c["chapter"] == chapter]
        if len(scoped) > occurrence:
            return scoped[occurrence]
    same_chapter = [c for c in candidates if c["chapter"] == current_chapter]
    if len(same_chapter) == 1:
        return same_chapter[0]
    candidates = same_chapter or candidates
    headings = [c for c in candidates if not c["pseudo"]]
    if len(headings) == 1:
        return headings[0]
    return candidates[0]


def linkify_plain(text: str, path: Path, by_title, figures, tables, examples, chapter_pages, stats):
    """为一小段未受保护的 Markdown 文本插入链接。"""
    chapter = chapter_slug(path)
    claims = []

    # 页+标题引用：先匹配「第 N 页「标题」」。
    for match in PAGE_TITLE_AFTER_RE.finditer(text):
        page, title = match.group(1), match.group("title")
        target = resolve_title(title, page, chapter, by_title)
        if target:
            claims.append(
                (match.start("title"), match.end("title"), title,
                 relative_link(path, target["path"], target["anchor"]))
            )
            stats["page_title"] += 1
        else:
            stats["unresolved"] += 1

    # 标题在前的写法形如「标题」（第 N 页）/「标题」一节，原书第 N 页。
    # 对每个没有紧跟标题的页引用，取它前面最近的引号标题；限制中间不能
    # 跨句，避免把前面句子里与页码无关的专名误当成这一页的标题。
    for match in PAGE_REF_RE.finditer(text):
        after = text[match.end():]
        if re.match(r"\s*(?:的\s*)?[「“\"]", after):
            continue
        base = max(0, match.start() - 80)
        before = text[base:match.start()]
        close = max(before.rfind("」"), before.rfind("”"), before.rfind("\""))
        if close < 0:
            continue
        opening = max(
            before.rfind("「", 0, close),
            before.rfind("“", 0, close),
            before.rfind("\"", 0, close),
        )
        if opening < 0:
            continue
        between = before[close + 1:]
        if len(between) > 30 or "。" in between or "\n" in between:
            continue
        title, page = before[opening + 1:close], match.group(1)
        target = resolve_title(title, page, chapter, by_title)
        if target:
            claims.append(
                (base + opening + 1, base + close, title,
                 relative_link(path, target["path"], target["anchor"]))
            )
            stats["page_title"] += 1
        else:
            stats["unresolved"] += 1

    def occupied(start, end):
        return any(start < c[1] and c[0] < end for c in claims)

    for match in CHAPTER_RE.finditer(text):
        if occupied(match.start(), match.end()):
            continue
        target = chapter_pages.get(str(int(match.group(1))))
        if target and target.exists():
            claims.append((match.start(), match.end(), match.group(0),
                           relative_link(path, target)))
            stats["chapter"] += 1
    for label, pattern, target_map, stat in (
        ("图", FIGURE_REF_RE, figures, "figure"),
        ("表", TABLE_REF_RE, tables, "table"),
        ("例", EXAMPLE_REF_RE, examples, "example"),
    ):
        for match in pattern.finditer(text):
            if occupied(match.start(), match.end()):
                continue
            key = (str(int(match.group(1))), str(int(match.group(2))))
            target = target_map.get(key)
            if target:
                target_path, anchor = target
                claims.append((match.start(), match.end(), match.group(0),
                               relative_link(path, target_path, anchor)))
                stats[stat] += 1

    if not claims:
        return text
    claims.sort(key=lambda c: c[0])
    result = []
    cursor = 0
    for start, end, label, href in claims:
        result.append(text[cursor:start])
        result.append(markdown_link(label, href))
        cursor = end
    result.append(text[cursor:])
    return "".join(result)


def linkify_line(line: str, path: Path, **context) -> str:
    if line.lstrip().startswith(("#", "<")):
        return line
    if TABLE_CAPTION_RE.match(line.rstrip("\r\n")) or EXAMPLE_CAPTION_RE.match(line.rstrip("\r\n")):
        return line
    out = []
    cursor = 0
    for match in PROTECT_RE.finditer(line):
        out.append(linkify_plain(line[cursor:match.start()], path, **context))
        out.append(match.group(0))
        cursor = match.end()
    out.append(linkify_plain(line[cursor:], path, **context))
    return "".join(out)


def rewrite_document(text: str, path: Path, **context) -> str:
    lines = text.splitlines(keepends=True)
    out = []
    fence = None
    in_frontmatter = False
    for index, line in enumerate(lines):
        if index == 0 and line.strip() == "---":
            in_frontmatter = True
            out.append(line)
            continue
        if in_frontmatter:
            out.append(line)
            if line.strip() == "---":
                in_frontmatter = False
            continue
        fence = fence_toggle(line, fence)
        if fence is not None:
            out.append(line)
            continue
        out.append(linkify_line(line, path, **context))
    return "".join(out)


def link_internal_refs():
    files = sorted(CHAPTERS.rglob("*.md"))
    if not files:
        print("DDIA 内链：没有章节 Markdown，跳过。")
        return

    texts = {}
    auto_anchors = defaultdict(set)
    figure_targets = []
    table_targets = []
    example_targets = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        text, anchors = convert_pseudo_headings(path, text)
        if anchors:
            auto_anchors[path].update(anchors)
        text, figs = add_figure_ids(path, text)
        figure_targets.extend((path, target) for target in figs)
        text, tables, examples = add_caption_anchors(path, text)
        table_targets.extend((path, target) for target in tables)
        example_targets.extend((path, target) for target in examples)
        texts[path] = text

    # 收集所有可作标题引用的目标；新生成的粗体小标题锚点也在其中。
    by_title = defaultdict(list)
    figure_map = {}
    table_map = {}
    example_map = {}
    for path in files:
        text = texts[path]
        for match in HEADING_RE.finditer(text):
            title = plain_heading(match.group(2))
            anchor = match.group(3)
            by_title[normalize_title(title)].append({
                "title": title,
                "anchor": anchor,
                "path": path,
                "chapter": chapter_slug(path),
                "pseudo": anchor in auto_anchors.get(path, ()),
            })
    for path, ((a, b), anchor) in figure_targets:
        figure_map[(str(int(a)), str(int(b)))] = (path, anchor)
    for path, ((a, b), anchor) in table_targets:
        table_map[(str(int(a)), str(int(b)))] = (path, anchor)
    for path, ((a, b), anchor) in example_targets:
        example_map[(str(int(a)), str(int(b)))] = (path, anchor)

    chapter_pages = {}
    for path in files:
        match = re.fullmatch(r"ch(\d+)", chapter_slug(path))
        if not match:
            continue
        number = str(int(match.group(1)))
        directory = CHAPTERS / chapter_slug(path)
        overview = directory / "index.md"
        if overview.exists():
            chapter_pages[number] = overview
        else:
            chapter_pages[number] = CHAPTERS / (chapter_slug(path) + ".md")

    stats = defaultdict(int)
    changed = 0
    for path in files:
        before = texts[path]
        after = rewrite_document(
            before, path, by_title=by_title, figures=figure_map, tables=table_map,
            examples=example_map, chapter_pages=chapter_pages, stats=stats,
        )
        if after != before:
            path.write_text(after, encoding="utf-8")
            changed += 1
    # 结果写成逐项计数，方便构建日志核对。
    print(
        "DDIA 内链：章节引用 %d，页/小节引用 %d，图 %d，表 %d，例 %d，"
        "改写 %d 个页面；未解析 %d。"
        % (
            stats["chapter"], stats["page_title"], stats["figure"], stats.get("table", 0),
            stats.get("example", 0), changed, stats.get("unresolved", 0),
        )
    )


if __name__ == "__main__":
    link_internal_refs()
