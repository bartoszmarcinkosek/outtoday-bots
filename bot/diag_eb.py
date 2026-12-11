"""Test Eventbrite w coverage (11.12.2026): ile linków zbiera collect() z wzorcem z coverage.py i ile przechodzi filtry."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
import coverage as C  # noqa: E402
with R.Browser() as br:
    for city, url, pat in [t for t in C.TICKET_LISTS if "eventbrite" in t[1]]:
        p = br.fetch(url)
        links = p.get("links") or []
        print(f"EB|{city}|links {len(links)}|final {p.get('final_url')}|status {p.get('status')}|text {len(p.get('text') or '')}")
        got = C.collect(br, url, pat)
        ok = [n for h, n in got.items() if not (C.PL_NOT_EVENT.search(n) or C.EB_NOT_EVENT.search(n))]
        print(f"EB|{city}|matched {len(got)}|after filters {len(ok)}|{'; '.join(list(got.values())[:5])[:300]}")
        print(f"EB|{city}|sample hrefs {[h for t, h in links if 'eventbrite' in (h or '') and '/e/' in (h or '')][:3]}")
