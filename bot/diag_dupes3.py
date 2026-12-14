"""14.12.2026 (Bartosz: „Wszystkie trzy” – szersze szukanie duplikatów przed premierą, ok. 0,20 USD).
Tylko odczyt. Najszersze sito, poza tym, co łapie diag_dupes2 (podobny tytuł):
D1 eventy w tym samym mieście, które dzielą dzień (ten sam start albo nakładające się daty przy wydarzeniach do 3 dni)
   ORAZ to samo miejsce (wspólne rzadkie słowo w nazwie miejsca) albo pinezki bliżej niż 150 m – tytuły mogą być zupełnie inne
   (np. „NYE at Vice” i „Countdown Party – Vice Dubai”).
D3 miejsca w tym samym mieście z pinezkami bliżej niż 120 m (inna nazwa tego samego miejsca).
Pary ocenia dupes_ai.py (AI, każda para raz). Wynik: linie DUP|… – nic nie zmienia w bazie.
Uruchomienie: diag.yml script=diag_dupes3"""
import os, re, sys, math, io, contextlib, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import run as R

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = dt.date.today().isoformat()
STOP = set("the a an at in of and by dubai abu dhabi sharjah ajman uae al hotel resort beach club bar restaurant lounge rooftop "
           "mall centre center park arena theatre theater hall island marina city downtown jumeirah palm by & - – | spa".split())


def words(s):
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).split() if len(w) > 2 and w not in STOP}


def km(a, b):
    if None in (a.get("lat"), a.get("lng"), b.get("lat"), b.get("lng")):
        return 99
    dy = (a["lat"] - b["lat"]) * 111.0
    dx = (a["lng"] - b["lng"]) * 111.0 * math.cos(math.radians(a["lat"]))
    return math.hypot(dx, dy)


ev = [e for e in db.get("events", {"select": "id,title,start_date,end_date,start_time,city,venue,lat,lng", "status": "eq.approved", "limit": "8000"})
      if (e.get("end_date") or e["start_date"]) >= today]
lines = []
by_city = {}
for e in ev:
    by_city.setdefault(e.get("city") or "", []).append(e)
for city, L in by_city.items():
    for i, a in enumerate(L):
        sa = (a["start_date"], a.get("end_date") or a["start_date"])
        if (dt.date.fromisoformat(sa[1]) - dt.date.fromisoformat(sa[0])).days > 3:
            continue
        for b in L[i + 1:]:
            sb = (b["start_date"], b.get("end_date") or b["start_date"])
            if (dt.date.fromisoformat(sb[1]) - dt.date.fromisoformat(sb[0])).days > 3:
                continue
            if not (sa[0] <= sb[1] and sb[0] <= sa[1]):
                continue
            same_place = bool(words(a.get("venue")) & words(b.get("venue"))) or km(a, b) < 0.15
            if not same_place:
                continue
            if a.get("start_time") and b.get("start_time") and abs(int(a["start_time"][:2]) - int(b["start_time"][:2])) >= 3:
                continue  # inne godziny – raczej dwa różne wydarzenia w tym samym miejscu
            lines.append(f"D1|{city}|{sa[0]}..{sa[1]} {a.get('start_time') or ''} {a['title'][:50]} @{(a.get('venue') or '')[:25]} #{a['id']}"
                         f" <> {sb[0]}..{sb[1]} {b.get('start_time') or ''} {b['title'][:50]} @{(b.get('venue') or '')[:25]} #{b['id']}")
pl = db.get("places", {"select": "id,name,city,lat,lng", "status": "eq.approved", "limit": "5000"})
for i, a in enumerate(pl):
    for b in pl[i + 1:]:
        if a.get("city") == b.get("city") and km(a, b) < 0.12:
            lines.append(f"D3|{a.get('city')}|{a['name']} #{a['id']} <> {b['name']} #{b['id']}")
lines = lines[:500]
print(f"D9|kandydatów {len(lines)}")
import dupes_ai
sys.stdin = io.StringIO("\n".join(lines) + "\n")
dupes_ai.main()
