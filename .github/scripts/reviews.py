"""Tylko odczyt (22.12.2026): opinie i oceny z App Store i Google Play. Bez nazw autorów (publiczne logi)."""
import json, os, time, jwt, requests
APP, PKG = "6837590273", "ae.outtoday.app"
def cl(s): return " ".join(str(s or "").split())[:600]
try:
    t = jwt.encode({"iss": os.environ["ISS"], "iat": int(time.time()), "exp": int(time.time()) + 900, "aud": "appstoreconnect-v1"},
                   os.environ["P8"], algorithm="ES256", headers={"kid": os.environ["KID"]})
    r = requests.get(f"https://api.appstoreconnect.apple.com/v1/apps/{APP}/customerReviews?limit=100&sort=-createdDate&include=response", headers={"Authorization": f"Bearer {t}"}, timeout=60)
    d = r.json().get("data", []); print("RV|ios|HTTP", r.status_code, "| opinie z tekstem:", len(d))
    for x in d:
        a = x["attributes"]; ans = bool((x.get("relationships", {}).get("response") or {}).get("data"))
        print(f"RV|ios|{a['createdDate'][:10]}|{a['rating']}*|{a['territory']}|odpowiedź={ans}|{cl(a.get('title'))}|{cl(a.get('body'))}")
except Exception as e: print("RV|ios|błąd", type(e).__name__)
for c in ("ae", "sa", "us", "gb"):
    try:
        j = requests.get(f"https://itunes.apple.com/lookup?id={APP}&country={c}&t={int(time.time())}", timeout=30).json()
        for x in j["results"]: print(f"RV|ios|sklep {c}|ocen {x.get('userRatingCount')}|średnia {x.get('averageUserRating')}")
    except Exception as e: print("RV|ios|sklep", c, type(e).__name__)
try:
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    s = AuthorizedSession(service_account.Credentials.from_service_account_info(json.loads(os.environ["SA"]), scopes=["https://www.googleapis.com/auth/androidpublisher"]))
    r = s.get(f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}/reviews?maxResults=100", timeout=60)
    d = r.json().get("reviews", []); print("RV|android|HTTP", r.status_code, "| opinie z tekstem (ostatni tydzień):", len(d))
    if r.status_code != 200: print("RV|android|", cl(r.json().get("error", {}).get("message")))
    for x in d:
        u = next(c["userComment"] for c in x["comments"] if "userComment" in c); ans = any("developerComment" in c for c in x["comments"])
        print(f"RV|android|{time.strftime('%Y-%m-%d', time.gmtime(int(u['lastModified']['seconds'])))}|{u['starRating']}*|{u.get('reviewerLanguage')}|odpowiedź={ans}|{cl(u['text'])}")
except Exception as e: print("RV|android|błąd", type(e).__name__)
