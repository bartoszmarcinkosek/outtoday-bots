"""Pomiar pokrycia (decyzja Bartosza 30.11.2026: „robić 1 i 2”). Bez AI, koszt zero.

Porównuje bazę z listami wzorcowymi:
  1. MIEJSCA – pełne listy atrakcji urzędów turystyki (Visit Sharjah, Visit Ras Al Khaimah, Visit Ajman, Visit Abu Dhabi).
  2. WYDARZENIA – listy wydarzeń Platinumlist (Dubaj, Abu Zabi, Szardża, RAK) na najbliższe tygodnie.
Wynik:
  audit/coverage.txt               – procent pokrycia wg rodzaju i emiratu (historia: jedna sekcja na przebieg, najnowsza na górze)
  audit/coverage_missing.txt       – lista braków `rodzaj | miasto | nazwa | url` (nadpisywana) – do sprawdzenia i dodania
Linie w logu: CV|rodzaj|miasto|wzorzec|mamy|%   CM|rodzaj|miasto|nazwa|url
Uruchomienie: python bot/coverage.py [--only places|events]
Zasada: lista braków to TYLKO podpowiedź – miejsce/wydarzenie dodajemy dopiero po sprawdzeniu na oficjalnej stronie
(strona urzędu turystyki jest oficjalnym źródłem dla miejsc)."""
from __future__ import annotations
import argparse, collections, datetime as dt, difflib, os, re, sys
from urllib.parse import urlparse
import time
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")

# Listy atrakcji: (miasto, strona listy, wzorzec adresu pozycji). Strony list zbierają linki do pozycji.
BOARDS = [
    ("Sharjah", "https://www.visitsharjah.com/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Sharjah", "https://www.visitsharjah.com/activities/heritage/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Sharjah", "https://www.visitsharjah.com/activities/beaches/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Sharjah", "https://www.visitsharjah.com/activities/family/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Sharjah", "https://www.visitsharjah.com/activities/culture/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Sharjah", "https://www.visitsharjah.com/activities/nature-and-wildlife/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Sharjah", "https://www.visitsharjah.com/activities/adventure/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Sharjah", "https://www.visitsharjah.com/activities/hiking-trails/", r"visitsharjah\.com/activities/[a-z-]+/[a-z0-9-]+/?$"),
    ("Ras Al Khaimah", "https://visitrasalkhaimah.com/discover/attractions/", r"visitrasalkhaimah\.com/discover/(attractions|activities)/[a-z0-9-]+/?$"),
    ("Ras Al Khaimah", "https://visitrasalkhaimah.com/discover/activities/", r"visitrasalkhaimah\.com/discover/(attractions|activities)/[a-z0-9-]+/?$"),
    ("Ajman", "https://visit-ajman.ae/en/destinations/", r"visit-ajman\.ae/en/destinations/[a-z0-9-]+/[a-z0-9-]+/?$"),
    ("Abu Dhabi", "https://visitabudhabi.ae/en/things-to-do", r"visitabudhabi\.ae/en/(things-to-do|what-to-see)/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+/?$"),
    # Dubaj: visitdubai.com blokuje roboty – oficjalna lista zabytków Dubai Municipality
    ("Dubai", "https://www.dm.gov.ae/discover-dubai-heritage-places/", r"dm\.gov\.ae/(discover-dubai-heritage-places/)?historic_item/[a-z0-9-]+/?$"),
    ("Al Ain", "https://visitabudhabi.ae/en/where-to-go/regions/al-ain", r"visitabudhabi\.ae/en/(things-to-do|what-to-see)/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+/?$"),
    ("Abu Dhabi", "https://visitabudhabi.ae/en/where-to-go/regions/al-dhafra", r"visitabudhabi\.ae/en/(things-to-do|what-to-see)/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+/?$"),
]
EXPAND = {"https://visitabudhabi.ae/en/things-to-do": r"visitabudhabi\.ae/en/things-to-do/[a-z0-9-]+/[a-z0-9-]+/?$"}
# Pozycje, które nie są miejscami w apce (hotele, restauracje, spa, malle, kina, golf, sklepy) – zasady właściciela.
NOT_PLACE = re.compile(r"hotel|resort|restaurant|cafe|spa\b|-spa|spa-|mall|cinema|vox|novo|golf|shopping|souq-saqr|textile|"
                       r"gold-souq|centre-mall|city-centre|accommodation|apartment|camp-?\d|bear-grylls|dana-mall|gym|"
                       r"club(?!-house)|clinic|hospital|office|council|airport|marina-1$|events?$|tours?$|itinerar", re.I)

PL_LISTS = [("Dubai", "https://dubai.platinumlist.net/event/list?page={}"),
            ("Abu Dhabi", "https://abu-dhabi.platinumlist.net/event/list?page={}"),
            ("Sharjah", "https://sharjah.platinumlist.net/event/list?page={}")]
# 8.12: ras-al-khaimah.platinumlist.net przekierowuje na america.platinumlist.net (0 wydarzeń) – usunięte.
# 8.12 (Bartosz „tak”): inni sprzedawcy biletów – tylko podpowiedź, karta powstaje ze strony wydarzenia u sprzedawcy
# (city = domyślne; board_events bierze miasto ze strony). Listy bez stronicowania – czytamy stronę główną/listę.
TICKET_LISTS = [("Dubai", "https://events.q-tickets.com/uae/events", r"q-tickets\.com/uae/eventdetails/\d+/[a-z0-9-]+/?$"),
                # 9.12.2026 (Bartosz: „więcej sprzedawców biletów”): Fever (Dubaj, Abu Zabi) i Platinumlist RAK – test diag_ticketlists: 124 / 81 / 7 linków
                ("Dubai", "https://feverup.com/en/dubai", r"feverup\.com/m/\d+/?$"),
                ("Abu Dhabi", "https://feverup.com/en/abu-dhabi", r"feverup\.com/m/\d+/?$"),
                ("Ras Al Khaimah", "https://rak.platinumlist.net/", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
                # 10.12.2026 (nocna praca): Platinumlist Ajman odpowiada botowi (diag_tl_bms: status 200, 5 linków do wydarzeń); BookMyShow nadal bez robots.txt – pomijamy
                ("Ajman", "https://ajman.platinumlist.net/", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
                # 10.12.2026 (kontrola czwartkowa): Platinumlist Al Ain i Fujairah odpowiadają botowi (diag_ticketlists2: status 200, 10 i 4 linki do wydarzeń)
                ("Al Ain", "https://al-ain.platinumlist.net/", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
                ("Fujairah", "https://fujairah.platinumlist.net/", r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$"),
                # 11.12.2026 (Bartosz: „tak, 1 i 2”): Eventbrite – lista przez przeglądarkę daje 65 / 34 / 11 linków (test diag_ticketlists)
                ("Dubai", "https://www.eventbrite.com/d/united-arab-emirates--dubai/events/", r"eventbrite\.[a-z.]+/e/[a-z0-9-]+-\d+/?$"),
                ("Abu Dhabi", "https://www.eventbrite.com/d/united-arab-emirates--abu-dhabi/events/", r"eventbrite\.[a-z.]+/e/[a-z0-9-]+-\d+/?$"),
                ("Sharjah", "https://www.eventbrite.com/d/united-arab-emirates--sharjah/events/", r"eventbrite\.[a-z.]+/e/[a-z0-9-]+-\d+/?$")]
# 8.12: District i Ticketmaster nie pokazują listy botowi (strona w JavaScript, 0 linków) – usunięte; ich wydarzenia łapie bot z prasy.
# 10.12.2026: mapy strony z adresami wydarzeń (lista na stronie w JavaScript): (miasto, mapa, wzorzec adresu wydarzenia)
SITEMAP_LISTS = [("Dubai", "https://www.dubaiopera.com/sitemap/events", r"dubaiopera\.com/en/events/[a-z0-9-]+/[a-z0-9-]+/?$")]
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def page_dates(txt: str) -> list[str]:
    """Daty z tekstu strony („10 Dec 2026”, „Dec 10, 2026”) jako RRRR-MM-DD."""
    out = []
    for d, m, y in re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+(20\d\d)", txt, re.I):
        out.append(f"{y}-{MONTHS[m.lower()]:02d}-{int(d):02d}")
    for m, d, y in re.findall(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)", txt, re.I):
        out.append(f"{y}-{MONTHS[m.lower()]:02d}-{int(d):02d}")
    return out


PL_ITEM = re.compile(r"platinumlist\.net/(?:[a-z]{2,3}/)?event-tickets/(?:\d+/)?[a-z0-9-]+/?$", re.I)
# Na listach Platinumlist są też stałe atrakcje i bilety wstępu – to nie wydarzenia (porównujemy je osobno z miejscami).
PL_NOT_EVENT = re.compile(r"combo|\+ ?free|playground|dolphinarium|garden|green planet|view at the palm|aya |house of hype|oktopus|admission|entry|day pass|attraction|museum|aquarium|waterpark|water park|theme park|"
                          r"burj khalifa|frame|safari|tour\b|cruise|desert|yacht|skydive|zipline|gift card|membership|pass\b|"
                          r"menu|buffet|brunch|lunch|breakfast|high tea|omakase|daycation|apres-sun|season card|congress|minigolf|horse riding|sound healing|dining", re.I)

# Eventbrite: dużo targów edukacyjnych, webinarów i spotkań biznesowych – to nie wydarzenia dla OutToday.
EB_NOT_EVENT = re.compile(r"education|university|info ?day|admission|webinar|online|seminar|summit|conference|expo\b|exhibition stand|career|job|recruit|"
                          r"networking|business|investor|investment|property|real estate|visa|immigration|certification|training|course|"
                          r"forex|crypto|trading|mlm|leadership|entrepreneur|startup|b2b|sales|marketing|hiring", re.I)

STOP = {"the", "and", "at", "of", "in", "a", "al", "el", "uae", "dubai", "abu", "dhabi", "sharjah", "ajman", "ras", "khaimah",
        "fujairah", "umm", "quwain", "ain", "by", "with", "for", "to", "on", "live", "presents", "tickets", "2026", "2027"}


def toks(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", R.norm(s)) if w not in STOP and len(w) > 1}


def similar(a: str, b: str) -> bool:
    ta, tb = toks(a), toks(b)
    if not ta or not tb:
        return False
    inter = len(ta & tb)
    if inter and (inter >= min(len(ta), len(tb)) * 0.8):
        return True
    return difflib.SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio() >= 0.85


def name_from(text: str, url: str) -> str:
    t = re.sub(r"\s+", " ", (text or "")).strip()
    t = t.split("\n")[0][:80]
    if len(t) < 3 or re.search(r"read more|discover|explore|learn more|view|more$", t, re.I):
        t = urlparse(url).path.rstrip("/").split("/")[-1].replace("-", " ").title()
    return t


def collect(br, url: str, pat: str) -> dict[str, str]:
    out = {}
    ok, why = R.robots_allows(url)
    if not ok:
        print(f"CX|{url}|{why}")
        return out
    try:
        p = br.fetch(url)
    except Exception as e:  # noqa: BLE001
        print(f"CX|{url}|{type(e).__name__}")
        return out
    if "queue." in (p.get("final_url") or ""):
        print(f"CX|{url}|kolejka ochronna sprzedawcy – pomijam (bez obchodzenia)")
        return out
    for text, href in p.get("links") or []:
        href = (href or "").split("#")[0].split("?")[0]
        if re.search(pat, href) and href not in out:
            out[href] = name_from(text, href)
        elif re.search(pat, href) and len(name_from(text, href)) > len(out[href]):
            out[href] = name_from(text, href)
    return out


# 30.11.2026: Visit Dubai blokuje roboty, a lista zabytków DM ma tylko kilka pozycji – stała lista najważniejszych
# atrakcji Dubaju (sprawdzona ręcznie 30.11: wszystkie były w bazie, Museum of Illusions czasowo zamknięte).
# Brak z tej listy trafia do coverage_missing bez adresu (bot board_places go pomija – dodaje się ręcznie).
DUBAI_REF = ["Burj Khalifa", "Dubai Aquarium", "Dubai Frame", "Museum of the Future", "Global Village",
    "Dubai Miracle Garden", "Dubai Garden Glow", "IMG Worlds of Adventure", "Ski Dubai", "Aquaventure",
    "Lost World Aquarium", "Wild Wadi", "LEGOLAND Dubai", "MOTIONGATE Dubai", "Real Madrid World", "The Green Planet",
    "Al Fahidi Historical Neighbourhood", "Etihad Museum", "Gold Souk", "Spice Souk", "Al Seef", "Kite Beach",
    "The Beach at JBR", "La Mer", "Ain Dubai", "The View at The Palm", "Dubai Opera", "The Dubai Fountain",
    "Hatta Kayak", "Al Qudra Lakes", "Dubai Butterfly Garden", "Zabeel Park", "Creek Park", "Mushrif Park",
    "Safa Park", "Quranic Park", "Dubai Dolphinarium", "OliOli", "KidZania Dubai", "Infinity des Lumières",
    "Al Shindagha Museum", "Coffee Museum", "Skydive Dubai", "Sky Views Dubai", "AURA Skypool", "Deep Dive Dubai",
    "Dubai Autodrome", "Al Mamzar Beach Park", "Sunset Beach", "Expo City Dubai", "Terra", "Jumeirah Mosque",
    "Ras Al Khor Wildlife Sanctuary", "Love Lake", "Dubai Safari Park", "Madame Tussauds Dubai", "XLine Dubai Marina",
    "ARTE Museum Dubai", "Dubai Crocodile Park", "Aventura Parks", "Dubai Desert Conservation Reserve"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["places", "events"])
    a = ap.parse_args()
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    today = R.today_uae()
    lines, missing = [], []
    with R.Browser() as br:
        if a.only != "events":
            places = db.get("places", {"select": "name,city,status,official_url", "limit": "9000"})
            urls_known = {(p.get("official_url") or "").rstrip("/").lower() for p in places}
            ref = {}
            pages = []
            for city, url, pat in BOARDS:
                pages.append((city, url, pat))
                if url in EXPAND:  # podstrony kategorii (np. museums-and-art, theme-parks)
                    for sub in list(collect(br, url, EXPAND[url]))[:40]:
                        pages.append((city, sub, pat))
            for city, url, pat in pages:
                for href, nm in collect(br, url, pat).items():
                    if NOT_PLACE.search(href) or NOT_PLACE.search(nm):
                        continue
                    ref.setdefault(href, (city, nm))
            for nm in DUBAI_REF:
                ref.setdefault("ref:dubai:" + nm.lower().replace(" ", "-"), ("Dubai", nm))
            per = collections.defaultdict(lambda: [0, 0])
            for href, (city, nm) in sorted(ref.items()):
                same = [p for p in places if p.get("city") == city or (city == "Abu Dhabi" and p.get("city") in ("Abu Dhabi", "Al Ain"))]
                have = href.rstrip("/").lower() in urls_known or any(similar(nm, p["name"]) for p in same)
                per[city][0] += 1
                per[city][1] += have
                if not have:
                    missing.append(("place", city, nm, href))
            for city, (n, h) in sorted(per.items()):
                lines.append(f"places | {city} | wzorzec {n} | mamy {h} | {round(100 * h / n) if n else 0}%")
        if a.only != "places":
            since = (today - dt.timedelta(days=1)).isoformat()
            evs = db.get("events", {"select": "title,city,status,official_url,start_date,end_date",
                                    "or": f"(end_date.gte.{since},and(end_date.is.null,start_date.gte.{since}))", "limit": "20000"})
            known = {(e.get("official_url") or "").split("?")[0].rstrip("/").lower() for e in evs}
            per = collections.defaultdict(lambda: [0, 0])
            for i, (city, tpl) in enumerate(PL_LISTS):
                if i:
                    time.sleep(90)  # przerwa między miastami (kolejka ochronna Platinumlist)
                ref = {}
                for page in range(1, 26):  # 8.12: do końca listy (Dubaj ok. 6–9 stron); strona za końcem wraca do 1. – stop, gdy nic nowego
                    got = collect(br, tpl.format(page), PL_ITEM.pattern)
                    if not got or not (set(got) - set(ref)):
                        break
                    time.sleep(15)  # wolno: przy szybkich zapytaniach Platinumlist włącza kolejkę ochronną (queue.platinumlist.net) – nie obchodzimy jej
                    ref.update({k: v for k, v in got.items() if k not in ref})
                for href, nm in ref.items():
                    if PL_NOT_EVENT.search(nm):  # 30.11: nie po adresie – każdy adres ma „event-tickets”
                        continue
                    same = [e for e in evs if e.get("city") == city]
                    have = href.rstrip("/").lower() in known or any(similar(nm, e["title"]) for e in same)
                    per[city][0] += 1
                    per[city][1] += have
                    if not have:
                        missing.append(("event", city, nm, href))
            for city, url, pat in TICKET_LISTS:
                if "eventbrite" in url:
                    # 11.12.2026: w osobnym teście (diag_eb) Eventbrite daje 63/33/11 linków, a w tym przebiegu po wielu innych stronach
                    # dawał 0 – osobna, świeża przeglądarka i jedna ponowna próba po 20 s.
                    got = {}
                    for attempt in (1, 2):
                        with R.Browser() as br2:
                            got = collect(br2, url, pat)
                        print(f"CX|{url}|eventbrite próba {attempt}: linków {len(got)}")
                        if got:
                            break
                        time.sleep(20)
                else:
                    got = collect(br, url, pat)
                n = h = 0
                for href, nm in got.items():
                    if PL_NOT_EVENT.search(nm) or ("eventbrite" in href and EB_NOT_EVENT.search(nm)):
                        continue
                    have = href.split("?")[0].rstrip("/").lower() in known or any(similar(nm, e["title"]) for e in evs)
                    n += 1
                    h += have
                    if not have:
                        missing.append(("event", city, nm, href))
                lines.append(f"events ({urlparse(url).netloc}) | {url} | wzorzec {n} | mamy {h} | {round(100 * h / n) if n else 0}%")
            # 10.12.2026 (nocna praca): Dubai Opera – lista na stronie jest w JavaScript, ale mapa strony /sitemap/events ma adresy
            # wydarzeń (52, w tym minione). Bez AI: otwieramy tylko brakujące strony i bierzemy je, gdy tekst ma datę od dziś wzwyż
            # (inaczej board_events płaciłby co przebieg za minione spektakle).
            for city, sm, pat in SITEMAP_LISTS:
                n = h = 0
                ok, why = R.robots_allows(sm)
                if not ok:
                    print(f"CX|{sm}|{why}")
                    continue
                st, body = br.fetch_raw(sm)
                locs = [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body or "", re.I) if re.search(pat, u)]
                allk = {(e.get(k) or "").split("?")[0].rstrip("/").lower() for e in evs for k in ("official_url", "url", "source_url")}
                for u in locs:
                    n += 1
                    if u.rstrip("/").lower() in allk:
                        h += 1
                        continue
                    nm = name_from("", u)
                    if any(similar(nm, e["title"]) for e in evs):
                        h += 1
                        continue
                    try:
                        pg = br.fetch(u)
                    except Exception:  # noqa: BLE001
                        continue
                    dates = [x for x in page_dates(pg.get("text") or "") + [str(z.get("start") or "")[:10] for z in (pg.get("structured") or [])] if x]
                    if dates and max(dates) >= today.isoformat():
                        missing.append(("event", city, nm, u))
                    else:
                        print(f"CS|{u}|bez przyszłej daty na stronie ({max(dates) if dates else 'brak daty'}) – pomijam")
                    time.sleep(2)
                lines.append(f"events (mapa strony {urlparse(sm).netloc}) | {sm} | wzorzec {n} | mamy {h} | {round(100 * h / n) if n else 0}%")
            for city, (n, h) in sorted(per.items()):
                lines.append(f"events (Platinumlist) | {city} | wzorzec {n} | mamy {h} | {round(100 * h / n) if n else 0}%")
    for l in lines:
        print("CV|" + l)
    for m in missing:
        print("CM|" + "|".join(m))
    stamp = today.isoformat()
    cov = os.path.join(ROOT, "audit", "coverage.txt")
    old = open(cov, encoding="utf-8").read() if os.path.exists(cov) else ""
    head = "# Pokrycie bazy vs listy wzorcowe (bot/coverage.py) – najnowszy przebieg na górze\n"
    old = old.replace(head, "")
    open(cov, "w", encoding="utf-8").write(head + f"\n## {stamp}\n" + "\n".join(lines) + "\n" + old)
    with open(os.path.join(ROOT, "audit", "coverage_missing.txt"), "w", encoding="utf-8") as f:
        f.write(f"# {stamp} – braki względem list wzorcowych (tylko podpowiedź: sprawdzić u źródła przed dodaniem)\n")
        f.write("# rodzaj | miasto | nazwa | url\n")
        for m in missing:
            f.write(" | ".join(m) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
