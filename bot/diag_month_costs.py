"""Koszty AI botów w bieżącym miesiącu wg skryptu (Bartosz 9.12.2026: „analiza kosztów, ile na co miesięcznie”).
Źródło: bot_runs, summary.kind='cost' (zapisuje bot/cachefix.py). Bez AI. Linie MC|skrypt|USD|uruchomień|USD na uruchomienie,
MD|dzień|USD, MT|razem|USD|dni|średnio dziennie|prognoza na miesiąc."""
import collections, datetime as dt, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=4)))
start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
rows = db.get("bot_runs", {"select": "finished_at,summary", "finished_at": f"gte.{start.isoformat()}",
                           "summary->>kind": "eq.cost", "limit": "5000"})
by, n, day = collections.Counter(), collections.Counter(), collections.Counter()
for r in rows:
    s = r.get("summary") or {}
    u = float(s.get("usd") or 0)
    k = s.get("script") or "?"
    by[k] += u; n[k] += 1
    day[(r.get("finished_at") or "")[:10]] += u
for k, v in by.most_common():
    print(f"MC|{k}|{v:.2f}|{n[k]}|{v / max(n[k], 1):.3f}")
for d in sorted(day):
    print(f"MD|{d}|{day[d]:.2f}")
tot = sum(by.values()); days = max((now - start).days + now.hour / 24, 0.5)
dim = ((start.replace(month=start.month % 12 + 1, year=start.year + (start.month == 12))) - start).days
print(f"MT|razem|{tot:.2f}|{days:.1f}|{tot / days:.2f}|{tot / days * dim:.2f}")

# 18.12.2026 (Bartosz: „ile od 28.11 zużyliśmy?”): suma od 28.11.2026 – linie MF|miesiąc|USD i MF|razem od 28.11|USD
f0 = dt.datetime(2026, 11, 28, tzinfo=dt.timezone(dt.timedelta(hours=4)))
rows2 = db.get("bot_runs", {"select": "finished_at,summary", "finished_at": f"gte.{f0.isoformat()}",
                            "summary->>kind": "eq.cost", "limit": "20000"})
mon = collections.Counter()
for r in rows2:
    mon[(r.get("finished_at") or "")[:7]] += float((r.get("summary") or {}).get("usd") or 0)
for m in sorted(mon):
    print(f"MF|{m}|{mon[m]:.2f}")
print(f"MF|razem od 28.11|{sum(mon.values()):.2f}|wierszy {len(rows2)}")
