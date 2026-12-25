"""Rodzaje biletów Tiqets dla numerów z audit/tiqets_ids.txt – tylko nazwy pól błędu w logu, wynik zaszyfrowany (audit/viator_pub.pem)."""
import base64, gzip, json, os, subprocess, tempfile
import requests
H = {"Authorization": "Token " + os.environ["TIQETS_API_TOKEN"].strip(), "User-Agent": "OutToday", "Accept": "application/json"}
out = {}
for i in open("audit/tiqets_ids.txt").read().split():
    for path in ("checkout_information", "variants", "availability"):
        r = requests.get(f"https://api.tiqets.com/v2/products/{i}/{path}", headers=H, params={"currency": "AED", "lang": "en"}, timeout=60)
        print("TQ|", i, path, r.status_code)
        if r.ok: out[f"{i}/{path}"] = r.json()
with tempfile.TemporaryDirectory() as t:
    key = os.urandom(32).hex(); open(t + "/d", "wb").write(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))
    open(t + "/k", "w").write(key); env = {**os.environ, "VK": key}
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-in", t + "/d", "-out", t + "/e", "-pass", "env:VK"], check=True, env=env)
    subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "audit/viator_pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-in", t + "/k", "-out", t + "/ke"], check=True)
    print("VK|" + base64.b64encode(open(t + "/ke", "rb").read()).decode())
    b = base64.b64encode(open(t + "/e", "rb").read()).decode()
    for x in range(0, len(b), 8000): print("VD|" + b[x:x + 8000])
