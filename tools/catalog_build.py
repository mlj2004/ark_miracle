"""Offline snapshots of https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/{干员,装备}数据库
six.json: obtainable TIER_6 names from Kengxxiao/ArknightsGameData character_table.json
"""

import json
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


def tables(kind):
    return BeautifulSoup(
        (ROOT / (kind + ".html")).read_bytes(), "html.parser", from_encoding="utf8"
    ).select("table")


data = {}
for grade, t in enumerate(tables("干员"), 1):
    for row in t.select("tr")[2:]:
        cells = row.select("td")
        for a in cells[0].select("a[title]"):
            name = a["title"].replace("(卫戍协议)", "")
            data.setdefault(name, ["干员", str(grade), cells[1].get_text(" ", strip=True)])
for name in json.loads((ROOT / "data/six.json").read_text(encoding="utf8")):
    data.setdefault(name, ["自选", "★", ""])
for t in tables("装备"):
    name = t.select_one(".sweep-item-title-cell b").get_text(strip=True)
    data[name] = ["装备", t["class"][-1].split("-")[-1], ""]
(ROOT / "data/catalog.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8")
from collections import Counter

print(Counter(x[0] for x in data.values()))
