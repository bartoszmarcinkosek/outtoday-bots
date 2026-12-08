"""OutToday: zestawienia z prasy i portali (The National, Gulf News, Khaleej Times, What's On, Time Out) – tylko PODPOWIEDZI.

Decyzja Bartosza 7.12.2026 („Dlaczego takich ważnych rzeczy nie mieliśmy?” – Katy Perry NYE w Atlantis, warsztaty z Instagrama):
1. AI przeszukuje portale i prasę (wyniki wyszukiwarki) pod kątem ważnych wydarzeń w ZEA w najbliższych ~10 tygodniach
   (sylwester, koncerty, gale, festiwale, duże sporty, warsztaty) i wypisuje: tytuł, datę, miejsce, miasto.
2. Pomija to, co już mamy w bazie (podobny tytuł albo to samo miejsce i data).
3. Dla reszty szuka strony ORGANIZATORA lub miejsca (bez portali, biletów i prasy) i potwierdza wydarzenie cytatem ze strony,
   łącznie z datą. Do bazy trafia tylko to, co potwierdza strona organizatora. Link w apce = strona organizatora.
4. Nic z prasy nie jest kopiowane – opis i cena tylko ze strony organizatora.

Uruchomienie: python bot/event_hints.py --limit 25 [--dry-run]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from urllib.parse import urlparse  # noqa: E402
import run as R  # noqa: E402
import verify as V  # noqa: E402

NEWS = ["thenationalnews.com", "gulfnews.com", "khaleejtimes.com", "whatson.ae", "timeoutdubai.com",
        "timeoutabudhabi.com", "visitdubai.com", "visitabudhabi.ae", "lovin.co", "timeoutsharjah.com"]
# 8.12 (Bartosz): gdy organizator jeszcze nie opublikował strony, wpis z rzetelnej prasy wchodzi od razu,
# bez linku (prasa nigdy nie jest linkiem), a bot przy każdym przebiegu dopytuje organizatora i uzupełnia dane.
PRESS_TRUSTED = ("thenationalnews.com", "gulfnews.com", "khaleejtimes.com", "wam.ae", "sharjah24.ae", "visitdubai.com", "visitabudhabi.ae")
PRESS_MARK = "UAE press – organiser page not yet published"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]

HINT_TOOL = {
    "name": "report_events",
    "description": "List upcoming UAE events mentioned in the search results.",
    "input_schema": {
        "type": "object",
        "properties": {"events": {"type": "array", "items": {"type": "object", "properties": {
            "title": {"type": "string", "description": "Event name as the organiser calls it, e.g. 'Katy Perry – New Year's Eve Gala Dinner'"},
            "start_date": {"type": "string", "description": "YYYY-MM-DD"},
            "end_date": {"type": "string", "description": "YYYY-MM-DD or empty for one day"},
            "venue": {"type": "string"},
            "city": {"type": "string", "enum": R.CITIES},
            "category": {"type": "string", "enum": R.EVENT_CATEGORIES},
            "organiser": {"type": "string", "description": "Venue, hotel or organiser that runs it, if stated"},
            "source_url": {"type": "string", "description": "URL of the news article that states the date"},
            "price_text": {"type": "string", "description": "Price as the article states it, e.g. 'Free entry' or 'From AED 95'; empty if not stated"},
            "summary": {"type": "string", "description": "1-2 neutral sentences in your own words: what it is and what visitors can do. No hype, no source mentions."},
        }, "required": ["title", "start_date", "venue", "city", "category"]}}},
        "required": ["events"],
    },
}
RULES = (
    "List only real, dated events open to the public in the UAE: concerts, New Year's Eve parties and galas, comedy, theatre, "
    "festivals, family shows, big sports events and races, markets, exhibitions, workshops and classes. "
    "Skip: business conferences and trade shows, deals that run every week, restaurant openings, things outside the UAE, "
    "and anything that has already happened. Use the exact date from the article; skip items without a clear date. "
    "Give the article URL in source_url, and the price only if the article states it. Never invent. At most 40 events."
)


def queries(today: dt.date) -> list[tuple[str, list[str]]]:
    m1 = MONTHS[today.month - 1]
    m2 = MONTHS[today.month % 12]
    y = today.year
    out = [
        (f"New Year's Eve {y} UAE concerts galas parties", NEWS),
        (f"things to do Dubai this week {m1} {y}", NEWS),
        (f"things to do Abu Dhabi this week {m1} {y}", NEWS),
        (f"concerts UAE {m1} {m2} {y}", NEWS),
        (f"festivals and events Abu Dhabi Al Ain Sharjah Ras Al Khaimah {m1} {y}", NEWS),
        (f"family events and workshops UAE {m1} {y}", NEWS),
    ]
    return out


def hints_from_search(client, query: str, today: dt.date, usage: dict, domains: list[str]) -> list[dict]:
    prompt = (f"Today is {today.isoformat()}. Search {', '.join(domains[:6])} and similar UAE news/listing sites for: {query}. "
              "From the search results, list upcoming events. " + RULES + " Then call report_events (empty list if nothing).")
    try:
        resp = client.messages.create(
            model=R.MODEL, max_tokens=4000,
            tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 1, "allowed_domains": domains}, HINT_TOOL],
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:
        print(f"   [AI] {type(e).__name__}: {str(e)[:120]}")
        return []
    usage["input"] += resp.usage.input_tokens
    usage["output"] += resp.usage.output_tokens
    usage["calls"] += 1
    usage["searches"] += int(getattr(getattr(resp.usage, "server_tool_use", None), "web_search_requests", 0) or 0)
    for b in resp.content:
        if getattr(b, "type", "") == "tool_use" and b.name == "report_events":
            return [h for h in (b.input.get("events") or []) if isinstance(h, dict) and h.get("title") and h.get("start_date")]
    # model często kończy zwykłym tekstem po wyszukiwaniu – drugie, tanie wywołanie wymusza listę z tego tekstu
    text = "".join(getattr(b, "text", "") or "" for b in resp.content if getattr(b, "type", "") == "text")
    if len(text) < 40:
        return []
    try:
        r2 = client.messages.create(model=R.MODEL, max_tokens=3000, system=RULES, tools=[HINT_TOOL],
                                    tool_choice={"type": "tool", "name": "report_events"},
                                    messages=[{"role": "user", "content": f"Today is {today.isoformat()}. Events found:\n{text[:20000]}"}])
    except Exception as e:
        print(f"   [AI2] {type(e).__name__}")
        return []
    usage["input"] += r2.usage.input_tokens
    usage["output"] += r2.usage.output_tokens
    usage["calls"] += 1
    for b in r2.content:
        if getattr(b, "type", "") == "tool_use":
            return [h for h in (b.input.get("events") or []) if isinstance(h, dict) and h.get("title") and h.get("start_date")]
    return []


def parse_date(s: str | None) -> dt.date | None:
    try:
        return dt.date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def known(h: dict, events: list[dict]) -> bool:
    d = parse_date(h["start_date"])
    for e in events:
        if R.titles_match(e.get("title") or "", h["title"]):
            ed = parse_date(e.get("start_date"))
            if not d or not ed or abs((ed - d).days) <= 3 or (e.get("end_date") and parse_date(e["end_date"]) and ed <= d <= parse_date(e["end_date"])):
                return True
    return False


def date_on_page(d: dt.date, page_norm: str) -> bool:
    """Data musi być na stronie organizatora (np. '31 december', 'dec 31', '31/12', '2026-12-31')."""
    mon = MONTHS[d.month - 1].lower()
    pats = [f"{d.day} {mon}", f"{d.day} {mon[:3]}", f"{mon} {d.day}", f"{mon[:3]} {d.day}", f"{d.day}th {mon}",
            f"{d.day}st {mon}", f"{d.day}nd {mon}", f"{d.day}rd {mon}", f"{d.day:02d}/{d.month:02d}", f"{d.day}/{d.month}/",
            d.isoformat(), f"{d.day}.{d.month:02d}"]
    return any(p in page_norm for p in pats)


def press_add(h, d, br, db, events, report, dry) -> bool:
    """Wpis z rzetelnej prasy, gdy organizator jeszcze milczy: artykuł z PRESS_TRUSTED, data i nazwa na stronie artykułu,
    konkretne miejsce. Bez linku, z dopiskiem w opisie; bot uzupełnia dane, gdy organizator opublikuje (część A)."""
    src = (h.get("source_url") or "").strip()
    host = urlparse(src).netloc.lower()
    if not src or not any(host.endswith(t) for t in PRESS_TRUSTED):
        return False
    if not (h.get("venue") or "").strip() or re.search(r"various|multiple|across|several|tbc|tba", h["venue"], re.I):
        return False
    if not R.robots_allows(src)[0]:
        return False
    try:
        page = br.fetch(src)
    except Exception:
        return False
    pn = R.norm(page.get("text") or "")
    toks = [t for t in R._tokens(h["title"]) if len(t) > 3]
    if not date_on_page(d, pn) or (toks and sum(t in pn for t in toks) < max(1, len(toks) // 2)):
        report.append((h, "prasa – artykuł nie potwierdza daty/nazwy", src))
        return False
    desc = (h.get("summary") or "").strip()
    desc = (desc + " " if desc else "") + "Details are from press reports; check with the organiser before you go."
    out = {"title": h["title"], "category": h["category"], "start_date": h["start_date"], "end_date": h.get("end_date") or None,
           "venue": h["venue"], "city": h["city"], "price_text": (h.get("price_text") or "").strip() or None,
           "description": desc, "status": "approved",
           "source_name": f"{PRESS_MARK} ({host.replace('www.', '')})"}
    if re.search(r"\bfree\b", out.get("price_text") or "", re.I):
        out["is_free"] = True
    out = {k: v for k, v in out.items() if v not in (None, [], "")}
    if not dry:
        db.insert("events", out)
        events.append(out)
    report.append((h, "dodane z prasy (bez linku; bot uzupełni u organizatora)", src))
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=25, help="ile nowych podpowiedzi sprawdzić u organizatora")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=6)
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=4)).date()
    events = db.get("events", {"select": "title,start_date,end_date,venue,city,status",
                               "start_date": f"gte.{(today - dt.timedelta(days=120)).isoformat()}", "limit": "10000"})
    usage = {"input": 0, "output": 0, "calls": 0, "searches": 0}
    report, added = [], 0

    hints: list[dict] = []
    for q, doms in queries(today):
        hs = hints_from_search(client, q, today, usage, doms)
        print(f"[prasa] {q}: {len(hs)}")
        hints += hs
    # pamięć odrzuconych (cache GitHub Actions): nie płacimy drugi raz za to samo; ponowna próba po 14 dniach
    memf = os.environ.get("HINTS_MEMORY", "hints_memory.json")
    try:
        memory = json.load(open(memf))
    except Exception:
        memory = {}
    memory = {k: v for k, v in memory.items() if (today - dt.date.fromisoformat(v)).days < 14}
    seen, todo = set(), []
    horizon = today + dt.timedelta(days=75)
    for h in hints:
        d = parse_date(h["start_date"])
        e = parse_date(h.get("end_date")) or d
        if not d or (e and e < today) or d > horizon:
            continue
        k = f"{h['city']}|{' '.join(sorted(R._tokens(h['title'])))[:60]}|{d}"
        if k in seen or k in memory or known(h, events):
            continue
        seen.add(k)
        h["_key"] = k
        todo.append(h)
    print(f"Nowe podpowiedzi: {len(todo)}; sprawdzam {min(len(todo), args.limit)}")

    with R.Browser() as br:
        # A) wpisy dodane wcześniej z prasy: czy organizator już opublikował szczegóły? (najwyżej 10 na przebieg)
        pend = db.get("events", {"select": "id,title,venue,city,start_date,end_date,start_time,price_text",
                                 "status": "eq.approved", "source_name": f"like.*{PRESS_MARK}*",
                                 "start_date": f"gte.{today.isoformat()}", "order": "start_date", "limit": "10"})
        for ev in pend:
            row = {k: ev.get(k) for k in ("title", "venue", "city", "start_date", "end_date")}
            url, why = V.find_official_url(client, "events", row, usage)
            if not url or not R.robots_allows(url)[0]:
                report.append((ev, "z prasy – organizator nadal bez strony", why or url))
                continue
            try:
                page = br.fetch(url)
            except Exception as e:
                report.append((ev, f"z prasy – błąd strony {type(e).__name__}", url))
                continue
            pn = R.norm(page["text"])
            facts = V.check_facts(V.ask_facts(client, "events", row, page["text"], url, usage), pn, "events", row)
            if not facts.get("found") or not date_on_page(parse_date(ev["start_date"]), pn):
                report.append((ev, "z prasy – strona organizatora jeszcze nie potwierdza", url))
                continue
            upd = {"official_url": page.get("final_url") or url, "source_name": "OutToday (organiser page; first reported by UAE press)"}
            for f in ("start_time", "price_text"):
                if facts.get(f) and not ev.get(f):
                    upd[f] = facts[f]
            if not args.dry_run:
                db.update("events", {"id": ev["id"]}, upd)
            report.append((ev, "z prasy – UZUPEŁNIONE u organizatora: " + ", ".join(k for k in upd if k != "source_name"), url))

        for h in todo[: args.limit]:
            d = parse_date(h["start_date"])
            row = {"title": h["title"], "venue": h["venue"], "city": h["city"], "start_date": h["start_date"],
                   "end_date": h.get("end_date") or None}
            url, why = V.find_official_url(client, "events", row, usage)
            if not url:
                if press_add(h, d, br, db, events, report, args.dry_run):
                    added += 1
                    continue
                report.append((h, "brak strony organizatora", why))
                memory[h["_key"]] = today.isoformat()
                continue
            ok, _ = R.robots_allows(url)
            if not ok:
                report.append((h, "robots.txt", url))
                memory[h["_key"]] = today.isoformat()
                continue
            try:
                page = br.fetch(url)
            except Exception as e:
                report.append((h, f"błąd strony {type(e).__name__}", url))
                continue
            page_norm = R.norm(page["text"])
            raw = V.ask_facts(client, "events", row, page["text"], url, usage)
            facts = V.check_facts(raw, page_norm, "events", row)
            if (not facts.get("found") or not date_on_page(d, page_norm)) and press_add(h, d, br, db, events, report, args.dry_run):
                added += 1
                continue
            if not facts.get("found"):
                report.append((h, "strona organizatora nie potwierdza", url))
                memory[h["_key"]] = today.isoformat()
                continue
            if not date_on_page(d, page_norm):
                report.append((h, "brak daty na stronie organizatora", url))
                memory[h["_key"]] = today.isoformat()
                continue
            out = {
                "title": h["title"], "category": h["category"], "start_date": h["start_date"],
                "end_date": h.get("end_date") or None, "venue": h["venue"], "city": h["city"],
                "start_time": facts.get("start_time"), "price_text": facts.get("price_text"),
                "official_url": page.get("final_url") or url,
                "status": "pending",  # nocna kontrola (qa_after_add) zatwierdza kompletne wpisy z cytatami
                "source_name": "OutToday (organiser page; hint from UAE press)",
            }
            out = {k: v for k, v in out.items() if v not in (None, [], "")}
            if not args.dry_run:
                db.insert("events", out)
                events.append(out)
            added += 1
            report.append((h, f"dodane: {facts.get('price_text') or 'bez ceny'}", url))
            time.sleep(R.PAUSE_SECONDS)

    if not args.dry_run:
        json.dump(memory, open(memf, "w"))
    print("\n| Miasto | Data | Wydarzenie | Wynik | Strona |\n|---|---|---|---|---|")
    for h, res, u in report:
        print(f"| {h['city']} | {h['start_date']} | {h['title']} | {res} | {u} |")
    cost = usage["input"] / 1e6 * 1.0 + usage["output"] / 1e6 * 5.0 + usage["searches"] * 0.01
    print(f"\nDodane: {added}. Wywołania AI: {usage['calls']}, wyszukiwania: {usage['searches']}, koszt ok. ${cost:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
