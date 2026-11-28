"""Tylko odczyt: dla każdego nadchodzącego wydarzenia pending – zatwierdzone o podobnym tytule w tym samym mieście i nakładających się datach (PDD|)."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
t = R.today_uae().isoformat()
flt = {"or": f"(end_date.gte.{t},and(end_date.is.null,start_date.gte.{t}))", "limit": "5000", "select": "id,title,city,venue,start_date,end_date,start_time,official_url,status"}
pend = db.get("events", {**flt, "status": "eq.pending"})
appr = db.get("events", {**flt, "status": "eq.approved"})
STOP = set("the a an at in of and for with by on to dubai abu dhabi sharjah 2026 2027 day night live".split())
tok = lambda s: {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in STOP and len(w) > 2}
for p in pend:
    ps, pe = p["start_date"], p.get("end_date") or p["start_date"]
    tp = tok(p["title"]) | tok(p.get("venue"))
    hits = []
    for a in appr:
        if a["city"] != p["city"]: continue
        as_, ae = a["start_date"], a.get("end_date") or a["start_date"]
        if ae < ps or as_ > pe: continue
        ta = tok(a["title"]) | tok(a.get("venue"))
        sc = len(tp & ta) / max(1, min(len(tp), len(ta)))
        if sc >= 0.5: hits.append((sc, a))
    hits.sort(key=lambda x: -x[0])
    print(f"PDD|{p['id']}|{p['start_date']}|{p['title']}|{p.get('venue') or ''}|{p.get('official_url') or ''}")
    for sc, a in hits[:3]:
        print(f"PDD|   ~{sc:.1f} {a['start_date']}..{a.get('end_date') or ''} {a['title']} @ {a.get('venue') or ''} [{a['id'][:8]}]")
