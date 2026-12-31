"""OutToday: darmowa kontrola, dokąd prowadzą linki (bez AI). Tylko odczyt.
Dla każdej zatwierdzonej pozycji pobiera official_url i sprawdza: błąd HTTP, przekierowanie na stronę główną,
brak słów z tytułu/miejsca w treści strony. Linie: LK|kod|tabela|id|miasto|tytuł|url|szczegół."""
from __future__ import annotations
import collections, concurrent.futures as cf, os, re, sys
from urllib.parse import urlparse
import requests
sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
T = R.today_uae().isoformat()
SKIP = ("instagram.com", "facebook.com", "tiktok.com", "wa.me", "whatsapp", "linkedin.com", "x.com", "twitter.com")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
STOP = set("the a an at in of and with for to by on from live show night day special edition dubai abu dhabi sharjah ajman uae al ras khaimah "
           "fujairah hotel resort restaurant bar lounge club beach offer deal brunch happy hour ladies breakfast lunch dinner pass pool 2026 2027".split())
items = []
for r in db.get("events", {"select": "id,title,venue,city,official_url,start_date", "status": "eq.approved", "or": f"(end_date.gte.{T},start_date.gte.{T})", "limit": "5000"}):
    items.append(("events", r, r["title"], r.get("venue") or ""))
for r in db.get("deals", {"select": "id,title,venue,city,official_url", "status": "eq.approved", "limit": "5000"}):
    items.append(("deals", r, r.get("title") or "", r.get("venue") or ""))
for r in db.get("places", {"select": "id,name,city,official_url", "status": "eq.approved", "limit": "5000"}):
    items.append(("places", r, r["name"], ""))
items = [i for i in items if (i[1].get("official_url") or "").startswith("http")]
if os.environ.get("LK_DAYS"):   # 31.12.2026: szybka kontrola w dniu imprezy – tylko wydarzenia startujące dziś .. dziś+N (diag_linkcheck_today)
    import datetime as _dt
    _to = (R.today_uae() + _dt.timedelta(days=int(os.environ["LK_DAYS"]))).isoformat()
    items = [i for i in items if i[0] == "events" and T <= (i[1].get("start_date") or "") <= _to]
urls = sorted({i[1]["official_url"] for i in items if not any(s in urlparse(i[1]["official_url"]).netloc for s in SKIP)})
print(f"LA|items with link {len(items)} | unique urls to fetch {len(urls)}")


def fetch(u):
    try:
        r = requests.get(u, headers=UA, timeout=25, allow_redirects=True)
        return u, r.status_code, r.url, re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", r.text[:600000], flags=re.S | re.I)
    except requests.RequestException as e:
        # 26.11.2026: domena, która nie istnieje (DNS NXDOMAIN), to martwy link, nie blokada robotów
        if re.search(r"NameResolution|getaddrinfo|Name or service not known|nodename nor servname|No address associated", str(e)):
            return u, -404, u, "domain does not exist"
        return u, 0, u, type(e).__name__


with cf.ThreadPoolExecutor(8) as ex:
    pages = {u: (st, fin, txt) for u, st, fin, txt in ex.map(fetch, urls)}
words = lambda s: [w for w in re.findall(r"[a-z0-9]{3,}", R.norm(s)) if w not in STOP]
try:
    LINK_OK = {l.split()[0] for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "link_ok.txt"), encoding="utf-8")
               if l.strip() and not l.startswith("#")}
except OSError:
    LINK_OK = set()


def arabic(txt):
    """Strona głównie po arabsku: ponad 40% liter to arabskie."""
    t = re.sub(r"<[^>]+>", " ", txt or "")
    ar = len(re.findall(r"[\u0600-\u06FF]", t))
    lat = len(re.findall(r"[A-Za-z]", t))
    return ar > 200 and ar > 0.4 * (ar + lat)


# 15.12.2026 (przegląd przed premierą): Chicago i koncert QE2 wisiały w apce jako pewne, choć Platinumlist miał „Event cancelled”;
# Paul Chowdhry i Elissa – „Sold out”. Napis stoi tuż pod „Share event” (nie w regulaminie na dole strony).
SOLD = re.compile(r"Share event.{0,160}?\b(Event cancell?ed|Postponed|Event ended|Sold out)\b", re.I)


def judge(table, title, venue, u, st, fin, txt):
    code = detail = ""
    p0, p1 = urlparse(u), urlparse(fin)
    if st == -404:
        code, detail = "NOT_FOUND", "domain does not exist"
    elif st == 0:
        code, detail = "NO_RESPONSE", txt
    elif st in (404, 410):
        code, detail = "NOT_FOUND", st
    elif st >= 400:
        code, detail = "BLOCKED_OR_ERROR", st      # często blokada robotów – tylko informacyjnie
    elif p1.netloc.startswith("queue."):
        code, detail = "BLOCKED_OR_ERROR", "waiting room"   # kolejka biletowni (Platinumlist) – strona istnieje
    elif len(p0.path.strip("/")) > 3 and len(p1.path.strip("/")) <= 3 and p0.netloc.split(".")[-2:] == p1.netloc.split(".")[-2:]:
        code, detail = "REDIRECT_HOME", fin
    elif "platinumlist" in p1.netloc and (bad := SOLD.search(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", txt)))):
        w0 = bad.group(1).lower()
        code, detail = ("CANCELLED" if "cancel" in w0 else "POSTPONED" if "postp" in w0 else "ENDED" if "ended" in w0 else "SOLD_OUT"), bad.group(1)
    elif re.search(r"\b(this )?offer is no longer (valid|available)\b", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", txt))[:20000], re.I):
        code, detail = "ENDED", "offer no longer valid"   # 1.01.2027: „Unlimited Pizza and Beer” w ikandy (Shangri-La) wisiało, choć strona hotelu: „This offer is no longer valid”
    elif "meetup.com" in p1.netloc and re.search(r"This event (was|has been) cancell?ed", re.sub(r"<[^>]+>", " ", txt)[:20000], re.I):
        code, detail = "CANCELLED", "Meetup: event canceled"   # 31.12.2026: odwołany badminton wisiał w apce
    elif "discovershurooq.ae" in p1.netloc and "/p/" in p1.path and re.search(r"\bsold[ -]?out\b", re.sub(r"<[^>]+>", " ", txt), re.I):
        code, detail = "SOLD_OUT", "Discover Shurooq: sold out"   # 31.12.2026: sylwester na Al Noor Island
    elif "feverup.com" in p1.netloc and "/m/" in p1.path and re.search(r"no tickets (are )?(currently )?available at the moment", re.sub(r"<[^>]+>", " ", txt), re.I):
        code, detail = "SOLD_OUT", "Fever: no tickets available"   # 16.12.2026: Candlelight Christmas Classics wisiał w apce bez biletów
    else:
        body = R.norm(re.sub(r"<[^>]+>", " ", txt))
        tw, vw = words(title), words(venue.split(",")[0])
        th = sum(w in body for w in tw)
        vh = sum(w in body for w in vw)
        if len(body) < 400:
            code, detail = "EMPTY_PAGE", len(body)  # strona ładowana skryptem – nie da się ocenić
        elif tw and th == 0 and (not vw or vh == 0):
            code, detail = "NO_MATCH", f"title words {tw[:5]} venue words {vw[:4]} not on page"
        elif table == "events" and len(tw) >= 2 and th / len(tw) < 0.34 and len(p1.path.strip("/")) <= 3:
            code, detail = "HOME_NOT_EVENT", f"{th}/{len(tw)} title words; link is a home page"
    return code, detail


# 10.12.2026 (Bartosz: „co zrobić, żeby te błędy się nie pojawiały?”): zwykłe pobieranie często dostaje blokadę robotów (403),
# kolejkę biletowni albo pustą stronę ładowaną skryptem. Takie linki sprawdzamy drugi raz prawdziwą przeglądarką.
# Gdy w przeglądarce strona działa – to nie jest błąd. Gdy dalej blokada – linia LB| (tylko informacja, człowiek widzi stronę normalnie).
# W raporcie LK| zostają tylko prawdziwe problemy: brak strony, przekierowanie na główną, strona bez tego wydarzenia.
DOUBT = {"BLOCKED_OR_ERROR", "NO_RESPONSE", "EMPTY_PAGE", "NO_MATCH", "HOME_NOT_EVENT"}
first = {}
for table, r, title, venue in items:
    u = r["official_url"]
    if u in pages:
        first[(table, r["id"])] = judge(table, title, venue, u, *pages[u])
recheck = sorted({r["official_url"] for table, r, *_ in items if first.get((table, r["id"]), ("",))[0] in DOUBT})[:int(os.environ.get("LK_BROWSER_MAX") or 150)]
browser = {}
if recheck and os.environ.get("LK_BROWSER", "1") == "1":
    with R.Browser() as br:
        if br._browser:
            for u in recheck:
                ctx = br._browser.new_context(user_agent=UA["User-Agent"], locale="en-US")
                try:
                    pg = ctx.new_page()
                    resp = pg.goto(u, wait_until="domcontentloaded", timeout=20_000)
                    try:
                        pg.wait_for_load_state("networkidle", timeout=6_000)
                    except Exception:
                        pass
                    browser[u] = (resp.status if resp else 0, pg.url, pg.inner_text("body")[:300000])
                except Exception as e:
                    browser[u] = (0, u, type(e).__name__)
                finally:
                    ctx.close()
print(f"LA|browser recheck {len(browser)} of {len(recheck)} doubtful urls")
cnt = collections.Counter()
for table, r, title, venue in items:
    u = r["official_url"]
    if (table, r["id"]) not in first:
        continue
    code, detail = first[(table, r["id"])]
    if code in DOUBT and u in browser:
        st2, fin2, txt2 = browser[u]
        code2, detail2 = judge(table, title, venue, u, st2, fin2, txt2)
        if not code2:
            continue  # w przeglądarce strona działa i ma to wydarzenie
        if code2 in ("BLOCKED_OR_ERROR", "NO_RESPONSE"):
            cnt["browser_blocked"] += 1
            print("LB|" + "|".join(str(x).replace("|", "/")[:160] for x in (code2, table, r["id"], r.get("city") or "", title[:70], u, detail2)))
            continue
        code, detail = code2, f"{detail2} (browser)"
    # 11.12.2026: NO_MATCH na stronie po arabsku (angielskie słowa tytułu nie mogą się zgadzać) albo para sprawdzona
    # ręcznie (audit/link_ok.txt, „id  # powód”) – to nie błąd. Strona 404 dalej jest zgłaszana.
    if code == "NO_MATCH" and (r["id"] in LINK_OK or arabic(pages.get(u, (0, "", ""))[2]) or arabic(browser.get(u, (0, "", ""))[2])):
        cnt["ok_reviewed"] += 1
        continue
    if code:
        cnt[code] += 1
        print("LK|" + "|".join(str(x).replace("|", "/")[:160] for x in (code, table, r["id"], r.get("city") or "", title[:70], u, detail)))
print("LA|" + " ".join(f"{k}={v}" for k, v in sorted(cnt.items())))
