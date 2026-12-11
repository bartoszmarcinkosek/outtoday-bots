"""Tylko odczyt: dla wpisów bez pinezki pyta Google Places (Text Search, New) o miejsce po nazwie.
Lepsze niż Geocoding API dla restauracji, barów i sal w hotelach. Nic nie zapisuje – wynik sprawdza człowiek/Claude,
a pinezki idą przez manual/*.json (fix_ids set lat/lng). Bezpiecznik: max 400 zapytań (darmowa pula Google ~5000/mies.).
Linie: PF|tabela|id|miasto|nazwa we wpisie|nazwa Google|adres Google|lat|lng|km od środka miasta|typ|zablokowana?"""
import os, sys, re, json, datetime, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R
import geocode as G
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
KEY = os.environ.get("GOOGLE_GEOCODE_KEY", "").strip()
blocked = json.load(open(os.path.join(os.path.dirname(__file__), "..", "sources", "pin_blocked.json")))
today = (datetime.datetime.utcnow() + datetime.timedelta(hours=4)).date().isoformat()
items = []
for t, nm in (("places", "name"), ("events", "venue"), ("deals", "venue")):
    cols = f"id,city,{nm},lat" + (",start_date,end_date" if t == "events" else "")
    for r in db.get(t, {"select": cols, "status": "eq.approved", "lat": "is.null", "limit": "3000"}):
        if t == "events" and (r.get("end_date") or r.get("start_date") or "") < today:
            continue
        v = (r.get(nm) or "").strip()
        if not v or G.VAGUE.search(v) or r["city"] not in G.CITY:
            continue
        items.append((t, r["id"], r["city"], v))
FIELDS = {"places": "places.displayName,places.formattedAddress,places.location,places.primaryType,places.regularOpeningHours,places.businessStatus",
          "events": "places.displayName,places.formattedAddress,places.location,places.primaryType",
          "deals": "places.displayName,places.formattedAddress,places.location,places.primaryType,places.businessStatus"}
# 10.12.2026: miejsca bez godzin też (Google regularOpeningHours) – linie PH|
for r in db.get("places", {"select": "id,city,name,lat,hours_text,category", "status": "eq.approved", "lat": "not.is.null", "limit": "3000"}):
    if not (r.get("hours_text") or "").strip() and r["city"] in G.CITY and r.get("category") not in ("daytrips",):
        items.append(("places", r["id"], r["city"], r["name"]))
# 11.12.2026: tryb ręczny – audit/pf_queries.txt („id | tabela | miasto | zapytanie”), 3 wyniki na zapytanie, bez reszty.
QF = os.path.join(os.path.dirname(__file__), "..", "audit", "pf_queries.txt")
if os.environ.get("PF_MANUAL") == "1" and os.path.exists(QF):
    for l in open(QF, encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            i, t, city, q = [x.strip() for x in l.split("|", 3)]
            c = G.CITY.get(city) or G.CITY["Dubai"]
            j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                              headers={"X-Goog-Api-Key": KEY, "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.location,places.businessStatus"},
                              json={"textQuery": q, "maxResultCount": 3, "regionCode": "AE",
                                    "locationBias": {"circle": {"center": {"latitude": c[0], "longitude": c[1]}, "radius": 50000}}}).json()
            for p in (j.get("places") or [])[:3] or [None]:
                if not p:
                    print(f"PQ|{i}|{q}|BRAK {json.dumps(j.get('error', ''))[:200]}"); continue
                print("|".join(["PQ", i, q, p.get("displayName", {}).get("text", ""), p.get("formattedAddress", "").replace("|", "/"),
                                f"{p['location']['latitude']:.6f}", f"{p['location']['longitude']:.6f}", p.get("businessStatus", "")]))
    sys.exit(0)
seen = {}
n = 0
errs = 0
for t, i, city, v in items:
    k = (v.lower(), city)
    if k not in seen:
        if n >= 400:
            break
        n += 1
        c = G.CITY[city]
        try:
            j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                              headers={"X-Goog-Api-Key": KEY, "X-Goog-FieldMask": FIELDS[t]},
                              json={"textQuery": f"{v}, {city}, United Arab Emirates", "maxResultCount": 1, "regionCode": "AE",
                                    "locationBias": {"circle": {"center": {"latitude": c[0], "longitude": c[1]}, "radius": 50000}}}).json()
        except Exception as e:
            j = {"error": {"message": type(e).__name__}}
        if "error" in j:
            print("PF|ERR|" + json.dumps(j["error"])[:700]); seen[k] = None
            errs += 1
            if errs >= 3:
                print("PF|STOP|3 błędy – przerywam"); break
            continue
        p = (j.get("places") or [None])[0]
        seen[k] = p
    p = seen[k]
    if not p:
        print(f"PF|{t}|{i}|{city}|{v}|BRAK"); continue
    la, lo = p["location"]["latitude"], p["location"]["longitude"]
    print("|".join(["PF", t, i, city, v.replace("|", "/"), p.get("displayName", {}).get("text", "").replace("|", "/"),
                    p.get("formattedAddress", "").replace("|", "/"), f"{la:.6f}", f"{lo:.6f}", str(round(G.km(G.CITY[city], (la, lo)), 1)),
                    p.get("primaryType", ""), "BLOK" if f"{v}|{city}" in blocked else "", p.get("businessStatus", "")]))
    oh = p.get("regularOpeningHours")
    if oh:
        print(f"PH|{t}|{i}|{v.replace('|', '/')}|" + " ; ".join(oh.get("weekdayDescriptions") or []) + "|" + json.dumps(oh.get("periods") or [], separators=(",", ":")))
print(f"PF|SUMMARY|wpisów {len(items)}|zapytań {n}")
