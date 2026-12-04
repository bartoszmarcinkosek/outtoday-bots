"""Tylko odczyt, bez AI: wydarzenia bez godziny startu (start w ciągu 30 dni), których link to post na Instagramie –
wypisuje treść tego posta z oficjalnego konta (Graph API business_discovery), żeby kontrola treści mogła wpisać godzinę.
Linie: NI|id|start_date|end_date|city|title|venue|źródło|permalink|data posta|treść posta  (albo ...|NO_POST|powód)."""
import os, sys, re, time, collections, datetime as dt, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R
from instagram import G, ig_user_id  # noqa: E402
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
t = R.today_uae()
ev = db.get("events", {"select": "id,title,city,start_date,end_date,official_url,source_name,venue", "status": "eq.approved",
                       "start_time": "is.null", "official_url": "like.*instagram.com*",
                       "or": f"(end_date.gte.{t},and(end_date.is.null,start_date.gte.{t}))", "limit": "5000"})
ev = [e for e in ev if dt.date.fromisoformat(e["start_date"]) <= t + dt.timedelta(days=30)]
code = lambda u: (re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([^/?#]+)", u or "") or [None, None])[1]
by = collections.defaultdict(list)
for e in ev:
    m = re.search(r"@([A-Za-z0-9_.]+)", e.get("source_name") or "")
    by[m.group(1) if m else ""].append(e)
tok = os.environ["IG_ACCESS_TOKEN"].strip(); ig = ig_user_id(tok)
row = lambda e: "|".join(str(e.get(k) or "").replace("|", "/") for k in ("id", "start_date", "end_date", "city", "title", "venue", "source_name", "official_url"))
for h, es in sorted(by.items(), key=lambda kv: min(x["start_date"] for x in kv[1])):
    posts, err = {}, ""
    if not h:
        err = "brak konta w source_name"
    else:
        r = requests.get(f"{G}/{ig}", params={"fields": f"business_discovery.username({h}){{media.limit(80){{caption,timestamp,permalink}}}}", "access_token": tok}, timeout=60).json()
        if "error" in r:
            err = r["error"].get("message", "")[:90]
        else:
            for m in ((r["business_discovery"].get("media") or {}).get("data") or []):
                posts[code(m.get("permalink"))] = m
        time.sleep(1)
    for e in es:
        p = posts.get(code(e["official_url"]))
        if not p:
            print(f"NI|{row(e)}|NO_POST|{err or 'posta nie ma wśród 80 ostatnich'}", flush=True); continue
        cap = re.sub(r"\s+", " ", p.get("caption") or "")[:1800].replace("|", "/")
        print(f"NI|{row(e)}|{p['timestamp'][:10]}|{cap}", flush=True)
    if "request limit" in err:
        print("NI|limit – koniec"); break
