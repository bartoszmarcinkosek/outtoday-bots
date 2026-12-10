"""Test list sprzedawców biletów (Bartosz 9.12.2026: „więcej sprzedawców biletów”). Tylko odczyt, bez AI, robots.txt szanowane.
Dla każdej listy: ile linków do pojedynczych wydarzeń widzi bot i 3 przykłady. Linie TL|miasto|url|liczba|przykłady."""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
from coverage import collect  # noqa: E402

LISTS = [
    ("Ras Al Khaimah", "https://rak.platinumlist.net/", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
    ("Ras Al Khaimah", "https://dubai.platinumlist.net/ras-al-khaimah", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
    ("Ajman", "https://dubai.platinumlist.net/ajman", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
    ("Fujairah", "https://dubai.platinumlist.net/fujairah", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
    ("Dubai", "https://feverup.com/en/dubai", r"feverup\.com/m/\d+"),
    ("Abu Dhabi", "https://feverup.com/en/abu-dhabi", r"feverup\.com/m/\d+"),
    ("Dubai", "https://www.virginmegastore.ae/en/tickets", r"virginmegastore\.ae/.*(ticket|event)[^/]*/[a-z0-9-]+"),
    ("Dubai", "https://www.eventbrite.com/d/united-arab-emirates--dubai/events/", r"eventbrite\.[a-z.]+/e/[a-z0-9-]+-\d+"),
    ("Abu Dhabi", "https://www.eventbrite.com/d/united-arab-emirates--abu-dhabi/events/", r"eventbrite\.[a-z.]+/e/[a-z0-9-]+-\d+"),
    ("Sharjah", "https://www.eventbrite.com/d/united-arab-emirates--sharjah/events/", r"eventbrite\.[a-z.]+/e/[a-z0-9-]+-\d+"),
    ("Ras Al Khaimah", "https://www.eventbrite.com/d/united-arab-emirates--ras-al-khaimah/events/", r"eventbrite\.[a-z.]+/e/[a-z0-9-]+-\d+"),
    ("Dubai", "https://www.tixbox.com/", r"tixbox\.com/.*event[^/]*/[a-z0-9-]+"),
    ("Dubai", "https://www.dubaiopera.com/whats-on", r"dubaiopera\.com/(?:en/)?(?:whats-on|event)/[a-z0-9-]+"),
]
with R.Browser() as br:
    for city, url, pat in LISTS:
        got = collect(br, url, pat)
        ex = "; ".join(list(got.values())[:3])
        print(f"TL|{city}|{url}|{len(got)}|{ex[:200]}")
        time.sleep(8)
