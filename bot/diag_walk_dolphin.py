"""13.12.2026: tylko odczyt – czy trasa spacerowa „przy Dolphin Park w stronę Al Reem” istnieje w Google Maps."""
import os, requests
KEY = os.environ.get("GOOGLE_GEOCODE_KEY", "").strip()
F = "places.displayName,places.formattedAddress,places.location,places.types,places.rating,places.userRatingCount,places.editorialSummary"
for q in [] and ["Dolphin Park Abu Dhabi", "walking track near Dolphin Park Abu Dhabi", "jogging track Al Nahyan Abu Dhabi",
          "cycling track Al Khaleej Al Arabi Street Abu Dhabi", "walking path towards Al Reem Island Abu Dhabi", "Al Reem Island bridge walkway"]:
    j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                      headers={"X-Goog-Api-Key": KEY, "X-Goog-FieldMask": F},
                      json={"textQuery": q, "maxResultCount": 5,
                            "locationBias": {"circle": {"center": {"latitude": 24.4529, "longitude": 54.4058}, "radius": 4000}}}).json()
    for p in j.get("places", []):
        loc = p.get("location", {})
        print(f"WK|{q[:40]}|{p['displayName']['text']}|{p.get('formattedAddress','')[:60]}|{loc.get('latitude',0):.5f},{loc.get('longitude',0):.5f}|{','.join(p.get('types',[])[:3])}|{p.get('rating','')}/{p.get('userRatingCount','')}|{(p.get('editorialSummary') or {}).get('text','')[:80]}")

# 13.12.2026: Scorpions – dwie czekające karty z różnymi datami (23.04 i 9.05.2027); co mówi oficjalna strona
import re, sys
sys.path.insert(0, os.path.dirname(__file__))
try:
    import run as R
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    for e in db.get("events", {"select": "id,title,start_date,start_time,official_url,url,description", "title": "ilike.*scorpions*"}):
        print("SC|card", e["id"], e["start_date"], e.get("start_time"), e.get("official_url"), e.get("url"), (e.get("description") or "")[:150])
        for u in {e.get("official_url"), e.get("url")} - {None}:
            if "instagram" in u: continue
            try:
                t = re.sub(r"<[^>]+>", " ", requests.get(u, timeout=30, headers={"User-Agent": "Mozilla/5.0"}).text)
                for m in re.finditer(r"(?i)scorpions.{0,200}", t):
                    s = re.sub(r"\s+", " ", m.group(0))
                    if re.search(r"20(26|27)|april|may|apr|\d{1,2}\s", s, re.I): print("SC|page", u[:60], "|", s[:200])
            except Exception as x: print("SC|err", u, x)
except Exception as x:
    print("SC|err", x)
