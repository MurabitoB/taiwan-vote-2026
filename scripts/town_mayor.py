#!/usr/bin/env python3
"""縣市長 results per 鄉鎮市區 from the CEC pages -> web/public/data/town-mayor.json (final results; run once)."""
import json, os, re, html, urllib.request, concurrent.futures as cf

BASE = "https://vote.cec.gov.tw/2026-local/"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "public", "data", "town-mayor.json")
UA = {"User-Agent": "taiwan-vote-2026-export"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode()

tree = json.loads(get(BASE + "assets/def/tree-compiled.2026-local.min.json"))
jobs = []
for k in tree["_AREAROOT"]["next"]:
    v = tree[k]; c = v["serial"]["c"]
    for n in v["next"]:
        _, code, name = tree[n][:3]
        jobs.append((v["zh"], name, f"{BASE}zh-TW/TC/{c}00{code}0000000.html"))

def text(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", s))).replace("\xa0", " ").strip()
def parse(job):
    county, town, url = job
    body = get(url)
    m = re.search(r"已送投票所數/總投票所數:\s*(\d+)\s*/\s*(\d+)", text(body))
    cands = []
    tb = re.search(r"(?s)<tbody.*?</tbody>", body).group(0)
    for tr in re.findall(r"(?s)<tr.*?</tr>", tb):
        tds = [text(x) for x in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)]
        if 'electmark' in tr: tds = tds[1:]
        if len(tds) < 6: continue
        cands.append({"name": tds[1], "votes": int(tds[3].replace(",", "")), "pct": float(tds[4]), "party": tds[5]})
    cands.sort(key=lambda x: -x["votes"])
    return county, town, {"counted": int(m.group(1)), "stations": int(m.group(2)), "cands": cands[:4]}

out = {}
with cf.ThreadPoolExecutor(4) as ex:
    for county, town, d in ex.map(parse, jobs):
        out.setdefault(county, {})[town] = d
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(jobs), "towns", sum(1 for c in out.values() for t in c.values() if t["counted"] != t["stations"]), "incomplete")
