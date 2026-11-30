"""Tylko odczyt, bez AI: wartość źródeł (30.11.2026, pytanie Bartosza „jakie źródło jest najlepsze?”).
Dla każdego source_name w events/deals/places: ile kart zatwierdzonych, odrzuconych, % odrzuceń, ile aktualnych
(wydarzenia od dziś, oferty/miejsca zatwierdzone), ile pełnych (godzina + cena + oficjalny link), ile z „Verified”.
Linie: SV|tabela|źródło|approved|rejected|odrzuty%|aktualne|pełne|verified   oraz ST|rodzaj|... – suma wg rodzaju źródła."""
import os, sys, re, collections
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = R.today_uae().isoformat()


def kind(s: str) -> str:
    s = (s or "").lower()
    if not s:
        return "brak"
    if "instagram" in s or s.startswith("@") or s.startswith("ig"):
        return "instagram"
    if "platinumlist" in s or "virgin" in s or "fever" in s or "ticket" in s or "coca-cola arena" in s or "etihad arena" in s:
        return "bilety/areny"
    if "newsletter" in s or "gmail" in s:
        return "newslettery"
    if "whatsapp" in s or "zrzut" in s or "screenshot" in s or "poster" in s:
        return "zrzuty/WhatsApp"
    if re.search(r"visit|tourism|dct|culture|municipality|gov|wam|media office|shurooq|authority", s):
        return "urzędy/turystyka"
    if re.search(r"hotel|resort|marriott|hilton|rotana|jumeirah|anantara|ritz|sofitel|accor|hyatt|beach club", s):
        return "hotele/kluby"
    if re.search(r"claude|kontrola|manual|tester|search0|qc|review", s):
        return "ręcznie (Claude)"
    return "strony organizatorów/inne"


cols = {"events": "source_name,status,start_date,end_date,start_time,price_text,official_url,verified_at",
        "deals": "source_name,status,start_time,price_text,official_url,verified_at",
        "places": "source_name,status,hours_text,price_text,official_url,verified_at"}
kinds = collections.defaultdict(lambda: collections.Counter())
for t, c in cols.items():
    try:
        rows = db.get(t, {"select": c, "limit": "40000"})
    except Exception:
        rows = db.get(t, {"select": c.replace(",verified_at", ""), "limit": "40000"})
    st = collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        s = (r.get("source_name") or "").strip()
        k = st[s]
        if r.get("status") == "approved":
            k["ap"] += 1
            cur = t != "events" or (r.get("end_date") or r.get("start_date") or "") >= today
            if cur:
                k["cur"] += 1
                full = bool(r.get("official_url")) and bool(r.get("price_text")) and bool(r.get("start_time") or r.get("hours_text") or t == "places")
                k["full"] += full
                k["ver"] += bool(r.get("verified_at"))
        elif r.get("status") == "rejected":
            k["rj"] += 1
    for s, k in sorted(st.items(), key=lambda x: -x[1]["cur"]):
        den = k["ap"] + k["rj"]
        pct = round(100 * k["rj"] / den) if den else 0
        if k["cur"] >= 3 or k["rj"] >= 10:
            print(f"SV|{t}|{s[:60]}|{k['ap']}|{k['rj']}|{pct}|{k['cur']}|{k['full']}|{k['ver']}")
        g = kinds[(t, kind(s))]
        for x in ("ap", "rj", "cur", "full", "ver"):
            g[x] += k[x]
        g["n"] += 1
for (t, kd), g in sorted(kinds.items()):
    den = g["ap"] + g["rj"]
    print(f"ST|{t}|{kd}|źródeł {g['n']}|approved {g['ap']}|rejected {g['rj']}|odrzuty {round(100*g['rj']/den) if den else 0}%|aktualne {g['cur']}|pełne {g['full']}|verified {g['ver']}")
