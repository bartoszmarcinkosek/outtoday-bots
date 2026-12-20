"""20.12.2026: udostępnij build testerom TestFlight (wszystkie grupy wewnętrzne). Bez adresów testerów w logu (repo publiczne)."""
import os, time, jwt, requests
KEY = open(os.environ["EXPO_ASC_API_KEY_PATH"]).read()
APP = os.environ.get("ASC_APP_ID", "6837590273")
NUM = os.environ.get("BUILD_NUMBER", "")
B = "https://api.appstoreconnect.apple.com/"
def tok():
    return jwt.encode({"iss": os.environ["EXPO_ASC_ISSUER_ID"], "iat": int(time.time()), "exp": int(time.time()) + 900,
                       "aud": "appstoreconnect-v1"}, KEY, algorithm="ES256", headers={"kid": os.environ["EXPO_ASC_KEY_ID"]})
def req(m, url, **kw):
    r = requests.request(m, url if url.startswith("http") else B + url, headers={"Authorization": f"Bearer {tok()}"}, timeout=60, **kw)
    print("TF|HTTP", m, r.status_code, url[:80])
    if r.status_code >= 400: print("TF|ERR", r.text[:400])
    return r
bs = req("GET", f"v1/builds?filter[app]={APP}&sort=-uploadedDate&limit=6&include=preReleaseVersion").json()
ver = {i["id"]: i["attributes"].get("version") for i in bs.get("included", [])}
target = None
for b in bs["data"]:
    a = b["attributes"]; pv = ver.get(b["relationships"]["preReleaseVersion"]["data"]["id"])
    print(f"TF|build|{pv}|{a['version']}|{a['processingState']}|encryption={a.get('usesNonExemptEncryption')}|expired={a.get('expired')}")
    if a["version"] == NUM: target = b
gs = req("GET", f"v1/apps/{APP}/betaGroups?limit=50").json()["data"]
for g in gs: print(f"TF|group|{g['attributes']['name']}|internal={g['attributes'].get('isInternalGroup')}|autoAll={g['attributes'].get('hasAccessToAllBuilds')}")
if target and target["attributes"]["processingState"] == "VALID":
    if target["attributes"].get("usesNonExemptEncryption") is None:
        req("PATCH", f"v1/builds/{target['id']}", json={"data": {"type": "builds", "id": target["id"], "attributes": {"usesNonExemptEncryption": False}}})
    for g in gs:
        if g["attributes"].get("isInternalGroup") and not g["attributes"].get("hasAccessToAllBuilds"):
            r = req("POST", f"v1/betaGroups/{g['id']}/relationships/builds", json={"data": [{"type": "builds", "id": target["id"]}]})
            print("TF|dodany do", g["attributes"]["name"], r.status_code)
    print("TF|OK build", NUM)
elif NUM:
    print("TF|build", NUM, "jeszcze nie gotowy albo brak")
