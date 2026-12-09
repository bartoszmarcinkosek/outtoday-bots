"""Drugi przebieg szukania stron „What's on / Events” (Bartosz 9.12.2026: „tak zrobić”). Lokale i hotele z sources/venues.json
i hotels.json, u których pierwszy przebieg (diag_whatson, sam HTML bez przeglądarki) nie znalazł zakładki wydarzeń
(nazwy znalezionych: audit/whatson_found_1.txt). Teraz prawdziwa przeglądarka – widzi też menu budowane JavaScriptem.
Bez AI, robots.txt szanowane, blokad nie obchodzimy. Tylko odczyt.
Linie: WO|miasto|nazwa|adres strony wydarzeń|tekst linku; WX|nazwa|powód (robots / status / błąd); WO|SUMMARY."""
import json
import os
import re
import sys
import time
from urllib.parse import urljoin, urlparse

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
from diag_whatson_rules import WORD, BAD  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
found1 = set(open(os.path.join(ROOT, "audit", "whatson_found_1.txt"), encoding="utf-8").read().split("\n"))
known = set()
for f in ("dubai_emirates.json", "abu_dhabi.json"):
    j = json.load(open(os.path.join(ROOT, "sources", f), encoding="utf-8"))
    for s in (j.get("sources") if isinstance(j, dict) else j) or []:
        for u in s.get("urls") or []:
            known.add(urlparse(u).netloc.lower().replace("www.", ""))
todo, seen = [], set()
for f in ("venues.json", "hotels.json"):
    for s in json.load(open(os.path.join(ROOT, "sources", f), encoding="utf-8")):
        u = s.get("url") or ""
        host = urlparse(u).netloc.lower().replace("www.", "")
        if u.startswith("http") and host and host not in known and u not in seen and s.get("name") not in found1:
            seen.add(u)
            todo.append(s)
print(f"WO|INFO|do sprawdzenia {len(todo)}")
found = 0
with R.Browser() as br:
    for s in todo:
        u = s["url"]
        ok, why = R.robots_allows(u)
        if not ok:
            print(f"WX|{s.get('name')}|robots: {why}")
            continue
        ctx = br._browser.new_context(user_agent=R.USER_AGENT, locale="en-US")
        try:
            page = ctx.new_page()
            resp = page.goto(u, wait_until="domcontentloaded", timeout=30_000)
            page.wait_for_timeout(2500)
            st = resp.status if resp else 0
            if st >= 400:
                print(f"WX|{s.get('name')}|status {st}")
                continue
            base = page.url
            links = page.eval_on_selector_all(
                "a[href]", "els => els.map(a => [(a.innerText || a.textContent || a.getAttribute('aria-label') || '').trim().slice(0,80), a.href])")
        except Exception as e:  # noqa: BLE001
            print(f"WX|{s.get('name')}|błąd {type(e).__name__}")
            continue
        finally:
            ctx.close()
        best = {}
        for text, href in links:
            label = re.sub(r"\s+", " ", text or "").strip()[:60]
            full = urljoin(base, (href or "").split("#")[0].strip())
            if urlparse(full).netloc.replace("www.", "") != urlparse(base).netloc.replace("www.", ""):
                continue
            if BAD.search(full) or BAD.search(label):
                continue
            path = urlparse(full).path
            if (WORD.search(label) or WORD.search(path)) and len(path) > 1:
                score = (2 if re.search(r"what'?s[\s-]*on|whatson|happenings", label + path, re.I) else 1, -len(path))
                if full not in best or score > best[full][0]:
                    best[full] = (score, label)
        if best:
            full, (score, label) = max(best.items(), key=lambda kv: kv[1][0])
            found += 1
            print(f"WO|{s.get('city')}|{s.get('name')}|{full}|{label}")
        time.sleep(1)
print(f"WO|SUMMARY|strony z zakładką wydarzeń: {found} z {len(todo)}")
