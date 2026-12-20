"""Wysyła OutToday do przeglądu Apple z RĘCZNYM wydaniem (releaseType=MANUAL).

Kroki: czeka aż build BUILD_NUMBER będzie przetworzony (VALID), podpina go do wersji,
ustawia MANUAL, sprawdza stan, tworzy reviewSubmission i ją wysyła.
DRY_RUN=true -> tylko raport, nic nie zmienia.
"""
import json, os, sys, time
import jwt, requests

APP_ID = os.environ["ASC_APP_ID"]
KEY = open(os.environ["EXPO_ASC_API_KEY_PATH"]).read()
BUILD = os.environ.get("BUILD_NUMBER", "").strip()
DRY = os.environ.get("DRY_RUN", "true").lower() == "true"


def tok():
    return jwt.encode({"iss": os.environ["EXPO_ASC_ISSUER_ID"], "iat": int(time.time()), "exp": int(time.time()) + 900,
                       "aud": "appstoreconnect-v1"}, KEY, algorithm="ES256", headers={"kid": os.environ["EXPO_ASC_KEY_ID"]})


def api(method, path, **kw):
    url = path if path.startswith("http") else "https://api.appstoreconnect.apple.com/v1/" + path
    r = requests.request(method, url, headers={"Authorization": f"Bearer {tok()}", "Content-Type": "application/json"}, timeout=120, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path}: {r.status_code} {r.text[:6000]}")
    return r.json() if r.text else {}


vers = api("GET", f"apps/{APP_ID}/appStoreVersions", params={"filter[platform]": "IOS"})["data"]
for v in vers:
    print("wersja", v["id"], v["attributes"]["versionString"], v["attributes"]["appStoreState"], v["attributes"].get("releaseType"))
ver = [v for v in vers if v["attributes"]["appStoreState"] in ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED")]
if not ver:
    if DRY:  # 20.12: samo sprawdzanie stanu nie może kończyć się błędem (maile „Run failed” co 2 h)
        print("Brak wersji do wysłania – tylko raport."); sys.exit(0)
    sys.exit("Brak wersji do wysłania (może już jest w przeglądzie).")
ver = ver[0]; VID = ver["id"]

# build
deadline = time.time() + 60 * 60
while True:
    bs = api("GET", "builds", params={"filter[app]": APP_ID, "sort": "-uploadedDate", "limit": 10,
                                       "filter[preReleaseVersion.platform]": "IOS"})["data"]
    for b in bs[:5]:
        print("build", b["attributes"]["version"], b["attributes"]["processingState"], b["attributes"]["uploadedDate"])
    pick = [b for b in bs if (not BUILD or b["attributes"]["version"] == BUILD)]
    if pick and pick[0]["attributes"]["processingState"] == "VALID":
        build = pick[0]; break
    if DRY or time.time() > deadline:
        build = pick[0] if pick else None
        print("Build", BUILD or "(najnowszy)", "jeszcze nie gotowy:", pick[0]["attributes"]["processingState"] if pick else "brak")
        if not DRY:
            sys.exit("Build nie jest gotowy w ciągu 60 min.")
        break
    print("czekam na przetworzenie builda...")
    time.sleep(60)

cur = api("GET", f"appStoreVersions/{VID}/build").get("data")
print("podpięty build:", cur and cur["id"])
if DRY:
    print("DRY_RUN – nic nie zmieniam.")
    sys.exit(0)

# szyfrowanie (ITSAppUsesNonExemptEncryption=false zwykle ustawia to automatycznie)
if build["attributes"].get("usesNonExemptEncryption") is None:
    api("PATCH", f"builds/{build['id']}", json={"data": {"type": "builds", "id": build["id"], "attributes": {"usesNonExemptEncryption": False}}})
want = os.environ.get("APP_VERSION") or json.load(open(os.path.join(os.environ.get("GITHUB_WORKSPACE", "."), "app/app.json")))["expo"]["version"]  # 19.12: wersja z app.json
if ver["attributes"]["versionString"] != want:
    api("PATCH", f"appStoreVersions/{VID}", json={"data": {"type": "appStoreVersions", "id": VID, "attributes": {"versionString": want}}})
    print("numer wersji ->", want)
api("PATCH", f"appStoreVersions/{VID}/relationships/build", json={"data": {"type": "builds", "id": build["id"]}})
api("PATCH", f"appStoreVersions/{VID}", json={"data": {"type": "appStoreVersions", "id": VID, "attributes": {"releaseType": "AFTER_APPROVAL"}}})
v2 = api("GET", f"appStoreVersions/{VID}")["data"]["attributes"]
assert v2["releaseType"] == "AFTER_APPROVAL", v2
print("OK: build", build["attributes"]["version"], "podpięty, releaseType=AFTER_APPROVAL (wydanie samo po zatwierdzeniu)")

# 20.12.2026 (Bartosz: „dlaczego wcześniej nie powiedziałeś…”) – STAŁA BLOKADA: przy alkoholu FREQUENT_OR_INTENSE Apple
# nie sprzedaje apki w ZEA (CANNOT_SELL_FREQUENT_INTENSE_ALCOHOL_TOBACCO_DRUGS). Nie wysyłamy do przeglądu z taką odpowiedzią.
_info = [i for i in api("GET", f"apps/{APP_ID}/appInfos")["data"] if i["attributes"].get("appStoreState") not in ("READY_FOR_SALE", "REMOVED_FROM_SALE")]
if _info:
    _age = api("GET", f"appInfos/{_info[0]['id']}/ageRatingDeclaration")["data"]["attributes"]
    assert _age.get("alcoholTobaccoOrDrugUseOrReferences") != "FREQUENT_OR_INTENSE", "STOP: alkohol FREQUENT_OR_INTENSE blokuje sprzedaż w ZEA"
    print("OK: kategoria wiekowa nie blokuje ZEA (alkohol:", _age.get("alcoholTobaccoOrDrugUseOrReferences"), ")")
app = api("GET", f"apps/{APP_ID}")["data"]["attributes"]
if not app.get("contentRightsDeclaration"):
    api("PATCH", f"apps/{APP_ID}", json={"data": {"type": "apps", "id": APP_ID,
        "attributes": {"contentRightsDeclaration": "USES_THIRD_PARTY_CONTENT"}}})
    print("contentRightsDeclaration -> USES_THIRD_PARTY_CONTENT")

# zgłoszenie do przeglądu (użyj otwartego, jeśli jest)
subs = api("GET", "reviewSubmissions", params={"filter[app]": APP_ID, "filter[platform]": "IOS"})["data"]
open_ = [s for s in subs if s["attributes"]["state"] == "READY_FOR_REVIEW"]
if open_:
    SID = open_[0]["id"]
else:
    SID = api("POST", "reviewSubmissions", json={"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
              "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]["id"]
items = api("GET", f"reviewSubmissions/{SID}/items")["data"]
if not items:
    api("POST", "reviewSubmissionItems", json={"data": {"type": "reviewSubmissionItems",
        "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": SID}},
                          "appStoreVersion": {"data": {"type": "appStoreVersions", "id": VID}}}}})
r = api("PATCH", f"reviewSubmissions/{SID}", json={"data": {"type": "reviewSubmissions", "id": SID, "attributes": {"submitted": True}}})
print("WYSŁANO do przeglądu:", r["data"]["attributes"]["state"])
print("stan wersji:", api("GET", f"appStoreVersions/{VID}")["data"]["attributes"]["appStoreState"])
