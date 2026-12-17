"""Szukanie zdjęć na Unsplash (oficjalne API, klucz z sekretów) dla kart bez zdjęcia. Tylko odczyt.
Zapytania wpisane niżej (QUERIES) – po użyciu można podmienić. Wynik: US|zapytanie|id|autor|opis|adres miniatury (do obejrzenia przed wyborem)."""
import os
import requests

k = os.environ.get("UNSPLASH_KEY", "")
QUERIES = ["dubai marina dhow night", "dubai marina yacht cruise", "dubai water canal night", "dhow dinner cruise dubai", "yellow speedboat tour sea", "dubai creek dhow lights", "desert quad bike dunes", "camel farm dubai", "arabian beach palm trees calm sea", "park palm trees lawn uae", "wadi hiking rocky mountains uae", "trampoline park indoor colorful", "bowling alley lanes", "sculpture studio gallery white", "parasailing sea", "wakeboarding sea", "stone fort tower oman", "escape room dark door"]
for q in QUERIES:
    r = requests.get("https://api.unsplash.com/search/photos", params={"query": q, "per_page": 8, "orientation": "portrait"},
                     headers={"Authorization": f"Client-ID {k}", "Accept-Version": "v1"}, timeout=20)
    if not r.ok:
        print("US|ERR", q, r.status_code)
        continue
    for p in r.json().get("results", []):
        print("US|" + "|".join([q, p["id"], p["user"]["name"], (p.get("alt_description") or "")[:70], p["urls"]["small"]]))
