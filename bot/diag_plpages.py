"""Tylko odczyt: ile linków daje każda strona list Platinumlist (diagnoza 8.12)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
from coverage import PL_LISTS, PL_ITEM
with R.Browser() as br:
    for city, tpl in PL_LISTS:
        for page in (1, 2, 5, 6, 10, 20):
            try:
                p = br.fetch(tpl.format(page))
                links = {(h or "").split("?")[0] for _, h in (p.get("links") or []) if PL_ITEM.search((h or "").split("?")[0])}
                cities = sorted({h.split("//")[1].split(".")[0] for h in links})
                print(f"PP|{city}|{page}|status {p.get('status')}|tekst {len(p.get('text') or '')}|linki {len(links)}|{cities}|{(p.get('final_url') or '')[:80]}")
            except Exception as e:
                print(f"PP|{city}|{page}|ERR {type(e).__name__} {str(e)[:100]}")
