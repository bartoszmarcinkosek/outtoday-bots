"""Platinumlist → stałe oferty (Deals): brunche, kolacje, day passy, cotygodniowe wieczory. 22.12.2026 (Bartosz: „Jak to stałych ofert nie dodaje?”).

API podaje nazwę, lokal i datę końca, ale dni i godziny są tylko na stronie biletu („Timing and schedule”), a cena „from” to często
cena dziecka. Dlatego dla NOWEJ oferty bot czyta stronę biletu; dni, godziny i cena muszą mieć cytat ze strony (H.check_offer).
Koszt: tylko nowe oferty, ułamek centa za sztukę, najwyżej MAX_NEW dziennie.
Istniejące oferty z Platinumlist: przedłuża valid_until, gdy sprzedaż przedłużono; ukrywa (pending) te, których API już nie sprzedaje.
Atrakcje: tylko posiłki i wejścia na basen (reszta to miejsca i wycieczki). Pomija: karnety i członkostwa, pozycje bez ceny / wyprzedane, wydarzenia jednorazowe (te bierze platinumlist_api.py).
Nowe karty: pending; id w PL_DEALS_FILE → krok kontroli jakości w workflow wypuszcza tylko te, które przejdą.

Uruchomienie: python bot/platinumlist_deals.py [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import hotels as H  # noqa: E402
import platinumlist_api as P  # noqa: E402
import run as R  # noqa: E402

MAX_NEW = 25
RETRY_DAYS = 21               # odrzuconą ofertę sprawdzamy ponownie po 3 tygodniach
SKIP = re.compile(r"membership|season card|gift card|voucher|iftar|suhoor|horse|desert safari|city tour|cruise ship|combo", re.I)
SKIP_TYPES = re.compile(r"season cards|exhibitions|museum", re.I)
ONE_TIME = re.compile(r"christmas|new year|\bnye\b|boxing day|thanksgiving|valentine|easter", re.I)
ATTR_OK = re.compile(r"pool and beach access|dining selection|brunches", re.I)
ATTR_NO = re.compile(r"safari|cruise|boat|sightseeing|outdoor|must-see|horse|tours|museum", re.I)
H.OFFER_RULES += """
THIS PAGE is a ticket page for ONE offer sold to the public. Report exactly that one offer (never other products on the page), also when it is
a dinner, lunch or breakfast set menu, a buffet or a weekly comedy/live night (deal_type "night_out").
Take days and times from "Timing and schedule". "Price from" is often the CHILD price: in price_text give the ADULT price first and label any
child price, e.g. "AED 599 adult; AED 299 child 3-11". price_text holds prices only: no remarks about the page."""
H.plain_meal = lambda *_a, **_k: False  # płatny bilet na konkretne menu to oferta, nie zwykła karta restauracji


def ongoing(ev: dict, now_ts: float) -> bool:
    if ev.get("is_online") or ev.get("status") != "on sale":
        return False
    st, en = ev.get("start") or 0, ev.get("end") or 0
    types = " ".join(t.get("name", "") for t in (ev.get("event_types") or {}).get("data", []))
    name = ev.get("name") or ""
    if not st or not en or en < now_ts or en - st <= P.MAX_SPAN or SKIP.search(name) or SKIP_TYPES.search(types) or ONE_TIME.search(name):
        return False
    if not P.price_of(ev)[0]:
        return False
    # atrakcje to miejsca i wycieczki (nie Deals) – poza posiłkami w restauracjach i wejściami na basen
    if ev.get("is_attraction"):
        return bool(ATTR_OK.search(types)) and not ATTR_NO.search(types)
    # to samo rozróżnienie co w platinumlist_api: krótkie serie przed startem (musicale, festiwale) to wydarzenia
    return en - st > P.MAX_RUN or bool(P.OFFER_TYPES.search(types + " " + name))


def few_dates(key: str, ev: dict, now_ts: float) -> list[tuple[int, int]] | None:
    """Pojedyncze terminy zamiast oferty co tydzień („Party at the Polo”: 28.11, 5.12, 23.01 – strona mówi tylko „Saturday”).
    Zwraca przyszłe terminy (start, koniec), gdy to NIE jest stała oferta; None = oferta albo nie da się ocenić.
    API oddaje najwyżej ok. 20 terminów, od najstarszych – przy pełnej liście nie zgadujemy."""
    try:
        r = P.requests.get(f"{P.API}/{ev['id']}", headers={"Api-Key": key}, timeout=60,
                           params={"scope": "affiliate.show.events", "include": "event_shows"})
        shows = (r.json()["data"].get("event_shows") or {}).get("data") or []
    except Exception:  # noqa: BLE001
        return None
    if not shows or len(shows) >= 20:
        return None
    days = sorted({dt.datetime.fromtimestamp(x["start"], P.TZ).date() for x in shows})
    gaps = [(b - a).days for a, b in zip(days, days[1:])]
    if len(days) >= 3 and max(gaps) <= 15:
        return None
    return sorted((x["start"], x.get("end") or 0) for x in shows if x["start"] > now_ts and not x.get("is_sold_out"))


def ticket_text(txt: str) -> str:
    """Tylko opis tej oferty: bez menu serwisu i bez cen innych produktów („You might also like”)."""
    i = txt.find("Add to favourites")
    txt = txt[i + 17:] if i >= 0 else txt
    j = txt.find("You might also like")
    return (txt[:j] if j > 0 else txt)[:9000]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    key = os.environ.get("PLATINUMLIST_API_KEY", "").strip()
    if not key:
        print("Brak PLATINUMLIST_API_KEY: pomijam.")
        return 0
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    now = dt.datetime.now(dt.timezone.utc)
    today = dt.datetime.now(P.TZ).date().isoformat()
    evs = P.fetch_all(key)
    uae = [e for e in evs if P.city_of(e)]
    deals = db.get("deals", {"select": "id,title,venue,city,deal_type,days_of_week,start_time,price_text,status,official_url,valid_until,source_name", "limit": "10000"})
    events = db.get("events", {"select": "id,title,venue,url,official_url", "status": "eq.approved", "or": f"(start_date.gte.{today},end_date.gte.{today})", "limit": "10000"})
    known = {P.slug(d.get("official_url") or "") for d in deals if "platinumlist" in (d.get("official_url") or "")}
    known |= {P.slug(u) for e in events for u in (e.get("url"), e.get("official_url")) if u and "platinumlist" in u}
    stats = {"oferty_w_api": 0, "nowe_do_sprawdzenia": 0, "dodane": 0, "przedluzone": 0, "ukryte": 0, "duplikaty": 0, "odrzucone": 0}

    # 1. istniejące oferty z Platinumlist: koniec sprzedaży i nowe terminy (tylko gdy API oddało pełną listę)
    on_sale = {P.slug(e.get("url") or ""): e for e in uae if e.get("status") == "on sale"}
    if P.CACHE.exists() and len(uae) > 400:
        for d in deals:
            if d.get("source_name") != P.SOURCE or d.get("status") != "approved":
                continue
            e = on_sale.get(P.slug(d.get("official_url") or ""))
            if not e:
                stats["ukryte"] += 1
                print(f"  - nie ma już w sprzedaży: {d['title']} @ {d['venue']}")
                if not a.dry_run:
                    db.update("deals", {"id": d["id"]}, {"status": "pending"})
                continue
            end = dt.datetime.fromtimestamp(e["end"], P.TZ).date().isoformat()
            if d.get("valid_until") and end > d["valid_until"]:
                stats["przedluzone"] += 1
                print(f"  ~ przedłużone do {end}: {d['title']}")
                if not a.dry_run:
                    db.update("deals", {"id": d["id"]}, {"valid_until": end})

    # 2. nowe oferty
    todo = []
    for e in uae:
        if not ongoing(e, now.timestamp()):
            continue
        stats["oferty_w_api"] += 1
        if P.slug(e.get("url") or "") in known:
            continue
        seen = db.get("bot_pages", {"select": "last_fetched_at", "url": f"eq.pldeal:{e['id']}"})
        if seen and (seen[0].get("last_fetched_at") or "") > (now - dt.timedelta(days=RETRY_DAYS)).isoformat():
            continue
        todo.append(e)
    stats["nowe_do_sprawdzenia"] = len(todo)
    ids: list[str] = []
    if todo:
        client, usage = H.client_usage()
        with R.Browser() as br:
            for e in todo[:MAX_NEW]:
                url = re.sub(r"/(?:aed|usd)/", "/", e["url"])
                dates = few_dates(key, e, now.timestamp())
                if dates is not None:  # to wydarzenie w wybrane dni: najbliższy termin jako karta wydarzenia (pending → nocna kontrola)
                    if not dates:
                        print(f"  x {e['name'][:60]}: brak kolejnych terminów")
                        continue
                    sdt = dt.datetime.fromtimestamp(dates[0][0], P.TZ)
                    bk = f"platinumlist:{e['id']}:{sdt.date().isoformat()}"
                    print(f"  > wybrane terminy, nie oferta: {e['name'][:60]} | {sdt:%Y-%m-%d %H:%M}")
                    if not a.dry_run and not db.get("events", {"select": "id", "bot_key": f"eq.{bk}"}):
                        pr, pmin = P.price_of(e)
                        ven = (((e.get("venues") or {}).get("data") or [{}])[0].get("name") or "").strip()
                        it = {"title": e["name"].strip()[:200], "description": P.describe(e), "category": P.category(e), "start_date": sdt.date().isoformat(),
                              "start_time": sdt.strftime("%H:%M"), "venue": ven, "city": P.city_of(e), "price_text": pr, "price_min_aed": pmin, "is_free": False,
                              "url": url, "official_url": url, "source_name": P.SOURCE, "source_url": url, "status": "pending", "bot_key": bk,
                              "last_seen_at": now.isoformat(), "evidence": {"page": url, "api": "Platinumlist API v7", "event_id": e["id"]}}
                        db.insert("events", {k: v for k, v in it.items() if v not in (None, "")} | {"gaps": []})
                    continue
                venue = (((e.get("venues") or {}).get("data") or [{}])[0].get("name") or "").strip()
                try:
                    page = br.fetch(url)
                except Exception as x:  # noqa: BLE001
                    print(f"  ! {e['name'][:60]}: strona {type(x).__name__}")
                    continue
                text = ticket_text(re.sub(r"\s+", " ", page.get("full_text") or page.get("text") or ""))
                if len(text) < 600 or "queue" in (page.get("final_url") or ""):
                    print(f"  ! {e['name'][:60]}: brak treści strony (kolejka biletowa?)")
                    continue  # bez zapisu w bot_pages: jutro spróbuje jeszcze raz
                place = {"name": venue or e["name"], "city": P.city_of(e), "url": url}
                offs = H.ask_offers(client, place, text, url, usage)
                why, row = "AI nie znalazła oferty", None
                for o in offs[:1]:
                    off, why = H.check_offer(o, R.norm(text))
                    if off:
                        outlet = off.pop("outlet", None)
                        v = f"{outlet}, {venue}" if outlet and venue and R.norm(outlet) not in R.norm(venue) and R.norm(venue) not in R.norm(outlet) else (outlet or venue)
                        row = {**off, "venue": v, "city": place["city"], "official_url": url, "source_name": P.SOURCE,
                               "valid_until": dt.datetime.fromtimestamp(e["end"], P.TZ).date().isoformat(), "status": "pending"}
                if not row or not row.get("venue"):
                    stats["odrzucone"] += 1
                    print(f"  x {e['name'][:60]}: {why or 'brak lokalu'}")
                elif not row.get("days_of_week") and not row.get("start_time"):
                    stats["odrzucone"] += 1
                    print(f"  x {row['title']}: strona nie podaje dni ani godzin")
                elif any(P.same_venue(x.get("venue"), row["venue"]) and (R.titles_match(x["title"], row["title"]) or R.titles_match(x["title"], e["name"])) for x in events):
                    stats["duplikaty"] += 1
                    print(f"  = jest już jako wydarzenie: {row['title']} @ {row['venue']}")
                elif H.sharjah_alcohol(row):
                    stats["odrzucone"] += 1
                    print(f"  x {row['title']}: alkohol w Szardży")
                elif H.is_dup(row, [d for d in deals if d.get("status") != "rejected"]):
                    stats["duplikaty"] += 1
                    print(f"  = duplikat: {row['title']} @ {row['venue']}")
                else:
                    row = {k: v for k, v in row.items() if v not in (None, "", [])}
                    print(f"  + {row['title']} | {row['venue']} | {row.get('price_text')} | dni {row.get('days_of_week')} | {row.get('start_time')}-{row.get('end_time')}")
                    stats["dodane"] += 1
                    if not a.dry_run:
                        db.insert("deals", row)
                        got = db.get("deals", {"select": "id", "official_url": f"eq.{url}", "status": "eq.pending"})
                        ids += [g["id"] for g in got]
                    deals.append(row)
                if not a.dry_run:
                    db.upsert("bot_pages", {"url": f"pldeal:{e['id']}", "content_hash": str(e["id"]), "last_fetched_at": now.isoformat(),
                                            "last_status": "pldeal"}, "url")
        print(f"koszt AI ≈ ${H.cost(usage):.3f}")
    out = os.environ.get("PL_DEALS_FILE")
    if out:
        json.dump({"events": [], "deals": sorted(set(ids)), "places": []}, open(out, "w"))
    print("Platinumlist oferty:", stats)
    return 0


if __name__ == "__main__":
    sys.exit(main())
