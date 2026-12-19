"""19.12.2026: tworzy nową wersję App Store (APP_VERSION, np. 1.0.1), jeśli nie ma wersji do edycji. Nic nie wysyła do przeglądu."""
import os, sys, time, jwt, requests
KEY = open(os.environ["EXPO_ASC_API_KEY_PATH"]).read(); APP = os.environ.get("ASC_APP_ID", "6837590273"); WANT = os.environ["APP_VERSION"]
def tok():
    return jwt.encode({"iss": os.environ["EXPO_ASC_ISSUER_ID"], "iat": int(time.time()), "exp": int(time.time()) + 900,
                       "aud": "appstoreconnect-v1"}, KEY, algorithm="ES256", headers={"kid": os.environ["EXPO_ASC_KEY_ID"]})
def api(m, path, **kw):
    r = requests.request(m, "https://api.appstoreconnect.apple.com/" + path, headers={"Authorization": f"Bearer {tok()}", "Content-Type": "application/json"}, timeout=60, **kw)
    if r.status_code >= 400: sys.exit(f"{m} {path}: {r.status_code} {r.text[:600]}")
    return r.json() if r.text else {}
vs = api("GET", f"v1/apps/{APP}/appStoreVersions?filter[platform]=IOS")["data"]
for v in vs: print("NV|", v["attributes"]["versionString"], v["attributes"]["appStoreState"])
if any(v["attributes"]["appStoreState"] in ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED") for v in vs):
    print("NV|jest już wersja do edycji – nic nie tworzę"); sys.exit(0)
r = api("POST", "v1/appStoreVersions", json={"data": {"type": "appStoreVersions", "attributes": {"platform": "IOS", "versionString": WANT, "releaseType": "AFTER_APPROVAL"},
        "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})
print("NV|utworzona", r["data"]["id"], WANT)
