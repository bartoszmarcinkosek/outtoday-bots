"""Test 2 sprzedawców biletów (Bartosz 9.12.2026: „dawaj”). Tylko odczyt, bez AI, robots.txt szanowane, bez obchodzenia blokad.
Część 1 – strony list: TP|miasto|url|status|znaki tekstu|linki razem|linki do wydarzeń|początek tekstu|przykłady
  (status 403/429 albo „Access denied”/„captcha” w tekście = blokada robotów; status 200, dużo tekstu, 0 linków = lista bez <a>).
Część 2 – mapy strony (sitemap) dla stron, których lista nie działa w przeglądarce: SM|domena|sitemap|liczba adresów wydarzeń|przykłady
  oraz SX|domena|powód, gdy mapy nie ma albo robots.txt jej nie podaje."""
import os
import re
import sys
import time
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

PL = r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"
PAGES = [
    ("Ajman", "https://ajman.platinumlist.net/", PL),
    ("Fujairah", "https://fujairah.platinumlist.net/", PL),
    ("Al Ain", "https://al-ain.platinumlist.net/", PL),
    ("Dubai", "https://www.ticketfairy.com/?c=ae", r"ticketfairy\.com/event/[a-z0-9-]+"),
    ("Dubai", "https://ae.bookmyshow.com/", r"bookmyshow\.com/.*(?:event|activit|play|sport)[a-z]*/[a-z0-9-]+"),
    ("Dubai", "https://www.bookmyshow.ae/", r"bookmyshow\.ae/.*(?:event|activit|play|sport)[a-z]*/[a-z0-9-]+"),
    ("Dubai", "https://www.visitdubai.com/en/whats-on/dubai-calendar", r"visitdubai\.com/en/whats-on/.+/[a-z0-9-]+"),
    ("Dubai", "https://www.ticketmaster.ae/", r"ticketmaster\.ae/.*event/[A-Za-z0-9-]+"),
    ("Dubai", "https://www.district.ae/", r"district\.ae/.*event[s]?/[a-z0-9-]+"),
    ("Dubai", "https://www.tixbox.com/", r"tixbox\.com/.*event[^/]*/[a-z0-9-]+"),
]
# Mapy strony: domena -> wzór adresu pojedynczego wydarzenia
SITEMAPS = [
    ("www.ticketmaster.ae", r"ticketmaster\.ae/.*event/[A-Za-z0-9-]+"),
    ("www.district.ae", r"district\.ae/.*event"),
    ("www.virginmegastore.ae", r"virginmegastore\.ae/.*(ticket|event)"),
    ("www.dubaiopera.com", r"dubaiopera\.com/.*(whats-on|event)/[a-z0-9-]+"),
    ("www.tixbox.com", r"tixbox\.com/.*event"),
    ("www.bookmyshow.ae", r"bookmyshow\.ae/.*(event|activit|play|sport)"),
    ("ae.bookmyshow.com", r"bookmyshow\.com/.*(event|activit|play|sport)"),
    ("www.ticketfairy.com", r"ticketfairy\.com/event/[a-z0-9-]+"),
    ("www.visitdubai.com", r"visitdubai\.com/en/whats-on/"),
]
BLOCK = re.compile(r"access denied|captcha|are you a robot|verify you are human|request blocked|attention required", re.I)
LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.I)


def pages(br):
    for city, url, pat in PAGES:
        ok, why = R.robots_allows(url)
        if not ok:
            print(f"TP|{city}|{url}|robots: {why}")
            continue
        try:
            p = br.fetch(url)
        except Exception as e:  # noqa: BLE001
            print(f"TP|{city}|{url}|błąd {type(e).__name__}")
            continue
        links = p.get("links") or []
        hits = []
        for _t, href in links:
            h = (href or "").split("#")[0].split("?")[0]
            if re.search(pat, h) and h not in hits:
                hits.append(h)
        txt = re.sub(r"\s+", " ", p.get("full_text") or "")
        flag = " BLOKADA?" if BLOCK.search(txt[:3000]) else ""
        print(f"TP|{city}|{url}|{p.get('status')}{flag}|{len(txt)}|{len(links)}|{len(hits)}|{txt[:90]}|{'; '.join(hits[:3])[:220]}")
        time.sleep(8)


def sitemaps(br):
    for host, pat in SITEMAPS:
        st, robots = br.fetch_raw(f"https://{host}/robots.txt")
        maps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots or "") if st == 200 else []
        if not maps:
            maps = [f"https://{host}/sitemap.xml"]
        found, seen, todo = [], 0, list(maps)[:6]
        while todo and seen < 12:
            sm = todo.pop(0)
            if sm.endswith(".gz"):
                print(f"SX|{host}|{sm}|plik .gz – pomijam")
                continue
            ok, why = R.robots_allows(sm)
            if not ok:
                print(f"SX|{host}|{sm}|robots: {why}")
                continue
            s, body = br.fetch_raw(sm)
            seen += 1
            if s != 200 or "<loc" not in (body or "").lower():
                print(f"SX|{host}|{sm}|status {s}, brak <loc>")
                continue
            locs = LOC.findall(body)
            if "<sitemapindex" in body.lower():
                kids = [u for u in locs if re.search(r"event|ticket|show|whats|activit", u, re.I)] or locs[:3]
                todo.extend(kids[:6])
                print(f"SI|{host}|{sm}|indeks: {len(locs)} map, biorę {min(len(kids), 6)}")
                continue
            ev = [u for u in locs if re.search(pat, u)]
            found += ev
            print(f"SM|{host}|{sm}|{len(locs)} adresów|{len(ev)} wydarzeń|{'; '.join(ev[:3])[:220]}")
            time.sleep(3)
        print(f"SS|{host}|razem adresów wydarzeń: {len(set(found))}")
        time.sleep(5)


# 10.12.2026: TL_ONLY="bookmyshow|ajman" zawęża test do pasujących adresów (np. powtórka dla tych, którzy nie odpowiedzieli)
ONLY = os.environ.get("TL_ONLY")
if ONLY:
    PAGES[:] = [x for x in PAGES if re.search(ONLY, x[1])]
    SITEMAPS[:] = [x for x in SITEMAPS if re.search(ONLY, x[0])]

with R.Browser() as br:
    pages(br)
    sitemaps(br)
