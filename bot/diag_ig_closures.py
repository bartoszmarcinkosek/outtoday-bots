"""2.01.2027: tylko odczyt, bez AI – posty organizatorów z ostatnich HOURS godzin, które mówią o odwołaniu, przełożeniu albo zamknięciu.
Najpierw konta z wydarzeń trwających i startujących w ciągu 8 dni, potem reszta kont. Linie: CL|konto|czas|link|treść ; CN| = podsumowanie."""
import os, sys, re, time, datetime as dt, json, requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R
from instagram import G, ig_user_id  # noqa: E402
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOURS = int(os.environ.get("HOURS") or "40")
P = re.compile(r"postpone|cancel+(ed|ation)|resched|temporar\w+ (clos|suspend|paus)|(is|are|will be|remain\w*|now) closed|suspend|until further notice|(not|no longer) (be )?(tak\w+ place|go\w* ahead|proceed|open)|current situation|safety of our|new date|تأجيل|تاجيل|إلغاء|الغاء|مغلق|إغلاق|تعليق|إشعار آخر", re.I)
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
t = R.today_uae()
ev = db.get("events", {"select": "title,start_date,end_date,source_name", "status": "eq.approved", "or": f"(end_date.gte.{t},and(end_date.is.null,start_date.gte.{t}))", "order": "start_date.asc", "limit": "5000"})
order = []
for e in ev:
    m = re.search(r"@([A-Za-z0-9_.]+)", e.get("source_name") or "")
    if m and e["start_date"] <= (t + dt.timedelta(days=8)).isoformat() and m.group(1).lower() not in order:
        order.append(m.group(1).lower())
n1 = len(order)
acc = json.load(open(os.path.join(ROOT, "sources", "instagram.json"), encoding="utf-8"))
for a in (acc if isinstance(acc, list) else acc.get("accounts", [])):
    u = (a.get("username") or "").lower()
    if u and u not in order:
        order.append(u)
order = order[int(os.environ.get("SKIP") or 0):]   # druga połowa kont: diag_ig_closures_b
tok = os.environ["IG_ACCESS_TOKEN"].strip(); ig = ig_user_id(tok)
since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=HOURS)
done = hit = 0
for h in order:
    try:
        r = requests.get(f"{G}/{ig}", params={"fields": f"business_discovery.username({h}){{media.limit(8){{caption,timestamp,permalink}}}}", "access_token": tok}, timeout=40).json()
    except Exception:  # noqa: BLE001
        continue
    if "error" in r:
        if re.search(r"limit", r["error"].get("message", ""), re.I):
            print("CN|limit Instagrama – koniec", flush=True); break
        continue
    done += 1
    for m in ((r["business_discovery"].get("media") or {}).get("data") or []):
        if dt.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z") < since:
            continue
        c = re.sub(r"\s+", " ", m.get("caption") or "").replace("|", "/")
        if P.search(c):
            hit += 1
            i = P.search(c).start()
            print(f"CL|{h}|{m['timestamp'][:16]}|{m.get('permalink')}|{c[max(0, i - 220):i + 330]}", flush=True)
    time.sleep(0.7)
print(f"CN|kont sprawdzonych {done} (z wydarzeń w najbliższych dniach: {n1}, wszystkich {len(order)}), trafień {hit}")
