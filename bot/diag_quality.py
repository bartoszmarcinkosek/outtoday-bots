"""Tylko odczyt, bez AI (Bartosz 15.12.2026: codzienna ocena jakości w liczbach + ocena źródeł).
1) Losuje 50 kart z apki (20 wydarzeń z 14 dni, 15 ofert, 15 miejsc; losowanie zależy od daty) i sprawdza każdą jak użytkownik:
   link otwiera się i mówi o tej karcie, data nie minęła, jest opis, tytuł bez śmieci; osobno braki: godzina, pinezka.
   QS|data|sprawdzone|bez błędu|z błędem|niepewne|bez godziny (wydarzenia)|bez pinezki
   QB|tabela|id|tytuł|błąd        QU|tabela|id|tytuł|niepewne (link zablokowany albo strona nie wspomina karty)
2) Źródła z ostatnich 14 dni: SR|źródło|przyjęte|odrzucone|% odrzuconych  (min. 4 ocenione, od najgorszych, 12 linii)"""
import collections, datetime as dt, os, random, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
t = R.today_uae(); ts = t.isoformat()
rnd = random.Random(ts)
ev = db.get("events", {"select": "id,title,venue,city,start_date,end_date,start_time,description,official_url,lat", "status": "eq.approved",
                       "start_date": f"lte.{t + dt.timedelta(days=14)}", "or": f"(end_date.gte.{ts},and(end_date.is.null,start_date.gte.{ts}))", "limit": "20000"})
de = db.get("deals", {"select": "id,title,venue,city,valid_until,details,official_url,lat,start_time,price_text", "status": "eq.approved", "limit": "20000"})
de = [d for d in de if not d.get("valid_until") or d["valid_until"] >= ts]
pl = db.get("places", {"select": "id,name,area,city,description,official_url,lat", "status": "eq.approved", "limit": "20000"})
pick = [("events", r) for r in rnd.sample(ev, min(20, len(ev)))] + [("deals", r) for r in rnd.sample(de, min(15, len(de)))] \
     + [("places", r) for r in rnd.sample(pl, min(15, len(pl)))]
STOP = set("the and with for from at in on of a an by to new year eve night day brunch dinner lunch live dubai abu dhabi sharjah ajman festival edition".split())
def words(s):
    return [w for w in re.findall(r"[a-z0-9']{4,}", (s or "").lower()) if w not in STOP]
ok = bad = unsure = notime = nopin = 0
with R.Browser() as br:
    for tb, r in pick:
        title = (r.get("title") or r.get("name") or "").replace("|", "/")
        errs, uns = [], []
        if re.search(r"\s\|\s|\s{2,}|link in bio|^\s*$", title, re.I): errs.append("tytuł ze śmieciami")
        if tb == "events" and (r.get("end_date") or r["start_date"]) < ts: errs.append("wydarzenie minęło")
        desc = r.get("description") or r.get("details") or ""
        if len(desc.strip()) < 40 and not (tb == "deals" and (r.get("price_text") or r.get("start_time"))): errs.append("brak opisu")
        if tb == "events" and not r.get("start_time"): notime += 1
        if r.get("lat") is None: nopin += 1
        u = r.get("official_url")
        if not u:
            if tb != "places": errs.append("brak linku")  # plaża czy punkt widokowy bez własnej strony to nie błąd
        else:
            allowed, why = R.robots_allows(u)
            if not allowed:
                uns.append("link: " + why)
            else:
                try:
                    p = br.fetch(u); st = p.get("status") or 0
                    txt = (p.get("full_text") or p.get("text") or "").lower()
                    if st in (404, 410): errs.append(f"martwy link ({st})")
                    elif st >= 400 or st <= 0 or len(txt) < 200: uns.append(f"link nie do odczytania ({st})")
                    elif not re.search(r"instagram\.com|facebook\.com", u):
                        ws = words(title) + words(r.get("venue") or r.get("area"))
                        if ws and not any(w in txt for w in ws): uns.append("strona nie wspomina karty")
                except Exception as e:
                    uns.append(f"link: błąd {type(e).__name__}")
        if errs:
            bad += 1; print(f"QB|{tb}|{r['id']}|{title[:70]}|{'; '.join(errs)}")
        elif uns:
            unsure += 1; print(f"QU|{tb}|{r['id']}|{title[:70]}|{'; '.join(uns)}|{u}")
        else:
            ok += 1
print(f"QS|{ts}|{len(pick)}|{ok}|{bad}|{unsure}|{notime}|{nopin}")
try:
    since = (t - dt.timedelta(days=14)).isoformat()
    sc = collections.defaultdict(collections.Counter)
    for tb in ("events", "deals"):
        for r in db.get(tb, {"select": "source_name,status", "status": "in.(approved,rejected)", "created_at": f"gte.{since}", "limit": "60000"}):
            sc[R.src_key(r.get("source_name"))][r["status"]] += 1
    rows = [(c["rejected"] / (c["approved"] + c["rejected"]), k, c) for k, c in sc.items() if k and c["approved"] + c["rejected"] >= 4]
    for sh, k, c in sorted(rows, key=lambda x: (-x[0], -x[2]["rejected"]))[:12]:
        print(f"SR|{k}|{c['approved']}|{c['rejected']}|{round(sh * 100)}%")
    print(f"SZ|źródeł ocenionych {len(rows)}|z co najmniej 40% odrzuconych {sum(1 for x in rows if x[0] >= 0.4)}")
except Exception as e:
    print(f"SZ|nie udało się policzyć źródeł ({type(e).__name__}: {str(e)[:120]})")
