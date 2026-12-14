"""Tylko odczyt (Bartosz 11.12.2026: „tak, 1 i 2”): nowe miejsca w małych emiratach z Google Places (Text Search, New),
po kategoriach. Pomija miejsca, które już mamy (ta sama nazwa albo ≤300 m od naszego miejsca), zamknięte i z małą liczbą opinii.
Nic nie zapisuje – listę przegląda Claude, dodanie przez manual/*.json. Ok. 60 zapytań (darmowa pula Google).
Linie: PD|miasto|kategoria|nazwa|adres|lat|lng|opinie|ocena|strona|typ|opis Google"""
import os, sys, re, json, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R
import geocode as G
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
KEY = os.environ.get("GOOGLE_GEOCODE_KEY", "").strip()
have = db.get("places", {"select": "name,city,lat,lng", "status": "neq.rejected", "limit": "5000"})
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()
names = {norm(p["name"]) for p in have}
pts = [(p["lat"], p["lng"]) for p in have if p.get("lat") is not None]
CITIES = {"Umm Al Quwain": "Umm Al Quwain", "Fujairah": "Fujairah", "Al Ain": "Al Ain", "Ajman": "Ajman", "Ras Al Khaimah": "Ras Al Khaimah",
          "Sharjah": "Sharjah"}
# 12.12.2026 (Bartosz: „chcemy mieć 1500”): też Dubaj i Abu Zabi – miasta z PD_CITIES (po przecinku).
if os.environ.get("PD_CITIES"):
    CITIES = {c.strip(): c.strip() for c in os.environ["PD_CITIES"].split(",")}
CATS = {"museums": ["museum", "heritage fort"], "parks": ["public park", "nature reserve"], "beaches": ["public beach"],
        "kids": ["kids play centre", "family entertainment centre"], "active": ["adventure park", "water sports centre"],
        "attractions": ["tourist attraction"], "markets": ["traditional souk market"], "studios": ["art studio workshop"]}
# 12.12.2026: druga lista kategorii (PD_EXTRA=1) – więcej rodzajów atrakcji dla celu 1500 kart.
if os.environ.get("PD_EXTRA") == "1":
    CATS = {"museums": ["art gallery", "heritage village"], "active": ["bowling alley", "indoor climbing gym", "go karting track", "escape room", "kayak tour"],
            "kids": ["trampoline park", "indoor playground"], "parks": ["botanical garden", "hiking trail"], "attractions": ["aquarium", "observation deck", "camel farm"]}
# 14.12.2026 (Bartosz: „do 19.12 jak najwięcej sprawdzonych kart”): trzecia lista (PD_EXTRA=2).
if os.environ.get("PD_EXTRA") == "2":
    CATS = {"attractions": ["theme park", "water park", "zoo wildlife park", "ice rink", "planetarium science centre"],
            "active": ["zipline", "horse riding stable", "dive centre", "skate park", "paintball", "archery range", "laser tag"],
            "kids": ["soft play area", "kids edutainment centre"],
            "studios": ["pottery studio class", "cooking class studio", "painting workshop studio"],
            "markets": ["farmers market", "flea market", "fish market"],
            "parks": ["beach park", "lake park", "camping site"]}
FM = ("places.displayName,places.formattedAddress,places.location,places.businessStatus,places.userRatingCount,places.rating,"
      "places.websiteUri,places.primaryType,places.editorialSummary")
seen = set()
n = 0
for city in CITIES:
    c = G.CITY[city]
    for cat, qs in CATS.items():
        for q in qs:
            n += 1
            j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                              headers={"X-Goog-Api-Key": KEY, "X-Goog-FieldMask": FM},
                              json={"textQuery": f"{q} in {city}, United Arab Emirates", "maxResultCount": 10, "regionCode": "AE",
                                    "locationRestriction": {"rectangle": {"low": {"latitude": c[0] - 0.35, "longitude": c[1] - 0.35},
                                                                          "high": {"latitude": c[0] + 0.35, "longitude": c[1] + 0.35}}}}).json()
            if "error" in j:
                print("PD|ERR|" + json.dumps(j["error"])[:300]); continue
            for p in j.get("places") or []:
                nm = p.get("displayName", {}).get("text", "")
                la, lo = p["location"]["latitude"], p["location"]["longitude"]
                if norm(nm) in seen or norm(nm) in names or p.get("businessStatus") != "OPERATIONAL" or (p.get("userRatingCount") or 0) < 100:
                    continue
                if any(G.km((la, lo), q2) < 0.3 for q2 in pts):
                    continue
                seen.add(norm(nm))
                print("|".join(["PD", city, cat, nm.replace("|", "/"), p.get("formattedAddress", "").replace("|", "/"), f"{la:.6f}", f"{lo:.6f}",
                                str(p.get("userRatingCount")), str(p.get("rating")), p.get("websiteUri", "") or "", p.get("primaryType", "") or "",
                                (p.get("editorialSummary") or {}).get("text", "").replace("|", "/")]))
print(f"PD|SUMMARY|zapytań {n}, kandydatów {len(seen)}")
