"""Szczegóły i ceny wg wieku dla kodów z audit/viator_codes.txt. Log publiczny: tylko liczby i paczka zaszyfrowana (audit/viator_pub.pem)."""
import base64, gzip, json, os, subprocess, tempfile, time
import requests
H = {"exp-api-key": os.environ["VIATOR_SANDBOX_KEY"].strip(), "Accept": "application/json;version=2.0", "Accept-Language": "en-US"}
B = "https://api.sandbox.viator.com/partner"
def get(p):
    for k in range(5):
        r = requests.get(B + p, headers=H, timeout=60)
        if r.status_code != 429 and r.status_code < 500: return r
        time.sleep(min(30, int(r.headers.get("Retry-After") or 5 * (k + 1))))
    return r
out = {}; st = {}
for c in open("audit/viator_codes.txt").read().split():
    a, b = get("/products/" + c), get("/availability/schedules/" + c)
    st[(a.status_code, b.status_code)] = st.get((a.status_code, b.status_code), 0) + 1
    p = a.json() if a.ok else {}
    out[c] = {"p": {k: p.get(k) for k in ("status", "title", "description", "inclusions", "exclusions", "additionalInfo", "itinerary", "logistics", "pricingInfo", "productOptions", "cancellationPolicy", "supplier", "reviews", "productUrl", "bookingRequirements")}, "s": b.json() if b.ok else {"http": b.status_code}}
    time.sleep(0.3)
print("VS|", st)
with tempfile.TemporaryDirectory() as t:
    key = os.urandom(32).hex(); open(t + "/d", "wb").write(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))
    open(t + "/k", "w").write(key); env = {**os.environ, "VK": key}
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-in", t + "/d", "-out", t + "/e", "-pass", "env:VK"], check=True, env=env)
    subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "audit/viator_pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-in", t + "/k", "-out", t + "/ke"], check=True)
    print("VK|" + base64.b64encode(open(t + "/ke", "rb").read()).decode())
    b = base64.b64encode(open(t + "/e", "rb").read()).decode()
    for x in range(0, len(b), 8000): print("VD|" + b[x:x + 8000])
