#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出各章分片进度。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for n in range(1, 13):
    parts = sorted((ROOT / "work" / "src").glob("ch%02d.part*.en.txt" % n))
    if not parts:
        continue
    rows = []
    for p in parts:
        key = re.search(r"part([A-Z])", p.name).group(1)
        d = ROOT / "work" / "drafts" / ("ch%02d.part%s.md" % (n, key))
        rows.append("%s:%s" % (key, ("%d" % d.stat().st_size) if d.exists() else "—"))
    c = ROOT / ("c%d.md" % n)
    print("ch%02d" % n, " ".join(rows), "| cN:", ("%d" % c.stat().st_size) if c.exists() else "—")
