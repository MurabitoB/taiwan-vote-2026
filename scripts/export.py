#!/usr/bin/env python3
"""Snapshot the live vote2026 service into static files under data/."""
import csv, datetime, json, os, urllib.request, collections, sys
TPE = datetime.timezone(datetime.timedelta(hours=8))
BASE = sys.argv[1] if len(sys.argv) > 1 else "https://bot.otibarum.app/vote2026"
def get(p):
    req = urllib.request.Request(BASE + p, headers={"User-Agent": "taiwan-vote-2026-export"})
    with urllib.request.urlopen(req, timeout=120) as r: return r.read()
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "public"))
os.makedirs("data/history", exist_ok=True)
res = json.loads(get("/api/results"))
rows = json.loads(get("/api/history"))
# Drop repeated snapshots whose votes are identical to the previous one for the
# same (race, source). The server hashed candidates in list order, so a reorder
# (e.g. 自由時報 missing for one round) was stored as a "change".
last, kept = {}, []
for r in rows:
    k = (r["race"], r["source"])
    v = (r.get("counted"), r.get("stations"), sorted((c["name"], c["votes"]) for c in r["cands"]))
    if last.get(k) == v:
        continue
    last[k] = v
    kept.append(r)
print("dropped", len(rows) - len(kept), "duplicate snapshots")
rows = kept
# 開票完成時間 = 中選會最後一次票數變動（臺北時間）
res["countEnd"] = max(r["time"] for r in rows if r["source"] == "中選會")
# 各台最後變動時間 = 該台在該縣市最後一筆（去重後）快照
res["mediaChanged"] = {}
for r in rows:
    if r["race"].startswith("TC"):
        t = datetime.datetime.strptime(r["time"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=TPE)
        res["mediaChanged"].setdefault(r["county"], {})[r["source"]] = t.isoformat()
res["cecFinal"] = max(r["updated"] for r in res["results"])  # 中選會頁面的資料時間（含當選註記）
json.dump(res, open("data/results.json", "w"), ensure_ascii=False, separators=(",", ":"))
by = collections.defaultdict(list)
for r in rows: by[r["race"]].append(r)
for rid, rs in by.items():
    json.dump(rs, open(f"data/history/{rid}.json", "w"), ensure_ascii=False, separators=(",", ":"))
for kind in ("mayor", "council"):
    with open(f"data/history-{kind}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["time", "source", "county", "race", "race_id", "counted", "stations", "cec_updated", "candidate", "party", "votes"])
        for r in rows:
            if r["race"].startswith("TC") != (kind == "mayor"):
                continue
            for c in r["cands"]:
                w.writerow([r["time"], r["source"], r["county"], r["label"], r["race"], r.get("counted", ""), r.get("stations", ""),
                            r.get("cecUpdated", ""), c["name"], c.get("party", ""), c["votes"]])
print(len(res["results"]), "races,", len(rows), "snapshots,", len(by), "history files")
