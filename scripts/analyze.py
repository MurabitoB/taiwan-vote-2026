#!/usr/bin/env python3
"""Media vote-count analysis for mayor races -> web/public/data/report.json."""
import json, os, glob, datetime, collections, itertools

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "public", "data")
TPE = datetime.timezone(datetime.timedelta(hours=8))
SRCS = ["中選會", "TVBS", "三立", "東森", "華視"]
SIX = ["臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市"]

def ts(s): return int(datetime.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=TPE).timestamp())
def hm(t): return datetime.datetime.fromtimestamp(t, TPE).strftime("%H:%M")

res = json.load(open(f"{ROOT}/results.json"))
mayors = {r["county"]: r for r in res["results"] if r["kind"] == "mayor"}
counties = sorted(mayors, key=lambda c: (c not in SIX, SIX.index(c) if c in SIX else 0, c))

out = {"generated": datetime.datetime.now(TPE).isoformat(timespec="seconds"), "counties": {}, "sources": SRCS}
T0 = T1 = None
allrows = {}
for c in counties:
    rows = json.load(open(f"{ROOT}/history/{mayors[c]['id']}.json"))
    allrows[c] = rows
    t = [ts(r["time"]) for r in rows]
    T0 = min(T0 or t[0], t[0]); T1 = max(T1 or t[-1], t[-1])
out["start"], out["end"] = hm(T0), hm(T1)

for c in counties:
    race = mayors[c]
    final = {k["name"]: k["votes"] for k in race["cands"]}
    validTotal = sum(final.values())
    top2 = [k["name"] for k in race["cands"][:2]]
    winner = top2[0]
    finalTop2 = sum(final[n] for n in top2)
    series = collections.defaultdict(list)  # src -> [(t, {name: votes}, counted)]
    for r in allrows[c]:
        series[r["source"]].append((ts(r["time"]), {k["name"]: k["votes"] for k in r["cands"]}, r.get("counted")))
    cec_done = next((t for t, _, cn in series["中選會"] if cn == race["stations"]), None)
    co = {"label": race["label"], "winner": winner, "runnerUp": top2[1], "finalTop2": finalTop2,
          "validTotal": validTotal, "cecDone": hm(cec_done) if cec_done else None, "src": {}}
    for s in SRCS:
        ser = series.get(s)
        if not ser:
            continue
        # progress = (votes of final top-2) / (final top-2 votes)
        prog = [(t, sum(v.get(n, 0) for n in top2) / finalTop2) for t, v, _ in ser]
        def reach(x):
            for t, p in prog:
                if p >= x: return hm(t) if t > T0 else "<" + hm(T0)
            return None
        # regressions (any candidate's votes going down), with size
        regs = []
        for (ta, va, _), (tb, vb, _) in zip(ser, ser[1:]):
            drops = {n: vb[n] - va[n] for n in vb if n in va and vb[n] < va[n]}
            if drops:
                n, d = min(drops.items(), key=lambda kv: kv[1])
                regs.append({"t": hm(tb), "name": n, "from": va[n], "to": vb[n], "d": d})
        # overshoot: a candidate above its final CEC count (>0.5% and >200 votes), or sum above valid total
        over = []
        for t, v, _ in ser:
            for n, x in v.items():
                if n in final and x > final[n] * 1.005 and x - final[n] > 200:
                    over.append({"t": hm(t), "name": n, "votes": x, "final": final[n], "pct": round((x - final[n]) / final[n] * 100, 1)})
        worst_over = max(over, key=lambda o: o["pct"]) if over else None
        # leader timeline (among final top-2)
        lead = [(t, max(top2, key=lambda n: v.get(n, -1))) for t, v, _ in ser if any(v.get(n, 0) for n in top2)]
        flips = sum(1 for a, b in zip(lead, lead[1:]) if a[1] != b[1])
        wrong = [t for t, n in lead if n != winner]
        locked = None
        for i in range(len(lead) - 1, -1, -1):
            if lead[i][1] != winner:
                locked = lead[i + 1][0] if i + 1 < len(lead) else None
                break
        else:
            locked = lead[0][0] if lead else None
        last_t, last_v, _ = ser[-1]
        dev = {n: last_v.get(n, 0) - final[n] for n in top2}
        co["src"][s] = {
            "n": len(ser),
            "reach50": reach(.5), "reach90": reach(.9), "reach99": reach(.99),
            "regs": len(regs), "maxReg": min(regs, key=lambda r: r["d"]) if regs else None,
            "regVotes": sum(-r["d"] for r in regs),
            "over": len(over), "worstOver": worst_over,
            "flips": flips, "wrongLead": len(wrong) > 0,
            "wrongFrom": hm(wrong[0]) if wrong else None, "wrongTo": hm(wrong[-1]) if wrong else None,
            "lockedAt": (hm(locked) if locked and locked > T0 else ("<" + hm(T0) if locked else None)),
            "last": hm(last_t), "lastTop2": sum(last_v.get(n, 0) for n in top2),
            "finalDev": dev, "finalDevPct": round(sum(last_v.get(n, 0) for n in top2) / finalTop2 * 100 - 100, 2),
            # progress curve sampled every 5 min, for charts
            "curve": [],
        }
        step, i, cur = 300, 0, None
        for t in range(T0 - T0 % step, T1 + step, step):
            while i < len(prog) and prog[i][0] <= t:
                cur = prog[i][1]; i += 1
            if cur is not None:
                co["src"][s]["curve"].append([hm(t), round(cur * 100, 2)])
    # identical numbers between TV sources at the same moment (1-minute grid)
    pairs = {}
    tv = [s for s in SRCS[1:] if s in series]
    grid = range(T0, T1, 60)
    def at(s, t):
        cur = None
        for tt, v, _ in series[s]:
            if tt > t: break
            cur = v
        return cur
    vals = {s: [at(s, t) for t in grid] for s in tv + ["中選會"]}
    for a, b in itertools.combinations(tv + ["中選會"], 2):
        same = tot = 0
        for va, vb in zip(vals[a], vals[b]):
            if va and vb and va.get(winner) and vb.get(winner):
                tot += 1
                same += all(va.get(n) == vb.get(n) for n in top2)
        if tot:
            pairs[f"{a}|{b}"] = round(same / tot * 100, 1)
    co["same"] = pairs
    out["counties"][c] = co

# headline aggregates across counties
agg = {}
for s in SRCS:
    rows = [co["src"][s] for co in out["counties"].values() if s in co["src"]]
    agg[s] = {
        "counties": len(rows),
        "regs": sum(r["regs"] for r in rows), "regVotes": sum(r["regVotes"] for r in rows),
        "over": sum(1 for r in rows if r["over"]), "wrongLead": sum(1 for r in rows if r["wrongLead"]),
        "flips": sum(r["flips"] for r in rows),
        "exact": sum(1 for r in rows if all(v == 0 for v in r["finalDev"].values())),
        "medianDevPct": sorted(r["finalDevPct"] for r in rows)[len(rows) // 2] if rows else None,
    }
out["agg"] = agg
json.dump(out, open(f"{ROOT}/report.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(json.dumps(agg, ensure_ascii=False, indent=1))
