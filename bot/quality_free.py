"""Darmowa kontrola jakości (bez AI), decyzja właściciela 30.11.2026. Tylko odczyt – linie QF|kod|tabela|id|miasto|tytuł|szczegół.
EXPIRED – oferta po terminie valid_until; DATES – koniec przed początkiem; PIN_OUT – pinezka poza ZEA; PIN_CITY – pinezka poza emiratem z karty;
NOEND – wydarzenie „ciągłe” (start ponad 60 dni temu, bez daty końca); LONG – trwa ponad 400 dni.
9.12.2026 (Bartosz: „jak to naprawić na zawsze?”): NO_PIN – karta bez pinezki; SHORT_DESC – opis krótszy niż 60 znaków
(oferty: 30); NO_HOURS – miejsce bez godzin (plaże i wycieczki pominięte). QF|SUM|... – liczniki; dopisywane też do audit/quality_trend.txt,
żeby było widać, czy braków ubywa."""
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
    print("QF|" + "|".join(str(x).replace("|", "/")[:120] for x in (code, table, r["id"], r.get("city") or "", r.get("title") or r.get("name") or "", detail)))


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


def gaps(table, r, text, minlen):
    """Braki, które da się uzupełnić: pinezka i opis."""
    if r.get("lat") is None or r.get("lng") is None:
        SUM["NO_PIN"] += 1
        out("NO_PIN", table, r, r.get("venue") or r.get("area") or "")
    if len((text or "").strip()) < minlen:
        SUM["SHORT_DESC"] += 1
        out("SHORT_DESC", table, r, f"{len((text or '').strip())} znaków: {(text or '').strip()[:70]}")


import re  # noqa: E402
# 9.12.2026 (Bartosz „4 ok”): cotygodniowy brunch / ladies' night zapisany jako wydarzenie na miesiące pokazuje się w apce codziennie –
# takie karty przenosimy do ofert (deals z dniem tygodnia). QF|WEEKLY = kandydat do przeniesienia.
WEEKLY = re.compile(r"\bevery\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day|\bweekly\b|\bbrunch\b|ladies'? ?(?:night|day)|happy hour|\bbusiness lunch", re.I)
ev = db.get("events", {"select": "id,title,city,start_date,end_date,lat,lng,venue,description", "status": "eq.approved", "limit": "20000"})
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
    if e.get("end_date") and (dt.date.fromisoformat(e["end_date"]) - dt.date.fromisoformat(e["start_date"])).days > 21 \
            and WEEKLY.search(f"{e.get('title') or ''} {e.get('description') or ''}"):
        out("WEEKLY", "events", e, f"{e['start_date']} .. {e['end_date']} – cotygodniowe? przenieść do ofert")
for d in db.get("deals", {"select": "id,title,city,valid_until,lat,lng,venue,details", "status": "eq.approved", "limit": "20000"}):
    if d.get("valid_until") and d["valid_until"] < T:
        out("EXPIRED", "deals", d, d["valid_until"])
    pin("deals", d)
    gaps("deals", d, d.get("details"), 30)
for p in db.get("places", {"select": "id,name,city,lat,lng,area,description,hours_text,category", "status": "eq.approved", "limit": "20000"}):
    pin("places", p)
    gaps("places", p, p.get("description"), 60)
    if not (p.get("hours_text") or "").strip() and p.get("category") not in ("beaches", "daytrips"):
        SUM["NO_HOURS"] += 1
        out("NO_HOURS", "places", p, p.get("category") or "")
print("QF|SUM|" + "|".join(f"{k}={v}" for k, v in SUM.items()))
try:
    with open(os.path.join(os.path.dirname(__file__), "..", "audit", "quality_trend.txt"), "a", encoding="utf-8") as f:
        f.write(f"{T} | bez pinezki {SUM['NO_PIN']} | krótki opis {SUM['SHORT_DESC']} | miejsca bez godzin {SUM['NO_HOURS']}\n")
except OSError as e:
    print(f"QF|WARN|trend: {e}")
print("QF|DONE")
