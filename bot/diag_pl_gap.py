"""Tylko odczyt, bez AI: pozycje Platinumlist w ZEA (API) kontra apka – ile mamy i dlaczego reszty nie ma.
Linie: PG|grupa|liczba, PX|grupa|nazwa|typy|daty|cena|miasto|link."""
import os, re, sys, datetime as dt, collections
sys.path.insert(0, os.path.dirname(__file__))
import platinumlist_api as P
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
now = dt.datetime.now(P.TZ); today = now.date().isoformat()
uae = [e for e in P.fetch_all(os.environ["PLATINUMLIST_API_KEY"].strip()) if P.city_of(e)]
rows = []
for t, nm, extra in (("events", "title", ",venue,start_date,end_date"), ("deals", "title", ",venue"), ("places", "name", "")):
    for r in db.get(t, {"select": f"id,{nm},status,url,official_url{extra}" if t != "deals" else f"id,{nm},status,official_url{extra}", "limit": "20000"}):
        r["t"] = t; r["nm"] = r.get(nm) or ""
        if t == "events" and (r.get("end_date") or r.get("start_date") or "") < today: continue
        rows.append(r)
bys = collections.defaultdict(list)
for r in rows:
    for u in (r.get("url"), r.get("official_url")):
        if u and "platinumlist" in u and P.slug(u): bys[P.slug(u)].append(r)
ok = [r for r in rows if r["status"] == "approved"]
cnt = collections.Counter(); out = []
W = lambda s: {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) > 3} - P._VSTOP - {"ticket", "tickets", "general", "admission", "experience"}
for e in uae:
    n = e.get("name") or ""; ty = ", ".join(t.get("name", "") for t in (e.get("event_types") or {}).get("data", []))
    st, en = e.get("start") or 0, e.get("end") or 0
    d = lambda x: dt.datetime.fromtimestamp(x, P.TZ).date().isoformat() if x else "?"
    v = (((e.get("venues") or {}).get("data") or [{}])[0].get("name") or "")
    hit = bys.get(P.slug(e.get("url") or ""), [])
    single = bool(st and not (en and en - st > P.MAX_SPAN))
    if any(r["status"] == "approved" for r in hit): g = "1 MAMY link do tego biletu (" + "/".join(sorted({r["t"] for r in hit if r["status"] == "approved"})) + ")"
    elif not e.get("is_attraction") and any(r["t"] == "events" and R.titles_match(r["nm"], n) and P.same_venue(r.get("venue"), v) and (not single or abs((dt.date.fromisoformat(r["start_date"]) - dt.date.fromisoformat(d(st))).days) <= 1) for r in ok): g = "2 MAMY wydarzenie z innym linkiem"
    elif any(r["t"] != "events" and (R.titles_match(r["nm"], n) or (len(W(r["nm"])) >= 2 and W(r["nm"]) <= W(n + " " + v))) for r in ok): g = "3 MAMY miejsce/oferta (inny bilet lub link)"
    elif e.get("status") != "on sale": g = "4 nie w sprzedazy (" + str(e.get("status")) + ")"
    elif not P.price_of(e)[0]: g = "5 wyprzedane lub bez ceny"
    elif re.search(r"combo|\+| & .*(ticket|pass)|bundle|2 in 1|pass$", n, re.I) and e.get("is_attraction"): g = "6 zestaw/karnet atrakcji"
    elif hit: g = "7 karta istnieje, ale " + "/".join(sorted({r["status"] for r in hit}))
    elif e.get("is_attraction"): g = "8 atrakcja nie dodana"
    elif single: g = "9 wydarzenie nie dodane"
    else: g = "A oferta ciagla nie dodana"
    m = ""
    if g[0] in "23":
        c = [r for r in ok if (r["t"] == "events") == (g[0] == "2") and (R.titles_match(r["nm"], n) or (g[0] == "3" and len(W(r["nm"])) >= 2 and W(r["nm"]) <= W(n + " " + v)))]
        has = any("platinumlist" in (r.get(u) or "") for r in c for u in ("url", "official_url"))
        m = "|" + ("PL" if has else "BEZ_PL") + "|" + " // ".join(r["t"][0] + ":" + r["id"][:8] + ":" + r["nm"][:40] for r in c[:3])
    cnt[g] += 1
    if g[0] in "23456789A": out.append(f"PX|{g}|{n[:80]}|{ty[:60]}|{d(st)}..{d(en)}|{P.price_of(e)[0]}|{P.city_of(e)}|{e.get('url')}{m}")
print("PG|razem", len(uae), "atrakcje", sum(bool(e.get("is_attraction")) for e in uae))
for k, c in sorted(cnt.items()): print(f"PG|{k}|{c}")
for x in sorted(out): print(x)
for t in ("events", "deals", "places"):
    a = [r for r in ok if r["t"] == t and any("platinumlist" in (r.get(u) or "") for u in ("url", "official_url"))]
    print(f"PG|karty z linkiem Platinumlist|{t}|{len(a)}")
