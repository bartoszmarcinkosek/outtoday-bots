"""REGUŁA (26.11.2026, decyzja właściciela): KONTROLA JAKOŚCI PO KAŻDYM WYSZUKIWANIU.
Uruchamiana automatycznie:
  - po każdym pliku manual/*.json (workflow manual-add.yml): ręczne wyszukiwanie, WhatsApp, zrzuty itd.,
  - po każdym przebiegu botów, które dodają lub poprawiają wpisy (workflow qa-after-bots.yml, tryb SINCE):
    sprawdza wszystko, co powstało lub zmieniło się od startu tego przebiegu.
    Zatwierdzona pozycja z błędem (FAIL) wraca do 'pending' (QA_FIX=1) – znika z apki do mojego przeglądu.
Bez AI, bezpłatna.
Dla każdej pozycji z pliku (nowej i poprawianej) sprawdza:
  - duplikat: to samo wydarzenie / oferta / miejsce już zatwierdzone pod inną nazwą (ten sam dzień i miasto),
  - daty: początek w przeszłości, koniec przed początkiem, rok w tytule inny niż rok wydarzenia,
  - link: brak (wydarzenia), agregator zamiast organizatora, strona nie istnieje (404, martwa domena),
  - podstawy: miasto spoza listy, kategoria, oferta bez ceny i bez godziny.
Linie: QA|FAIL|... (do naprawy od razu), QA|WARN|... (do sprawdzenia), QA|OK|liczba. Przy FAIL run kończy się błędem,
żeby było go widać na liście runów."""
import datetime as dt, json, os, re, sys
from urllib.parse import urlparse
sys.path.insert(0, os.path.dirname(__file__))
import requests
import run as R

CITIES = {"Abu Dhabi", "Al Ain", "Dubai", "Sharjah", "Ajman", "Umm Al Quwain", "Ras Al Khaimah", "Fujairah"}
AGGR = re.compile(r"yalla|timeout(?!market)|whatson\.ae|cobone|groupon|allevents|bayut|propertyfinder|tripadvisor|wego|trip\.com|klook|headout|ticketfairy|kidzapp|comingsoon\.ae|running\.life", re.I)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = R.today_uae()
fails = warns = oks = 0


_CITY_EV = {}  # pamięć: zatwierdzone eventy per miasto (kontrola duplikatów pod innym tytułem)


def out(level, kind, ident, title, msg):
    global fails, warns
    fails += level == "FAIL"; warns += level == "WARN"
    print(f"QA|{level}|{kind}|{ident}|{(title or '')[:70]}|{msg}")


def link_state(u):
    try:
        r = requests.get(u, headers=UA, timeout=12, allow_redirects=True)
        return r.status_code
    except requests.RequestException as e:
        return -404 if re.search(r"NameResolution|getaddrinfo|Name or service not known", str(e)) else 0


def check_link(kind, ident, title, u, need):
    # link do artykułu-listy („Top 20 things to do…”) zamiast strony tej pozycji (Al Jazirah Aviation Club, zgłoszenie 27.11.2026)
    if u and re.search(r"/blog/[^?#]*(top-?\d+|things-to-do|best-|-guide|adventures|sightseeing)|top-\d+-things", u, re.I):
        out("FAIL", kind, ident, title, f"link do artykułu-listy, nie do strony tej pozycji: {u}")
    if SINCE and STATUS.get(ident) != "approved":
        if u and AGGR.search(urlparse(u).netloc):
            out("FAIL", kind, ident, title, f"link do agregatora: {u}")
        return  # oczekujące: link sprawdzam przy przeglądzie, tu tylko agregator
    if not u:
        if need:
            out("WARN", kind, ident, title, "brak linku do organizatora")
        return
    if AGGR.search(urlparse(u).netloc):
        out("FAIL", kind, ident, title, f"link do agregatora: {u}"); return
    st = link_state(u)
    if st in (404, 410):
        # 29.11.2026: strony blokujące roboty odpowiadają 404 na wszystko (Taj Exotica – oferta działała w przeglądarce, a bramka ją ukryła).
        # Jeśli STRONA GŁÓWNA tej samej domeny też daje 404/403/410, to blokada robotów, nie martwy link → tylko ostrzeżenie.
        pu = urlparse(u)
        root = link_state(f"{pu.scheme}://{pu.netloc}/")
        if root in (403, 404, 410, 0):
            out("WARN", kind, ident, title, f"strona blokuje roboty (link {st}, strona główna {root}) – sprawdzić ręcznie: {u}")
            return
    if st in (404, 410, -404):
        out("FAIL", kind, ident, title, f"martwy link ({'domena nie istnieje' if st == -404 else st}): {u}")


SINCE = os.environ.get("SINCE", "").strip()
FIX = os.environ.get("QA_FIX") == "1"
STAT = "in.(approved,pending)" if SINCE else "eq.approved"
fixed = []


def changed(table, cols):
    """Tryb SINCE: wiersze dodane lub zmienione od startu przebiegu bota."""
    try:
        return db.get(table, {"select": cols, "status": STAT, "or": f"(created_at.gte.{SINCE},updated_at.gte.{SINCE})", "limit": "3000"})
    except Exception:
        return db.get(table, {"select": cols, "status": STAT, "created_at": f"gte.{SINCE}", "limit": "3000"})


files = [f for f in os.environ.get("FILES", "").split() if f.startswith("manual/") and f.endswith(".json") and os.path.exists(f)]
ev_ids, dl_ids, pl_ids = set(), set(), set()
NOFIX = set()  # zatwierdzone ręcznie: błąd tylko wypisujemy
new_ev, new_dl, new_pl = [], [], []
for path in files:
    d = json.load(open(path, encoding="utf-8"))
    new_ev += d.get("events", []); new_dl += d.get("deals", []); new_pl += d.get("places", [])
    ev_ids |= {u["id"] for u in d.get("update_event_ids", [])}
    # 15.12.2026: od 12.12 nowe karty z pliku wchodzą jako pending, a do apki wypuszcza je approve_event_ids – i wtedy kontrola ich
    # nie widziała („checked 0”). Teraz zatwierdzane też są sprawdzane; FAIL jest wypisany, ale nie cofa (approve = także fałszywy alarm).
    _ap = {(u if isinstance(u, str) else u["id"]) for u in d.get("approve_event_ids", [])} - ev_ids
    ev_ids |= _ap; NOFIX |= _ap
    dl_ids |= {u["id"] for u in d.get("update_deal_ids", [])}
    # 16.12.2026: to samo dla ofert – zatwierdzane przez approve_deal_ids nie były sprawdzane („checked 0”)
    _apd = {(u if isinstance(u, str) else u["id"]) for u in d.get("approve_deal_ids", [])} - dl_ids
    dl_ids |= _apd; NOFIX |= _apd
    pl_ids |= {u["id"] for u in d.get("update_place_ids", [])}
    rejected = set(d.get("reject_event_ids", [])) | set(d.get("reject_deal_ids", [])) | set(d.get("reject_places", []))
    ev_ids -= rejected; dl_ids -= rejected; pl_ids -= rejected

# wiersze z bazy: poprawiane po id, nowe po tytule
events = db.get("events", {"select": "id,title,city,venue,start_date,end_date,start_time,end_time,official_url,status,category,description,price_text", "id": f"in.({','.join(ev_ids)})"}) if ev_ids else []
for e in new_ev:
    events += [r for r in db.get("events", {"select": "id,title,city,venue,start_date,end_date,start_time,end_time,official_url,status,category,description,price_text",
               "title": f"eq.{e['title']}", "start_date": f"eq.{e['start_date']}"})]
deals = db.get("deals", {"select": "id,title,city,venue,price_text,start_time,official_url,status,source_name,details,valid_until", "id": f"in.({','.join(dl_ids)})"}) if dl_ids else []
for e in new_dl:
    deals += db.get("deals", {"select": "id,title,city,venue,price_text,start_time,official_url,status,source_name,details,valid_until", "title": f"eq.{e['title']}", "venue": f"eq.{e.get('venue','')}"})
places = db.get("places", {"select": "id,name,city,official_url,status,category,description,source_name", "id": f"in.({','.join(pl_ids)})"}) if pl_ids else []
for p in new_pl:
    places += db.get("places", {"select": "id,name,city,official_url,status,category,description,source_name", "name": f"eq.{p['name']}"})

EV_COLS = "id,title,city,venue,start_date,end_date,start_time,end_time,official_url,status,category,description,price_text"  # 29.12.2026: + godziny (reguły duplikatów)
if SINCE:
    events, deals, places = changed("events", EV_COLS), changed("deals", "id,title,city,venue,price_text,start_time,official_url,status,source_name,details"), \
        changed("places", "id,name,city,official_url,status,category,description,source_name")
    print(f"QA|INFO|tryb SINCE {SINCE}: events {len(events)}, deals {len(deals)}, places {len(places)}")

# bramka: nowe pozycje z pliku czekają jako "pending" i są sprawdzane jak zatwierdzone (także link)
_gf = os.environ.get("QA_GATE_FILE", "")
GATE = {}
if _gf and os.path.exists(_gf):
    if _gf.endswith(".jsonl"):
        for _l in open(_gf):
            if _l.strip():
                _r = json.loads(_l); GATE.setdefault(_r["t"], []).append(_r["id"])
    else:
        GATE = json.load(open(_gf))
GATE_IDS = {i for ids in GATE.values() for i in ids}
# 23.12.2026 (część I): id z pliku bramki, którego nie ma wśród wczytanych wierszy (np. czekająca karta wysłana do ponownej
# kontroli przez run.py gate_recheck), było na końcu zatwierdzane BEZ kontroli. Brakujące wiersze są dociągane po id.
_have = {x["id"] for x in events + deals + places}
for _t, _rows, _cols in (("events", events, "id,title,city,venue,start_date,end_date,start_time,end_time,official_url,status,category,description,price_text"),
                         ("deals", deals, "id,title,city,venue,price_text,start_time,official_url,status,source_name,details,valid_until"),
                         ("places", places, "id,name,city,official_url,status,category,description,source_name")):
    _miss = [i for i in GATE.get(_t, []) if i not in _have]
    for _k in range(0, len(_miss), 60):
        _rows += db.get(_t, {"select": _cols, "id": f"in.({','.join(_miss[_k:_k + 60])})", "status": "in.(approved,pending)"})
for x in events + deals + places:
    if x["id"] in GATE_IDS:
        x["status"] = "approved"
# 15.12.2026 (Bartosz: „za dużo błędów, co by było, gdybym nie zapytał”): proste poprawki od razu, bez odsyłania do kolejki.
for x in events + deals:
    if x["id"] in GATE_IDS and x.get("title") and re.search(r"\s[|\\]\s", x["title"]):
        nt = re.sub(r"\s+[|\\]\s+", " – ", x["title"]).strip()
        db.update("events" if x in events else "deals", {"id": x["id"]}, {"title": nt})
        print(f"QA|AUTOFIX|{x['id']}|tytuł: {x['title'][:60]} → {nt[:60]}")
        x["title"] = nt
# 15.12.2026 (przegląd przed premierą): impreza „22:00–04:00” z datą końca dzień później (tak podaje Platinumlist) pokazywała się
# w apce także następnego dnia („Thu 31 Dec to Fri 1 Jan” – 27 kart). Data końca = data startu; godzina po północy zostaje.
_ids = [e["id"] for e in events if e.get("end_date") and e.get("start_date") and e["end_date"] != e["start_date"]]
for _k in range(0, len(_ids), 100):
    for r in db.get("events", {"select": "id,title,start_date,end_date,start_time,end_time", "id": f"in.({','.join(_ids[_k:_k + 100])})"}):
        if not (r.get("start_time") and r.get("end_time")) or r["start_time"] < "17:00" or r["end_time"] >= "07:00":
            continue
        if (dt.date.fromisoformat(r["end_date"]) - dt.date.fromisoformat(r["start_date"])).days == 1:
            db.update("events", {"id": r["id"]}, {"end_date": r["start_date"]})
            print(f"QA|AUTOFIX|{r['id']}|koniec po północy: {r['title'][:60]} {r['end_date']} → {r['start_date']}")
            for e in events:
                if e["id"] == r["id"]:
                    e["end_date"] = r["start_date"]
# 16.12.2026 (kontrola jakości, część I): notatki robocze w opisie („The page gives no start time”, „link in the organiser's bio”,
# „Tickets are sold via Platinumlist”, „according to the title”) – drugi raz w tygodniu. Zdanie z notatką wypada, gdy reszta opisu
# ma co najmniej 60 znaków; inaczej kartę zatrzymuje warunek FAIL niżej (ten sam wzorzec).
from card_rules import DANGLING, NOTE_PAT, NOTE_SENT, NOTE_CLAUSE, bare_price, child_price, strip_notes, clean_title, fix_venue, region_city, race_part, trials_day, stay_pack, bad_venue_city, not_english, skel  # noqa: E402 – wspólne z nocną kontrolą całej bazy (quality_free.py)
# 17.12.2026 (część I): pewne poprawki przy wejściu – emoji w tytule, zlepek adresu z Meetup jako miejsce („Dubai Dubai, Dubai United
# Arab Emirates” – 2 karty w tygodniu), region Al Dhafra/Liwa wpisany pod innym emiratem („Al Dhafra Falconer Programme” jako Ras Al Khaimah).
for x in events:
    if x["id"] not in GATE_IDS:
        continue
    _set = {}
    _t2 = clean_title(x.get("title"))
    if _t2:
        _set["title"] = _t2
    _v2 = fix_venue(x.get("venue"), x.get("city"))
    # 26.12.2026 03:07 (część I): zlepek adresu Meetup podaje emirat („Dubai Dubai, Dubai United Arab Emirates”) – karta ze źródła
    # „Meetup Sharjah” dostaje ten emirat (Rally Social Ride jako Szardża, 2. raz), chyba że tytuł nazywa teren poza miastem.
    _bc = bad_venue_city(x.get("venue"))
    if _bc and _bc != x.get("city") and not re.search(r"\b(wadi|jebel|jabal|khor ?fakkan|kalba|dibba|masafi|shees|showka|mleiha|liwa|al hayl|al hail|hajar|hatta|fujairah|ras al khaimah|ajman|sharjah|abu dhabi|al ain)\b", x.get("title") or "", re.I):
        _set["city"] = _bc
    if _v2:
        _set["venue"] = _v2
    _c2 = region_city(x.get("title"), x.get("venue"), "", _set.get("city") or x.get("city"))
    if _c2:
        _set["city"] = _c2
    if _set:
        db.update("events", {"id": x["id"]}, _set)
        print(f"QA|AUTOFIX|{x['id']}|{', '.join(f'{k}: {str(x.get(k))[:40]} → {v[:50]}' for k, v in _set.items())}")
        x.update(_set)
    if bare_price(x.get("price_text")):   # 22.12.2026 03:07 (część I): „162” bez waluty (kwota z przelicznika walut na stronie hotelu)
        db.update("events", {"id": x["id"]}, {"price_text": None})
        print(f"QA|AUTOFIX|{x['id']}|cena bez waluty usunięta: {x['price_text']}: {(x.get('title') or '')[:60]}")
        x["price_text"] = None
# 19.12.2026 03:07 (część I): miasto z Meetup było złe 5. dzień (4 karty jednej nocy: Dubaj zapisany jako Szardża/Abu Zabi; do tego
# spotkanie z West Des Moines w stanie Iowa jako Ras Al Khaimah). Strona wydarzenia Meetup podaje adres w danych strukturalnych
# (addressLocality / addressCountry) – bramka czyta go wprost: inny emirat → poprawka miasta, inny kraj → odrzucenie („poza ZEA”).
_MEETUP_CITY = {"dubai": "Dubai", "abu dhabi": "Abu Dhabi", "sharjah": "Sharjah", "ajman": "Ajman", "fujairah": "Fujairah", "al fujairah": "Fujairah",
                "ras al khaimah": "Ras Al Khaimah", "ras al-khaimah": "Ras Al Khaimah", "umm al quwain": "Umm Al Quwain", "al ain": "Al Ain"}
MEETUP_ABROAD = set()
MEETUP_PRIVATE = set()


def meetup_place(url):
    """(kraj, miejscowość) ze strony wydarzenia Meetup albo (None, None), gdy strona nie odpowiada / nie ma adresu."""
    try:
        r = requests.get(url.split("?")[0], headers=UA, timeout=15)
        if r.status_code != 200:
            return None, None
        # 2.01.2027 03:07 (część I): „Stairways to Heaven (Ras Al Gash)” grupy Alpine Trekkers – strona pokazuje tylko „This content is
        # available only to members” (prywatna grupa, miejsce ukryte); karta weszła dwa razy, z miastem Dubaj i złą datą.
        if re.search(r"This content is available only to members", r.text):
            MEETUP_PRIVATE.add(url.split("?")[0])
        c = re.search(r'"addressCountry"\s*:\s*"([^"]{2,40})"', r.text)
        l = re.search(r'"addressLocality"\s*:\s*"([^"]{2,60})"', r.text)
        return (c.group(1).strip() if c else None), (l.group(1).strip() if l else None)
    except requests.RequestException:
        return None, None


for x in events:
    if x["id"] not in GATE_IDS or not re.search(r"meetup\.com/[^/]+/events/\d", x.get("official_url") or "", re.I):
        continue
    _ctry, _loc = meetup_place(x["official_url"])
    if _ctry and _ctry.lower() not in ("ae", "are", "united arab emirates", "uae"):
        MEETUP_ABROAD.add(x["id"])
        print(f"QA|MEETUP|{x['id']}|adres poza ZEA: {_loc}, {_ctry} – {(x.get('title') or '')[:60]}")
    # 23.12.2026 (część I): wyjazd w góry / do wadi ma na stronie Meetup miasto GRUPY („Wadi Al Hayl New Year 2027 … Hike” – Fudżajra,
    # poprawiona ręcznie, a bramka tej samej nocy wpisała z powrotem Dubaj). Tytuł/miejsce z nazwą terenu poza miastem → bez zmiany miasta.
    elif (_loc and _MEETUP_CITY.get(_loc.lower()) and _MEETUP_CITY[_loc.lower()] != x.get("city")
          and not re.search(r"\b(wadi|jebel|jabal|khor ?fakkan|kalba|dibba|masafi|shees|showka|mleiha|liwa|al hayl|al hail|hajar)\b", f"{x.get('title') or ''} {x.get('venue') or ''}", re.I)
          # wydarzenie bez adresu dostaje na stronie miasto grupy – wycieczka „… in Fujairah” grupy z Dubaju zostaje przy mieście z tytułu/miejsca
          and (x.get("city") or "").lower() not in f"{x.get('title') or ''} {x.get('venue') or ''}".lower()):
        _nc = _MEETUP_CITY[_loc.lower()]
        db.update("events", {"id": x["id"]}, {"city": _nc})
        print(f"QA|AUTOFIX|{x['id']}|miasto wg adresu na stronie Meetup: {x.get('city')} → {_nc}: {(x.get('title') or '')[:60]}")
        x["city"] = _nc
for x in events + deals:
    _f = "description" if x in events else "details"
    if x["id"] in GATE_IDS and x.get(_f) and (re.search(NOTE_PAT, x[_f], re.I) or NOTE_CLAUSE.search(x[_f]) or DANGLING.search(x[_f])):
        _n = strip_notes(x[_f], 60) or ""
        if len(_n) >= 60 and not re.search(NOTE_PAT, _n, re.I):
            db.update("events" if x in events else "deals", {"id": x["id"]}, {_f: _n})
            print(f"QA|AUTOFIX|{x['id']}|notatka robocza usunięta z opisu: {(x.get('title') or '')[:60]}")
            x[_f] = _n
# 16.12.2026 (część I, 11:07): karta sama podaje cenę dla dzieci („AED 65 per child”, „kids under 6 eat free”), a flaga kid_friendly
# jest wyłączona – 8 kart świątecznych poprawionych ręcznie i 20 kolejnych w bazie. Flaga włączana od razu (filtr „z dziećmi” w apce).
for _t, _rows, _f in (("events", events, "description"), ("deals", deals, "details")):
    _g = [x["id"] for x in _rows if x["id"] in GATE_IDS]
    for _k in range(0, len(_g), 100):
        for r in db.get(_t, {"select": f"id,title,price_text,kid_friendly,{_f}", "id": f"in.({','.join(_g[_k:_k + 100])})"}):
            if not r.get("kid_friendly") and child_price(f"{r.get('price_text') or ''} ; {r.get(_f) or ''}"):
                db.update(_t, {"id": r["id"]}, {"kid_friendly": True})
                print(f"QA|AUTOFIX|{r['id']}|kid_friendly włączone (karta podaje cenę dla dzieci): {(r.get('title') or '')[:60]}")
failed = set()
_out = out


# 15.12.2026: powody, przy których karta na pewno nie wejdzie – nowa karta (bramka) od razu odrzucona zamiast czekać w kolejce.
SURE_REJECT = re.compile(r"wyprzedane|sama usługa|pojedyncza gonitwa|dzień prób koni|poza ZEA|zakupowe targi|produkt na wynos|pakiet pobytu|otwarcie lokalu|to samo co stałe miejsce|to samo co stała oferta|minęło|już minął", re.I)
MEETUP_OLD_ID = 315000000  # 25.12.2026: numery wydarzeń Meetup sprzed ok. połowy 2026 r. (patrz reguła „stary numer wydarzenia Meetup”)
autorej = set()


def _nt(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def out(level, kind, ident, title, msg):  # noqa: F811 – przy FIX zatwierdzona pozycja z FAIL wraca do pending
    _out(level, kind, ident, title, msg)
    if level == "FAIL":
        failed.add(ident)
        if ident in GATE_IDS and ident not in autorej:
            m = re.search(r"możliwy duplikat: \S+ '([^']*)'", msg)
            sure = bool(SURE_REJECT.search(msg)) or bool(m and _nt(m.group(1))[:40] == _nt(title)[:40])
            if sure:
                autorej.add(ident)
                db.update({"event": "events", "deal": "deals", "place": "places"}[kind], {"id": ident, "status": "pending"}, {"status": "rejected"})
                print(f"QA|AUTOREJECT|{kind}|{ident}|{title[:60]}|{msg[:80]}")
    # 19.12.2026 03:07 (część I): dwie zatwierdzone karty będące duplikatem siebie nawzajem cofały się OBIE („Kundalini Yoga at Kite
    # Beach” 70f78d90 i ce1697eb – z apki zniknęło całe wydarzenie). Gdy druga karta z pary już wróciła do pending w tym przebiegu,
    # ta zostaje w apce.
    if (level == "FAIL" and FIX and ident not in fixed and STATUS.get(ident) == "approved" and re.search(r"duplikat|druga karta tego samego|ten sam bilet", msg)
            and any(u != ident and u in fixed for u in re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", msg))):
        print(f"QA|KEEP|{kind}|{ident}|druga karta z pary już wróciła do pending – ta zostaje")
        return
    if level == "FAIL" and FIX and ident not in fixed and ident not in NOFIX and STATUS.get(ident) == "approved":
        fixed.append(ident)
        db.update({"event": "events", "deal": "deals", "place": "places"}[kind], {"id": ident}, {"status": "pending"})
        print(f"QA|FIXED|{kind}|{ident}|wraca do pending")


# 15.12.2026: „New Year's Eve Gala Dinner at Kanpai” i „… at Beach by FIVE” – wspólne są tylko słowa sylwestrowe/świąteczne,
# lokale są różne → to nie duplikat (13 fałszywych alarmów na 24 karty).
SEASON_RE = re.compile(r"new year|\bnye\b|christmas|xmas|festive", re.I)
SEASON_W = set("new year years year's eve nye christmas xmas day boxing festive season celebration celebrations gala dinner lunch brunch party "
               "edition night live music concert fireworks countdown show special at in the a an and of with on by for from to s dubai abu dhabi uae "
               "sharjah ajman fujairah al ain ras khaimah hotel resort restaurant 2026 2027 view views beach park".split())
# tester B 26.12.2026: „Emaar New Year's Eve at Burj Park” i „New Year's Eve at JLT Park” łączyło tylko słowo „park” – karta Emaar wróciła do pending


AREA_W = set("jlt jbr difc marina downtown palm jumeirah barsha quoz deira creek business bay yas saadiyat corniche reem maryah khalifa city "
             "al island lakes towers mall walk festival hills silicon oasis mirdif hatta majaz qasba khor fakkan khorfakkan kalba marjan hamra".split())


def _season_only(a, b):
    """True, gdy podobieństwo tytułów bierze się tylko ze słów świątecznych, a miejsca są wyraźnie różne."""
    if not (SEASON_RE.search(a.get("title") or "") and SEASON_RE.search(b.get("title") or "") and a.get("venue") and b.get("venue")):
        return False
    # 18.12.2026 (11:07): nazwa dzielnicy to nie wspólne słowo – „New Year's Eve at JLT Park” (festyn w parku) i
    # „New Year's Eve Celebration at McGettigan's JLT” (pub) łączyło tylko „JLT”; karta z parku wróciła do pending.
    w = lambda s: set(re.findall(r"[^\W_]+", (s or "").lower())) - SEASON_W - AREA_W
    return not (w(a["title"]) & w(b["title"])) and not (w(a["venue"]) & w(b["venue"]))


_cache = {}


def _city(table, cols, city):
    if (table, city) not in _cache:
        _cache[(table, city)] = db.get(table, {"select": cols, "status": "eq.approved", "city": f"eq.{city}", "limit": "3000"})
    return _cache[(table, city)]


STATUS = {x["id"]: x["status"] for x in events + deals + places}

# pary sprawdzone ręcznie: podobne nazwy, ale to różne rzeczy (audit/qa_not_dupes.txt: "id1 id2 # opis")
_nd = os.path.join(os.path.dirname(__file__), "..", "audit", "qa_not_dupes.txt")
NOT_DUPES = {frozenset(l.split()[:2]) for l in (open(_nd) if os.path.exists(_nd) else []) if len(l.split()) >= 2 and not l.startswith("#")}
# miejsca za granicą w tytule / miejscu wydarzenia; globalni organizatorzy wędrówek (dają wydarzenia z całego świata)
FOREIGN_RE = r"\b(australia|melbourne|sydney|\bvic\b|lebanon|beirut|ehmej|macedon|amman|wadi rum|egypt|cairo|sinai|saudi|riyadh|jeddah|alula|bahrain|manama(?!,? ?ajman)|kuwait|tbilisi|armenia|yerevan|nepal|kathmandu|kilimanjaro|tanzania|kenya|morocco|marrakech|atlas mountains|istanbul|cappadocia|croatia|zagreb|giza|pyramids|sharm el sheikh|sharm|hurghada|el gouna|oman|muscat|al buraimi|buraimi|jabal al akhdar|jebel akhdar|salalah|jebel shams|jabal shams|nizwa|wadi shab|uganda|rwanda|slovenia|julian alps|\\balps\\b|kyrgyzstan|kazakhstan|uzbekistan|sri lanka|maldives|zanzibar|socotra|georgia trip|trip to georgia|kazbegi)\b"
GLOBAL_ORG_RE = r"highlanderadventure\.com"
US_PLACE_RE = r"\b(arizona|phoenix|scottsdale|tempe|des[ -]moines|iowa)\b|\bphx|\baz(?=emerging|[- ]social)"
FOREIGN_TRIP_MORE = r"|colombia|peru|machu picchu|bolivia|patagonia|everest|annapurna|k2 base camp|iceland|petra|azerbaijan|baku|bosnia|albania|montenegro|seychelles|mauritius|madagascar"
UAE_RE = r"\b(uae|emirates|dubai|abu dhabi|sharjah|ajman|ras al khaimah|rak|fujairah|umm al quwain|al ain|hatta|jebel jais|jais|khor ?fakkan|kalba|dibba|liwa|al dhafra|mleiha)\b"
_GENERIC = set("christmas festive holiday brunch dinner lunch breakfast supper buffet evening morning afternoon weekend saturday sunday friday thursday wednesday tuesday monday december january february special edition presents present official tickets ticket concert comedy standup stand-up screening cinema outdoor family children ladies workshop session masterclass festival market exhibition celebration countdown party gala tribute candlelight classics classic orchestra theatre musical experience immersive championship tournament league series season night nights sunset sunrise rooftop garden beach pool lounge restaurant hotel resort island dubai sharjah ajman fujairah emirates arabian international national shopping winter summer annual weekly monthly members member community social meetup club centre center arena stadium opera gallery museum village square avenue tower towers".split())


def _vhead(v):
    return re.sub(r"[^a-z0-9]+", " ", (v or "").split(",")[0].lower()).strip()


# 17.12.2026 (część I): duplikaty o innym tytule nadal wchodziły (6 par w nocy): „ACBJJ 24 …” (słowo 5-literowe), „Tarabband … @Alserkal
# Avenue” i „… @The Yard, Alserkal Avenue” (to samo miejsce zapisane inaczej), „PDC Dubai Darts Masters” 22–23.01 (dwa dni – reguła
# brała tylko jednodniowe). Teraz: słowa od 5 liter (z dłuższą listą słów ogólnych), miejsce zgodne także wtedy, gdy nazwa jednego
# zawiera się w drugim, oraz wydarzenia kilkudniowe o identycznym początku i końcu.
_GENERIC |= set("night party music lunch class event events dance salsa happy hours ladies trivia karaoke padel tennis rugby cricket football final finals round match games pilates rides tours movie movies latin disco house techno world grand royal golden silver great little first second third opening closing daily years santa table tables drinks sound sounds vibes under stars light lights magic dream story stage voice piano craft crafts paint kids camps show shows live brunches quiz salsa bachata group weekly today tonight offer offers early later after before every other their there where about young adult adults women girls guys start starts until ultra super mega mini plus best more with from hotel palace plaza place point street road walk park parks mall bay city town souk souq yas marina creek desert mountain jebel wadi abu dhabi ain ras khaimah quwain umm palm jumeirah downtown deira global expo emaar arabia arabic emirati indian asian irish british italian french greek turkish mexican japanese chinese korean african filipino russian".split())


def _vnorm(v):
    return re.sub(r"[^a-z0-9]+", " ", (v or "").lower()).strip()


def _same_venue(a, b):
    """To samo miejsce: ta sama nazwa przed przecinkiem albo nazwa jednego (min. 8 znaków) zawarta w pełnym zapisie drugiego."""
    ha, hb = _vhead(a), _vhead(b)
    if not ha or not hb:
        return False
    return ha == hb or (len(ha) >= 8 and ha in _vnorm(b)) or (len(hb) >= 8 and hb in _vnorm(a))


def _twords(t, v):
    vw = set(re.findall(r"[a-z]{3,}", (v or "").lower()))
    return {w for w in re.findall(r"[a-z]{5,}", (t or "").lower()) if w not in _GENERIC and w not in vw}


def _tskel(t, v):
    return {k for k in (skel(w) for w in _twords(t, v)) if len(k) >= 5}


def _near_word(t1, t2, v):
    """28.12.2026 03:07 (część I): ta sama nazwa z literówką – „BIOXAL At Euphoria” (strona lokalu) i „Bioxial in the Booth” (Instagram),
    Bâoli 30.01, ta sama godzina. Dwa nietypowe słowa tytułów (6+ liter) różniące się jedną–dwiema literami (podobieństwo ≥ 0,88)."""
    import difflib
    for a in _twords(t1, v):
        for b in _twords(t2, v):
            if a != b and len(a) >= 6 and len(b) >= 6 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.88:
                return True
    return False


def _joined_word(t1, t2, v):
    """30.12.2026 03:07 (część I): ta sama nazwa raz pisana łącznie, raz osobno – „masoncollective at Bohemia Presents” (Instagram) i
    „Bohemia Presents Mason Collective” (strona klubu), 10.04, ta sama godzina. Nietypowe słowo jednego tytułu (8+ liter) równe
    sklejce dwóch sąsiednich słów drugiego."""
    for a, b in ((t1, t2), (t2, t1)):
        ws = re.findall(r"[a-z]+", (b or "").lower())
        pairs = {ws[i] + ws[i + 1] for i in range(len(ws) - 1)}
        if any(len(w) >= 8 and w in pairs for w in _twords(a, v)):
            return True
    return False


_DESC_CACHE = {}


def _title_in_desc(e, o):
    """31.12.2026: co najmniej 2 nietypowe słowa tytułu jednej karty występują w opisie drugiej (koncert w ramach gali, występ w ramach festiwalu)."""
    if o["id"] not in _DESC_CACHE:
        try:
            r = db.get("events", {"select": "id,description", "id": f"eq.{o['id']}"})
            _DESC_CACHE[o["id"]] = (r[0].get("description") or "") if r else ""
        except Exception:
            _DESC_CACHE[o["id"]] = ""
    od, edsc = _DESC_CACHE[o["id"]].lower(), (e.get("description") or "").lower()
    v = e.get("venue") or ""
    a = [w for w in _twords(e["title"], v) if re.search(rf"\b{re.escape(w)}\b", od)]
    b = [w for w in _twords(o["title"], v) if re.search(rf"\b{re.escape(w)}\b", edsc)]
    return len(a) >= 2 or len(b) >= 2


# 31.12.2026 03:07 (część I): „Eid Al Adha at Bluewaters” weszło z datą 27–29.05.2027 – strona opisuje zeszłoroczne święto (27.05.2026),
# bot dopisał bieżący rok. Święta ruchome mają znane okna; data poza oknem = strona z poprzedniej edycji, karta czeka.
_EID_WINDOWS = {("adha", 2026): ("2026-05-22", "2026-06-02"), ("adha", 2027): ("2027-05-11", "2027-05-23"), ("adha", 2028): ("2028-04-30", "2028-05-12"),
                ("fitr", 2026): ("2026-03-15", "2026-03-26"), ("fitr", 2027): ("2027-03-05", "2027-03-16"), ("fitr", 2028): ("2028-02-22", "2028-03-04")}


def eid_out_of_window(title, start_date):
    m = re.search(r"\beid[ -]+(?:al|ul|el)[ -]+(adha|fitr)\b", (title or "").lower())
    if not m or not start_date:
        return False
    w = _EID_WINDOWS.get((m.group(1), int(str(start_date)[:4])))
    return bool(w) and not (w[0] <= str(start_date)[:10] <= w[1])


def _occasion(t):
    """Okazja z tytułu: sylwester / Nowy Rok / Wigilia / Boże Narodzenie (ogólne „festive” to nie okazja – w jednym miejscu bywa ich kilka)."""
    t = (t or "").lower().replace("’", "'")
    if re.search(r"new year'?s? day", t):
        return "nyd"
    if re.search(r"new year|\bnye\b|countdown to 20\d\d", t):
        return "nye"
    if re.search(r"christmas eve", t):
        return "xeve"
    if re.search(r"christmas day", t):
        return "xday"
    return None


_OFFER_W = re.compile(r"\b(brunch|roast|ladies'? ?(?:night|day)|happy hours?|afternoon tea|business lunch|quiz night)\b", re.I)
_OFFER_STOP = _GENERIC | set("brunch roast ladies happy hours afternoon business lunch quiz night restaurant lounge hotel resort beach club sundays saturdays fridays weekly every proper signature unlimited "
                             "dubai sharjah ajman fujairah khaimah quwain dhabi five luxe palm jumeirah marina downtown rixos hilton marriott sofitel address vida rotana hyatt radisson sheraton anantara fairmont".split())


def _otok(t):
    return {w for w in re.findall(r"[a-z]{4,}", (t or "").lower()) if w not in _OFFER_STOP}


def _ukey(u):
    return re.sub(r"^https?://(www\.)?|/aed/|[?#].*$", lambda m: "/" if m.group(0) == "/aed/" else "", (u or "").strip().lower()).rstrip("/")


_dealx = {}


def _deals_full(city):
    if city not in _dealx:
        _dealx[city] = db.get("deals", {"select": "id,title,venue,official_url,days_of_week", "status": "eq.approved", "city": f"eq.{city}", "limit": "3000"})
    return _dealx[city]


def _price1(t):
    """Pierwsza liczba ceny (≥ 50), np. „AED 350 per person” → 350; brak ceny / Free → None. Do porównania dwóch kart tego samego lokalu."""
    m = re.search(r"\d[\d,]*", (t or "").replace("\u00a0", " "))
    n = int(m.group(0).replace(",", "")) if m else 0
    return n if n >= 50 else None


_BG_STOP = set("new year years eve day christmas night the and with for from live show party brunch dinner lunch edition season festival dubai abu dhabi sharjah".split())


def _bigrams(t, v):
    """1.01.2027 03:07 (część I): pary sąsiednich słów tytułu (3+ litery, spoza nazwy miejsca); para liczy się, gdy choć jedno słowo
    nie jest z krótkiej listy słów okazji/świąt – „community run”, „quiz night”, ale nie „new year” ani „christmas dinner”."""
    vw = set(re.findall(r"[a-z]{3,}", (v or "").lower()))
    w = [x for x in re.findall(r"[a-z]{3,}", (t or "").lower()) if x not in vw]
    return {(a, b) for a, b in zip(w, w[1:]) if a not in _BG_STOP and b not in _BG_STOP}


_RUN_STOP = set("candlelight tribute the of at in a an and with for to by on new year years eve day christmas night nights ladies quiz comedy live music brunch dinner lunch happy hour party show special edition adnoc pro league cup championship round race series season festival dubai abu dhabi sharjah ajman fujairah".split())


def _common_run(a, b):
    """2.01.2027 03:07 (część I): najdłuższy wspólny ciąg KOLEJNYCH słów dwóch tytułów – liczy się przy 3+ słowach, z których
    co najmniej 2 nie są ogólne („week of the stars”, nie „ladies night at”, nie „(ADNOC Pro League)”)."""
    wa = re.findall(r"[a-z0-9]+", (a or "").lower().replace("’", "").replace("'", ""))
    wb = re.findall(r"[a-z0-9]+", (b or "").lower().replace("’", "").replace("'", ""))
    best = []
    for i in range(len(wa)):
        for j in range(len(wb)):
            k = 0
            while i + k < len(wa) and j + k < len(wb) and wa[i + k] == wb[j + k]:
                k += 1
            if k > len(best):
                best = wa[i:i + k]
    return len(best) >= 3 and len([w for w in best if len(w) >= 4 and w not in _RUN_STOP and not w.isdigit()]) >= 2


def _first_word(t):
    w = re.findall(r"[a-z]{4,}", (t or "").lower()[:40])
    return w[0] if w and (t or "").lower().lstrip().startswith(w[0]) and w[0] not in _GENERIC and w[0] not in ("live", "the", "with", "from", "candlelight", "dubai", "abu") else None


# numer terminu na końcu tytułu: „29/1”, „(9–10 Dec)”, „– 12 Dec”, „(Day 2)”, „Show 2”, „Ripe Market -4”
SESSION_RE = re.compile(r"\s*(\(\s*\d{1,2}(\s*[–-]\s*\d{1,2})?\s*[a-z]{3,9}\.?\s*\)|\(\s*[a-z]{3,9}\s+\d{1,2}(\s*[–-]\s*\d{1,2})?\s*\)|\b\d{1,2}/\d{1,2}(/\d{2,4})?|[–-]\s*\d{1,2}\s+[a-z]{3,9}|\(?\b(day|show|session|part)\s*\d\)?|\s[–-]\s?\d{1,2}|(?<=[a-z])[–-]\s\d{1,2})\s*$", re.I)
# 2.01.2027: miejsca zamknięte do odwołania (sytuacja bezpieczeństwa) – wzorzec w polu „zamkniete”; po otwarciu usunąć nazwę z pliku
try:
    CLOSED_NOW = "|".join(json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "audit", "konflikt_2027-01.json"), encoding="utf-8")).get("zamkniete") or [])
except Exception:  # noqa: BLE001
    CLOSED_NOW = ""
for e in {x["id"]: x for x in events}.values():
    if e["status"] not in ("approved", "pending") or (not SINCE and e["status"] != "approved"):
        continue
    try:
        sd = dt.date.fromisoformat(e["start_date"]); ed = dt.date.fromisoformat(e["end_date"]) if e.get("end_date") else sd
    except Exception:
        out("FAIL", "event", e["id"], e["title"], "zła data"); continue
    if CLOSED_NOW and sd <= today + dt.timedelta(days=30) and re.search(CLOSED_NOW, f"{e['title']} {e.get('venue') or ''}", re.I):
        out("FAIL", "event", e["id"], e["title"], "miejsce zamknięte do odwołania (audit/konflikt_2027-01.json) – czeka na oficjalne otwarcie"); continue
    if ed < today and os.environ.get("QA_SKIP_PAST"):  # pełna kontrola bazy (diag_qa_all): minionych apka nie pokazuje
        continue
    if ed < today:
        out("FAIL", "event", e["id"], e["title"], f"wydarzenie już minęło ({e['start_date']}–{e.get('end_date')})")
    if ed < sd:
        out("FAIL", "event", e["id"], e["title"], "koniec przed początkiem")
    if eid_out_of_window(e["title"], e["start_date"]):
        out("FAIL", "event", e["id"], e["title"], "data święta Eid poza kalendarzem na ten rok – strona opisuje pewnie poprzednią edycję; sprawdź rok")
    # 2.01.2027 (tester A): 12 kart z 31.12/1.01 (Platinumlist, thedubaimall.com) – sylwestry 31.12.2026 i zimowe atrakcje Dubai Mall z grudnia
    # weszły z datą grudzień 2027 (bot po Nowym Roku dopisał następny rok do minionej daty). Sezonowa okazja (sylwester / święta / zima)
    # ponad 270 dni naprzód = strona opisuje minioną edycję.
    if (sd - today).days > 270 and re.search(r"new year|\bnye\b|countdown|christmas|xmas|festive|winter|noël|noel", e["title"] or "", re.I):
        out("FAIL", "event", e["id"], e["title"], f"sezonowe wydarzenie prawie rok naprzód ({e['start_date']}) – strona opisuje pewnie minioną edycję; sprawdź rok")
    yrs = re.findall(r"\b(20\d\d)\b", e["title"])
    if yrs and str(sd.year) not in yrs and str(ed.year) not in yrs:
        out("WARN", "event", e["id"], e["title"], f"rok w tytule {yrs} ≠ rok wydarzenia {sd.year}")
    if e.get("city") not in CITIES:
        out("FAIL", "event", e["id"], e["title"], f"miasto spoza listy: {e.get('city')}")
    # duplikaty: zatwierdzone wydarzenia w tym samym mieście, nachodzące daty, podobny tytuł
    near = db.get("events", {"select": "id,title,start_date,end_date,venue,start_time,end_time,official_url,price_text,category", "status": "eq.approved", "city": f"eq.{e['city']}",
                             "start_date": f"lte.{ed.isoformat()}", "or": f"(end_date.gte.{sd.isoformat()},and(end_date.is.null,start_date.gte.{sd.isoformat()}))", "limit": "500"})
    # 24.12.2026 11:07 (część I): dwie karty tego samego wydarzenia z JEDNEJ partii bramki nie były ze sobą porównywane (obie czekały,
    # a porównanie brało tylko zatwierdzone) – „MoBlack at Nammos Dubai” i „Afro House Afternoon with MoBlack” (2.01, dwa posty tego
    # samego konta) weszły razem. Druga karta z pary (wyższe id) jest porównywana także z pierwszą; pierwsza przechodzi.
    near = near + [x for x in events if x["id"] in GATE_IDS and x["id"] < e["id"] and x.get("city") == e.get("city")
                   and x.get("start_date") and x["id"] not in {o["id"] for o in near} and x["id"] not in autorej]
    for o in near:
        # ten sam dzień startu + podobny tytuł = duplikat; inny dzień to zwykle osobny punkt programu festiwalu
        if o["id"] != e["id"] and o["start_date"] == e["start_date"] and R.titles_match(o["title"], e["title"]) \
                and frozenset((o["id"], e["id"])) not in NOT_DUPES and not _season_only(o, e):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat: {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 16.12.2026 (kontrola jakości, część I): duplikat z INNYM tytułem wchodził do apki i dopiero nocą łapał go diag_dupes2
        # („Vagabond – Prospa” ze strony klubu i „Prospa at Surf Club” z Instagrama; „Ludovico Einaudi & UAE National Orchestra” i
        # „Ludovico Einaudi Live at Etihad Arena”). Nowa karta czeka, gdy: to samo miejsce, ten sam jeden dzień, ta sama godzina
        # (albo jedna karta bez godziny) i wspólne nietypowe słowo tytułu (6+ liter, spoza nazwy miejsca i spoza słów ogólnych).
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and _same_venue(o.get("venue"), e.get("venue"))
              and (o.get("end_date") or o["start_date"]) == ed.isoformat()
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])
              and ((_twords(o["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}") & _twords(e["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}"))
                   # 26.12.2026 03:07 (część I): ta sama nazwa w innej transliteracji – „Majed Al Muhandis Concert” (Instagram areny)
                   # obok „Majid Al Mohandis Live in Dubai” (Platinumlist), Coca-Cola Arena 16.01. Porównanie szkieletów spółgłoskowych (5+ znaków).
                   or (_tskel(o["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}") & _tskel(e["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}"))
                   or _near_word(o["title"], e["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}")  # 28.12.2026: Bioxal / Bioxial
                   or _joined_word(o["title"], e["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}"))  # 30.12.2026: masoncollective / Mason Collective
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, dzień i słowo w tytule): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 21.12.2026 03:07 (część I): „RAK NYE Festival and Sky Show” weszło obok „Ras Al Khaimah New Year's Eve festival (RAKNYE)” –
        # ten sam link (raknye.com), to samo miejsce, dzień i godzina, a tytuły bez wspólnego nietypowego słowa. Ten sam link (nie Instagram)
        # + to samo miejsce + ten sam jeden dzień + ta sama godzina (obie karty ją mają) = druga karta tego samego wydarzenia.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and e.get("official_url")
              and "instagram.com" not in e["official_url"] and (o.get("official_url") or "").rstrip("/") == e["official_url"].rstrip("/")
              and _same_venue(o.get("venue"), e.get("venue")) and (o.get("end_date") or o["start_date"]) == ed.isoformat()
              and o.get("start_time") and e.get("start_time") and o["start_time"][:5] == e["start_time"][:5]
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (ten sam link, miejsce, dzień i godzina): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 27.12.2026 03:07 (część I): ten sam post Instagrama dawał dwie karty tego samego wydarzenia pod innym tytułem – „New Year's Day
        # Party at Monkey Bar” i „New Year's Day Party with Patch, Maamgi and Moudah” (1.01), dwa koncerty w Arte Museum (27.12); reguła
        # z 21.12 pomijała linki Instagrama i wymagała godziny. Ten sam post + to samo miejsce + ten sam dzień startu i końca = druga
        # karta tego samego. Post z kilkoma lokalami (Marcella i Hunter & Barrel) albo z kilkoma terminami (miesięczny program klubu)
        # przechodzi, bo różni się miejsce albo dzień.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"]
              and re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", e.get("official_url") or "")
              and re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", o.get("official_url") or "")
              and re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", e["official_url"]).group(1)
              == re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", o["official_url"]).group(1)
              and _same_venue(o.get("venue"), e.get("venue")) and (o.get("end_date") or o["start_date"]) == ed.isoformat()
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])  # kolacja 19:00 i after-party 23:00 z jednego posta to dwie karty
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (ten sam post Instagrama, miejsce i dzień): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 31.12.2026 11:07 (część I): ten sam post Instagrama dał dwie karty bez miejsca – „Discover Old Dubai with Teenovation” i
        # „Discover Old Dubai Teen Afternoon” (3.01); reguła wyżej wymaga miejsca na obu kartach, więc pary nie widziała, a nocny przegląd
        # czekających zatwierdził obie. Ten sam post + ten sam dzień startu i końca + brak miejsca na co najmniej jednej karcie + wspólne
        # nietypowe słowo tytułu (bez sprzecznej godziny) = druga karta tego samego. Post z kilkoma różnymi wydarzeniami przechodzi,
        # bo tytuły nie mają wspólnego słowa.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"]
              and re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", e.get("official_url") or "")
              and re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", o.get("official_url") or "")
              and re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", e["official_url"]).group(1)
              == re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([\w-]+)", o["official_url"]).group(1)
              and (not (o.get("venue") or "").strip() or not (e.get("venue") or "").strip())
              and (o.get("end_date") or o["start_date"]) == ed.isoformat()
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])
              and (_twords(e["title"], "") & _twords(o["title"], ""))
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (ten sam post Instagrama i dzień, karta bez miejsca, wspólne słowo tytułu): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 28.12.2026 03:07 (część I): sylwester tego samego lokalu wchodził dwa razy pod tytułami z samych słów świątecznych –
        # „New Year's Eve at COVEBEACH” i „New Year's Eve at Cove Beach JBR” (dwa posty konta, 31.12, 19:00) oraz „New Year 2027” i
        # „New Year's Eve at Banan Beach” (ta sama strona, obie bez godziny). Reguły wyżej tego nie widzą: tytuły nie mają wspólnego
        # nietypowego słowa, a reguła tego samego linku wymagała godziny. Teraz: to samo miejsce + ten sam jeden dzień + ta sama okazja
        # (sylwester / Nowy Rok / Wigilia / Boże Narodzenie) i ALBO ta sama godzina na obu kartach, ALBO ten sam link (nie Instagram)
        # bez sprzecznej godziny = karta czeka. Kolacja 20:00 i after-party 23:00 przechodzą; dwie restauracje hotelu mają inne miejsce.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and ed == sd
              and (o.get("end_date") or o["start_date"]) == o["start_date"] and _same_venue(o.get("venue"), e.get("venue"))
              and _occasion(e["title"]) and _occasion(o["title"]) == _occasion(e["title"])
              and ((o.get("start_time") and e.get("start_time") and o["start_time"][:5] == e["start_time"][:5])
                   or (e.get("official_url") and "instagram.com" not in e["official_url"]
                       and (o.get("official_url") or "").rstrip("/") == e["official_url"].rstrip("/")
                       and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])))
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, dzień i okazja): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 31.12.2026 03:07 (część I): „Schalk Bezuidenhout Live at The Laughter Factory” (post, 29.01, 20:30) weszło obok karty trasy
        # „Schalk Bezuidenhout: Hey Hey Divorcé” (29–30.01, 20:30, dwa miejsca w polu venue) – reguła wspólnego słowa wymagała identycznego
        # początku i końca. To samo miejsce + ten sam dzień startu + ta sama godzina + wspólne nietypowe słowo tytułu (min. 7 liter)
        # = karta czeka, także gdy jedna karta obejmuje więcej dni.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"]
              and _same_venue(o.get("venue"), e.get("venue"))
              and o.get("start_time") and e.get("start_time") and o["start_time"][:5] == e["start_time"][:5]
              and any(len(w) >= 7 for w in _twords(e["title"], e.get("venue")) & _twords(o["title"], e.get("venue")))
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, dzień, godzina i słowo w tytule; inna długość terminu): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 31.12.2026 03:07 (część I): noworoczna impreza centrum handlowego wchodziła 2–3 razy z kolejnych postów tego samego konta –
        # Hili Mall 1–3.01 („The New Year Funzone”, „New Year Family Celebration…”, „Winter Wonderland 2027”) i Dalma Mall 1.01 („Hello 2027
        # New Year's Celebration”, „Winter, with Love New Year Celebration”). Reguła okazji z 28.12 wymagała jednego dnia i tej samej
        # godziny albo tego samego linku. Teraz: centrum handlowe („mall” w miejscu) + ten sam początek i koniec + ta sama okazja
        # + oba linki to posty Instagrama + brak sprzecznej godziny = karta czeka (prawdziwa para → audit/qa_not_dupes.txt).
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"]
              and (o.get("end_date") or o["start_date"]) == ed.isoformat() and _same_venue(o.get("venue"), e.get("venue"))
              and re.search(r"\bmall\b", e.get("venue") or "", re.I) and re.search(r"\bmall\b", o.get("venue") or "", re.I)
              and _occasion(e["title"]) and _occasion(o["title"]) == _occasion(e["title"])
              and "instagram.com" in (e.get("official_url") or "") and "instagram.com" in (o.get("official_url") or "")
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo centrum handlowe, termin i okazja, dwa posty): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 31.12.2026 03:07 (część I): koncert w ramach gali wszedł obok karty gali – „Hussain Al Jassmi and Tamer Ashour Live” (post areny,
        # bez godziny) i „Arab Hope Makers 2027” (strona areny, 3.01, w opisie obaj artyści). Tytuły nie mają wspólnego słowa. Teraz: to
        # samo miejsce + ten sam jeden dzień + brak sprzecznej godziny + co najmniej 2 nietypowe słowa tytułu jednej karty w OPISIE
        # drugiej = karta czeka. Opis drugiej karty jest dociągany tylko dla takich kandydatów (limit transferu).
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and ed == sd
              and (o.get("end_date") or o["start_date"]) == o["start_date"] and _same_venue(o.get("venue"), e.get("venue"))
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])
              and frozenset((o["id"], e["id"])) not in NOT_DUPES and _title_in_desc(e, o)):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce i dzień, tytuł jednej karty w opisie drugiej): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 29.12.2026 03:07 (część I): ta sama impreza dwa razy pod zupełnie innym tytułem – „The Comedy Lab at Easy Tiger” i „The Roast
        # of 2026” (29.12, 20:00–23:30, dwie podstrony organizatora) oraz „Season of Joy at Al Wahda Mall” i „Season of Joy: Ring Toss…”
        # (19.12–3.01, 16:00–22:00, dwa posty). Reguły wyżej wymagają wspólnego słowa, linku albo okazji. To samo miejsce + ten sam
        # termin (start i koniec) + ta sama godzina początku ORAZ końca = karta czeka. Dwa różne wydarzenia w jednym miejscu o identycznych
        # godzinach od–do są rzadkie; prawdziwą parę dopisuje się do audit/qa_not_dupes.txt.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"]
              and (o.get("end_date") or o["start_date"]) == ed.isoformat() and _same_venue(o.get("venue"), e.get("venue"))
              and o.get("start_time") and e.get("start_time") and o["start_time"][:5] == e["start_time"][:5]
              and o.get("end_time") and e.get("end_time") and o["end_time"][:5] == e["end_time"][:5]
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, termin i godziny od–do): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 30.12.2026 03:07 (część I): „Dylan & Dillon Sunday Family Fun” (post Yas Bay, karta na jedną niedzielę) weszło obok „Sunday Funday
        # is Back” (strona Yas Bay, 3–31.01) – to samo miejsce i te same godziny 16:00–18:00, ale termin jednej karty leży W terminie
        # drugiej, więc reguła wyżej (identyczny start i koniec) jej nie widziała. To samo miejsce + ta sama godzina początku ORAZ końca
        # + nachodzące terminy = karta czeka (prawdziwa para → audit/qa_not_dupes.txt).
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and _same_venue(o.get("venue"), e.get("venue"))
              and o.get("start_time") and e.get("start_time") and o["start_time"][:5] == e["start_time"][:5]
              and o.get("end_time") and e.get("end_time") and o["end_time"][:5] == e["end_time"][:5]
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, godziny od–do, nachodzące terminy): {o['id']} '{o['title'][:50]}' {o['start_date']}..{o.get('end_date')}")
        # 18.12.2026 03:07 (część I): to samo kilkudniowe wydarzenie drugi raz z INNYM dniem startu – „Ice Skating Winter Camp” 14–25.12
        # i 18–25.12 (dwa posty tego samego konta), „Art Dubai Fair 2027” 7–11.04 i „Art Dubai 2027” 9–11.04 (strona i Instagram).
        # Warunki: oba kilkudniowe, to samo miejsce, podobny tytuł, wspólne dni to co najmniej połowa DŁUŻSZEGO terminu
        # (krótki punkt programu w długim festiwalu nie jest duplikatem).
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] != e["start_date"] and o.get("end_date") and ed > sd
              and o["end_date"] > o["start_date"] and _same_venue(o.get("venue"), e.get("venue")) and R.titles_match(o["title"], e["title"])
              and frozenset((o["id"], e["id"])) not in NOT_DUPES and not _season_only(o, e)):
            _os, _oe = dt.date.fromisoformat(o["start_date"]), dt.date.fromisoformat(o["end_date"])
            _ov = (min(ed, _oe) - max(sd, _os)).days + 1
            if _ov * 2 >= max((ed - sd).days, (_oe - _os).days) + 1:
                out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, podobny tytuł, nachodzące daty): {o['id']} '{o['title'][:50]}' {o['start_date']}..{o['end_date']}")
        # 25.12.2026 03:07 (część I): duplikaty o innym tytule z dwóch postów TEGO SAMEGO lokalu wracały 5. dzień (6 par w nocy):
        # „Festive Dining at Marcella” / „4-Course Spanish Christmas Menu at Marcella” i „Festive Set Menu at Mika” / „Christmas Festive
        # Menu at Mika” (24–25.12, AED 350), „Raclette Lunch at BDP Chalet” / „Dimanche au Port” (27.12, AED 295). Tytuły bez wspólnego
        # nietypowego słowa, ale: to samo miejsce, te same dni (start i koniec) i ta sama cena (pierwsza liczba ≥ 50) = karta czeka.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and _same_venue(o.get("venue"), e.get("venue"))
              and (o.get("end_date") or o["start_date"]) == ed.isoformat() and _price1(o.get("price_text")) and _price1(o.get("price_text")) == _price1(e.get("price_text"))
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, dni i cena): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # „Kino Band” (strona areny) i „KINO Live in Concert” (Instagram areny), 6.01: wspólne słowo ma 4 litery, więc reguła słów 5-literowych
        # go nie widziała. To samo miejsce, ten sam jeden dzień i to samo PIERWSZE słowo tytułu (4+ litery, nieogólne) = karta czeka.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and ed == sd and (o.get("end_date") or o["start_date"]) == o["start_date"]
              and _same_venue(o.get("venue"), e.get("venue")) and _first_word(o["title"]) and _first_word(o["title"]) == _first_word(e["title"])
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, dzień i pierwsze słowo tytułu): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 1.01.2027 03:07 (część I): „Community Run Series: First Evening Run of the Season” (Instagram The Ripe Market) weszło obok
        # „Community Run at The Ripe Market” (Premier Online), 10.01 17:00 – jedyne wspólne słowa („community”, „run”) są ogólne albo za
        # krótkie, więc żadna reguła słów nie zadziałała. To samo miejsce + ten sam jeden dzień + ta sama godzina (albo jedna karta bez
        # godziny) + wspólna PARA sąsiednich słów tytułu (obie spoza słów okazji) = karta czeka.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and ed == sd and (o.get("end_date") or o["start_date"]) == o["start_date"]
              and _same_venue(o.get("venue"), e.get("venue"))
              and (not o.get("start_time") or not e.get("start_time") or o["start_time"][:5] == e["start_time"][:5])
              and (_bigrams(o["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}") & _bigrams(e["title"], f"{o.get('venue') or ''} {e.get('venue') or ''}"))
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (to samo miejsce, dzień i para słów tytułu): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # 2.01.2027 03:07 (część I): repost konta @admsc.ae bez nazwy serii i bez miejsca („2027 Season Kick-off Race in Abu Dhabi”,
        # 15–17.01) wszedł trzeci raz obok karty „UIM F1H2O World Championship 2027 Opening Round” – tytuły nie mają wspólnych słów.
        # Nowa karta z posta BEZ MIEJSCA + ten sam kilkudniowy termin (od–do) + ta sama kategoria w tym samym mieście = karta czeka.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and ed > sd and o["start_date"] == e["start_date"] and (o.get("end_date") or "") == ed.isoformat()
              and not (e.get("venue") or "").strip() and re.search(r"instagram\.com/", e.get("official_url") or "")
              and e.get("category") and o.get("category") == e.get("category")
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (karta z posta bez miejsca, ten sam kilkudniowy termin i kategoria): {o['id']} '{o['title'][:50]}' {o['start_date']}..{o.get('end_date')}")
        # 2.01.2027 03:07 (część I): „Week of the Stars 2027: Team Kalba match” (Instagram, „Sharjah Sports Club”) obok „Sharjah's Week
        # of the Stars - Night of the Stars” (Platinumlist, „Sharjah Football Stadium”), 9.01 20:30 – to samo wydarzenie, a miejsce
        # zapisane inaczej, więc reguły „to samo miejsce” go nie widziały. Ten sam jeden dzień + ta sama godzina (na obu kartach) +
        # wspólny ciąg 3+ kolejnych słów tytułu z 2 nieogólnymi = karta czeka, także przy innym zapisie miejsca.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] == e["start_date"] and ed == sd and (o.get("end_date") or o["start_date"]) == o["start_date"]
              and o.get("start_time") and e.get("start_time") and o["start_time"][:5] == e["start_time"][:5]
              and not _same_venue(o.get("venue"), e.get("venue")) and _common_run(o["title"], e["title"])
              and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (ten sam dzień i godzina, wspólny ciąg słów tytułu, miejsce zapisane inaczej): {o['id']} '{o['title'][:50]}' {o['start_date']}")
        # „Little Entrepreneur Market” w Deerfields Mall 18–27.12 i drugi raz 25–27.12 (drugi post konta): identyczny tytuł i miejsce,
        # nachodzące daty, a wspólne dni to mniej niż połowa dłuższego terminu, więc reguła wyżej przepuszczała.
        elif (e["id"] in GATE_IDS and o["id"] != e["id"] and o["start_date"] != e["start_date"] and _nt(o["title"]) == _nt(e["title"]) and len(_nt(e["title"])) >= 10
              and _same_venue(o.get("venue"), e.get("venue")) and frozenset((o["id"], e["id"])) not in NOT_DUPES):
            out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat (ten sam tytuł i miejsce, nachodzące daty): {o['id']} '{o['title'][:50]}' {o['start_date']}..{o.get('end_date')}")
    # ten sam wydarzenie dwa razy z różnymi datami: ta sama strona biletów + podobny tytuł (Lamhayab ft. Yassar Lemghari:
    # 25.12 i 9.01 – strona Platinumlist podaje tylko 25.12; tester 27.11.2026). Druga data pochodzi z błędnego odczytu.
    # 22.12.2026 03:07 (część I): Fever – „Candlelight: Tribute to Michael Jackson” i „…Adele” weszły drugi raz z datą 2.02 (strona:
    # 2 Jan / „2 Jan - 20 Feb”); bramka dawała tylko WARN, bo feverup nie był na liście stron biletów. Tylko NOWE karty (stare
    # pary z dwoma prawdziwymi terminami zostają; prawdziwy drugi termin → para do audit/qa_not_dupes.txt).
    if e.get("official_url") and (re.search(r"platinumlist|virginmegastore|ticketmaster|coca-cola-arena|etihadarena|dubaiopera", e["official_url"], re.I)
                                  or ((SINCE or e["id"] in GATE_IDS) and re.search(r"feverup\.com/m/\d+", e["official_url"], re.I))):
        # 24.12.2026 11:07 (część I): ten sam bilet Platinumlist bywa zapisany z numerem i bez („/event-tickets/110617/elvis-…” i
        # „/event-tickets/elvis-…”) – porównanie całego adresu tego nie widziało („Elvis, Opera & Christmas Magic” 27.12 i 9.01).
        _pls = re.search(r"platinumlist\.net/event-tickets/(?:\d+/)?([a-z0-9-]{6,})/?(?:[?#].*)?$", e["official_url"], re.I)
        _same_ticket = (db.get("events", {"select": "id,title,start_date,official_url,venue", "status": "eq.approved", "official_url": f"like.*platinumlist.net/event-tickets/*{_pls.group(1)}*", "limit": "20"})
                        if _pls else db.get("events", {"select": "id,title,start_date,venue", "status": "eq.approved", "official_url": f"eq.{e['official_url']}", "limit": "20"}))
        if _pls:
            _same_ticket = [o for o in _same_ticket if re.search(r"/event-tickets/(?:\d+/)?" + re.escape(_pls.group(1)) + r"/?(?:[?#].*)?$", o.get("official_url") or "", re.I)]
        for o in _same_ticket:
            # 17.12.2026: „Sotto La Neve – Christmas Dinner at L'Olivo” 25.12 i „Sotto La Neve Christmas Eve Dinner” 24.12 – ten sam bilet,
            # tytuły zbyt różne dla titles_match → wystarczy wspólne nietypowe słowo tytułu (tylko strony pojedynczego wydarzenia).
            # 22.12.2026: druga karta z datą, która już minęła, to wcześniejszy termin tego samego spektaklu (Furusiyya 12.12 → 9.01,
            # Sooryaputhran 3.12 → 26.12 przełożony), a nie błąd – nie zatrzymuj nowego terminu
            if o["start_date"] < __import__("datetime").date.today().isoformat():
                continue
            if o["id"] != e["id"] and o["start_date"] != e["start_date"] and (R.titles_match(o["title"], e["title"]) or (
                    e["id"] in GATE_IDS and re.search(r"/event-tickets/|/event/\d+/|/m/\d+", e["official_url"]) and (_twords(o["title"], e.get("venue")) & _twords(e["title"], e.get("venue"))))) \
                    and frozenset((o["id"], e["id"])) not in NOT_DUPES \
                    and (not o.get("venue") or not e.get("venue") or _same_venue(o.get("venue"), e.get("venue"))):
                # 1.01.2027 03:07 (część I): trasa The Laughter Factory (Emmanuel Sonubi) – jeden bilet Platinumlist, trzy terminy w trzech
                # RÓŻNYCH miejscach (Grand Millennium 15.01, Jumeirah Golf Estates 16.01, The Club 17.01). Po dopisaniu pinezki bramka
                # cofnęła z apki dobrą kartę 15.01. Inny dzień w INNYM miejscu to kolejny przystanek trasy, nie błąd daty.
                out("FAIL", "event", e["id"], e["title"], f"ten sam bilet co {o['id']} ({o['start_date']}) – jedna z dat jest błędna albo połącz w jedną kartę")
                break
    # 18.12.2026 03:07 (część I): strony „Meetup Sharjah / Ajman” pokazują wydarzenia grup z Dubaju – karta dostawała miasto strony
    # (3 karty 18.12: „Paint your Mood”, „The Pretty Little Evening”, „Strength & Core”; reguła address_city z 16.12 działa tylko,
    # gdy adres w polu venue kończy się nazwą emiratu). Grupa z „dubai” w adresie + karta w Szardży/Ajmanie → czeka na sprawdzenie miasta.
    _mg = re.search(r"meetup\.com/([^/]+)/events/", e.get("official_url") or "", re.I)
    if (e["id"] in GATE_IDS and _mg and re.search(r"(^|-)dubai(-|$)|^dubai", _mg.group(1), re.I) and e.get("city") in ("Sharjah", "Ajman")
            and not re.search(r"sharjah|ajman", f"{e.get('venue') or ''} {e.get('title') or ''} {_mg.group(1)}", re.I)):
        out("FAIL", "event", e["id"], e["title"], f"Meetup: grupa z Dubaju („{_mg.group(1)[:40]}”), a karta ma miasto {e['city']} – sprawdź adres na stronie wydarzenia")
    if (e.get("official_url") or "").split("?")[0] in MEETUP_PRIVATE:
        out("FAIL", "event", e["id"], e["title"], "wydarzenie prywatnej grupy Meetup – szczegóły i miejsce widzą tylko członkowie; nie dla każdego (odrzuć)")
    if e["id"] in MEETUP_ABROAD:
        out("FAIL", "event", e["id"], e["title"], "wydarzenie poza ZEA (adres na stronie Meetup jest w innym kraju)")
    # wydarzenie za granicą (Highlander: Mount Macedon w Australii, Ehmej w Libanie, wpisane jako Ras Al Khaimah – tester 26.11.2026)
    _txt = f"{e['title']} {e.get('venue') or ''}"
    # 17.12.2026: koncert w Carnegie Hall w Nowym Jorku z programu Abu Dhabi Festival wszedł jako Abu Zabi – miejsce za granicą w polu venue
    if (re.search(r"carnegie hall|\bnew york\b|\blondon, (uk|england)\b|, (usa|uk)\s*$|united states|united kingdom", e.get("venue") or "", re.I) and not re.search(UAE_RE, e.get("venue") or "", re.I)) or re.search(FOREIGN_RE, e.get("venue") or "", re.I) or (re.search(FOREIGN_RE, f"{e['title']} | {e.get('area') or ''}", re.I) and not re.search(UAE_RE, f"{e['title']} {e.get('venue') or ''} {e.get('area') or ''}", re.I)) or (re.search(GLOBAL_ORG_RE, e.get("official_url") or "", re.I)
                                             and not re.search(UAE_RE, f"{_txt} {e.get('description') or ''}", re.I)):
        out("FAIL", "event", e["id"], e["title"], "wydarzenie poza ZEA (miejsce za granicą albo globalny organizator bez miejsca w ZEA)")
    # 23.12.2026 (część I): wyjazd zagraniczny grupy Meetup ma jako „miejsce” punkt zbiórki w ZEA („The Lost City | Journey Across
    # Colombia” – Airport Terminal 3; „The Great Oman Getaway: A Salalah Eid Journey” – Abu Dhabi), więc reguła wyżej go nie widziała.
    elif re.search(r"meetup\.com/", e.get("official_url") or "", re.I) and re.search(FOREIGN_RE[:-3] + FOREIGN_TRIP_MORE + r")\b", e["title"], re.I):
        out("FAIL", "event", e["id"], e["title"], "wydarzenie poza ZEA (wyjazd zagraniczny grupy Meetup – w ZEA jest tylko punkt zbiórki)")
    # 24.12.2026 (część I): sześć źródeł „Meetup …” miało po automatycznej naprawie adres ogólny meetup.com/find/?source=EVENTS –
    # Meetup pokazuje wtedy wydarzenia z okolicy serwera bota (26 kart z Phoenix i Tempe w Arizonie zapisanych jako Ras Al Khaimah;
    # 18.12 West Des Moines w Iowa). Nazwa stanu/miasta USA w tytule, miejscu albo w adresie grupy, bez nazwy z ZEA → poza ZEA.
    # Karta, której link to sama strona wyszukiwarki Meetup, też nie jest wydarzeniem.
    elif re.search(r"meetup\.com/find/?(\?|$)", e.get("official_url") or "", re.I) or (
            re.search(r"meetup\.com/", e.get("official_url") or "", re.I)
            and re.search(US_PLACE_RE, f"{e['title']} {e.get('venue') or ''} {(e.get('official_url') or '').split('?')[0]}", re.I)
            and not re.search(UAE_RE, f"{e['title']} {e.get('venue') or ''}", re.I)):
        out("FAIL", "event", e["id"], e["title"], "wydarzenie poza ZEA (grupa Meetup z USA albo link do wyszukiwarki Meetup zamiast wydarzenia)")
    # ten sam spektakl rozbity na osobne karty dla każdego terminu („… 29/1”, „… 30/1”; „Peter Pan (9–10 Dec)” i „(11–12 Dec)”)
    _stem = SESSION_RE.sub("", e["title"]).strip(" –-")
    # (też identyczny tytuł w tym samym miejscu 1–3 dni później: Hansel & Gretel 9.12 i 10.12 jako dwie karty)
    same_venue = db.get("events", {"select": "id,title,start_date,venue", "status": "eq.approved", "city": f"eq.{e['city']}",
                                   "venue": f"eq.{e.get('venue')}", "start_date": f"gte.{(sd - dt.timedelta(days=7)).isoformat()}", "limit": "200"}) if e.get("venue") else []
    for o in same_venue:
        if o["start_date"] > (sd + dt.timedelta(days=7)).isoformat():
            continue
        if o["id"] != e["id"] and o.get("venue") == e.get("venue") and o["start_date"] != e["start_date"] and frozenset((o["id"], e["id"])) not in NOT_DUPES:
            _same = SESSION_RE.sub("", o["title"]).strip(" –-").lower() == _stem.lower()
            if (_same and _stem.lower() != e["title"].strip().lower()) or (o["title"].strip().lower() == e["title"].strip().lower()
                    and abs((dt.date.fromisoformat(o["start_date"]) - sd).days) <= 3):
                out("FAIL", "event", e["id"], e["title"], f"ten sam spektakl jako osobna karta na każdy termin: {o['id']} {o['start_date']} – połącz w jedną kartę (od–do)")
                break
    # ten sam event dwa razy pod trochę innym tytułem i z inną datą w tym samym miejscu („Tony Robbins BREAKTHROUGH” 24.04.2027
    # i „Tony Robbins Breakthrough 2027” z błędną datą 10–11.12 – tester A 27.11.2026): tytuł bez roku i wielkości liter
    if e.get("venue"):
        # pełna kontrola bazy 27.11.2026: „Phantom of the Opera Abu Dhabi” 17.04 vs „Phantom of the Opera” 10.03, „Andre/André Rieu”,
        # „Charlie and the Chocolate Factory” vs „…: The Musical”, „Youssou N'DOUR/N'Dour” – ten sam event, druga data błędna.
        # Inny zapis tytułu = inne źródło = duplikat z błędną datą -> FAIL (ukryte do sprawdzenia). Identyczny tytuł = cykl -> tylko WARN.
        import unicodedata
        def _norm(t):
            t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
            t = re.sub(r"\b(20\d\d|the musical|musical|live|in concert|the|in (abu dhabi|dubai|sharjah|al ain|ras al khaimah)|abu dhabi|dubai)\b|&|\band\b", " ", t)
            return re.sub(r"[^a-z0-9]", "", t)
        _vk = lambda v: re.sub(r"[^a-z]", "", (v or "").lower().split(",")[0].split("·")[0])[:12]
        if e["city"] not in _CITY_EV:
            _CITY_EV[e["city"]] = db.get("events", {"select": "id,title,start_date,end_date,venue,official_url", "status": "eq.approved", "city": f"eq.{e['city']}", "limit": "3000"})
        # „Riverdance 2027 at Etihad Arena in Abu Dhabi” = „Riverdance” (pełna kontrola 1.12.2026): końcówka „at <to samo miejsce>” nie zmienia eventu
        def _cut_at(t, v):
            m = re.search(r"\s(?:at|@)\s+(.+)$", t, re.I)
            return t[:m.start()] if m and _vk(v) and _vk(m.group(1))[:8] == _vk(v)[:8] else t
        # ta sama strona wydarzenia (Meetup / Platinumlist z numerem) i ten sam dzień = druga karta tego samego (joga Sunset Beach, vision board,
        # Rally Social Ride, Dance at the Park, sylwester w Liwa Village – tester A 17.12.2026); parametry „?recId=…” w linku ukrywały to wcześniej
        _ek = lambda u: (re.search(r"meetup\.com/.+/events/(\d{6,})", u or "") or re.search(r"platinumlist\.net/(?:\w\w/)?event-tickets/(\d{5,})", u or ""))
        if _ek(e.get("official_url")):
            for o in _CITY_EV[e["city"]]:
                if o["id"] != e["id"] and o["start_date"] == e["start_date"] and _ek(o.get("official_url")) and _ek(o["official_url"]).group(0).split("/")[-1] == _ek(e["official_url"]).group(0).split("/")[-1] and frozenset((o["id"], e["id"])) not in NOT_DUPES:
                    out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], f"ta sama strona wydarzenia i ten sam dzień co {o['id']} '{o['title'][:40]}' – druga karta tego samego, odrzuć słabszą")
                    break
        # część jednego programu jako osobna karta (tester 18.12.2026: The Green Planet ×3 z posta o „Festive Season”, seanse „This Could Be Anywhere: …”
        # obok festiwalu, wyścigi F1H2O obok „F1H2O … Week”). Program = inna karta w tym samym miejscu, 2–21 dni, obejmująca te daty.
        _igp = lambda u: (re.search(r"instagram\.com/(?:p|reel)/([\w-]+)", u or "") or [None, ""])[1]
        for o in _CITY_EV[e["city"]]:
            if o["id"] == e["id"] or not o.get("end_date") or not _vk(e.get("venue")) or _vk(o.get("venue")) != _vk(e.get("venue")) or frozenset((o["id"], e["id"])) in NOT_DUPES:
                continue
            _od = (dt.date.fromisoformat(o["end_date"]) - dt.date.fromisoformat(o["start_date"])).days
            if not (1 <= _od <= 21 and o["start_date"] <= e["start_date"] and (e.get("end_date") or e["start_date"]) <= o["end_date"] and (ed - sd).days < _od):
                continue
            _umb = bool(re.search(r"festive season|festival|\bweek\b|championship|wonderland|carnival", o["title"], re.I))
            _pre = e["title"].split(":")[0].strip().lower() if ":" in e["title"] else ""
            _codes = lambda s: set(re.findall(r"\b(?=\w*[a-z])(?=\w*\d)[a-z0-9]{4,}\b", (s or "").lower())) - {"2026", "2027"}
            if _umb and ((_igp(e.get("official_url")) and _igp(e.get("official_url")) == _igp(o.get("official_url")))
                         or (len(_pre) >= 10 and o["title"].lower().startswith(_pre)) or (_codes(e["title"]) & _codes(o["title"]))):
                out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], f"część programu, który ma już kartę: {o['id']} '{o['title'][:40]}' {o['start_date']}–{o['end_date']} – dopisz do opisu tamtej karty i odrzuć")
                break
        for o in _CITY_EV[e["city"]]:
            if o["id"] == e["id"] or o["start_date"] == e["start_date"] or _vk(o.get("venue")) != _vk(e.get("venue")) or frozenset((o["id"], e["id"])) in NOT_DUPES:
                continue
            if _norm(_cut_at(o["title"], o.get("venue"))) and _norm(_cut_at(o["title"], o.get("venue"))) == _norm(_cut_at(e["title"], e.get("venue"))):
                ov = o["start_date"] <= (e.get("end_date") or e["start_date"]) and e["start_date"] <= (o.get("end_date") or o["start_date"])
                gap = abs((dt.date.fromisoformat(o["start_date"]) - dt.date.fromisoformat(e["start_date"])).days)
                weekly = gap % 7 == 0  # cotygodniowe spotkania (Saturday Run, Sunday Padel) – osobne karty na każdy tydzień są OK
                lvl = "FAIL" if (o["title"].strip() != e["title"].strip() and not ov and not weekly) else "WARN"
                out(lvl, "event", e["id"], e["title"], f"ten sam event pod innym zapisem tytułu w tym samym miejscu: {o['id']} '{o['title'][:40]}' {o['start_date']} – jedna z dat jest błędna, sprawdź u organizatora")
                break
    # słowo WIELKIMI LITERAMI w tytule (BREAKTHROUGH, IMAGINARY … KRASOTA) – tester A 27.11.2026
    if re.search(r"\b[A-Z]{8,}\b", e["title"]):
        out("WARN", "event", e["id"], e["title"], "słowo WIELKIMI LITERAMI w tytule – zapisz normalnie")
    # tytuł z wyciętym separatorem (kilka spacji: „Yaw Owusu   Where The Tide Flows”) – stare wpisy sprzed poprawki w run.py (tester 27.11.2026)
    if re.search(r"\S {2,}\S", e["title"]):
        out("FAIL", "event", e["id"], e["title"], "tytuł z kilkoma spacjami (wycięty separator) – wstaw „ – ”")
    # separator „|” albo „\” w tytule (Alserkal „Faris Alshafar | Everybody…”, „Saturday Run \ Al Heera Beach” – tester B 27.11.2026)
    if re.search(r"\s[|\\]\s|\s[|\\]|[|\\]\s", e["title"]):
        out("FAIL", "event", e["id"], e["title"], "separator „|” lub „\\” w tytule – wstaw „ – ”")
    # kod fazy turnieju zamiast nazwy („Final: Winner of Q1 v Winner of Q2”, „Qualifier 1: Seed 1 vs Seed 2”) – tester B 30.11.2026
    if re.search(r"\bwinner of (q|sf|qf|match)\s?\d|\bseed \d+ vs\.? seed \d+|\bloser of (q|match)\s?\d", e["title"], re.I):
        out("WARN", "event", e["id"], e["title"], "tytuł z kodem fazy turnieju – wpisz nazwę turnieju (np. „DP World ILT20 Final”)")
    # zawody skoków rozbite na karty klas FEI („CSIJ-A Abu Dhabi”, „CSICh-A …”, „CSI1* …” – ten sam pokaz, te same dni) – tester A 2.12.2026
    # 22.12.2026 03:07 (część I): „Sharjah Nation Cup CSIOY / CSIYH1* / CSIO4* / CSI1* / CSIOJ” – 5 kart jednych zawodów (kod klasy na
    # KOŃCU tytułu, reguła z 2.12 patrzyła tylko na początek). Tytuł z kodem w nawiasie („… Show Jumping (CSIO4*)”) przechodzi.
    if re.match(r"^\s*(abu dhabi |[a-z]+ )?(fbma )?csi(o|ch|j|y|yh|u25|am)?\d?\*?(-[a-z]+)?\b", e["title"], re.I) \
            or re.search(r"\bcsi(o|ch|j|y|yh|u25|am)?(j|y|yh|ch)?\d?\*?(-[a-z]+)?\s*$", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "tytuł zaczyna się kodem klasy FEI (CSI…) – jedna karta na zawody z czytelnym tytułem, np. „Al Forsan International Show Jumping (CSI4*)”")
    # pakiet pobytu w hotelu jako wydarzenie („National Day Stay with …”) – tester B 30.11.2026
    # 20.12.2026: wspólna reguła card_rules.stay_pack (także „Getaway” / „Escape” w tytule i „resort stay”, „holiday stay” w opisie)
    if stay_pack(e["title"], e.get("description")):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], stay_pack(e["title"], e.get("description")))
    # godzina w tytule („Board game night …, 6 PM”) – godzina należy do pola start_time (tester B 27.11.2026)
    # także w nawiasie: „RAK NYE early fireworks at Manar Mall (8 pm)” (tester A 1.12.2026)
    if re.search(r",?\s\(?\d{1,2}(:\d{2})?\s?(am|pm)\)?\s*$", e["title"], re.I):
        out("WARN", "event", e["id"], e["title"], "godzina w tytule – przenieś do start_time")
    # nazwa konta Instagram zamiast nazwy artysty („arodes_ofc Race Weekend”, „mestiza.music”, „Camelphatmusic”) – tester A 29.11.2026
    if re.search(r"(?<![\w.])[a-z][a-z0-9]*[._][a-z0-9._]*[a-z]\b|\b[A-Za-z]{3,}(music|official|ofc)\b", e["title"]) and not re.search(r"\bvol\.|\bst\.|\bno\.|\bft\.|\bfeat\.", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "nazwa konta Instagram w tytule – wpisz nazwę artysty/wydarzenia")
    # promocja zakupowa centrum handlowego: atrakcja tylko za paragon / wydanie X AED w sklepach (Al Hamra Mall Festive Wonder, Al Jimi Mall Winter Carnival,
    # Bawadi Mall Winter Village – tester A 12.12.2026) – to kampania sprzedażowa, nie wyjście
    if re.search(r"\bspend(s|ing)? (aed|dhs?) ?\d+ (or more )?(at|in) (any )?(retail|store|shop|the mall)|shoppers spending|purchase receipt|present (a|your) (purchase )?receipt", e.get("description") or "", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "atrakcja centrum handlowego tylko za zakupy (paragon / wydaj X AED) – kampania sprzedażowa, nie wydarzenie; odrzuć")
    # jedzenie na wynos / produkt, pakiet, godziny otwarcia – to nie wyjście (Turkey Takeaway, Extended Park Hours – tester A 29.11.2026)
    # próbne biegi koni (kalendarz ERA) jako osobna karta na każdy bieg (tester 16.12.2026: „Trial 3 - Thoroughbred (Open)”)
    if re.search(r"^trial \d+\b.*(thoroughbred|arabian)", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "próbny bieg koni – nie wydarzenie dla widzów; odrzuć (dzień wyścigów to jedna karta)")
    # 22.12.2026 03:07 (część I): karnet sezonowy jako wydarzenie („Sharjah Sports Club Season Cards 2026 - 2027”) – produkt na wynos
    if re.search(r"\bseason (cards?|tickets?)\b", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "karnet sezonowy – produkt na wynos, nie wydarzenie; odrzuć")
    # tylko na zaproszenie / tort jako wydarzenie (tester 16.12.2026: Art @ Embassies, Signature Christmas Bûche de Noël)
    if re.search(r"\b(by invit(e|ation) only|invitation[- ]only)\b", f"{e['title']} {e.get('description') or ''}", re.I) or re.search(r"b[ûu]che de no[ëe]l|yule log", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "tylko na zaproszenie albo produkt (ciasto) – nie powód do wyjścia; odrzuć")
    # tester A 17.12.2026: karta bez nazwy przedstawienia (strona Theatre by QE2 pokazuje same daty), tylko dla posiadaczy rocznych karnetów,
    # wiek wzięty za cenę (Q-Tickets „Admission: 5+” → „From AED 5”), ciasto Galette des Rois
    if re.search(r"^(theatre )?show(,| on) \d{1,2}\b", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "tytuł bez nazwy przedstawienia (sama data) – wpisz nazwę ze strony biletów albo odrzuć")
    if re.search(r"\bannual pass[- ]?(members|holders)\b", f"{e['title']} {e.get('description') or ''}", re.I) or re.search(r"\bgalette des rois\b", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "tylko dla posiadaczy rocznych karnetów albo produkt (ciasto) – nie wyjście dla każdego; odrzuć")
    if "q-tickets" in (e.get("official_url") or "") and re.fullmatch(r"\s*(from )?(aed )?([1-9]|1\d|21)(\.0+)?( aed)?\s*", e.get("price_text") or "", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], f"cena '{e.get('price_text')}' z Q-Tickets to raczej wiek („Admission: 5+”) – sprawdź")
    # tester A 23.12.2026: rok następnego roku w tytule sylwestra 31.12 („New Year's Eve 2027: Al Wasl Dhow Cruise”, 6 kart) – czytelnik myśli, że to za rok
    _sd = str(e.get("start_date") or "")
    # tester A 25.12.2026: także bez słowa „NYE” w tytule („Under the Stars 2027 at BIBE Rooftop”, 31.12)
    if _sd[5:10] == "12-31" and _sd[:4].isdigit() and str(int(_sd[:4]) + 1) in e["title"]:
        out("WARN", "event", e["id"], e["title"], "sylwester 31.12 z rokiem następnego roku w tytule – usuń rok z tytułu")
    # tester A 25.12.2026: opłata startowa jeźdźców z uaeerf.ae (EntryFee AED 200) wzięta za cenę wstępu (Al Forsan National Show)
    if "uaeerf.ae" in (e.get("official_url") or "") and re.search(r"\d", e.get("price_text") or ""):
        out("WARN", "event", e["id"], e["title"], f"cena '{e.get('price_text')}' ze strony federacji jeździeckiej to opłata startowa jeźdźców, nie wstęp – usuń")
    # tester A 25.12.2026: stoisko urzędu z jego usługami (Nawafith 10, Ajman Municipality) i targi kawy B2B (Coffee Connect: „Trade & Business Networking”)
    if re.search(r"\b(discover|explore|learn about) (our|the (department|municipality|authority)'?s?) services\b|\btrade (and|&) business networking\b", f"{e['title']} {e.get('description') or ''}", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "stoisko z usługami urzędu albo targi B2B – nie powód do wyjścia; odrzuć")
    # tester A 23.12.2026: networking / pitch dla inwestorów jako wydarzenie (GCC Elite Investors Dinner) – B2B, nie wyjście dla ogółu
    if re.search(r"\binvestors? (dinner|summit|forum|networking)\b|\bpitch (presentations?|night)\b", f"{e['title']} {e.get('description') or ''}", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "spotkanie inwestorów / pitch (B2B) – nie powód do wyjścia; odrzuć")
    # opis o podpisie pod postem zamiast o wydarzeniu (tester 14.12 i 16.12.2026: „The caption is mostly atmospheric…”)
    if re.search(r"\bthe (caption|post|listing) (is|was|says|does|mentions|promises|invites|gives)\b", e.get("description") or "", re.I):
        out("WARN", "event", e["id"], e["title"], "opis mówi o poście / podpisie zamiast o wydarzeniu – przepisz")
    # 2.01.2027 03:07 (część I): „EVA Volley Term 2 Training Season” (4.01–4.07, 14 sal) – zapisy na semestr zajęć akademii to nie
    # wydarzenie, na które można pójść. Tytuł z „Term 2” / „Training Season” / „Academy Term” + termin dłuższy niż 60 dni = karta czeka.
    if re.search(r"\bterm \d\b|\btraining season\b|\bacademy (season|term)\b", e["title"] or "", re.I) and (ed - sd).days > 60 and (SINCE or e["id"] in GATE_IDS):
        out("FAIL", "event", e["id"], e["title"], "zapisy na semestr zajęć (akademia / szkółka) – nie wydarzenie; odrzuć")
    # tester A 19.12.2026: dzień otwarty uczelni (rekrutacja), targi B2B (Arabian Travel Market), karta z ogólnej listy kalendarza bez miejsca
    # (heartofrak.com/en/calendar: Festive Treasures, A World of Wonder, Little Makers' Recycled Tree, Light On The Silk Road), impreza w Tulum (Gitano)
    if re.search(r"\b(university|college|school|campus)\b.*\bopen day\b|\bopen day\b.*\b(university|college|campus)\b|\barabian travel market\b|^atm dubai\b|\b(idex|navdex|gulfood|arab health)\b|\bleadership\b.*\bseminar\b|\bseminar\b.*\bleadership\b", e["title"], re.I):  # tester A 26.12: IDEX/NAVDEX, seminarium AIM
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "dzień otwarty uczelni / targi branżowe – nie powód do wyjścia; odrzuć")
    if not (e.get("venue") or "").strip() and re.search(r"/(en/)?(calendar|events)/?$", e.get("official_url") or "", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "brak miejsca, a link to ogólna lista kalendarza – znajdź miejsce i stronę wydarzenia albo odrzuć")
    if re.search(r"\btulum\b", f"{e['title']} {e.get('description') or ''}", re.I) and re.search(r"gitano", f"{e['title']} {e.get('venue') or ''}", re.I):
        out("FAIL", "event", e["id"], e["title"], "Gitano w Tulum (Meksyk) – nie w ZEA; odrzuć")
    if race_part(e["title"]):   # 18.12.2026: 6 kart „… (Race 7)” z jednego wieczoru na Meydan
        out("FAIL", "event", e["id"], e["title"], race_part(e["title"]))
    if re.search(r"\bparking\s*$", e["title"] or "", re.I):   # 29.12.2026: „New Year's Eve Parking” (Coca-Cola Arena) – miejsce parkingowe to nie wyjście
        out("FAIL", "event", e["id"], e["title"], "sama usługa (parking), nie wydarzenie")
    if trials_day(e["title"], e.get("description")):   # 28.12.2026: „Jebel Ali Race Meeting” 30.12 – same próby (Trial 1–7), bez gonitw
        out("FAIL", "event", e["id"], e["title"], trials_day(e["title"], e.get("description")))
    # 20.12.2026: „delivery” nie dotyczy tytułu filmu „Kiki's Delivery Service” (pokaz w Cinema Akil odrzucony od razu jako „produkt na wynos”)
    if re.search(r"\b(take ?away|takeout|delivery(?! service\b)|hampers?|extended (park |opening )?hours|opening hours|pop-?up (shop|store|exhibition))\b", e["title"], re.I):
        out("FAIL", "event", e["id"], e["title"], "produkt na wynos / godziny otwarcia / sklep pop-up, nie wydarzenie")
    # zakupowe targi mody, abai, perfum, biżuterii (Sajaya, Ghabgat Sajaya, Latifa Al Ameri, Wa'ad Luxury, Emirates Perfumes and Oud, Jewels of Emirates,
    # Watch & Jewellery Middle East Show, Middle East Cosmetics Show – tester A 7.12) – sprzedaż, nie powód do wyjścia (zasada 2.12, tester A 5.12.2026)
    _SHOP_RE = r"\bsajaya\b|perfumes? (and|&) oud|\bjewel(le)?ry (middle east )?(show|exhibition)|\bjewels of emirates\b|\bwatch (and|&) jewel|\bluxury event\b|\b(fashion|abaya|modest fashion) (exhibition|showcase|show)\b|\b(cosmetics?|beauty) (show|expo|exhibition)\b"
    # 8.12.2026: trafienie tylko w opisie przy zawodach / festiwalu jedzenia to fałszywy alarm
    # (Fujairah International Arabian Horse Championship, Salon du Chocolat et de la Pâtisserie)
    if re.search(_SHOP_RE, e["title"], re.I) or (re.search(_SHOP_RE, e.get("description") or "", re.I)
            and not re.search(r"championship|\bcup\b|show jumping|\brace\b|chocolat|p[aâ]tisserie|food|festival", e["title"], re.I)):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "zakupowe targi (moda, abaje, perfumy, biżuteria) – sprzedaż, nie wydarzenie; odrzuć")
    # część większego wydarzenia jako osobna karta: sesje i turnieje „GITEX Global” (miejsce = targi), Pit Lane Walk tylko dla posiadaczy biletów GP (tester B 29.11.2026)
    _bigev = re.search(r",\s*(gitex global|abu dhabi grand prix|world art dubai|art dubai)\b", e.get("venue") or "", re.I)
    if (_bigev and _bigev.group(1).lower() not in e["title"].lower()) or re.search(r"\b(available|open|exclusive) (only )?to (all )?[\w\s-]{0,25}ticket[- ]?holders\b|\b(main|cyber|conference)[- ]stage (session|talk)", e.get("description") or "", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "część większego wydarzenia (sesja/turniej na targach, atrakcja tylko z biletem) – jedna karta głównego wydarzenia")
    # wydarzenie wyprzedane: „sold out” w opisie (Premium Car Track Day, Track Day – Novice, Yas Marina – tester A 10.12.2026)
    if re.search(r"\bsold[ -]?out\b", e.get("description") or "", re.I) and not re.search(r"\b(almost|nearly|before it)\b[^.]{0,20}sold[ -]?out|sell[s]? out fast", e.get("description") or "", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "opis mówi, że wydarzenie jest wyprzedane (sold out) – odrzucić")
    # oferta / nowe menu / otwarcie lokalu jako wydarzenie (Edge Walk Offer for UAE Nationals, Wagyu Menu Launch, House 49 Opening – tester B 29.11.2026)
    if re.search(r"\boffers?\b|menu launch|\bnew menu\b|\b(grand )?opening$", e["title"], re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "oferta / menu / otwarcie lokalu, nie wydarzenie – oferta do deals, lokal do places")
    # nazwa portalu biletowego albo powtórzona nazwa w polu miejsca („Umm Al Emarat Park, Virgin Megastore Tickets”) – tester A 29.11.2026
    if re.search(r"virgin megastore|platinumlist|ticketmaster|tickets?\b", e.get("venue") or "", re.I):
        out("WARN", "event", e["id"], e["title"], f"portal biletowy w polu miejsca: '{e.get('venue')}'")
    # miejsce sklejone z kilku lokali hotelu („Above Eleven, Lobby Lounge and Cucina, Marriott Resort…”, „The Croft, Observatory Lounge, …”) – tester A 3.12.2026
    if len([p for p in (e.get("venue") or "").split(",") if p.strip()]) >= 3 and re.search(r"\b(lounge|cucina|bar|restaurant|terrace)\b.*,.*\b(hotel|resort|marriott|hilton|rotana|sls|raffles)\b", e.get("venue") or "", re.I):
        out("WARN", "event", e["id"], e["title"], f"miejsce wygląda na listę kilku lokali hotelu: '{e.get('venue')}' – zostaw jeden lokal + hotel")
    # miejsce jako zastępczy tekst („Dubai (venue on the ticket page)”, TBA) – karta nie mówi, dokąd iść (tester A 1.12.2026)
    if re.search(r"venue on the ticket|see (the )?(ticket|website)|\btb[ac]\b|to be (announced|confirmed)", e.get("venue") or "", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], f"brak prawdziwego miejsca: '{e.get('venue')}' – wpisz lokal ze strony biletów")
    # opis o stronie portalu zamiast o wydarzeniu („Football match listed on the Platinumlist Abu Dhabi events page.” – tester A 30.11.2026;
    # „An event at Nahel Park listed on the Al Ain City Municipality events page” – tester A 7.12.2026)
    if re.search(r"\blisted on (the )?(platinumlist|virgin|ticketmaster|time ?out)|\blisted on the [\w\s]{0,40}events? (page|calendar)|\blink in (the )?bio\b", e.get("description") or "", re.I) or re.search(NOTE_PAT, e.get("description") or "", re.I) or NOTE_CLAUSE.search(e.get("description") or ""):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "opis mówi o portalu / „link in bio” zamiast o wydarzeniu – opisz wydarzenie ze strony organizatora")
    # tester A 9.12: atrakcje hotelu tylko dla gości hotelu (Rixos Bab Al Bahr: Wigilia, Boże Narodzenie, sylwester dla dzieci) – nie powód do wyjścia dla ogółu
    if re.search(r"\b(exclusively|only) for (in-?house|hotel|resort) guests\b|\b(in-?house|hotel|resort) guests only\b|\bfor in-?house guests\b", f"{e.get('title') or ''} {e.get('description') or ''}", re.I):
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "tylko dla gości hotelu – nie powód do wyjścia dla ogółu (odrzuć)")
    # brak opisu = nie wiadomo, o co chodzi (Ghostly Kisses, zgłoszenie 27.11.2026). Nowe pozycje: FAIL (ukryte do uzupełnienia), stare: WARN
    # 26.12.2026 03:07 (część I): opis skopiowany ze strony cyrylicą („Oleg Torbosov's lecture "Salvador Dali"”, Platinumlist) – karta czeka na opis po angielsku
    if not_english(e.get("description")) and (SINCE or e["id"] in GATE_IDS):
        out("FAIL", "event", e["id"], e["title"], "opis nie po angielsku – napisz 1–2 zdania po angielsku ze strony organizatora")
    if len((e.get("description") or "").strip()) < 40:
        out("FAIL" if (SINCE or e["id"] in GATE_IDS) else "WARN", "event", e["id"], e["title"], "brak opisu albo za krótki (<40 znaków) – dopisz 1–2 zdania ze strony organizatora")
    # promocje sklepów i centrów handlowych to nie wydarzenia (zasada właściciela; „12-Day Super Sale” w Reem Mall, 26.11.2026)
    if re.search(r"\b(super |mega |big |flash |mid[- ]season |year[- ]end |summer |winter |clearance )?sales?\b|\d+\s?% off|\bdiscounts?\b|\bshopping festival offers?\b", e["title"], re.I) \
            and not re.search(r"book (sale|fair)|garage sale|car boot|yard sale|charity", e["title"], re.I):
        out("FAIL", "event", e["id"], e["title"], "promocja/wyprzedaż, nie wydarzenie")
    # 25.12.2026 03:07 (część I): losowanie nagród w centrum handlowym („Winter Bonanza Prize Draw”) to promocja zakupowa, nie wyjście
    if re.search(r"\b(prize|lucky|raffle) draw\b", e["title"], re.I) and not re.search(r"charity|festival|gala", e["title"], re.I):
        out("FAIL", "event", e["id"], e["title"], "promocja/wyprzedaż, nie wydarzenie (losowanie nagród za zakupy)")
    # 25.12.2026 03:07 (część I): źródło „UAE Weekend Lovers (Meetup)” podało MINIONE wycieczki z 2026 r. (lista grupy pokazuje też stare),
    # a bot dopisał im rok 2027 – 4 weszły do apki, 6 czekało. Numery wydarzeń Meetup rosną z czasem: w grudniu 2026 nowe mają 316–318 mln,
    # tamte 312–314 mln. Stary numer + data za ponad 14 dni = karta czeka na sprawdzenie roku (cykliczne mają numer literowy – nie dotyczy).
    # 30.12.2026 03:07 (część I): post z Instagrama z grudnia 2026 („Topgolf Dubai / 31 December”, „21–23 December”) dostał rok 2027 –
    # „Topgolf Dubai New Year's Eve Party” 31.12.2027 i „Learning from the Impressionists” 21–23.12.2027 wisiały w apce (druga już minęła).
    # 2.01.2027 11:07 (część I): strona sezonu świątecznego hotelu (Rixos Bab Al Bahr, „daty bez roku”) po Nowym Roku oddała minione pozycje
    # z rokiem 2027 – „Snowflake Masquerade Kids Celebration” 31.12.2027 weszło do apki. Okazja świąteczna + data za ponad 300 dni = karta czeka.
    if (sd - today).days > 300 and (SINCE or e["id"] in GATE_IDS) and not re.search(r"instagram\.com/(p|reel|tv)/", e.get("official_url") or "") \
            and re.search(r"\b(christmas|xmas|santa|festive|new year|nye|masquerade|tree lighting|boxing day)\b", f"{e.get('title') or ''} {e.get('description') or ''}", re.I) \
            and not re.search(r"\b20(2[7-9]|3\d)\b", e.get("title") or ""):
        out("FAIL", "event", e["id"], e["title"], f"okazja świąteczna z datą {e['start_date']} za ponad 300 dni – to może być minione wydarzenie z dopisanym rokiem (strona sezonowa bez roku); sprawdź rok na stronie")
    # Konta zapowiadają najbliższe tygodnie: data za ponad 300 dni przy linku do posta = karta czeka na sprawdzenie roku.
    if re.search(r"instagram\.com/(p|reel|tv)/", e.get("official_url") or "") and (sd - today).days > 300 and (SINCE or e["id"] in GATE_IDS):
        out("FAIL", "event", e["id"], e["title"], f"data {e['start_date']} za ponad 300 dni przy poście z Instagrama – to może być tegoroczne albo minione wydarzenie z dopisanym rokiem; sprawdź datę w poście")
    # 30.12.2026 03:07 (część I): koncert Diljita Dosanjha przeniesiony z 31.12.2026 na 27.11.2027 wrócił ze starą datą ze strony Visit
    # Abu Dhabi (karta z nowym terminem już była). Ten sam tytuł w tym samym mieście + istniejąca karta mówi o przeniesieniu = stara data.
    if SINCE or e["id"] in GATE_IDS:
        try:
            _same_t = db.get("events", {"select": "id,title,start_date,description", "status": "eq.approved", "city": f"eq.{e['city']}", "title": f"eq.{e['title']}", "limit": "5"})
        except Exception:
            _same_t = []
        for _o in _same_t:
            if (_o["id"] != e["id"] and _o["start_date"] > e["start_date"]
                    and re.search(r"\b(moved from|postponed from|rescheduled from|originally (planned|scheduled|set) for|new date)\b", _o.get("description") or "", re.I)):
                out("FAIL", "event", e["id"], e["title"], f"możliwy duplikat: {_o['id']} '{_o['title'][:50]}' {_o['start_date']} – wydarzenie przeniesione, ta karta ma starą datę")
    _mu = re.search(r"meetup\.com/[^/]+/events/(\d{9})\b", e.get("official_url") or "")
    if _mu and int(_mu.group(1)) < MEETUP_OLD_ID and (sd - today).days > 14 and (SINCE or e["id"] in GATE_IDS):
        out("FAIL", "event", e["id"], e["title"], f"stary numer wydarzenia Meetup ({_mu.group(1)}) przy dacie {e['start_date']} – to może być minione wydarzenie z dopisanym rokiem; sprawdź datę na stronie")
    # 25.12.2026 03:07 (część I): cotygodniowy brunch zapisany już jako OFERTA wrócił z Platinumlist jako wydarzenie na 2 miesiące
    # („Nautiluna Seafood Night Brunch in Marriott Marquis Dubai Creek”, drugi raz po zdjęciu) – apka pokazywała go codziennie.
    if (ed - sd).days >= 14 and (SINCE or e["id"] in GATE_IDS):
        for o in _city("deals", "id,title,venue", e["city"]):
            _dt = _nt(o.get("title"))
            if len(_dt) >= 14 and _nt(e["title"]).startswith(_dt) and _same_venue(o.get("venue"), e.get("venue")) or \
                    (len(_dt) >= 14 and _nt(e["title"]).startswith(_dt) and _vnorm(e.get("venue")) and _vnorm(e.get("venue")) in _vnorm(o.get("venue"))):
                out("FAIL", "event", e["id"], e["title"], f"to samo co stała oferta: {o['id']} '{(o.get('title') or '')[:50]}' – cotygodniowa oferta jest już w ofertach")
                break
        # 26.12.2026 03:07 (część I): reguła wyżej wymaga tytułu zaczynającego się jak tytuł oferty i nie złapała powrotów z Platinumlist:
        # „Brunch at Bisou Bisou by FIVE LUXE JBR” (oferta „Bisou Bisou Brunch”, ten sam link biletu) i „Sana Sunday Brunch in Dubai”
        # (oferta „SANA Sundays Brunch”) – oba drugi raz. Teraz także: (a) ten sam link co zatwierdzona oferta z dniem tygodnia,
        # (b) ten sam rodzaj oferty w obu tytułach (brunch, roast, ladies night…) + wspólne słowo nazwy + wspólne słowo miejsca.
        else:
            for o in _deals_full(e["city"]):
                if not o.get("days_of_week") or frozenset((o["id"], e["id"])) in NOT_DUPES:
                    continue
                _mo, _me = _OFFER_W.search(o.get("title") or ""), _OFFER_W.search(e["title"])
                _samelink = bool(e.get("official_url")) and "instagram.com" not in e["official_url"] and _ukey(o.get("official_url")) == _ukey(e["official_url"])
                # wspólne słowo musi być nazwą LOKALU (człon miejsca oferty przed przecinkiem), nie hotelu – inaczej dwa brunche w jednym hotelu by się zlewały
                _sameoffer = bool(_mo and _me and _mo.group(1).lower()[:5] == _me.group(1).lower()[:5]
                                  and (_otok(o.get("title")) & _otok(e["title"]) & _otok((o.get("venue") or "").split(",")[0]) & _otok(e.get("venue"))))
                if _samelink:   # pewne → odrzucane od razu (SURE_REJECT)
                    out("FAIL", "event", e["id"], e["title"], f"to samo co stała oferta: {o['id']} '{(o.get('title') or '')[:50]}' – cotygodniowa oferta jest już w ofertach (ten sam link)")
                    break
                if _sameoffer:  # do sprawdzenia → karta czeka
                    out("FAIL", "event", e["id"], e["title"], f"możliwy powrót stałej oferty jako wydarzenie: {o['id']} '{(o.get('title') or '')[:50]}' (ten sam rodzaj, nazwa lokalu i miejsce) – sprawdź, czy to nie cotygodniowa oferta")
                    break
    # 1.01.2027 11:07 (część I): cotygodniowa oferta wróciła jako JEDNODNIOWE wydarzenie – „Lost at Bohemia: Ladies Day” (piątek 1.01,
    # strona FIVE: „Every Friday from 1PM”), choć oferta „LOST at Bohemia Ladies Day” (piątki) była w apce. Reguły z 25–26.12 patrzą
    # tylko na wydarzenia trwające 14+ dni. Teraz: wydarzenie 1-dniowe w dniu tygodnia zatwierdzonej oferty z tego samego miasta
    # i tym samym tytułem (bez znaków) → „to samo co stała oferta” (odrzucane od razu); tytuł tylko zaczynający się jak tytuł oferty
    # → karta czeka. Wydania specjalne („LOST at Bohemia – Christmas Special”) mają inny tytuł i przechodzą.
    if (ed - sd).days <= 1 and (SINCE or e["id"] in GATE_IDS):
        _dow, _et = (sd.weekday() + 1) % 7, _nt(e["title"])
        for o in _deals_full(e["city"]):
            _dt = _nt(o.get("title"))
            if len(_dt) < 14 or _dow not in (o.get("days_of_week") or []) or frozenset((o["id"], e["id"])) in NOT_DUPES:
                continue
            if _et == _dt:
                out("FAIL", "event", e["id"], e["title"], f"to samo co stała oferta: {o['id']} '{(o.get('title') or '')[:50]}' – cotygodniowa oferta jest już w ofertach (ten sam tytuł, dzień tygodnia oferty)")
                break
            if _et.startswith(_dt) or (len(_et) >= 14 and _dt.startswith(_et)):
                out("FAIL", "event", e["id"], e["title"], f"możliwy powrót stałej oferty jako wydarzenie: {o['id']} '{(o.get('title') or '')[:50]}' (podobny tytuł w dniu tygodnia oferty) – sprawdź, czy to nie cotygodniowa oferta")
                break
    # długie wydarzenie, które jest stałym miejscem z apki (La Perle jako miejsce i jako „wydarzenie do 31.12”, zgłoszenie 26.11.2026)
    if (ed - sd).days >= 14:
        for o in _city("places", "id,name", e["city"]):
            nm = (o["name"] or "").strip()
            if len(nm) >= 6 and re.match(re.escape(nm) + r"\b", e["title"], re.I) and frozenset((o["id"], e["id"])) not in NOT_DUPES:
                out("FAIL", "event", e["id"], e["title"], f"to samo co stałe miejsce: {o['id']} '{nm}'")
                break
    check_link("event", e["id"], e["title"], e.get("official_url"), True)
    oks += 1

for d in {x["id"]: x for x in deals}.values():
    if d["status"] not in ("approved", "pending") or (not SINCE and d["status"] != "approved"):
        continue
    if not d.get("price_text") and not d.get("start_time"):
        out("FAIL", "deal", d["id"], d["title"], "oferta bez ceny i bez godziny")
    if d.get("city") not in CITIES:
        out("FAIL", "deal", d["id"], d["title"], f"miasto spoza listy: {d.get('city')}")
    # 25.12.2026 03:07 (część I): „Urban Staycation” (Anantara Downtown) – pakiet noclegowy jako oferta; pobyt w hotelu to nie wyjście z domu
    if re.search(r"\bstaycations?\b|\bstay package\b|\bovernight stay\b", d["title"], re.I) and (SINCE or d["id"] in GATE_IDS):
        out("FAIL", "deal", d["id"], d["title"], "pakiet pobytu w hotelu (staycation) – nie oferta na wyjście (odrzuć)")
    # 2.01.2027 03:07 (część I): „Half-Board Dine Around Package” (NH Collection Ibn Battuta: „Hotel stay with daily breakfast…”) –
    # pakiet noclegowy bez słowa „staycation” w tytule. Wyżywienie w cenie pokoju albo „hotel stay” w opisie = pobyt, nie wyjście.
    if (re.search(r"\bhalf[- ]board\b|\bfull[- ]board\b|\bdine[- ]around package\b", d["title"] or "", re.I)
            or re.search(r"\bhotel stay\b|\bper room per night\b", d.get("details") or "", re.I)) and (SINCE or d["id"] in GATE_IDS):
        out("FAIL", "deal", d["id"], d["title"], "pakiet pobytu w hotelu (wyżywienie w cenie pokoju) – nie oferta na wyjście (odrzuć)")
    # brak miejsca albo urwana nazwa („Dubai Marina)”): karta nie mówi, gdzie to jest (tester A 28.11 – Cargo, Crafty Fox, Nuri)
    _v = (d.get("venue") or "").strip()
    if not _v or _v.count("(") != _v.count(")"):
        out("FAIL" if (SINCE or d["id"] in GATE_IDS) else "WARN", "deal", d["id"], d["title"], f"brak miejsca albo urwana nazwa miejsca: '{_v}'")
    # nazwa agregatora ofert w polu miejsca („Il Forno, Dubai Daily Deals”, sam „Dubai Daily Deals” bez lokalu) = oferta tylko z portalu,
    # niepotwierdzona u lokalu; często też złe miasto (Longbeach Campground w RAK jako Dubaj) – tester A 30.11.2026
    if re.search(r"daily deals|time ?out|what'?s ?on|cobone|groupon|lovin|curly ?tales|best bites|yalla", _v, re.I):
        out("FAIL" if (SINCE or d["id"] in GATE_IDS) else "WARN", "deal", d["id"], d["title"], f"agregator/portal w polu miejsca: '{_v}' – potwierdź u lokalu i wpisz sam lokal")
    # opis wskazuje inny emirat niż pole miasta (Beachfront Glamping … in Ras Al Khaimah jako Dubaj – tester A 30.11.2026)
    _other = [c for c in CITIES if c != d.get("city") and re.search(r"\bin " + re.escape(c) + r"\b", d.get("details") or "", re.I)]
    if _other and not re.search(r"\bin " + re.escape(d.get("city") or "~") + r"\b", d.get("details") or "", re.I):
        out("WARN", "deal", d["id"], d["title"], f"opis mówi o innym mieście ({_other[0]}), a pole miasta to {d.get('city')}")
    same = _city("deals", "id,title,venue", d["city"])
    for o in same:
        if o["id"] != d["id"] and R.norm(o.get("venue") or "")[:20] == R.norm(d.get("venue") or "")[:20] and R.titles_match(o["title"], d["title"]):
            out("FAIL", "deal", d["id"], d["title"], f"możliwy duplikat: {o['id']} '{o['title'][:50]}'")
    # oferta tylko z przewodnika/portalu, bez strony lokalu, albo z dopiskiem „confirm before you go” = niepotwierdzona (27.11.2026)
    if (not (d.get("official_url") or "").strip() and re.search(r"time ?out|yalla|what'?s ?on|the national|kidzapp|best bites|cobone|groupon|curly ?tales", d.get("source_name") or "", re.I)) \
            or re.search(r"confirm before you go|sources differ|listed (in )?20\d\d", f"{d.get('details') or ''} {d.get('price_text') or ''}", re.I):
        out("FAIL", "deal", d["id"], d["title"], "niepotwierdzona u lokalu (tylko portal / stara lista) – potwierdź na stronie lub IG lokalu")
    # oferta sezonowa (miesiąc / pora roku w tytule) bez daty końca – zostanie po sezonie (tester B 28.11: „October & November Family Staycation”)
    if re.search(r"\b(january|february|march|april|may|june|july|august|september|october|november|december|summer|winter|spring|autumn)\b", d["title"], re.I) \
            and "valid_until" in d and not d.get("valid_until"):
        out("WARN", "deal", d["id"], d["title"], "oferta sezonowa bez daty końca (valid_until) – sprawdź, do kiedy obowiązuje")
    check_link("deal", d["id"], d["title"], d.get("official_url"), False)
    oks += 1

# pary sprawdzone ręcznie: podobne nazwy, ale to różne miejsca (audit/qa_not_dupes.txt: "id1 id2 # opis")
for p in {x["id"]: x for x in places}.values():
    if p["status"] not in ("approved", "pending") or (not SINCE and p["status"] != "approved"):
        continue
    same = _city("places", "id,name", p["city"])
    for o in same:
        if o["id"] != p["id"] and frozenset((o["id"], p["id"])) not in NOT_DUPES and R.titles_match(o["name"], p["name"]):
            out("FAIL", "place", p["id"], p["name"], f"możliwy duplikat: {o['id']} '{o['name'][:50]}'")
    # 24.12.2026: wycieczka od sprzedawcy biletów (źródło „Tour seller list”) nie ma innej strony niż bilet – kontrola ukryła 25 kart
    # (Ticket Fairy) i Yas Marina Circuit Venue Tour, gdy tylko zmieniono w nich cokolwiek.
    _tour = (p.get("source_name") or "").startswith("Tour seller list") and re.search(r"ticketfairy\.com/event/|tiqets\.com/|viator\.com/tours/|getyourguide\.com/", p.get("official_url") or "")
    if not _tour:
        check_link("place", p["id"], p["name"], p.get("official_url"), False)
    elif link_state(p["official_url"]) in (404, 410):
        out("FAIL", "place", p["id"], p["name"], f"martwy link: {p['official_url']}")
    # 2.01.2027 03:07 (część I): „Bedouin Oasis Desert Chalets for Two” (Ticket Fairy: „Spend a night in the desert in a chalet…”) –
    # nocleg sprzedawany jak wycieczka. Nazwa z domkiem/willą + nocleg w opisie = pakiet pobytu, nie miejsce na wyjście.
    if re.search(r"\b(chalets?|villas?|cabins?|lodges?)\b", p.get("name") or "", re.I) and re.search(r"\bspend a night\b|\bovernight\b|\bper night\b|\bcheck-?in\b", p.get("description") or "", re.I) \
            and (SINCE or p["id"] in GATE_IDS):
        out("FAIL", "place", p["id"], p["name"], "pakiet pobytu (nocleg w domku / willi) – nie miejsce na wyjście (odrzuć)")
    # wycieczka szkolna (Arabian Adventures „/school-trips/”) jako miejsce dla zwiedzających – tester A 10.12.2026
    if re.search(r"/school-trips?/", p.get("official_url") or "", re.I):
        out("FAIL" if SINCE or p["id"] in GATE_IDS else "WARN", "place", p["id"], p["name"], "wycieczka szkolna (School Trips) – nie dla zwiedzających")
    oks += 1

for tbl, ids in GATE.items():
    for i in ids:
        if i in failed:
            print(f"QA|HELD|{tbl}|{i}|nie przeszło kontroli – zostaje niewidoczne (pending)")
        else:
            # tylko gdy nadal „pending” – nie przywracamy pozycji odrzuconych w międzyczasie przez przegląd (zgoda właściciela 29.11.2026)
            db.update(tbl, {"id": i, "status": "pending"}, {"status": "approved"})
            print(f"QA|PASSED|{tbl}|{i}|przeszło kontrolę – widoczne w apce (jeśli nadal czekało)")
print(f"QA|SUMMARY|checked {oks}|fail {fails}|warn {warns}|back to pending {len(fixed)}")
# w trybie botów błąd już naprawiony (pozycja ukryta) – run nie jest czerwony; ręczne dodanie – czerwony, poprawiam od razu
# zatrzymane przez kontrolę (ukryte do poprawy) to nie awaria – bez czerwonego wyniku i e-maila (decyzja właściciela 27.11.2026);
# czerwono tylko, gdy błąd został, a nic go nie ukryło (przegląd bez QA_FIX)
sys.exit(1 if fails and not FIX else 0)
