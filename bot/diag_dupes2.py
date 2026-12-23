"""Tylko odczyt: szerokie szukanie duplikatów, których nocna kontrola nie łapie.
D1 eventy: to samo miasto, podobny tytuł, nakładające się daty (także inny dzień startu / inne miejsce).
D2 oferty: to samo miejsce (venue), podobny tytuł, ten sam typ.
D3 miejsca: podobna nazwa w tym samym mieście."""
import os, sys, re, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = dt.date.today().isoformat()
ev = [e for e in db.get("events", {"select": "id,title,start_date,end_date,start_time,city,venue,description,official_url", "status": "eq.approved", "limit": "8000"})
      if (e.get("end_date") or e["start_date"]) >= today]
def clean(t):
    t = re.sub(r"\((?:[^)]*\d[^)]*)\)", " ", t or "")
    t = re.sub(r"\b20\d\d\b|\blive\b|\b(?:in|at)\s+(?:abu dhabi|dubai|sharjah|al ain|ras al khaimah|ajman|fujairah)\b", " ", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()
def ct(e, f="title"):
    t = e[f] or ""
    v = (e.get("venue") or "").split(",")[0].strip()
    if v and len(v) > 3:
        t = re.sub(r"\b(?:at|@)\s+" + re.escape(v), " ", t, flags=re.I)
    return clean(t)
def span(e):
    return e["start_date"], (e.get("end_date") or e["start_date"])
by_city = {}
for e in ev: by_city.setdefault(e["city"], []).append(e)
n = 0
for city, rows in by_city.items():
    rows.sort(key=lambda e: e["start_date"])
    for i, a in enumerate(rows):
        for b in rows[i+1:i+400]:
            if a["start_time"] and b["start_time"] and a["start_time"] != b["start_time"] and a["start_date"] == b["start_date"]:
                continue
            ta, tb = ct(a), ct(b)
            if len(R._tokens(ta)) < 2 and len(R._tokens(tb)) < 2 and R.norm(ta) != R.norm(tb):
                continue
            if not R.titles_match(ta, tb):
                continue
            sa, sb = span(a), span(b)
            overlap = sa[0] <= sb[1] and sb[0] <= sa[1]
            near = abs((dt.date.fromisoformat(a["start_date"]) - dt.date.fromisoformat(b["start_date"])).days) <= 14
            if overlap or near:
                n += 1
                print(f"D1|{city}|{sa[0]}..{sa[1]} {a.get('start_time') or ''} {a['title'][:50]} @{(a.get('venue') or '')[:25]} #{a['id']}"
                      f" <> {sb[0]}..{sb[1]} {b.get('start_time') or ''} {b['title'][:50]} @{(b.get('venue') or '')[:25]} #{b['id']}")
# 10.12.2026: szersze sito – nocna kontrola przepuściła m.in. „Mariah Carey's Christmastime” vs „Mariah Carey Live at Etihad Arena”,
# „Focal Point 2026” vs „Focal Point Art Book Fair”, „LOST” vs „LOST at Bohemia – Christmas Special”. Ten sam dzień (albo nakładające się daty)
# + to samo miejsce (wspólne słowo nazwy miejsca) + wspólne rzadkie słowo w tytule -> kandydat D1 dla dupes_ai (AI ocenia każdą parę raz).
GEN = set("""brunch dinner lunch breakfast party night day christmas festive season winter new year eve nye boxing roast menu market festival show live
concert experience celebration celebrations edition special family kids ladies weekend friday saturday sunday thursday dubai abu dhabi sharjah ajman
fujairah ain ras khaimah umm quwain uae emirati film month the and with from at for by club beach bar hotel resort tour workshop session class
open championship challenge run race series presents music dj santa gala""".split())
GEN |= set("art arts years year museum gallery exhibition park mall season2026 the".split())
def rare(t):
    return {w for w in re.findall(r"[a-z0-9]{3,}", R.norm(t)) if w not in GEN and not w.isdigit()}
seen_pairs = set()
for city, rows in by_city.items():
    for i, a in enumerate(rows):
        for b in rows[i+1:i+400]:
            sa, sb = span(a), span(b)
            if not (sa[0] <= sb[1] and sb[0] <= sa[1]):
                continue
            if a["start_time"] and b["start_time"] and a["start_time"] != b["start_time"] and a["start_date"] == b["start_date"]:
                continue
            va, vb = rare((a.get("venue") or "").split(",")[0]), rare((b.get("venue") or "").split(",")[0])
            if not (va & vb or not va or not vb):
                continue
            if not ((rare(a["title"]) - va - vb) & (rare(b["title"]) - va - vb)):
                continue
            if R.titles_match(ct(a), ct(b)):
                continue  # już wypisane wyżej
            n += 1
            print(f"D1|{city}|{sa[0]}..{sa[1]} {a.get('start_time') or ''} {a['title'][:50]} @{(a.get('venue') or '')[:25]} #{a['id']}"
                  f" <> {sb[0]}..{sb[1]} {b.get('start_time') or ''} {b['title'][:50]} @{(b.get('venue') or '')[:25]} #{b['id']}")
# 15.12.2026 (przegląd przed premierą): trzecie sito – ok. 35 duplikatów świątecznych przeszło, bo tytuły miały tylko słowa ogólne
# („Christmas Eve Dinner at Cascades” / „Christmas Eve buffet at Cascades”) albo nazwa miejsca była w tytule.
# Ten sam lokal (pierwsza część nazwy, bez słów ogólnych) + ten sam dzień startu + ta sama godzina (albo jedna pusta), albo identyczny zakres dat.
PLACE_GEN = GEN | set("hotel resort restaurant cafe lounge spa island palm jumeirah marina downtown city centre center yas saadiyat marjan mina residences village foundation cultural".split())
def vkey(e):
    return {w for w in re.findall(r"[a-z0-9]{3,}", R.norm((e.get("venue") or "").split(",")[0])) if w not in PLACE_GEN and not w.isdigit()}
printed = set()
for city, rows in by_city.items():
    for i, a in enumerate(rows):
        ka = vkey(a)
        if not ka:
            continue
        for b in rows[i+1:i+400]:
            kb = vkey(b)
            if not kb or not (ka <= kb or kb <= ka):
                continue
            same_day = a["start_date"] == b["start_date"] and (a["start_time"] == b["start_time"] or not a["start_time"] or not b["start_time"])
            sa, sb = span(a), span(b)
            if not (same_day or (sa == sb and sa[0] != sa[1])):
                continue
            if R.titles_match(ct(a), ct(b)) or ((rare(a["title"]) - rare(a.get("venue") or "")) & (rare(b["title"]) - rare(b.get("venue") or ""))):
                continue  # wypisane wyżej
            n += 1
            print(f"D1|{city}|{sa[0]}..{sa[1]} {a.get('start_time') or ''} {a['title'][:50]} @{(a.get('venue') or '')[:40]} #{a['id']}"
                  f" <> {sb[0]}..{sb[1]} {b.get('start_time') or ''} {b['title'][:50]} @{(b.get('venue') or '')[:40]} #{b['id']}")
# 23.12.2026 (pełny przegląd: 15 duplikatów, których sita nie zgłosiły) – czwarte sito: ten sam lokal + wspólny dzień, niezależnie od słów
# tytułu i od RÓŻNEJ godziny („Winterland” / „Winter World at Al Qana”; kolacja 19:00 / 21:00 w tym samym barze), oraz ten sam link + wspólny dzień.
# AI dostaje też początek opisu, bo same tytuły nie wystarczały.
sn = lambda t: re.sub(r"[|#<>\s]+", " ", t or "")[:130]  # noqa: E731
P4 = set()
for city, rows in by_city.items():
    for i, a in enumerate(rows):
        for b in rows[i+1:]:
            sa, sb = span(a), span(b)
            if not (sa[0] <= sb[1] and sb[0] <= sa[1]):
                continue
            ka, kb = vkey(a), vkey(b)
            link = (a.get("official_url") or "")
            same_link = link and link == b.get("official_url") and link.rstrip("/").count("/") > 3 and "instagram.com" in link
            if not (same_link or (ka and kb and (ka <= kb or kb <= ka) and (sa == sb or a["start_date"] == b["start_date"]))):
                continue
            P4.add((a["id"], b["id"])); n += 1
            print(f"D1|{city}|{sa[0]}..{sa[1]} {a.get('start_time') or ''} {sn(a['title'])[:60]} @{sn(a.get('venue'))[:40]} ({sn(a.get('description'))}) #{a['id']}"
                  f" <> {sb[0]}..{sb[1]} {b.get('start_time') or ''} {sn(b['title'])[:60]} @{sn(b.get('venue'))[:40]} ({sn(b.get('description'))}) #{b['id']}")
dl = db.get("deals", {"select": "id,title,venue,city,deal_type,days_of_week,start_time,details,price_text", "status": "eq.approved", "limit": "5000"})
by_v = {}
for d in dl: by_v.setdefault((d["city"], R.norm((d.get("venue") or "").split(",")[0])), []).append(d)
for k, rows in by_v.items():
    for i, a in enumerate(rows):
        for b in rows[i+1:]:
            if a["deal_type"] == b["deal_type"] and (R.titles_match(a["title"], b["title"]) or R.norm(a["title"]) == R.norm(b["title"])):
                n += 1
                print(f"D2|{k[0]}|{a['deal_type']}|{a['title'][:50]} [{a.get('days_of_week')}] #{a['id']} <> {b['title'][:50]} [{b.get('days_of_week')}] #{b['id']} @{(a.get('venue') or '')[:30]}")
# 23.12.2026: oferty w tym samym lokalu z innym tytułem („Day pass: Al Raha…” / „Pool & Beach Day Pass”; trzy karty Wet Cherry w środy)
NEAR = {"ladies_night": "night", "night_out": "night", "brunch": "meal", "lunch": "meal", "dinner": "meal", "happy_hour": "drinks"}
for k, rows in by_v.items():
    for i, a in enumerate(rows):
        for b in rows[i+1:]:
            if NEAR.get(a["deal_type"], a["deal_type"]) != NEAR.get(b["deal_type"], b["deal_type"]) or R.titles_match(a["title"], b["title"]):
                continue
            da, dbb = set(a.get("days_of_week") or range(7)), set(b.get("days_of_week") or range(7))
            if not (da & dbb) or (len(da) < 7 and len(dbb) < 7 and da != dbb):
                continue
            n += 1
            print(f"D2|{k[0]}|{a['deal_type']}|{sn(a['title'])[:60]} [{a.get('days_of_week')}] {a.get('start_time') or ''} {sn(a.get('price_text'))[:60]} ({sn(a.get('details'))}) #{a['id']}"
                  f" <> {sn(b['title'])[:60]} [{b.get('days_of_week')}] {b.get('start_time') or ''} {sn(b.get('price_text'))[:60]} ({sn(b.get('details'))}) #{b['id']} @{(a.get('venue') or '')[:30]}")
pl = db.get("places", {"select": "id,name,city", "status": "eq.approved", "limit": "5000"})
by_c = {}
for p in pl: by_c.setdefault(p["city"], []).append(p)
for c, rows in by_c.items():
    for i, a in enumerate(rows):
        for b in rows[i+1:]:
            if R.titles_match(a["name"], b["name"]):
                n += 1
                print(f"D3|{c}|{a['name']} #{a['id']} <> {b['name']} #{b['id']}")
print(f"D9|kandydatów {n} (eventy {len(ev)}, oferty {len(dl)}, miejsca {len(pl)})")
