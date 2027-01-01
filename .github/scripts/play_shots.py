# Zrzuty telefonu w Google Play. MODE=list: tylko odczyt (edycja robocza jest kasowana). MODE=replace: podmienia wszystkie na pliki z app/store/play.
import glob, hashlib, json, os, sys
import requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request
PKG = "ae.outtoday.app"; MODE = os.environ.get("MODE", "list"); LIMIT = 8
c = service_account.Credentials.from_service_account_info(json.loads(os.environ["SA"]), scopes=["https://www.googleapis.com/auth/androidpublisher"])
c.refresh(Request()); H = {"Authorization": "Bearer " + c.token}
B = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PKG}/edits"
def call(m, u, **k):
    r = requests.request(m, u, timeout=120, headers={**H, **k.pop("headers", {})}, **k)
    if not r.ok:
        print("BŁĄD", m, r.status_code, r.text[:500]); raise SystemExit(1)
    return r.json() if r.text.strip() else {}
E = call("POST", B, json={})["id"]; done = False
try:
    langs = [x["language"] for x in call("GET", f"{B}/{E}/listings").get("listings", [])]
    files = sorted(glob.glob("app/store/play/*.png"))
    for l in langs:
        im = call("GET", f"{B}/{E}/listings/{l}/phoneScreenshots").get("images", [])
        print("LANG", l, "zrzutów:", len(im))
        for i in im: print("IMG", l, i["id"], i.get("sha256", "")[:12], i.get("url"))
        if MODE == "replace":
            if not 2 <= len(files) <= LIMIT:
                print("STOP: plików", len(files)); sys.exit(1)
            call("DELETE", f"{B}/{E}/listings/{l}/phoneScreenshots")
            for f in files:
                call("POST", f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PKG}/edits/{E}/listings/{l}/phoneScreenshots?uploadType=media", data=open(f, "rb").read(), headers={"Content-Type": "image/png"})
                print("DODANO", l, f)
    if MODE == "replace":
        call("POST", f"{B}/{E}:commit"); done = True; print("COMMIT OK")
finally:
    if not done: requests.delete(f"{B}/{E}", headers=H, timeout=60)
