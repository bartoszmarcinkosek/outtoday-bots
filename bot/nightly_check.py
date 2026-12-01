"""Nocna kontrola danych BEZ AI (koszt 0 USD): niedziałające linki i oczywiste duplikaty.
Nic nie zmienia w danych – zapisuje raport w bot_runs (summary.kind = "nightly_check"), a poranny e-mail go pokazuje.
Linki: każdej nocy sprawdza część (ok. 1/7), więc każdy link jest sprawdzany mniej więcej raz w tygodniu."""
import datetime as dt
import hashlib
import os
import re
import sys
import time
from urllib.parse import urlparse

import requests

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = dt.datetime.now(dt.timezone(dt.timedelta(hours=4))).date()
day_slot = today.toordinal() % 7

ev = [e for e in db.get("events", {"select": "id,title,start_date,end_date,start_time,city,venue,official_url,url", "status": "eq.approved",
                                   "start_date": f"gte.{(today - dt.timedelta(days=120)).isoformat()}", "limit": "8000"})
      if (e.get("end_date") or e["start_date"]) >= today.isoformat()]
pl = db.get("places", {"select": "id,name,city,official_url", "status": "eq.approved", "limit": "5000"})
dl = db.get("deals", {"select": "id,title,venue,city,official_url", "status": "eq.approved", "limit": "5000"})


def key(s: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", R.norm(s or "")).strip()


# ---- duplikaty (ten sam tytuł + ten sam dzień + to samo miasto; miejsca: ta sama nazwa + miasto)
dupes = []
groups: dict[tuple, list] = {}
for e in ev:
    groups.setdefault(("event", key(e["title"]), e["start_date"], e["city"]), []).append(e)
for p in pl:
    groups.setdefault(("place", key(p["name"]), "", p["city"]), []).append(p)
for d in dl:
    groups.setdefault(("deal", key(d["title"]), key(d.get("venue")), d["city"]), []).append(d)
# ---- duplikaty "rozmyte" (23.11): ten sam dzień + miasto, tytuły podobne po zdjęciu roku, "in Abu Dhabi", "at Etihad Arena", "live", dat w nawiasie
def clean_title(t: str) -> str:
    t = re.sub(r"\((?:[^)]*\d[^)]*)\)", " ", t or "")
    t = re.sub(r"\b20\d\d\b|\blive\b|\b(?:in|at)\s+(?:abu dhabi|dubai|sharjah|al ain|etihad arena|coca[- ]cola arena|dubai opera)\b", " ", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


def ct(e: dict) -> str:
    t = e["title"] or ""
    v = (e.get("venue") or "").split(",")[0].strip()
    if v:
        t = re.sub(r"\b(?:at|@)\s+" + re.escape(v), " ", t, flags=re.I)
    return clean_title(t)


by_day: dict[tuple, list] = {}
for e in ev:
    by_day.setdefault((e["start_date"], e["city"]), []).append(e)
seen_fuzzy = set()
for (day, city), rows in by_day.items():
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if key(a["title"]) == key(b["title"]) or (a["id"], b["id"]) in seen_fuzzy \
                    or (a.get("start_time") and b.get("start_time") and a["start_time"] != b["start_time"]):  # inne godziny = osobne seanse
                continue
            va, vb = key(a.get("venue"))[:12], key(b.get("venue"))[:12]
            if va and va == vb and R.titles_match(ct(a), ct(b)):  # sam link nie wystarcza (linki ogólne łączyły różne występy)
                seen_fuzzy.add((a["id"], b["id"]))
                groups.setdefault(("event", "fuzzy:" + a["id"], day, city), []).extend([a, b])
for (kind, _, _, city), rows in groups.items():
    rows[:] = list({r["id"]: r for r in rows}.values())
    if len(rows) > 1:
        dupes.append({"kind": kind, "title": rows[0].get("title") or rows[0].get("name"), "city": city,
                      "date": rows[0].get("start_date"), "ids": [r["id"] for r in rows]})

# ---- linki (404/410/brak domeny = martwy; 403/429 = strona blokuje automaty, pomijamy)
links: dict[str, list] = {}
for kind, rows in (("event", ev), ("place", pl), ("deal", dl)):
    for r in rows:
        u = r.get("official_url") or r.get("url")
        if u and u.startswith("http"):
            links.setdefault(u, []).append({"kind": kind, "id": r["id"], "title": r.get("title") or r.get("name"), "city": r.get("city")})
todo = [u for u in links if int(hashlib.md5(u.encode()).hexdigest(), 16) % 7 == day_slot and not u.startswith("http://")]
# 1.12.2026: link http:// telefon otwiera z ostrzeżeniem – co noc wszystkie: wersja https działa → podmiana, nie działa → link usuwany
http_fix = []
for u in [u for u in links if u.startswith("http://")]:
    s = "https://" + u[7:]
    try:
        r = requests.get(s, headers={"User-Agent": "Mozilla/5.0 (compatible; OutTodayBot/1.0)"}, timeout=15, allow_redirects=True)
        ok = r.status_code < 400 and r.url.startswith("https://")
    except requests.RequestException:
        ok = False
    http_fix.append((u, r.url if ok else None))
dead = []
UA = {"User-Agent": "Mozilla/5.0 (compatible; OutTodayBot/1.0; +https://outtodayapp.github.io)"}
for u in todo:
    ok, _ = R.robots_allows(u)
    if not ok:
        continue
    why = None
    try:
        r = requests.get(u, headers=UA, timeout=15, allow_redirects=True)
        if r.status_code in (404, 410):
            why = f"HTTP {r.status_code}"
        elif r.url.startswith("http://"):
            why = "TLS: brak https"  # 1.12.2026: telefon pokazuje ostrzeżenie „witryna nie obsługuje bezpiecznego połączenia”
    except requests.exceptions.SSLError as ex:
        # tylko błędy, które telefon też pokaże (wygasły, cudzy, samopodpisany). „unable to get local issuer” to brak
        # certyfikatu pośredniego – Chrome i iPhone go dociągają, więc strona w telefonie działa (np. dubaiculture.gov.ae)
        if re.search(r"expired|hostname|mismatch|self.signed|SSLV3_ALERT|TLSV1_ALERT|WRONG_VERSION", str(ex), re.I):
            why = "TLS: zły certyfikat"   # np. wygasły (madcap.ae) – telefon pokazuje „connection is not private”
    except requests.exceptions.ConnectionError as ex:
        if "Name or service not known" in str(ex) or "NameResolutionError" in str(ex):
            why = "domena nie istnieje"
    except requests.RequestException:
        pass  # chwilowy błąd sieci – nie zgłaszamy
    if why:
        for x in links[u]:
            dead.append({**x, "url": u, "why": why})
    time.sleep(0.5)

print(f"L|eventy {len(ev)}, miejsca {len(pl)}, oferty {len(dl)} | duplikaty: {len(dupes)} | linki sprawdzone {len(todo)}/{len(links)}, martwe: {len(dead)}")
for d in dupes[:50]:
    print("L|DUP", d["kind"], d["date"] or "", d["city"], d["title"][:60], len(d["ids"]))
for d in dead[:50]:
    print("L|DEAD", d["kind"], d["title"][:50], urlparse(d["url"]).netloc, d["why"])
# ---- poprawki (zgoda Bartosza 19.11: "jak coś znajdziesz to poprawiaj")
# duplikat: zostaje wpis z największą liczbą wypełnionych pól, reszta -> rejected
# martwy link: event zostaje, link usunięty; miejsce/oferta -> pending (ukryte), bo strona zniknęła = oferta mogła się skończyć
fixed = []
if not os.environ.get("DRY"):
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    table_of = {"event": "events", "place": "places", "deal": "deals"}
    pool = {("event", r["id"]): r for r in ev} | {("place", r["id"]): r for r in pl} | {("deal", r["id"]): r for r in dl}
    # 1.12.2026: najpierw wpis zapisany przez ludzi w ulubionych (app_stats item=favid:<kind>:<id>), potem najpełniejszy
    favn = {}
    try:
        for r in db.get("app_stats", {"select": "value", "name": "eq.item", "value": "like.favid:*", "limit": "50000"}):
            favn[r["value"][6:]] = favn.get(r["value"][6:], 0) + 1
    except Exception as e:
        print("L|favid niedostępne:", e)
    for d in dupes:
        rows = sorted((pool[(d["kind"], i)] for i in d["ids"]),
                      key=lambda r: (-favn.get(f"{d['kind']}:{r['id']}", 0), -sum(1 for v in r.values() if v)))
        for r in rows[1:]:
            db.update(table_of[d["kind"]], {"id": r["id"]}, {"status": "rejected"})
            fixed.append(f"duplikat usunięty: {d['title']}")
    for u, s in http_fix:
        for x in links[u]:
            row = pool[(x["kind"], x["id"])]
            col = "official_url" if row.get("official_url") == u else "url"
            db.update(table_of[x["kind"]], {"id": x["id"]}, {col: s})
            fixed.append(f"link http {'→ https' if s else 'usunięty (brak https)'}: {x['title']}")
    for d in dead:
        if d["why"].startswith("TLS"):  # strona działa, tylko bez bezpiecznego połączenia: zabieramy link, wpis zostaje
            row = pool[(d["kind"], d["id"])]
            fix = {"official_url": None} if row.get("official_url") == d["url"] else {"url": None}
            db.update(table_of[d["kind"]], {"id": d["id"]}, fix)
            fixed.append(f"link bez bezpiecznego połączenia usunięty: {d['title']}")
            continue
        if d["kind"] == "event":
            row = pool[("event", d["id"])]
            fix = {"official_url": None} if row.get("official_url") == d["url"] else {"url": None}
            db.update("events", {"id": d["id"]}, {**fix, "updated_at": now})
            fixed.append(f"martwy link usunięty: {d['title']}")
        else:
            db.update(table_of[d["kind"]], {"id": d["id"]}, {"status": "pending"})
            fixed.append(f"ukryte do sprawdzenia (strona zniknęła): {d['title']}")
    import fix_titles  # wielkie/małe litery w tytułach (bez AI)
    fixed += [f"tytuł poprawiony: {c}" for c in fix_titles.run(db)]
    for f in fixed:
        print("L|FIX", f)
if not os.environ.get("DRY"):
    db.insert("bot_runs", {"dry_run": False, "finished_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                           "summary": {"kind": "nightly_check", "report": {"dupes": dupes[:60], "dead": dead[:60],
                                                                          "checked": len(todo), "links": len(links), "fixed": fixed[:80]}}})
