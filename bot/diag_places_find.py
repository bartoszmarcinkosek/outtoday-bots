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
seen = {}
n = 0
for t, i, city, v in items:
    k = (v.lower(), city)
    if k not in seen:
        if n >= 400:
            break
        n += 1
        c = G.CITY[city]
        try:
            j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                              headers={"X-Goog-Api-Key": KEY, "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.location,places.primaryType"},
                              json={"textQuery": f"{v}, {city}, United Arab Emirates", "maxResultCount": 1, "regionCode": "AE",
                                    "locationBias": {"circle": {"center": {"latitude": c[0], "longitude": c[1]}, "radius": 50000}}}).json()
        except Exception as e:
            j = {"error": {"message": type(e).__name__}}
        if "error" in j:
            print("PF|ERR|" + str(j["error"].get("message", ""))[:150]); seen[k] = None
            if n <= 2: continue
        p = (j.get("places") or [None])[0]
        seen[k] = p
    p = seen[k]
    if not p:
        print(f"PF|{t}|{i}|{city}|{v}|BRAK"); continue
    la, lo = p["location"]["latitude"], p["location"]["longitude"]
    print("|".join(["PF", t, i, city, v.replace("|", "/"), p.get("displayName", {}).get("text", "").replace("|", "/"),
                    p.get("formattedAddress", "").replace("|", "/"), f"{la:.6f}", f"{lo:.6f}", str(round(G.km(G.CITY[city], (la, lo)), 1)),
                    p.get("primaryType", ""), "BLOK" if f"{v}|{city}" in blocked else ""]))
print(f"PF|SUMMARY|wpisów {len(items)}|zapytań {n}")
