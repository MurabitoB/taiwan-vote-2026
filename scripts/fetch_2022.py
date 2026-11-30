#!/usr/bin/env python3
"""2022 (111年) 九合一 final results from the CEC 選舉資料庫 (db.cec.gov.tw) -> web/public/data/y2022.json

Mayor: county totals, per-town results and turnout. Council: per-district candidates and the towns each
district covers (to detect redistricting). Raw downloads are cached in scripts/.cache-2022/.
"""
import json, os, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "web", "public", "data", "y2022.json")
CACHE = os.path.join(HERE, ".cache-2022")
B = "https://db.cec.gov.tw/static/elections/data/"
UA = {"User-Agent": "taiwan-vote-2026-export"}
os.makedirs(CACHE, exist_ok=True)

MAYOR = [("C1", "05cc7b904c7a30cc7c88d5b10898c98e"),   # 直轄市長
         ("C2", "63615098f5afa8ec53159c4a86fc01d3"),   # 縣市長
         ("C2", "1275d73551f2c0caf202e803b1766057")]   # 嘉義市長重行選舉 (2022-12-18)
COUNCIL = {"C1": [("T1", "T1", "25e12c45f9f5641aab4193598d5aff6e"), ("T1", "T2", "44cf35b1708568b94bb3b4c38a3fc74c"),
                  ("T1", "T3", "699b1ece9739edf4ec4662cea25a0bb3")],
           "C2": [("T2", "T1", "72976331a1ea6b85cfb1ed3380ae5f35"), ("T2", "T2", "c8f4dc82f282bed4ebcdf0f52552cf58"),
                  ("T2", "T3", "4ad215cf6c4ef28b25278bd1a13bc7bf")]}

def get(path):
    f = os.path.join(CACHE, path.replace("/", "__") + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    try:
        body = urllib.request.urlopen(urllib.request.Request(B + path + ".json", headers=UA), timeout=30).read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            json.dump(None, open(f, "w")); return None
        raise
    time.sleep(0.2)
    open(f, "wb").write(body)
    return json.loads(body)

def rows(d):
    return [r for v in (d or {}).values() for r in v]

def cand(r):
    return {"name": r["cand_name"].strip(), "votes": r["ticket_num"], "pct": r["ticket_percent"],
            "party": r["party_name"], "elected": r["is_victor"].strip() in ("*", "!"), "incumbent": r["is_current"] == "Y"}

out = {"source": "中央選舉委員會 選舉資料庫 https://db.cec.gov.tw/", "mayor": {}, "townMayor": {}, "council": []}
counties = {}  # county name -> (prv, city, mayor subject)

for subj, theme in MAYOR:
    t = rows(get(f"tickets/ELC/{subj}/00/{theme}/C/00_000_00_000_0000"))
    p = {r["area_name"]: r for r in rows(get(f"profiles/ELC/{subj}/00/{theme}/C/00_000_00_000_0000"))}
    for name in sorted({r["area_name"] for r in t}):
        cs = sorted((cand(r) for r in t if r["area_name"] == name), key=lambda c: -c["votes"])
        if not any(c["elected"] for c in cs):  # 嘉義市 in the 11/26 theme has no result
            continue
        r0 = next(r for r in t if r["area_name"] == name)
        counties[name] = (r0["prv_code"], r0["city_code"], subj, theme)
        pr = p[name]
        out["mayor"][name] = {"date": "2022-12-18" if theme.startswith("1275") else "2022-11-26",
                              "turnout": pr["vote_to_elect"], "valid": pr["valid_ticket"],
                              "electors": pr["votable_population"], "cands": cs}

for name, (prv, city, subj, theme) in counties.items():
    code = f"{prv}_{city}_00_000_0000"
    t = rows(get(f"tickets/ELC/{subj}/00/{theme}/D/{code}"))
    p = {r["area_name"]: r for r in rows(get(f"profiles/ELC/{subj}/00/{theme}/D/{code}"))}
    towns = {}
    for town in dict.fromkeys(r["area_name"] for r in t):
        cs = sorted((cand(r) for r in t if r["area_name"] == town), key=lambda c: -c["votes"])
        towns[town] = {"turnout": p.get(town, {}).get("vote_to_elect"),
                       "cands": [{k: c[k] for k in ("name", "votes", "pct", "party")} for c in cs[:4]]}
    out["townMayor"][name] = towns

    for csubj, ltype, ctheme in COUNCIL[subj]:
        a = rows(get(f"tickets/ELC/{csubj}/{ltype}/{ctheme}/A/{code}"))
        if not a:
            continue
        d = rows(get(f"tickets/ELC/{csubj}/{ltype}/{ctheme}/D/{code}"))
        for area in dict.fromkeys(r["area_code"] for r in a):
            cs = sorted((cand(r) for r in a if r["area_code"] == area), key=lambda c: -c["votes"])
            towns_ = list(dict.fromkeys(r["area_name"] for r in d if r["area_code"] == area))
            out["council"].append({"id": f"{ltype}{prv}{city}{area}", "county": name, "type": ltype,
                                   "label": next(r["area_name"] for r in a if r["area_code"] == area),
                                   "seats": sum(c["elected"] for c in cs), "towns": towns_, "cands": cs})

json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out["mayor"]), "mayors", sum(len(v) for v in out["townMayor"].values()), "towns",
      len(out["council"]), "council districts", sum(x["seats"] for x in out["council"]), "seats")
