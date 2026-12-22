"""Szukanie zdjęć na Unsplash (oficjalne API, klucz z sekretów) dla kart bez zdjęcia. Tylko odczyt.
Zapytania wpisane niżej (QUERIES) – po użyciu można podmienić. Wynik: US|zapytanie|id|autor|opis|adres miniatury (do obejrzenia przed wyborem)."""
import os
import requests

k = os.environ.get("UNSPLASH_KEY", "")
QUERIES = ["BAPS Hindu Mandir Abu Dhabi", "hindu temple abu dhabi", "smashed plates broken", "sledgehammer smashing", "cricket nets batting", "cricket bat ball indoor", "butterfly on flower greenhouse", "laser tag neon", "neon led floor game", "indoor golf simulator"]
for q in QUERIES:
    r = requests.get("https://api.unsplash.com/search/photos", params={"query": q, "per_page": 8, "orientation": "portrait"},
                     headers={"Authorization": f"Client-ID {k}", "Accept-Version": "v1"}, timeout=20)
    if not r.ok:
        print("US|ERR", q, r.status_code)
        continue
    for p in r.json().get("results", []):
        print("US|" + "|".join([q, p["id"], p["user"]["name"], (p.get("alt_description") or "")[:70], p["urls"]["small"]]))
