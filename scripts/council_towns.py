#!/usr/bin/env python3
"""Council district -> towns (鄉鎮市區) from the CEC tree definition -> web/public/data/council-towns.json"""
import json, os, urllib.request
URL = "https://vote.cec.gov.tw/2026-local/assets/def/tree-compiled.2026-local.min.json"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "public", "data", "council-towns.json")
req = urllib.request.Request(URL, headers={"User-Agent": "taiwan-vote-2026-export"})
t = json.load(urllib.request.urlopen(req, timeout=60))
out = {}
for k in t["_AREAROOT"]["next"]:
    v = t[k]; c = v["serial"]["c"]
    nx = [o["mutations"]["next"] for o in v.get("overrides", []) if o["conditions"].get("ancestors") == ["qbd0"]][0]
    for n in nx:
        a = t[n]; typ, y = a[0], a[2]
        if typ == 3:  # 區域 only; 原住民選區 overlap the regular ones
            out[f"T1{c}{y}"] = [t[x][2] for x in a[3]]
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "districts")
