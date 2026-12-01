"""Tylko odczyt: powroty użytkowników bez identyfikatora (od 1.12.2026 apka raz dziennie wysyła open=day:N,
N = dni od instalacji). Nowe instalacje = day:0. Powrót D1/D7/D30 ≈ ile urządzeń otworzyło apkę N dni po instalacji
w stosunku do instalacji sprzed N dni (okno ±1 dzień, bo każdy zlicza się raz dziennie)."""
import datetime as dt
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = db.get("app_stats", {"select": "day,value,platform", "name": "eq.open", "value": "like.day:*", "limit": "100000"})
by = Counter()  # (dzień, N) -> liczba
for r in rows:
    try:
        by[(r["day"], int(r["value"][4:]))] += 1
    except ValueError:
        pass
inst = Counter({d: c for (d, n), c in by.items() if n == 0})
print(f"RT|wierszy {len(rows)} | instalacji razem {sum(inst.values())}")
for d in sorted(inst)[-14:]:
    print(f"RT|instalacje|{d}|{inst[d]}")
today = dt.date.today()
for N in (1, 7, 30):
    base = back = 0
    for d, c in inst.items():
        dd = dt.date.fromisoformat(d)
        if (today - dd).days < N + 1:
            continue  # ta grupa jeszcze nie mogła wrócić
        base += c
        back += sum(by[((dd + dt.timedelta(days=N + k)).isoformat(), N + k)] for k in (0,))
    print(f"RT|D{N}|{back}/{base}|{(100 * back / base):.0f}%" if base else f"RT|D{N}|brak danych (za wcześnie)")
active7 = sum(c for (d, n), c in by.items() if (today - dt.date.fromisoformat(d)).days < 7)
print(f"RT|aktywni dziennie (śr. 7 dni)|{active7 / 7:.1f}")
