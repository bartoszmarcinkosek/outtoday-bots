"""Tylko odczyt, bez AI: dla adresów z audit/fetch_urls.txt (`klucz | url`) czyta dane strukturalne JSON-LD (Event)
z prawdziwej przeglądarki (szanuje robots.txt). Linie: PL|klucz|status|name|startDate|endDate|venue|address|lowPrice|currency|eventStatus|url
oraz PD|klucz|opis (do 400 znaków) – do ręcznego dodawania wydarzeń ze sprzedawcy biletów."""
import json, os, re, sys, html as H
sys.path.insert(0, os.path.dirname(__file__))
import run as R
src = os.path.join(os.path.dirname(__file__), "..", "audit", "fetch_urls.txt")
rows = [[x.strip() for x in l.split("|", 1)] for l in open(src, encoding="utf-8") if "|" in l and not l.startswith("#")]


def events(obj):
    if isinstance(obj, list):
        for o in obj:
            yield from events(o)
    elif isinstance(obj, dict):
        t = obj.get("@type")
        if (isinstance(t, str) and "Event" in t) or (isinstance(t, list) and any("Event" in x for x in t)):
            yield obj
        for k in ("@graph", "subEvent", "itemListElement"):
            if k in obj:
                yield from events(obj[k])


with R.Browser() as br:
    for k, u in rows[:60]:
        ok, why = R.robots_allows(u)
        if not ok:
            print(f"PL|{k}|{why}|||||||||{u}"); continue
        try:
            st, htm = br.fetch_raw(u)
        except Exception as e:
            print(f"PL|{k}|błąd {type(e).__name__}|||||||||{u}"); continue
        found = False
        for blk in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', htm, re.S | re.I):
            try:
                data = json.loads(blk.strip())
            except Exception:
                continue
            for ev in events(data):
                loc = ev.get("location") or {}
                if isinstance(loc, list): loc = loc[0] if loc else {}
                addr = loc.get("address") if isinstance(loc, dict) else ""
                if isinstance(addr, dict): addr = ", ".join(str(addr.get(x, "")) for x in ("streetAddress", "addressLocality") if addr.get(x))
                off = ev.get("offers") or {}
                if isinstance(off, list): off = off[0] if off else {}
                price = off.get("lowPrice") or off.get("price") or ""
                print("PL|" + "|".join(str(x).replace("|", "/") for x in (k, st, H.unescape(ev.get("name", "")), ev.get("startDate", ""), ev.get("endDate", ""),
                      (loc.get("name", "") if isinstance(loc, dict) else ""), addr, price, off.get("priceCurrency", ""), ev.get("eventStatus", ""), u)))
                d = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", ev.get("description", ""))))[:400]
                print(f"PD|{k}|{d}")
                found = True
                break
            if found: break
        if not found:
            m = re.search(r'<title>(.*?)</title>', htm, re.S)
            print(f"PL|{k}|{st}|brak JSON-LD: {(m.group(1).strip() if m else '')[:100]}||||||||{u}")
