#!/usr/bin/env python3
"""2022 vs 2026 comparison -> web/public/data/compare.json

Inputs: web/public/data/y2022.json (scripts/fetch_2022.py), results.json, town-mayor.json, council-towns.json.
"""
import json, os, re, collections

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "public", "data")
ld = lambda f: json.load(open(os.path.join(D, f)))
y22, r26, tm26, ct26 = ld("y2022.json"), ld("results.json")["results"], ld("town-mayor.json"), ld("council-towns.json")

KMT, DPP = "中國國民黨", "民主進步黨"
ALIAS = {"台灣團結聯盟": "台聯黨"}
party = lambda p: ALIAS.get(p, p)
def norm(s): return re.sub(r"[\s‧·．・]", "", s).replace("台", "臺")

def share(cands, p):
    return round(sum(c["pct"] for c in cands if c["party"] == p), 2)

# ---------- 縣市長 ----------
mayor26 = {r["county"]: r for r in r26 if r["kind"] == "mayor"}
mayors, towns = [], {}
for county, m22 in y22["mayor"].items():
    m26 = mayor26[county]
    c22, c26 = m22["cands"], sorted(m26["cands"], key=lambda c: -c["votes"])
    w22, w26 = c22[0], c26[0]
    ran = next((c for c in c26 if norm(c["name"]) == norm(w22["name"])), None)
    both = {p: any(c["party"] == p for c in c22) and any(c["party"] == p for c in c26) for p in (KMT, DPP)}
    # 同一人換黨籍連任（例如無黨籍改掛國民黨）時，藍綠得票率的變化反映的是黨籍變更，不算擺盪
    if norm(w22["name"]) == norm(w26["name"]) and party(w22["party"]) != party(w26["party"]):
        both = {KMT: False, DPP: False}
    gap = lambda cs: share(cs, KMT) - share(cs, DPP)
    mayors.append({
        "county": county, "date22": m22["date"],
        "w22": {"name": w22["name"], "party": party(w22["party"]), "pct": w22["pct"], "margin": round(w22["pct"] - c22[1]["pct"], 2)},
        "w26": {"name": w26["name"], "party": party(w26["party"]), "pct": w26["pct"], "margin": round(w26["pct"] - c26[1]["pct"], 2)},
        "flip": party(w22["party"]) != party(w26["party"]),
        "same": norm(w22["name"]) == norm(w26["name"]),
        "inc": "連任" if ran and ran.get("elected") else "落選" if ran else "任期屆滿" if w22["incumbent"] else "未參選",
        "valid22": m22["valid"], "valid26": sum(c["votes"] for c in c26),
        "k22": share(c22, KMT), "d22": share(c22, DPP), "k26": share(c26, KMT), "d26": share(c26, DPP),
        "swing": round(gap(c26) - gap(c22), 2) if all(both.values()) else None,
    })
    t = {}
    for town, a in y22["townMayor"][county].items():
        b = tm26.get(county, {}).get(town)
        if not b:
            continue
        g22, g26 = share(a["cands"], KMT) - share(a["cands"], DPP), share(b["cands"], KMT) - share(b["cands"], DPP)
        t[town] = {"p22": party(a["cands"][0]["party"]), "p26": party(b["cands"][0]["party"]),
                   "k22": share(a["cands"], KMT), "d22": share(a["cands"], DPP),
                   "k26": share(b["cands"], KMT), "d26": share(b["cands"], DPP),
                   "swing": round(g26 - g22, 2) if all(both.values()) else None}
    towns[county] = t

# ---------- 議員：席次與得票 ----------
c26 = [r for r in r26 if r["kind"] == "council"]
c22 = y22["council"]
seats = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
votes = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
for i, rs in ((0, c22), (1, c26)):
    for d in rs:
        for c in d["cands"]:
            p = party(c["party"])
            votes[d["county"]][p][i] += c["votes"]
            votes["全國"][p][i] += c["votes"]
            if c.get("elected"):
                seats[d["county"]][p][i] += 1
                seats["全國"][p][i] += 1
def vshare(v):
    tot = [sum(x[i] for x in v.values()) for i in (0, 1)]
    return {p: [round(100 * x[0] / tot[0], 2), round(100 * x[1] / tot[1], 2)] for p, x in v.items()}

# ---------- 議員：選區對照 ----------
def towns_of(r):
    if r["id"] in ct26:
        return ct26[r["id"]]
    s = r.get("towns", "")
    return None if "個" in s else s.split("、")
by22 = {}
for d in c22:
    by22.setdefault((d["county"], d["type"]), []).append(d)
def key26(r):
    tw = towns_of(r)
    return ("n", int(re.match(r"(\d+)", r["towns"]).group(1))) if tw is None else ("s", frozenset(tw))
def fits(k, d):
    return len(d["towns"]) == k[1] if k[0] == "n" else frozenset(d["towns"]) == k[1]
districts = []
for r in c26:
    typ, k = r["id"][:2], key26(r)
    same26 = [x for x in c26 if x["county"] == r["county"] and x["id"][:2] == typ and key26(x) == k]
    same22 = [d for d in by22.get((r["county"], typ), []) if fits(k, d)]
    # 只有兩屆「同一組鄉鎮」的選區數相同才配對；否則視為重劃（例如一區拆成兩區）
    m = same22[same26.index(r)] if len(same22) == len(same26) else None
    p22 = collections.Counter(party(c["party"]) for c in (m["cands"] if m else []) if c["elected"])
    p26 = collections.Counter(party(c["party"]) for c in r["cands"] if c.get("elected"))
    districts.append({"id": r["id"], "county": r["county"], "label": r["label"], "seats26": r["seats"],
                      "id22": m["id"] if m else None, "seats22": m["seats"] if m else None,
                      "p22": dict(p22), "p26": dict(p26)})

# ---------- 議員：2022 當選人 2026 去向 ----------
idx26 = collections.defaultdict(list)
for r in r26:
    for c in r["cands"]:
        idx26[norm(c["name"])].append((r, c))
race22 = {}
people = []
for d in c22:
    for c in d["cands"]:
        if not c["elected"]:
            continue
        hits = idx26.get(norm(c["name"]), [])
        same = [h for h in hits if h[0]["county"] == d["county"]]
        pick = (same or [None])[0]  # 不同縣市的同名者視為不同人
        if pick is None:
            st = "未參選"
        else:
            r, c2 = pick
            if r["kind"] == "mayor":
                st = "轉戰縣市長" + ("當選" if c2.get("elected") else "落選")
            else:
                st = "連任" if c2.get("elected") else "落選"
        people.append({"name": c["name"], "county": d["county"], "d22": d["label"], "p22": party(c["party"]),
                       "votes22": c["votes"], "status": st,
                       "d26": pick[0]["label"] if pick else None,
                       "p26": party(pick[1]["party"]) if pick else None,
                       "votes26": pick[1]["votes"] if pick else None,
                       "ambiguous": len(hits) > 1})
won22 = {(p["county"], norm(p["name"])) for p in people}
fresh = collections.defaultdict(collections.Counter)
for r in c26:
    for c in r["cands"]:
        if c.get("elected") and (r["county"], norm(c["name"])) not in won22:
            fresh[r["county"]][party(c["party"])] += 1

out = {"generated": "2026-11-30", "mayors": mayors, "towns": towns,
       "seats": {k: dict(v) for k, v in seats.items()},
       "voteShare": {k: vshare(v) for k, v in votes.items()},
       "districts": districts, "people": people, "fresh": {k: dict(v) for k, v in fresh.items()},
       "totals": {"seats22": sum(d["seats"] for d in c22), "seats26": sum(r["seats"] for r in c26)}}
json.dump(out, open(os.path.join(D, "compare.json"), "w"), ensure_ascii=False, separators=(",", ":"))

st = collections.Counter(p["status"] for p in people)
ran = sum(v for k, v in st.items() if k in ("連任", "落選"))
print("mayor flips:", [(m["county"], m["w22"]["party"], "->", m["w26"]["party"]) for m in mayors if m["flip"]])
print("mayor inc:", collections.Counter(m["inc"] for m in mayors))
print("people:", dict(st), f"re-elect {st['連任']}/{ran} = {100*st['連任']/ran:.1f}%")
print("ambiguous:", [(p["name"], p["county"]) for p in people if p["ambiguous"]])
print("fresh 2026 winners:", sum(sum(v.values()) for v in fresh.values()))
print("districts matched:", sum(1 for d in districts if d["id22"]), "/", len(districts))
print("seats 全國:", {p: v for p, v in out["seats"]["全國"].items()})
