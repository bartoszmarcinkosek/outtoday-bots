"""Koszt jednego nowego wydarzenia wg źródła (Bartosz 9.12.2026: „chcę zobaczyć, kiedy przestanie się opłacać”). Tylko odczyt, bez AI.
Bierze koszty AI z bot_runs (summary.kind = cost, zapisuje je cachefix.py) i nowe zatwierdzone wydarzenia z ostatnich DAYS dni (domyślnie 7).
Linie: CE|źródło|nowe wydarzenia|koszt USD|USD za wydarzenie   oraz   CE|EMIRAT|miasto|nowe|nadchodzące razem.
Dopisuje jedną linię dziennie do audit/cost_per_event.txt. Próg właściciela: źródło droższe niż 0,10 USD za wydarzenie przez tydzień – ograniczyć."""
import datetime as dt
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

DAYS = int(os.environ.get("DAYS") or 7)
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = R.today_uae()
since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DAYS)).isoformat()
# skrypt -> źródło; koszty skryptów spoza listy idą do „kontrola i poprawki” (nie tworzą wydarzeń)
SCRIPT = {"instagram.py": "Instagram (oficjalne konta)", "ig_mentions.py": "Instagram (oficjalne konta)",
          "board_events.py": "Sprzedawcy biletów (Platinumlist, Q-Tickets)", "coverage.py": "Sprzedawcy biletów (Platinumlist, Q-Tickets)",
          "event_hints.py": "Prasa (wskazówki)", "hints_bot.py": "Zrzuty ekranu i wskazówki", "hints.py": "Zrzuty ekranu i wskazówki",
          "run.py": "Strony organizatorów i Meetup (bot wydarzeń)", "newsletters.py": "Newslettery", "eventbrite.py": "Eventbrite", "ticketmaster.py": "Ticketmaster"}


def source_of(name: str) -> str:
    n = (name or "").lower()
    if "instagram" in n:
        return "Instagram (oficjalne konta)"
    if "coverage bot" in n or "platinumlist" in n or "q-tickets" in n:
        return "Sprzedawcy biletów (Platinumlist, Q-Tickets)"
    if "press" in n:
        return "Prasa (wskazówki)"
    if "newsletter" in n:
        return "Newslettery"
    if "eventbrite" in n:
        return "Eventbrite"
    if "ticketmaster" in n:
        return "Ticketmaster"
    if "hint" in n or "screenshot" in n:
        return "Zrzuty ekranu i wskazówki"
    return "Strony organizatorów i Meetup (bot wydarzeń)"


cost = defaultdict(float)
other = Counter()
for r in db.get("bot_runs", {"select": "summary", "finished_at": f"gte.{since}", "summary->>kind": "eq.cost", "limit": "5000"}):
    s = r.get("summary") or {}
    src = SCRIPT.get(s.get("script") or "")
    if src:
        cost[src] += float(s.get("usd") or 0)
    else:
        other[s.get("script") or "?"] += float(s.get("usd") or 0)
new = Counter()
city_new = Counter()
for e in db.get("events", {"select": "source_name,city", "status": "eq.approved", "created_at": f"gte.{since}", "limit": "20000"}):
    new[source_of(e.get("source_name"))] += 1
    city_new[e.get("city") or "?"] += 1
T = today.isoformat()
city_all = Counter(e.get("city") or "?" for e in db.get("events", {"select": "city", "status": "eq.approved", "limit": "20000",
                                                                    "or": f"(end_date.gte.{T},and(end_date.is.null,start_date.gte.{T}))"}))
parts = []
for src in sorted(set(cost) | set(new), key=lambda k: -new[k]):
    per = cost[src] / new[src] if new[src] else None
    print(f"CE|{src}|{new[src]}|{cost[src]:.2f}|{'%.3f' % per if per is not None else 'brak nowych'}")
    parts.append(f"{src.split(' (')[0]}: {new[src]} za {cost[src]:.2f} USD")
tot_new, tot_cost, ctrl = sum(new.values()), sum(cost.values()), sum(other.values())
print(f"CE|RAZEM {DAYS} dni|{tot_new}|{tot_cost:.2f}|{'%.3f' % (tot_cost / tot_new) if tot_new else 'brak'}")
print(f"CE|KONTROLA I POPRAWKI (nie tworzą wydarzeń)|-|{ctrl:.2f}|" + ", ".join(f"{k} {v:.2f}" for k, v in other.most_common(8)))
for c, n in city_all.most_common():
    print(f"CE|EMIRAT|{c}|{city_new[c]}|{n}")
try:
    with open(os.path.join(os.path.dirname(__file__), "..", "audit", "cost_per_event.txt"), "a", encoding="utf-8") as f:
        f.write(f"{T} | {DAYS} dni | nowe {tot_new} | koszt źródeł {tot_cost:.2f} USD | kontrola {ctrl:.2f} USD | nadchodzące {sum(city_all.values())} | " + "; ".join(parts) + "\n")
except OSError as e:
    print(f"CE|WARN|{e}")
