#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查站点内部链接、图片与锚点。用法：python scripts/check_links.py [site]"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

import yaml

SITE = Path(sys.argv[1] if len(sys.argv) > 1 else "site")
try:
    BASE = urlparse(yaml.safe_load(open("mkdocs.yml", encoding="utf-8"))["site_url"]).path.strip("/")
except Exception:
    BASE = ""
missing, anchors_missing, checked = [], [], 0
ids_cache = {}


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and "href" in d:
            self.links.append(("a", d["href"]))
        elif tag in ("img", "script", "source") and "src" in d:
            self.links.append(("src", d["src"]))
        elif tag == "link" and "href" in d:
            self.links.append(("src", d["href"]))


def ids_of(path):
    if path not in ids_cache:
        try:
            ids_cache[path] = set(re.findall(r'id="([^"]+)"', path.read_text(encoding="utf-8", errors="ignore")))
        except Exception:
            ids_cache[path] = set()
    return ids_cache[path]


for html_file in SITE.rglob("*.html"):
    p = P()
    p.feed(html_file.read_text(encoding="utf-8", errors="ignore"))
    for kind, url in p.links:
        if url.startswith(("http://", "https://", "mailto:", "data:", "javascript:", "#")):
            continue
        parsed = urlparse(url)
        path = unquote(parsed.path)
        if not path:
            target = html_file
        elif path.startswith("/"):
            rel = path.lstrip("/")
            if BASE and rel.startswith(BASE + "/"):
                rel = rel[len(BASE) + 1:]
            elif BASE and rel == BASE:
                rel = ""
            target = (SITE / rel)
            if str(path).endswith("/") or target.is_dir():
                target = target / "index.html"
        else:
            target = (html_file.parent / path).resolve()
            if path.endswith("/"):
                target = target / "index.html"
            elif not target.exists() and (target / "index.html").exists():
                target = target / "index.html"
        checked += 1
        if not target.exists():
            missing.append((str(html_file), url))
            continue
        if parsed.fragment and parsed.fragment not in ids_of(target):
            anchors_missing.append((str(html_file), url))

print("检查链接:", checked, "缺失:", len(missing), "缺失锚点:", len(anchors_missing))
for m in missing[:10]:
    print("  ", m)
for m in anchors_missing[:10]:
    print("  ", m)

if missing or anchors_missing:
    sys.exit(1)
