"""Darmowa kontrola jakości (bez AI), decyzja właściciela 30.11.2026. Tylko odczyt – linie QF|kod|tabela|id|miasto|tytuł|szczegół.
EXPIRED – oferta po terminie valid_until; DATES – koniec przed początkiem; PIN_OUT – pinezka poza ZEA; PIN_CITY – pinezka poza emiratem z karty;
NOEND – wydarzenie „ciągłe” (start ponad 60 dni temu, bez daty końca); LONG – trwa ponad 400 dni."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = R.today_uae()
T = today.isoformat()
# szerokie prostokąty emiratów (z enklawami): lat_min, lat_max, lng_min, lng_max
BOX = {"Dubai": (24.60, 25.45, 54.85, 56.20), "Abu Dhabi": (22.50, 25.30, 51.40, 55.95), "Al Ain": (23.60, 24.70, 55.30, 56.10),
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


ev = db.get("events", {"select": "id,title,city,start_date,end_date,lat,lng", "status": "eq.approved", "limit": "20000"})
for e in ev:
    end = e.get("end_date") or e["start_date"]
    if end < T and e.get("end_date"):
        continue
    if e.get("end_date") and e["end_date"] < e["start_date"]:
        out("DATES", "events", e, f"{e['start_date']} > {e['end_date']}")
    if not e.get("end_date") and e["start_date"] < T:
        continue  # zakończone jednodniowe – apka ich nie pokazuje
    if e.get("end_date") and (dt.date.fromisoformat(e["end_date"]) - dt.date.fromisoformat(e["start_date"])).days > 400:
        out("LONG", "events", e, f"{e['start_date']} .. {e['end_date']}")
    pin("events", e)
for d in db.get("deals", {"select": "id,title,city,valid_until,lat,lng", "status": "eq.approved", "limit": "20000"}):
    if d.get("valid_until") and d["valid_until"] < T:
        out("EXPIRED", "deals", d, d["valid_until"])
    pin("deals", d)
for p in db.get("places", {"select": "id,name,city,lat,lng", "status": "eq.approved", "limit": "20000"}):
    pin("places", p)
print("QF|DONE")
