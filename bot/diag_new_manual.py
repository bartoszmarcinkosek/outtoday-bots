"""Tylko odczyt: id kart z jednego pliku manual (env/ostatni male-emiraty*) + szukanie pinezek w OpenStreetMap (audit/geo_q.txt). Linie NM| i GQ|."""
import glob, json, os, sys, time, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
d = json.load(open(os.environ.get("NM_FILE") or open("audit/nm_file.txt").read().strip(), encoding="utf-8"))
for t, n, k in (("events", "title", "events"), ("places", "name", "places")):
    for e in d.get(k, []):
        for r in db.get(t, {"select": f"id,{n},status,lat,lng,city", n: f"eq.{e[n]}"}):
            print("NM|" + "|".join(str(x) for x in (t, r["id"], r["status"], r[n], r["lat"], r["lng"], r["city"])), flush=True)
for q in [l.strip() for l in open("audit/geo_q.txt", encoding="utf-8") if l.strip()]:
    try:
        for g in requests.get("https://nominatim.openstreetmap.org/search", params={"q": q, "format": "json", "limit": 3, "countrycodes": "ae"}, headers={"User-Agent": "OutToday/1.0 (outtoday.ae)"}, timeout=30).json():
            print(f"GQ|{q}|{g['lat']}|{g['lon']}|{g.get('type')}|{g['display_name'][:120]}", flush=True)
    except Exception as x:
        print(f"GQ|{q}|ERR {type(x).__name__}")
    time.sleep(1.2)
