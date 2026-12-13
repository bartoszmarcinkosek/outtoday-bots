"""13.12.2026: tylko odczyt – czy trasa spacerowa „przy Dolphin Park w stronę Al Reem” istnieje w Google Maps."""
import os, requests
KEY = os.environ.get("GOOGLE_GEOCODE_KEY", "").strip()
F = "places.displayName,places.formattedAddress,places.location,places.types,places.rating,places.userRatingCount,places.editorialSummary"
for q in ["Dolphin Park Abu Dhabi", "walking track near Dolphin Park Abu Dhabi", "jogging track Al Nahyan Abu Dhabi",
          "cycling track Al Khaleej Al Arabi Street Abu Dhabi", "walking path towards Al Reem Island Abu Dhabi", "Al Reem Island bridge walkway"]:
    j = requests.post("https://places.googleapis.com/v1/places:searchText", timeout=30,
                      headers={"X-Goog-Api-Key": KEY, "X-Goog-FieldMask": F},
                      json={"textQuery": q, "maxResultCount": 5,
                            "locationBias": {"circle": {"center": {"latitude": 24.4529, "longitude": 54.4058}, "radius": 4000}}}).json()
    for p in j.get("places", []):
        loc = p.get("location", {})
        print(f"WK|{q[:40]}|{p['displayName']['text']}|{p.get('formattedAddress','')[:60]}|{loc.get('latitude',0):.5f},{loc.get('longitude',0):.5f}|{','.join(p.get('types',[])[:3])}|{p.get('rating','')}/{p.get('userRatingCount','')}|{(p.get('editorialSummary') or {}).get('text','')[:80]}")
