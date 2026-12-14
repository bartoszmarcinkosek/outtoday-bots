"""14.12.2026: tylko odczyt – ile limitu aplikacji Instagrama zużyto (nagłówek X-App-Usage) po 1 lekkim zapytaniu."""
import os, requests, json
tok = os.environ["IG_ACCESS_TOKEN"].strip()
r = requests.get("https://graph.facebook.com/v21.0/me", params={"fields": "id", "access_token": tok}, timeout=30)
print("IU|x-app-usage:", r.headers.get("x-app-usage"), "| x-business-use-case-usage:", (r.headers.get("x-business-use-case-usage") or "")[:300], "| status", r.status_code)
