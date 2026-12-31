"""Darmowa kontrola jakości (bez AI), decyzja właściciela 30.11.2026. Tylko odczyt (poza dwiema pewnymi poprawkami AUTOFIX z 16.12 na końcu) – linie QF|kod|tabela|id|miasto|tytuł|szczegół.
EXPIRED – oferta po terminie valid_until; DATES – koniec przed początkiem; PIN_OUT – pinezka poza ZEA; PIN_CITY – pinezka poza emiratem z karty;
NOEND – wydarzenie „ciągłe” (start ponad 60 dni temu, bez daty końca); LONG – trwa ponad 400 dni.
9.12.2026 (Bartosz: „jak to naprawić na zawsze?”): NO_PIN – karta bez pinezki; SHORT_DESC – opis krótszy niż 60 znaków
(oferty: 30); NO_HOURS – miejsce bez godzin (plaże i wycieczki pominięte). QF|SUM|... – liczniki; dopisywane też do audit/quality_trend.txt,
żeby było widać, czy braków ubywa.
18.12.2026: DUP – dwie karty tego samego wydarzenia (data + miejsce + słowo w tytule); tylko zgłoszenie."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = R.today_uae()
T = today.isoformat()
# szerokie prostokąty emiratów (z enklawami): lat_min, lat_max, lng_min, lng_max
BOX = {"Dubai": (24.60, 25.45, 54.85, 56.20), "Abu Dhabi": (22.50, 25.30, 51.40, 55.95), "Al Ain": (23.60, 24.70, 55.15, 56.10),
       "Sharjah": (24.70, 25.70, 55.30, 56.45), "Ajman": (24.70, 25.50, 55.35, 56.15), "Umm Al Quwain": (25.30, 25.80, 55.45, 56.00),
       "Ras Al Khaimah": (24.95, 26.15, 55.65, 56.35), "Fujairah": (24.95, 25.80, 55.95, 56.45)}


def out(code, table, r, detail):
    if code in ("NO_PIN", "SHORT_DESC", "NO_HOURS"):
        detail = ("NEW " if is_new(r) else "OLD ") + str(detail)
    print("QF|" + "|".join(str(x).replace("|", "/")[:260] for x in (code, table, r["id"], r.get("city") or "", r.get("title") or r.get("name") or "", detail)))


def pin(table, r):
    la, ln = r.get("lat"), r.get("lng")
    if la is None or ln is None:
        return
    if not (22.5 <= la <= 26.3 and 51.3 <= ln <= 56.6):
        return out("PIN_OUT", table, r, f"{la:.4f},{ln:.4f}")
    b = BOX.get(r.get("city") or "")
    if b and not (b[0] <= la <= b[1] and b[2] <= ln <= b[3]):
        out("PIN_CITY", table, r, f"{la:.4f},{ln:.4f} poza: {r.get('city')}")


SUM = {"NO_PIN": 0, "SHORT_DESC": 0, "NO_HOURS": 0}
# 11.12.2026 (Bartosz: „dlaczego codziennie tyle błędów?”): podział na NOWE (karta dodana w ostatnich 30 h) i STARE,
# żeby było widać, czy stara lista maleje. Kod w linii QF dostaje dopisek „NEW”, gdy karta jest nowa.
NEW = {"NO_PIN": 0, "SHORT_DESC": 0, "NO_HOURS": 0}
CUT = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=30)).isoformat()


def is_new(r):
    return (r.get("created_at") or "") >= CUT


def bump(code, r):
    SUM[code] += 1
    if is_new(r):
        NEW[code] += 1


# 11.12.2026: karty, które z natury nie mają jednego punktu na mapie (wycieczki z odbiorem z hotelu, festiwale w wielu
# miejscach, pustynia) – sprawdzone ręcznie, nie liczą się jako brak. Plik: audit/nopin_ok.txt („id  # powód”).
try:
    NOPIN_OK = {l.split()[0] for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "nopin_ok.txt"), encoding="utf-8")
                if l.strip() and not l.startswith("#")}
except OSError:
    NOPIN_OK = set()


def gaps(table, r, text, minlen):
    """Braki, które da się uzupełnić: pinezka i opis."""
    if (r.get("lat") is None or r.get("lng") is None) and r["id"] not in NOPIN_OK:
        bump("NO_PIN", r)
        out("NO_PIN", table, r, r.get("venue") or r.get("area") or "")
    if len((text or "").strip()) < minlen:
        bump("SHORT_DESC", r)
        out("SHORT_DESC", table, r, f"{len((text or '').strip())} znaków: {(text or '').strip()[:70]}")


import re  # noqa: E402
# 9.12.2026 (Bartosz „4 ok”): cotygodniowy brunch / ladies' night zapisany jako wydarzenie na miesiące pokazuje się w apce codziennie –
# takie karty przenosimy do ofert (deals z dniem tygodnia). QF|WEEKLY = kandydat do przeniesienia.
WEEKLY = re.compile(r"\bevery\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day|\bweekly\b|\bbrunch\b|ladies'? ?(?:night|day)|happy hour|\bbusiness lunch", re.I)
ev = db.get("events", {"select": "id,title,city,start_date,end_date,start_time,lat,lng,venue,description,created_at,days_of_week,source_name,official_url", "status": "eq.approved", "limit": "20000"})
for e in ev:
    end = e.get("end_date") or e["start_date"]
    if end < T and e.get("end_date"):
        continue
    if e.get("end_date") and e["end_date"] < e["start_date"]:
        out("DATES", "events", e, f"{e['start_date']} > {e['end_date']}")
    if not e.get("end_date") and e["start_date"] < T:
        continue  # zakończone jednodniowe – apka ich nie pokazuje
    if e.get("end_date") and (dt.date.fromisoformat(e["end_date"]) - dt.date.fromisoformat(e["start_date"])).days > 800:
        out("LONG", "events", e, f"{e['start_date']} .. {e['end_date']}")
    pin("events", e)
    gaps("events", e, e.get("description"), 60)
    # 18.12.2026 (Bartosz „tak”): karta dodana tylko z plakatu (source_name zaczyna się od „Plakat”) – 2 dni przed startem
    # sprawdzić jeszcze raz u organizatora (strona, oficjalne konto), czy termin i godzina się nie zmieniły.
    if (e.get("source_name") or "").startswith("Plakat") and today <= dt.date.fromisoformat(e["start_date"]) <= today + dt.timedelta(days=2):
        out("POSTER", "events", e, f"start {e['start_date']} – tylko z plakatu: potwierdzić u organizatora (część B)")
    if e.get("end_date") and not e.get("days_of_week") and (dt.date.fromisoformat(e["end_date"]) - dt.date.fromisoformat(e["start_date"])).days > 6 \
            and WEEKLY.search(f"{e.get('title') or ''} {e.get('description') or ''}"):
        out("WEEKLY", "events", e, f"{e['start_date']} .. {e['end_date']} – cotygodniowe? oferta (brunch, ladies night…) → przenieść do ofert; koncert/zajęcia/pokaz → ustawić dni: fix_ids \"days_of_week\": [6] (0 = niedziela), gdy strona potwierdza dzień")
# 18.12.2026 (Bartosz „tak”): QF|DUP – dwie karty tego samego wydarzenia (ta sama data, miejsce i słowo w tytule). Tylko zgłoszenie:
# kontrola (część B) otwiera obie, zostawia kartę organizatora / pełniejszą, drugą odrzuca przez fix_ids z "expect".
# Para sprawdzona jako RÓŻNE wydarzenia → dopisać do audit/dup_ok.txt („id8 id8 # opis”), żeby nie wracała co noc.
try:
    import card_rules as _C
    for _a, _b in _C.dup_pairs([e for e in ev if (e.get("end_date") or e["start_date"]) >= T], os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit", "dup_ok.txt")):
        out("DUP", "events", _a, f"{_a['start_date']} {_a.get('venue')} – druga karta: {_b['id'][:8]} „{(_b.get('title') or '')[:40]}”. To samo? zostaw kartę organizatora, drugą odrzuć (fix_ids + expect). Różne? dopisz parę do audit/dup_ok.txt")
    # 18.12.2026 (11:07): ten sam link i tytuł, inna data startu – jedna z kart ma złą datę (duplikat ze złą datą, 4. dzień z rzędu)
    for _a, _b in _C.dup_date_pairs([e for e in ev if (e.get("end_date") or e["start_date"]) >= T], os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit", "dup_ok.txt")):
        out("DUP", "events", _a, f"{_a['start_date']} – ten sam link i tytuł co karta {_b['id'][:8]} z datą {_b['start_date']}. Sprawdź datę na stronie i odrzuć kartę ze złą datą (fix_ids + expect). Dwa prawdziwe terminy? dopisz parę do audit/dup_ok.txt")
except Exception as _e:
    print(f"QF|WARN|dup: {_e}")
for d in db.get("deals", {"select": "id,title,city,valid_until,lat,lng,venue,details,created_at", "status": "eq.approved", "limit": "20000"}):
    if d.get("valid_until") and d["valid_until"] < T:
        out("EXPIRED", "deals", d, d["valid_until"])
    pin("deals", d)
    gaps("deals", d, d.get("details"), 30)
for p in db.get("places", {"select": "id,name,city,lat,lng,area,description,hours_text,category,created_at", "status": "eq.approved", "limit": "20000"}):
    pin("places", p)
    gaps("places", p, p.get("description"), 60)
    if not (p.get("hours_text") or "").strip() and p.get("category") not in ("beaches", "daytrips"):
        bump("NO_HOURS", p)
        out("NO_HOURS", "places", p, p.get("category") or "")
# 16.12.2026 (kontrola jakości, część I – „błędy nie mogą się powtarzać”): dwie pewne poprawki bramki nowych kart działają tu co noc
# na CAŁEJ bazie (bramka widzi tylko nowe karty, a stare wracały w zgłoszeniach): zdanie-notatka w opisie wypada, flaga kid_friendly
# włącza się, gdy karta sama podaje cenę dla dzieci. To jedyne miejsca, w których ten skrypt zapisuje do bazy. AUTOFIX=0 wyłącza.
if os.environ.get("AUTOFIX", "1") != "0":
    try:
        import card_rules as C
        for _t, _f, _cols in (("events", "description", "id,title,city,start_date,end_date,venue,price_min_aed"), ("deals", "details", "id,title,city,venue")):
            for r in db.get(_t, {"select": f"{_cols},price_text,kid_friendly,{_f}", "status": "eq.approved", "limit": "20000"}):
                if _t == "events" and (r.get("end_date") or r["start_date"]) < T:
                    continue
                if _t == "events" and C.not_outing(r.get("title")):   # 18.12.2026: stare karty-produkty (bramka widzi tylko nowe)
                    out("NOT_OUTING", _t, r, C.not_outing(r.get("title")))
                elif _t == "events" and C.trials_day(r.get("title"), r.get(_f)):   # 28.12.2026: dzień samych prób koni na STAREJ karcie
                    out("NOT_OUTING", _t, r, C.trials_day(r.get("title"), r.get(_f)) + " – sprawdzić i zdjąć")
                elif _t == "events" and C.stay_pack(r.get("title"), r.get(_f)):   # 20.12.2026: pakiet pobytu w hotelu na STAREJ karcie
                    out("NOT_OUTING", _t, r, C.stay_pack(r.get("title"), r.get(_f)) + " – sprawdzić i zdjąć")
                _n = C.strip_notes(r.get(_f), 60 if _t == "events" else 30)
                if _n:
                    db.update(_t, {"id": r["id"]}, {_f: _n})
                    out("AUTOFIX_NOTE", _t, r, "notatka robocza usunięta z opisu")
                elif r.get(_f) and (re.search(C.NOTE_PAT, r[_f], re.I) or C.NOTE_CLAUSE.search(r[_f]) or C.DANGLING.search(r[_f]) or C.NOTE_FLAG.search(r[_f])):
                    out("NOTE", _t, r, "notatka robocza w opisie – poprawić ręcznie: " + r[_f][:60])
                _p = C.norm_price(r.get("price_text"))   # 18.12.2026: 132 ceny w zapisie „225.00 AED” – zapis poprawia się sam
                if _p:
                    db.update(_t, {"id": r["id"]}, {"price_text": _p})
                    out("AUTOFIX_PRICE", _t, r, f"zapis ceny: {r['price_text']} → {_p}")
                elif C.bare_price(r.get("price_text")):   # 22.12.2026: sama liczba bez waluty („162” z przelicznika walut) – pole czyszczone
                    db.update(_t, {"id": r["id"]}, {"price_text": None})
                    out("AUTOFIX_PRICE", _t, r, f"cena bez waluty usunięta: {r['price_text']}")
                _v = C.dup_venue(r.get("venue"))   # 23.12.2026: „Zuma Dubai (lounge), Zuma Dubai”
                if _v:
                    db.update(_t, {"id": r["id"]}, {"venue": _v})
                    out("AUTOFIX_VENUE", _t, r, f"nazwa dwa razy: {r['venue']} → {_v}")
                _m = C.price_min_fix(r.get("price_text"), r.get("price_min_aed"))   # 23.12.2026: kwota do filtra inna niż w tekście (USD jako AED)
                if _m:
                    db.update(_t, {"id": r["id"]}, {"price_min_aed": _m})
                    out("AUTOFIX_PRICE", _t, r, f"cena do filtra: {r['price_min_aed']} → {_m:g} ({r['price_text'][:40]})")
                if not r.get("kid_friendly") and C.child_price(f"{r.get('price_text') or ''} ; {r.get(_f) or ''}"):
                    db.update(_t, {"id": r["id"]}, {"kid_friendly": True})
                    out("AUTOFIX_KID", _t, r, "kid_friendly włączone – karta podaje cenę dla dzieci")
        for r in db.get("places", {"select": "id,name,city,category,price_text,description,is_free", "status": "eq.approved", "limit": "20000"}):
            if r.get("is_free") is not True and C.free_place(r.get("name"), r.get("category"), r.get("price_text"), r.get("description")):
                db.update("places", {"id": r["id"]}, {"is_free": True})
                out("AUTOFIX_FREE", "places", r, "miejsce ogólnodostępne bez opłaty – włączone „Free”")
        _nm = {}   # 29.12.2026: to samo miejsce dwa razy, nazwa z odstępem albo bez („Play DXB” / „PlayDXB”)
        for r in db.get("places", {"select": "id,name,city,created_at", "status": "eq.approved", "order": "created_at.asc", "limit": "20000"}):
            _k = (re.sub(r"[\W_]+", "", (r.get("name") or "").lower()), r.get("city"))
            if _k[0] and _k in _nm:
                out("DUP", "places", r, f"ta sama nazwa co {_nm[_k]} – zostawić jedną kartę")
            _nm.setdefault(_k, r["id"])
        _mt = {}   # 31.12.2026: ten sam mecz z różną pisownią drużyn („Bani Yas FC” / „Baniyas FC”)
        for r in db.get("events", {"select": "id,title,city,start_date", "status": "eq.approved", "start_date": f"gte.{dt.date.today().isoformat()}", "limit": "20000"}):
            _p = re.split(r"\s+vs?\.?\s+", re.sub(r"\(.*?\)|\b(fc|club|sc)\b", " ", (r.get("title") or "").lower()))
            if len(_p) == 2:
                _k = (r["start_date"], *sorted(re.sub(r"[\W_]+", "", x) for x in _p))
                if _k in _mt:
                    out("DUP", "events", r, f"ten sam mecz co {_mt[_k]} – zostawić jedną kartę")
                _mt.setdefault(_k, r["id"])
        import hours_sync as HS   # 23.12.2026: tekst godzin poprawiony, a pole „otwarte teraz” zostawało stare (36 miejsc)
        for r in db.get("places", {"select": "id,name,city,hours_text,hours", "status": "eq.approved", "limit": "20000"}):
            _h = HS.parse(r.get("hours_text"))
            if _h and HS.norm(r.get("hours")) != HS.norm(_h):
                db.update("places", {"id": r["id"]}, {"hours": _h})
                out("AUTOFIX_HOURS", "places", r, f"„otwarte teraz” wyrównane do tekstu: {r['hours_text']}")
    except Exception as e:  # poprawki są dodatkiem – raport ma powstać także wtedy, gdy się nie udadzą
        print(f"QF|WARN|autofix: {e}")
print("QF|SUM|" + "|".join(f"{k}={v} (nowe {NEW[k]}, stare {v - NEW[k]})" for k, v in SUM.items()))
try:
    with open(os.path.join(os.path.dirname(__file__), "..", "audit", "quality_trend.txt"), "a", encoding="utf-8") as f:
        f.write(f"{T} | bez pinezki {SUM['NO_PIN']} (stare {SUM['NO_PIN'] - NEW['NO_PIN']}) | krótki opis {SUM['SHORT_DESC']} (stare {SUM['SHORT_DESC'] - NEW['SHORT_DESC']})"
                f" | miejsca bez godzin {SUM['NO_HOURS']} (stare {SUM['NO_HOURS'] - NEW['NO_HOURS']})\n")
except OSError as e:
    print(f"QF|WARN|trend: {e}")
print("QF|DONE")
