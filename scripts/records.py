#!/usr/bin/env python3
"""Join 台灣前進「2026 台灣政治人物刑事紀錄圖鑑」(CC BY 4.0) with our results -> web/public/data/records.json

Source: https://council2026.taiwangogo.tw/ (export/people.json). Re-run to pick up their updates.
"""
import json, os, urllib.request, urllib.parse, datetime

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "public", "data")
SRC = "https://council2026.taiwangogo.tw/"
req = urllib.request.Request(SRC + "export/people.json", headers={"User-Agent": "taiwan-vote-2026-export"})
people = json.load(urllib.request.urlopen(req, timeout=60))
results = json.load(open(f"{ROOT}/results.json"))["results"]

sq = lambda s: s.replace(" ", "").replace("台", "臺")
idx = {(r["county"], sq(c["name"])): (r, c) for r in results for c in r["cands"]}

def status(s):
    if s.startswith("行政罰"): return "行政罰"
    if s.startswith("已確定"): return "定讞"
    if s.startswith("終局未確認"): return "狀態未確認"
    return "未定讞"

out, missing = [], []
for p in people:
    hit = idx.get((sq(p["city"]), sq(p["name"])))
    if not hit:
        missing.append(p["id"]); continue
    r, c = hit
    types = {x["recordType"] for x in p["records"]}
    cat = ("有罪" if "有罪" in types else "起訴中" if "起訴中" in types
           else "當選無效" if p["electionInvalidityRecords"] else "行政罰" if types else "家族")
    out.append({
        "name": c["name"], "county": r["county"], "race": r["id"], "label": r["label"], "kind": r["kind"],
        "party": c["party"], "elected": bool(c.get("elected")), "votes": c["votes"], "incumbent": p["incumbent"],
        "cat": cat, "tags": p["tags"],
        "records": [{"type": x["recordType"], "offense": x["offense"], "status": status(x["status"]),
                     "statusText": x["status"], "case": x.get("caseNo", ""), "url": x.get("judgmentUrl", "")}
                    for x in p["records"]],
        "invalid": len(p["electionInvalidityRecords"]), "family": len(p["familyRecords"]),
        "link": SRC + "?q=" + urllib.parse.quote(p["name"]),
    })
if missing: print("unmatched:", missing)
json.dump({"source": SRC, "license": "CC BY 4.0", "author": "台灣前進",
           "fetched": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
           "people": out}, open(f"{ROOT}/records.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "people")
