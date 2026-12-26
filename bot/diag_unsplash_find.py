"""Szukanie zdjęć na Unsplash (oficjalne API, klucz z sekretów) dla kart bez zdjęcia. Tylko odczyt.
Zapytania wpisane niżej (QUERIES) – po użyciu można podmienić. Wynik: US|zapytanie|id|autor|opis|adres miniatury (do obejrzenia przed wyborem)."""
import os
import requests

k = os.environ.get("UNSPLASH_KEY", "")
QUERIES = ["holi festival colours crowd", "holi colour powder celebration", "vintage motorcycle show", "classic motorcycles parked row", "cafe racer motorcycle park", "taekwondo competition", "fencing competition"]
for q in QUERIES:
    r = requests.get("https://api.unsplash.com/search/photos", params={"query": q, "per_page": 8, "orientation": "portrait"},
                     headers={"Authorization": f"Client-ID {k}", "Accept-Version": "v1"}, timeout=20)
    if not r.ok:
        print("US|ERR", q, r.status_code)
        continue
    for p in r.json().get("results", []):
        print("US|" + "|".join([q, p["id"], p["user"]["name"], (p.get("alt_description") or "")[:70], p["urls"]["small"]]))

for pid in ():  # gdzie zrobiono zdjęcie (miejsce konkretne = tylko prawdziwe)
    j = requests.get(f"https://api.unsplash.com/photos/{pid}", headers={"Authorization": f"Client-ID {k}", "Accept-Version": "v1"}, timeout=20).json()
    print("UL|" + "|".join([pid, str(j.get("location")), str(j.get("description")), str([t.get("title") for t in j.get("tags", [])]), str(j.get("created_at"))]))
