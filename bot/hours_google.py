"""10.12.2026 (Bartosz: „co zrobić, żeby te błędy się nie pojawiały”): godziny otwarcia NOWYCH miejsc z Google Maps (Places API, regularOpeningHours).
Bez AI. Tylko gdy wszystkie znaczące słowa naszej nazwy są w nazwie z Google i miejsce działa (OPERATIONAL). Wycieczki (daytrips) pomijamy.
Wynik: manual/hours-google-<data>.json (update_place_ids: hours_text + hours) -> manual-add. Sprawdzone karty w audit/hours_google_tried.txt."""
import json, os, sys, datetime as dt
import requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
import geocode as G  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TRIED = os.path.join(ROOT, "audit", "hours_google_tried.txt")
MAX = int(os.environ.get("MAX") or 60)
D = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
tried = {l.split("|")[0].strip() for l in open(TRIED, encoding="utf-8")} if os.path.exists(TRIED) else set()
rows = [r for r in db.get("places", {"select": "id,name,city,category,hours_text", "status": "eq.approved", "limit": "5000"})
        if not (r.get("hours_text") or "").strip() and r.get("category") != "daytrips" and r["city"] in G.CITY and r["id"] not in tried][:MAX]
print(f"HG|bez godzin, nowe do sprawdzenia: {len(rows)}")


def conv(periods):
    if len(periods) == 1 and "close" not in periods[0]:
        return {str(i): [["00:00", "24:00"]] for i in range(7)}, "Open 24 hours"
    out = {}
    for p in periods:
        o, c = p["open"], p.get("close")
        if not c:
            return None, None
        e = f"{c['hour']:02d}:{c['minute']:02d}"
        out.setdefault(str(o["day"]), []).append([f"{o['hour']:02d}:{o['minute']:02d}", "24:00" if e == "00:00" else e])
    spans = {d: ", ".join(f"{a}–{b}" for a, b in v) for d, v in out.items()}
    groups = []
    for d in [1, 2, 3, 4, 5, 6, 0]:
        s = spans.get(str(d), "closed")
        if groups and groups[-1][1] == s:
            groups[-1][0].append(d)
        else:
            groups.append([[d], s])
    if len(groups) == 1:
        return out, f"Daily {groups[0][1]}"
    return out, "; ".join((D[g[0][0]] if len(g[0]) == 1 else f"{D[g[0][0]]}–{D[g[0][-1]]}") + " " + g[1] for g in groups)


upd, log = [], []
for r in rows:
    c = G.CITY[r["city"]]
    try:
        j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                          headers={"X-Goog-Api-Key": G.GKEY, "X-Goog-FieldMask": "places.displayName,places.regularOpeningHours,places.businessStatus"},
                          json={"textQuery": f"{r['name']}, {r['city']}, United Arab Emirates", "maxResultCount": 1, "regionCode": "AE",
                                "locationBias": {"circle": {"center": {"latitude": c[0], "longitude": c[1]}, "radius": 50000}}}).json()
    except Exception as e:
        print(f"HG|ERR|{type(e).__name__}"); continue
    if "error" in j:
        print(f"HG|ERR|{str(j['error'].get('message'))[:100]}"); break
    p = (j.get("places") or [None])[0]
    log.append(f"{r['id']} | {r['name']} | {dt.date.today().isoformat()}")
    want = G._pw(r["name"].split(",")[0].split("(")[0])
    gname = (p or {}).get("displayName", {}).get("text", "")
    if not p or not want or not want <= G._pw(gname) or p.get("businessStatus") != "OPERATIONAL" or not p.get("regularOpeningHours"):
        print(f"HG|SKIP|{r['name'][:50]}|{gname[:40]}"); continue
    h, t = conv(p["regularOpeningHours"].get("periods") or [])
    if not h:
        continue
    upd.append({"id": r["id"], "set": {"hours_text": t[:160], "hours": h}})
    print(f"HG|SET|{r['name'][:50]}|{gname[:40]}|{t}")
if log:
    with open(TRIED, "a", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
if upd:
    fn = f"manual/hours-google-{R.today_uae().isoformat()}-auto.json"
    json.dump({"note": "Godziny z Google Maps (bot hours_google, ścisłe dopasowanie nazwy)", "update_place_ids": upd},
              open(os.path.join(ROOT, fn), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"HG|FILE|{fn}")
print(f"HG|SUMMARY|set {len(upd)}|checked {len(log)}")
