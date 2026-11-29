#!/usr/bin/env python3
"""Snapshot the live vote2026 service into static files under data/."""
import json, os, urllib.request, collections, sys
BASE = sys.argv[1] if len(sys.argv) > 1 else "https://bot.otibarum.app/vote2026"
def get(p):
    req = urllib.request.Request(BASE + p, headers={"User-Agent": "taiwan-vote-2026-export"})
    with urllib.request.urlopen(req, timeout=120) as r: return r.read()
os.makedirs("data/history", exist_ok=True)
res = json.loads(get("/api/results"))
rows = json.loads(get("/api/history"))
# 開票完成時間 = 中選會最後一次票數變動（臺北時間）
res["countEnd"] = max(r["time"] for r in rows if r["source"] == "中選會")
res["cecFinal"] = max(r["updated"] for r in res["results"])  # 中選會頁面的資料時間（含當選註記）
json.dump(res, open("data/results.json", "w"), ensure_ascii=False, separators=(",", ":"))
by = collections.defaultdict(list)
for r in rows: by[r["race"]].append(r)
for rid, rs in by.items():
    json.dump(rs, open(f"data/history/{rid}.json", "w"), ensure_ascii=False, separators=(",", ":"))
for kind in ("mayor", "council"):
    open(f"data/history-{kind}.csv", "wb").write(get(f"/api/csv?kind={kind}"))
print(len(res["results"]), "races,", len(rows), "snapshots,", len(by), "history files")
