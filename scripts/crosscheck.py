#!/usr/bin/env python3
"""Cross-check our records against 開票畫面觀測站 (tally.observe.tw, MIT) -> web/public/data/crosscheck.json

Their public archive is cleaned: one point per channel per minute, decreases removed.
We only publish derived statistics, not their data.
"""
import json, os, urllib.request, statistics as st, datetime

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "public", "data")
URL = "https://raw.githubusercontent.com/skyhong2002/tally.observe.tw/static/archive-2026/mayors.json"
TPE = datetime.timezone(datetime.timedelta(hours=8))
T0 = datetime.datetime(2026, 11, 28, 16, 0, tzinfo=TPE)
SIX = ["臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市"]

src = json.load(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "taiwan-vote-2026-crosscheck"}), timeout=120))
names = src["sourceNames"]
res = json.load(open(f"{ROOT}/results.json"))
mayor = {r["county"]: r for r in res["results"] if r["kind"] == "mayor"}

def hm(m):
    if m is None: return None
    t = T0 + datetime.timedelta(minutes=m)
    return t.strftime("%H:%M")
def ourmin(s):  # "2026-11-28 17:49:49" -> minutes since 16:00
    t = datetime.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=TPE)
    return (t - T0).total_seconds() / 60

SCREEN = ["tvbs", "setn-board", "setn", "ebc", "cts", "ftv", "ctinews", "ttv", "ctv", "pts", "cna", "udn", "hakka", "titv"]
API = ["ebc-api", "cts-api", "ctinews-api", "cna-api"]
CHANNELS = SCREEN + API

def series(ch, top2):
    """[(minute, top2 votes)] for a channel; minutes where both top-2 are present."""
    out = []
    for i, m in enumerate(ch["t"]):
        try:
            v = [ch["votes"][n][i] for n in top2]
        except (KeyError, IndexError):
            continue
        if None in v: continue
        out.append((m, sum(v)))
    return out

def reach(ser, final, x):
    for m, v in ser:
        if v >= final * x: return m
    return None

per = {}
for race in src["races"]:
    c = race["city"]
    if c not in mayor: continue
    r = mayor[c]
    top2 = [k["name"] for k in r["cands"][:2]]
    final = sum(k["votes"] for k in r["cands"][:2])
    cec = series(race["cec"], top2)
    row = {"cec": {"first": hm(cec[0][0]) if cec else None, "r50": reach(cec, final, .5), "r90": reach(cec, final, .9), "r99": reach(cec, final, .99)}, "ch": {}}
    for ch in CHANNELS:
        if ch not in race["channels"]: continue
        s = series(race["channels"][ch], top2)
        if len(s) < 2: continue
        last_change = max((m for (m, v), (_, pv) in zip(s[1:], s) if v != pv), default=s[0][0])
        row["ch"][ch] = {"first": s[0][0], "r50": reach(s, final, .5), "r90": reach(s, final, .9), "r99": reach(s, final, .99),
                         "last": last_change, "endPct": round(s[-1][1] / final * 100, 1),
                         "at": {str(m): round(next((v for mm, v in reversed(s) if mm <= m), 0) / final * 100, 1) for m in (30, 60, 90, 109)}}
    row["cecAt"] = {str(m): round(next((v for mm, v in reversed(cec) if mm <= m), 0) / final * 100, 1) for m in (30, 60, 90, 109)}
    per[c] = row

# --- per channel, across 22 counties: minutes ahead/behind CEC ---
def med(a): return round(st.median(a), 1) if a else None
channels = []
for ch in CHANNELS:
    d50, d90, last, n = [], [], [], 0
    for c, row in per.items():
        x = row["ch"].get(ch)
        if not x: continue
        n += 1
        if x["r50"] is not None and row["cec"]["r50"] is not None: d50.append(x["r50"] - row["cec"]["r50"])
        if x["r90"] is not None and row["cec"]["r90"] is not None: d90.append(x["r90"] - row["cec"]["r90"])
        last.append(x["last"])
    if n:
        channels.append({"id": ch, "name": names.get(ch, ch), "kind": "api" if ch in API else "screen", "counties": n,
                         "d50": med(d50), "n50": len(d50), "d90": med(d90), "n90": len(d90), "last": hm(round(st.median(last)))})

# --- early window (before our records start at 17:49) for 六都 ---
early = {}
for c in SIX:
    row = per[c]
    early[c] = {"cec": row["cecAt"], "ch": {ch: x["at"] for ch, x in row["ch"].items() if ch in SCREEN}}

# --- method check: same outlet, their reading vs our record (minutes both exist, >= 17:49) ---
ours = {}
for c, r in mayor.items():
    rows = json.load(open(f"{ROOT}/history/{r['id']}.json"))
    top2 = [k["name"] for k in r["cands"][:2]]
    for x in rows:
        v = {k["name"]: k["votes"] for k in x["cands"]}
        if all(n in v for n in top2):
            ours.setdefault((c, x["source"]), []).append((ourmin(x["time"]), sum(v[n] for n in top2)))
PAIRS = [("ebc-api", "東森"), ("cts-api", "華視"), ("tvbs", "TVBS"), ("setn-board", "三立"), ("ebc", "東森"), ("cts", "華視")]
method = []
for ch, ours_src in PAIRS:
    eq = tot = 0; diffs = []; lags = []
    for race in src["races"]:
        c = race["city"]
        if c not in mayor or ch not in race["channels"]: continue
        top2 = [k["name"] for k in mayor[c]["cands"][:2]]
        final = sum(k["votes"] for k in mayor[c]["cands"][:2])
        theirs = series(race["channels"][ch], top2)
        o = ours.get((c, ours_src), [])
        if not theirs or not o: continue
        for m, v in theirs:
            ov = next((val for t, val in reversed(o) if t <= m + 1), None)  # our value at the end of that minute
            if ov is None: continue
            tot += 1; eq += (ov == v)
            diffs.append((v - ov) / final * 100)
        # lag: when did their series first reach each of our values?
        for t, val in o[::5]:
            hit = next((m for m, v in theirs if v >= val), None)
            if hit is not None: lags.append(hit - t)
    if tot:
        method.append({"theirs": names[ch], "ours": ours_src, "points": tot, "samePct": round(eq / tot * 100, 1),
                       "medDiffPct": med(diffs), "medLagMin": med(lags)})

out = {"source": "https://tally.observe.tw/archive", "repo": "https://github.com/skyhong2002/tally.observe.tw",
       "cleaning": src.get("rules"), "channels": channels, "early": early, "method": method,
       "cec": {c: {k: hm(v) if isinstance(v, int) else v for k, v in row["cec"].items()} for c, row in per.items()},
       "names": {k: names.get(k, k) for k in CHANNELS}}
json.dump(out, open(f"{ROOT}/crosscheck.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(json.dumps({"channels": channels, "method": method}, ensure_ascii=False, indent=1))
print(json.dumps(early["臺北市"], ensure_ascii=False))
