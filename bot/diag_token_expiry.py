"""13.12.2026: tylko odczyt – kiedy wygasa token Instagrama (wypisuje tylko daty, nigdy tokenu)."""
import os, requests, datetime as dt
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
j = requests.get("https://graph.facebook.com/v21.0/debug_token", params={"input_token": tok, "access_token": tok}, timeout=30).json()
d = j.get("data", {})
f = lambda t: dt.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d") if t else "nigdy (0)"
print("TK|ważny:", d.get("is_valid"), "| typ:", d.get("type"), "| wygasa:", f(d.get("expires_at")), "| dostęp do danych do:", f(d.get("data_access_expires_at")), "| błąd:", (j.get("error") or {}).get("message", "")[:80])
