"""Tylko odczyt, bez AI (Bartosz 16.12.2026: karty na weekend premiery 19–21.12). Otwiera stronę każdego wydarzenia z dni D1..D2
(zmienne LA_FROM, LA_TO; domyślnie 2026-12-19..21) i wypisuje tylko podejrzane:
LX|id|start|tytuł|powód|url   (odwołane / wyprzedane / strona nie podaje daty startu / martwy link)
LT|id|start|tytuł|url|godziny znalezione na stronie (dla kart bez godziny)   LS| podsumowanie   LI|id – karty z linkiem do social (pomijane)"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
d1, d2 = os.environ.get("LA_FROM") or "2026-12-19", os.environ.get("LA_TO") or "2026-12-21"
ev = db.get("events", {"select": "id,title,venue,city,start_date,end_date,start_time,price_text,official_url", "status": "eq.approved",
                       "start_date": f"lte.{d2}", "or": f"(end_date.gte.{d1},and(end_date.is.null,start_date.gte.{d1}))", "limit": "5000"})
MON = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
def date_on_page(txt, iso):
    y, m, d = (int(x) for x in iso.split("-")); mn = MON[m - 1]; ms = mn[:3]
    pats = [rf"\b0?{d}(st|nd|rd|th)?\s*(of\s+)?{ms}", rf"\b{ms}[a-z]*\.?\s*0?{d}\b", rf"\b0?{d}[./-]0?{m}\b", rf"{y}-{m:02d}-{d:02d}"]
    return any(re.search(p, txt) for p in pats)
BAD = re.compile(r"\b(event cancell?ed|has been cancell?ed|cancelled|postponed|rescheduled|sold out|no tickets (are )?(currently )?available|event (has )?ended|this event has passed|sales ended)\b", re.I)
TIME = re.compile(r".{0,45}\b(?:[01]?\d|2[0-3])[:.][0-5]\d\s*(?:am|pm)?\b.{0,25}|.{0,45}\b(?:1[0-2]|0?[1-9])\s*(?:am|pm)\b.{0,25}", re.I)
n = sus = soc = blk = ok = 0
with R.Browser() as br:
    for r in sorted(ev, key=lambda x: x["start_date"]):
        u = r.get("official_url") or ""; t = (r.get("title") or "").replace("|", "/")[:70]
        if not u:
            print(f"LX|{r['id']}|{r['start_date']}|{t}|brak linku|"); sus += 1; continue
        if re.search(r"instagram\.com|facebook\.com|tiktok\.com", u):
            soc += 1; print(f"LI|{r['id']}|{r['start_date']}|{t}|{'bez godziny' if not r.get('start_time') else ''}"); continue
        allowed, why = R.robots_allows(u)
        if not allowed:
            blk += 1; continue
        try:
            p = br.fetch(u); st = p.get("status") or 0
            txt = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")
        except Exception:
            blk += 1; continue
        n += 1
        if st in (404, 410):
            print(f"LX|{r['id']}|{r['start_date']}|{t}|martwy link {st}|{u}"); sus += 1; continue
        if st >= 400 or len(txt) < 300:
            blk += 1; continue
        low = txt.lower(); why = []
        m = BAD.search(txt[:2500])
        if m: why.append("na stronie: „" + txt[max(0, m.start() - 40):m.end() + 40].replace("|", "/") + "”")
        single = d1 <= r["start_date"] <= d2
        if single and not date_on_page(low, r["start_date"]):
            ds = re.findall(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:" + "|".join(x[:3] for x in MON) + r")[a-z]*|\b(?:" + "|".join(x[:3] for x in MON) + r")[a-z]*\s+\d{1,2}\b", low)
            why.append("strona nie podaje daty " + r["start_date"] + "; daty na stronie: " + ", ".join(list(dict.fromkeys(ds))[:6]))
        if why:
            print(f"LX|{r['id']}|{r['start_date']}|{t}|{' ; '.join(why)[:330]}|{u}"); sus += 1
        else:
            ok += 1
        if not r.get("start_time") and single:
            ts = [x.strip().replace("|", "/") for x in TIME.findall(txt)][:5]
            if ts: print(f"LT|{r['id']}|{r['start_date']}|{t}|{u}|{' ¦ '.join(ts)[:420]}")
print(f"LS|{d1}..{d2}|wydarzeń {len(ev)}|otwartych stron {n}|bez zastrzeżeń {ok}|podejrzane {sus}|social {soc}|zablokowane/nieczytelne {blk}|bez godziny {sum(1 for r in ev if not r.get('start_time'))}")
