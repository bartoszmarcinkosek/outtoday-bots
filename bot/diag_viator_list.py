"""Lista ofert Viatora (klucz testowy) do porównania cen. Repo i logi są publiczne: w logu tylko liczby i paczka zaszyfrowana kluczem publicznym audit/viator_pub.pem (klucz prywatny poza repo)."""
import base64, gzip, json, os, subprocess, tempfile, time
import requests
H = {"exp-api-key": os.environ["VIATOR_SANDBOX_KEY"].strip(), "Accept": "application/json;version=2.0", "Accept-Language": "en-US"}
B = "https://api.sandbox.viator.com/partner"
D = {"Dubai": "828", "Abu Dhabi": "4474", "Sharjah": "26417", "Ras Al Khaimah": "25313", "Fujairah": "4473", "Ajman": "38683", "Umm Al Quwain": "50365", "Al Ain": "25942"}
def post(body):
    for k in range(6):
        r = requests.post(B + "/products/search", headers=H, json=body, timeout=60)
        if r.status_code != 429 and r.status_code < 500: return r
        time.sleep(min(60, int(r.headers.get("Retry-After") or 5 * (k + 1))))
    return r
out = {}
for n, i in D.items():
    start, tot, err, got = 1, None, "", 0
    while tot is None or start <= tot:
        r = post({"filtering": {"destination": i}, "sorting": {"sort": "TRAVELER_RATING", "order": "DESCENDING"}, "currency": "USD", "pagination": {"start": start, "count": 50}})
        if not r.ok: err = f"HTTP {r.status_code} przy {start}"; break
        j = r.json(); tot = j.get("totalCount") or 0; ps = j.get("products") or []
        if not ps: break
        for p in ps:
            rv = p.get("reviews") or {}; pr = p.get("pricing") or {}
            out.setdefault(p["productCode"], {"n": [], "t": p.get("title"), "d": (p.get("description") or "")[:260], "r": rv.get("combinedAverageRating"), "c": rv.get("totalReviews"), "p": (pr.get("summary") or {}).get("fromPrice"), "b": (pr.get("summary") or {}).get("fromPriceBeforeDiscount"), "h": p.get("duration"), "u": (p.get("productUrl") or "").split("?")[0], "g": p.get("tags"), "f": p.get("flags")})["n"].append(n)
        got += len(ps); start += 50; time.sleep(0.4)
    print(f"VL|{n}|razem {tot}|pobrane {got}|{err}")
with tempfile.TemporaryDirectory() as t:
    key = os.urandom(32).hex(); open(t + "/d", "wb").write(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))
    open(t + "/k", "w").write(key); env = {**os.environ, "VK": key}
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-in", t + "/d", "-out", t + "/e", "-pass", "env:VK"], check=True, env=env)
    subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "audit/viator_pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-in", t + "/k", "-out", t + "/ke"], check=True)
    print("VK|" + base64.b64encode(open(t + "/ke", "rb").read()).decode())
    b = base64.b64encode(open(t + "/e", "rb").read()).decode()
    for x in range(0, len(b), 8000): print("VD|" + b[x:x + 8000])
