"""Tylko odczyt, bez AI (Bartosz 8.12, praca MSAI-631 o stronniczości): rozkład zatwierdzonych wydarzeń na 30 dni
wg emiratów, kategorii, darmowe/płatne i źródeł – czy apka nie faworyzuje dużych miast, płatnych i jednego sprzedawcy."""
import collections, datetime as dt, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
t = R.today_uae()
end = (t + dt.timedelta(days=30)).isoformat()
evs = db.get("events", {"select": "city,category,is_free,price_min_aed,source_name", "status": "eq.approved",
                        "start_date": f"lte.{end}", "or": f"(end_date.gte.{t},and(end_date.is.null,start_date.gte.{t}))", "limit": "20000"})
n = len(evs) or 1
print(f"BAL|wydarzenia 30 dni: {len(evs)}")
for name, key in (("emirat", lambda e: e.get("city") or "?"), ("kategoria", lambda e: e.get("category") or "?"),
                  ("cena", lambda e: "darmowe" if e.get("is_free") else ("płatne" if e.get("price_min_aed") else "cena nieznana")),
                  ("źródło", lambda e: (e.get("source_name") or "?").split(" (")[0][:40])):
    for k, c in collections.Counter(map(key, evs)).most_common(12):
        print(f"BAL|{name}|{k}|{c}|{round(100 * c / n)}%")
