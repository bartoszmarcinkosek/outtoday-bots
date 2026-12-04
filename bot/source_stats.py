"""Statystyka źródeł (Bartosz 4.12.2026: „potrzebuję statystyk, skąd są brane wszystkie”).
Grupuje aktywne wydarzenia, oferty i miejsca według rodzaju źródła (source_name) + ile doszło w ostatnich 7 dniach.
Uruchomienie: python3 bot/source_stats.py [--md plik]"""
import argparse
import datetime as dt
import json
import os
import re
import urllib.request
from collections import Counter, defaultdict

GROUPS = [
    ("Instagram – bot", r"instagram"),
    ("WhatsApp / plakaty od organizatorów", r"whatsapp|plakat"),
    ("Meetup", r"meetup"),
    ("Bilety (Platinumlist, Virgin, Fever, Ticketmaster…)", r"platinumlist|virgin|fever|ticketmaster|eventbrite|hopasports|premieronline|ticketing|tixbox|q-tickets|bookmyshow|dubai ?tickets"),
    ("Urzędy i turystyka", r"visit ?(abu|dubai|ras|sharjah|fujairah|ajman|umm)|abudhabiculture|abu dhabi culture|dct|museums authority|sharjah events|dubai calendar|dubai_calendar|government|municipality|tourism|federation|ministry|\.gov|culture|department|authority|rta|sheikh zayed festival|expo city"),
    ("Hotele", r"marriott|address|fairmont|hilton|jumeirah|rotana|sevenrooms|hyatt|ritz|four seasons|sofitel|accor|radisson|kempinski|rixos|anantara|waldorf|st\.? regis|w hotel|ihg|intercontinental|novotel|atlantis|shangri|mandarin|emaar|hotel|resort"),
    ("Newslettery", r"newsletter"),
    ("Przewodniki i media (wskazówki)", r"property finder|gulf news|the national|khaleej|rough guides|yalla|time ?out|what'?s on|whatson|insidedubai|guide|wow-|lovin|curly tales|secret|blog"),
    ("Google Maps / listy miejsc", r"google|osm|openstreetmap|maps"),
    ("Ręcznie (Claude / zgłoszenia / kontrole)", r"zrzut ekranu|screenshot|coverage bot|missing check|manual|claude|zgłosz|hint|gaps|bartosz|tester|ręczn|wskazów"),
]


def group_of(name: str) -> str:
    n = (name or "").lower()
    for g, rx in GROUPS:
        if re.search(rx, n):
            return g
    return "Strony lokali i organizatorów" if n else "brak źródła"


def get(q):
    url = (os.environ.get("SUPABASE_URL") or "https://ibpuispeimyyqiailjfy.supabase.co").rstrip("/")
    key = os.environ.get("SUPABASE_SECRET_KEY") or "sb_publishable_2SPY_zl7rAw7K5D1T2TzwQ_mxpzYrCS"
    out, o = [], 0
    while True:
        r = urllib.request.Request(f"{url}/rest/v1/{q}", headers={"apikey": key, "Authorization": f"Bearer {key}", "Range": f"{o}-{o + 999}"})
        p = json.load(urllib.request.urlopen(r, timeout=60))
        out += p
        if len(p) < 1000:
            return out
        o += 1000


def stats() -> dict:
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=4)).date().isoformat()
    wk = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).isoformat()
    tables = {
        "Wydarzenia": get(f"events?select=source_name,created_at&status=eq.approved&or=(end_date.gte.{today},and(end_date.is.null,start_date.gte.{today}))"),
        "Oferty": get(f"deals?select=source_name,created_at&status=eq.approved&or=(valid_until.gte.{today},valid_until.is.null)"),
        "Miejsca": get("places?select=source_name,created_at&status=eq.approved"),
    }
    res = {}
    for t, rows in tables.items():
        act, new, top = Counter(), Counter(), defaultdict(Counter)
        for r in rows:
            g = group_of(r.get("source_name"))
            act[g] += 1
            top[g][r.get("source_name") or "?"] += 1
            if (r.get("created_at") or "") >= wk:
                new[g] += 1
        res[t] = {"total": len(rows), "active": act, "new7": new, "top": top}
    return res


def markdown(res: dict) -> str:
    out = [f"# Skąd są dane – {dt.date.today().isoformat()}", ""]
    for t, d in res.items():
        out += [f"## {t}: {d['total']} aktywnych", "", "| Źródło | Aktywne | % | Nowe 7 dni | Najwięcej z |", "|---|---|---|---|---|"]
        for g, n in d["active"].most_common():
            tops = ", ".join(f"{k[:40]} ({v})" for k, v in d["top"][g].most_common(3))
            out.append(f"| {g} | {n} | {100 * n / max(d['total'], 1):.0f}% | {d['new7'].get(g, 0)} | {tops} |")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--md")
    a = ap.parse_args()
    md = markdown(stats())
    print(md)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(md)
