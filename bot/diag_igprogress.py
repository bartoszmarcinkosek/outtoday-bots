"""Tylko odczyt: postęp bota Instagram dziś – ostatnie zapisy w bot_pages i nowe wpisy od bota."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
since = "2026-11-28T10:50:00"
bp = db.get("bot_pages", {"select": "url,last_fetched_at", "url": "like.https://www.instagram.com/*", "last_fetched_at": f"gte.{since}", "order": "last_fetched_at.desc", "limit": "5000"})
print(f"IGP|posty przeczytane od 10:50 UTC: {len(bp)}; ostatni: {bp[0]['last_fetched_at'] if bp else '-'}")
for t in ("events", "deals", "places"):
    r = db.get(t, {"select": "title" if t != "places" else "name", "source_name": "like.*Instagram bot*", "created_at": f"gte.{since}", "limit": "2000"}) if t != "places" else []
    if t != "places":
        r2 = db.get(t, {"select": "created_at", "source_name": "like.*Instagram bot*", "created_at": f"gte.{since}", "order": "created_at.desc", "limit": "1"})
        print(f"IGP|{t}: nowe od bota {len(r)}; ostatni {r2[0]['created_at'] if r2 else '-'}")
