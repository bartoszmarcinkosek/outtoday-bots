"""Liczba ofert Viatora na miasto (klucz testowy). Repo i logi są publiczne: drukujemy TYLKO liczby, żadnych treści z API ani klucza."""
import os
import requests
K = os.environ.get("VIATOR_SANDBOX_KEY", "").strip()
H = {"exp-api-key": K, "Accept": "application/json;version=2.0", "Accept-Language": "en-US"}
B = "https://api.sandbox.viator.com/partner"
D = {"Dubai": "828", "Abu Dhabi": "4474", "Sharjah": "26417", "Ras Al Khaimah": "25313", "Fujairah": "4473", "Ajman": "38683", "Umm Al Quwain": "50365"}
print("klucz ustawiony:", bool(K))
if K:
    r = requests.get(B + "/destinations", headers=H, timeout=60)
    print("destinations HTTP", r.status_code)
    if r.ok:
        for x in r.json().get("destinations", []):
            if x.get("name") == "Al Ain":
                D["Al Ain"] = str(x["destinationId"])
    for n, i in D.items():
        r = requests.post(B + "/products/search", headers=H, timeout=60,
                          json={"filtering": {"destination": i}, "currency": "USD", "pagination": {"start": 1, "count": 1}})
        print(f"VC|{n}|{i}|HTTP {r.status_code}|{r.json().get('totalCount') if r.ok else ''}")
