"""Dubai Opera: mapa strony /sitemap/events vs baza (nocna praca 10.12.2026). Tylko odczyt, bez AI, robots.txt szanowane.
Linie: DO|MAP|liczba adresów   DO|HAVE|url|tytuł w bazie|data|status   DO|MISS|url|tytuł ze strony|daty ze strony (JSON-LD)|przyszłe?
Na końcu DO|SUM. Brakujące nadchodzące zapisuje do /tmp/opera_missing.txt w formacie coverage_missing (`event | Dubai | nazwa | url`)."""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

MAP = "https://www.dubaiopera.com/sitemap/events"
LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.I)


def norm(u: str) -> str:
    return (u or "").split("?")[0].split("#")[0].rstrip("/").lower().replace("http://", "https://")


db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = R.today_uae().isoformat()
evs = db.get("events", {"select": "id,title,start_date,end_date,status,official_url,url,source_url,venue",
                        "or": "(official_url.ilike.*dubaiopera*,url.ilike.*dubaiopera*,source_url.ilike.*dubaiopera*,venue.ilike.*dubai opera*)",
                        "limit": "3000"})
by_url = {}
for e in evs:
    for k in ("official_url", "url", "source_url"):
        if e.get(k) and "dubaiopera" in e[k]:
            by_url.setdefault(norm(e[k]), e)
upcoming_db = [e for e in evs if (e.get("end_date") or e["start_date"]) >= today and e["status"] == "approved"]
print(f"DO|DB|wydarzeń z Dubai Opera w bazie {len(evs)}|nadchodzące zatwierdzone {len(upcoming_db)}")
missing = []
with R.Browser() as br:
    ok, why = R.robots_allows(MAP)
    if not ok:
        print(f"DO|ROBOTS|{why}")
        sys.exit(0)
    st, body = br.fetch_raw(MAP)
    locs = [u for u in LOC.findall(body or "") if "dubaiopera.com" in u]
    print(f"DO|MAP|status {st}|{len(locs)} adresów")
    for u in locs:
        e = by_url.get(norm(u))
        if e:
            print(f"DO|HAVE|{u}|{e['title'][:60]}|{e['start_date']}|{e['status']}")
            continue
        ok, why = R.robots_allows(u)
        if not ok:
            print(f"DO|SKIP|{u}|{why}")
            continue
        try:
            p = br.fetch(u)
        except Exception as ex:  # noqa: BLE001
            print(f"DO|ERR|{u}|{type(ex).__name__}")
            continue
        txt = re.sub(r"\s+", " ", p.get("text") or "")
        st = p.get("structured") or []
        pst = p.get("status")
        dates = "; ".join(f"{x.get('name', '')[:40]}: {x.get('start')}–{x.get('end')}" for x in st[:3])
        ends = [str(x.get("end") or x.get("start") or "")[:10] for x in st]
        future = any(d >= today for d in ends if d) if ends else None
        title = (st[0]["name"][:80] if st else u.rstrip("/").split("/")[-1].replace("-", " ").title())
        # tytuł w bazie podobny (inny link) – raczej już jest
        sim = [e for e in evs if R.titles_match(e["title"], title)]
        tag = "SIMILAR" if sim else "MISS"
        print(f"DO|{tag}|{u}|{pst}|{title}|{dates or '-'}|przyszłe={future}|{(sim[0]['title'][:50] + ' ' + sim[0]['start_date']) if sim else ''}|{txt[:160]}")
        if tag == "MISS" and future is not False:
            missing.append(f"event | Dubai | {title} | {u}")
        time.sleep(2)
open("/tmp/opera_missing.txt", "w", encoding="utf-8").write("\n".join(missing) + "\n")
print(f"DO|SUM|adresów {len(locs)}|w bazie {sum(1 for u in locs if norm(u) in by_url)}|brakujące (przyszłe lub bez daty) {len(missing)}")
for m in missing:
    print("DO|TODO|" + m)
