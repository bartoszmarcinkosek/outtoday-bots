"""Tylko odczyt (19.12.2026): dostępność apki w wybranych krajach App Store i powody blokady (contentStatuses)."""
import os, time, jwt, requests
KEY = open(os.environ["EXPO_ASC_API_KEY_PATH"]).read()
APP = os.environ.get("ASC_APP_ID", "6837590273")
def tok():
    return jwt.encode({"iss": os.environ["EXPO_ASC_ISSUER_ID"], "iat": int(time.time()), "exp": int(time.time()) + 900,
                       "aud": "appstoreconnect-v1"}, KEY, algorithm="ES256", headers={"kid": os.environ["EXPO_ASC_KEY_ID"]})
def get(url):
    r = requests.get(url if url.startswith("http") else "https://api.appstoreconnect.apple.com/" + url, headers={"Authorization": f"Bearer {tok()}"}, timeout=60)
    print("AV|HTTP", r.status_code, url[:90]); r.raise_for_status(); return r.json()
a = get(f"v1/apps/{APP}/appAvailabilityV2")
aid = a["data"]["id"]; print("AV|availability", aid, a["data"]["attributes"])
url = f"v2/appAvailabilities/{aid}/territoryAvailabilities?limit=200&include=territory"
seen = 0
while url:
    j = get(url)
    for t in j["data"]:
        tid = t["relationships"]["territory"]["data"]["id"]; at = t["attributes"]; seen += 1
        if tid in ("ARE", "SAU", "QAT", "POL", "USA", "KWT") or not at.get("available") or at.get("contentStatuses") not in (None, [], ["AVAILABLE"]):
            print(f"AV|{tid}|available={at.get('available')}|status={at.get('contentStatuses')}|release={at.get('releaseDate')}|preorder={at.get('preOrderEnabled')}")
    url = j.get("links", {}).get("next")
print("AV|razem", seen)
