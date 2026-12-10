"""Test wycieczek dla Day Trips (Bartosz 9.12.2026: płatne wycieczki jako karty Day Trips). Tylko odczyt, bez AI, robots.txt szanowane.
TP|miasto|url|status|znaki|linki razem|linki do wycieczek|w tym ze słowem tour/safari/cruise/trip|początek tekstu|przykłady"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

PAGES = [
    ("Dubai", "https://dubai.platinumlist.net/attraction/tours", r"platinumlist\.net/(?:[a-z]{2,3}/)?(?:attraction|event-tickets)/(?:\d+/)?[a-z0-9-]+/?$"),
    ("Dubai", "https://dubai.platinumlist.net/attraction", r"platinumlist\.net/(?:[a-z]{2,3}/)?(?:attraction|event-tickets)/(?:\d+/)?[a-z0-9-]+/?$"),
    ("Abu Dhabi", "https://abu-dhabi.platinumlist.net/attraction", r"platinumlist\.net/(?:[a-z]{2,3}/)?(?:attraction|event-tickets)/(?:\d+/)?[a-z0-9-]+/?$"),
    ("Dubai", "https://www.ticketfairy.com/?c=ae", r"ticketfairy\.com/event/[a-z0-9-]+"),
    ("Dubai", "https://www.headout.com/dubai/", r"headout\.com/.*-e-\d+"),
    ("Abu Dhabi", "https://www.headout.com/abu-dhabi/", r"headout\.com/.*-e-\d+"),
    ("Dubai", "https://www.klook.com/city/78-dubai-things-to-do/", r"klook\.com/(?:[a-z-]+/)?activity/\d+"),
    ("Dubai", "https://www.tiqets.com/en/dubai-attractions-c60005/", r"tiqets\.com/.*-p\d+"),
    ("Dubai", "https://www.getyourguide.com/dubai-l173/", r"getyourguide\.com/.*-t\d+"),
    ("Abu Dhabi", "https://www.getyourguide.com/abu-dhabi-l1150/", r"getyourguide\.com/.*-t\d+"),
    ("Dubai", "https://www.arabian-adventures.com/", r"arabian-adventures\.com/.*(tour|safari|excursion|trip)"),
    ("Dubai", "https://www.platinum-heritage.com/", r"platinum-heritage\.com/.*(tour|safari|experience)"),
]
TOUR = re.compile(r"tour|safari|cruise|trip|excursion|dhow|desert|kayak|boat|hike|balloon", re.I)
BLOCK = re.compile(r"access denied|captcha|are you a robot|verify you are human|request blocked|attention required", re.I)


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
        hits = {}
        for t, href in links:
            h = (href or "").split("#")[0].split("?")[0]
            if re.search(pat, h) and h not in hits:
                hits[h] = t
        tours = [h for h, t in hits.items() if TOUR.search(h + " " + (t or ""))]
        txt = re.sub(r"\s+", " ", p.get("full_text") or "")
        flag = " BLOKADA?" if BLOCK.search(txt[:3000]) else ""
        print(f"TP|{city}|{url}|{p.get('status')}{flag}|{len(txt)}|{len(links)}|{len(hits)}|{len(tours)}|{txt[:80]}|{'; '.join(tours[:4])[:300]}")
        time.sleep(8)


with R.Browser() as br:
    pages(br)
