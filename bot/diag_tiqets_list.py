"""Lista ofert Tiqets z ZEA do porównania cen. Repo i logi są publiczne: w logu tylko liczby i paczka zaszyfrowana kluczem publicznym audit/viator_pub.pem (klucz prywatny poza repo)."""
import base64, collections, gzip, json, os, re, subprocess, tempfile, time
import requests
K = (os.environ.get("TIQETS_API_TOKEN") or "").strip()
print("TQ|token", "jest" if K else "BRAK SEKRETU")
if not K: raise SystemExit(0)
H = {"Authorization": "Token " + K, "User-Agent": "OutToday", "Accept": "application/json"}
out, page, tot = {}, 1, None
while tot is None or (page - 1) * 100 < tot:
    for k in range(5):
        r = requests.get("https://api.tiqets.com/v2/products", headers=H, params={"country_name": "United Arab Emirates", "currency": "AED", "lang": "en", "page": page, "page_size": 100}, timeout=60)
        if r.status_code != 429 and r.status_code < 500: break
        time.sleep(5 * (k + 1))
    print(f"TQ|strona {page}|HTTP {r.status_code}")
    if not r.ok: print("TQ|błąd|", re.sub(re.escape(K), "***", r.text)[:300]); break
    j = r.json(); tot = (j.get("pagination") or {}).get("total") or 0; ps = j.get("products") or []
    if not ps: break
    for p in ps: out[str(p.get("id"))] = {k: v for k, v in p.items() if k != "images"}
    page += 1; time.sleep(0.5)
print("TQ|razem", tot, "|pobrane", len(out))
print("TQ|miasta", dict(collections.Counter(p.get("city_name") for p in out.values()).most_common(12)))
print("TQ|kraje", dict(collections.Counter(p.get("country_name") for p in out.values()).most_common(5)))
print("TQ|sprzedaż", dict(collections.Counter(p.get("sale_status") for p in out.values())))
print("TQ|partner w linku", dict(collections.Counter((re.search(r"[?&]partner=([^&]+)", p.get("product_url") or "") or [0, "brak"])[1] for p in out.values())))
with tempfile.TemporaryDirectory() as t:
    key = os.urandom(32).hex(); open(t + "/d", "wb").write(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))
    open(t + "/k", "w").write(key); env = {**os.environ, "VK": key}
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-in", t + "/d", "-out", t + "/e", "-pass", "env:VK"], check=True, env=env)
    subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "audit/viator_pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-in", t + "/k", "-out", t + "/ke"], check=True)
    print("VK|" + base64.b64encode(open(t + "/ke", "rb").read()).decode())
    b = base64.b64encode(open(t + "/e", "rb").read()).decode()
    for x in range(0, len(b), 8000): print("VD|" + b[x:x + 8000])
