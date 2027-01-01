"""OutToday: eventy z postów na Instagramie oficjalnych kont (hotele, areny, muzea, organizatorzy).

1. Czyta najnowsze posty kont z sources/instagram.json przez oficjalne Instagram Graph API (business_discovery).
2. Pomija posty już przeczytane (tabela bot_pages) i starsze niż 30 dni.
3. AI (Haiku) wypisuje eventy WYŁĄCZNIE z opisu posta, z dosłownymi cytatami; program sprawdza każdy cytat.
4. Każdy event z Instagrama trafia jako 'pending' (do zatwierdzenia w porannym mailu). Bez daty = pomijany.

Uruchomienie: python bot/instagram.py [--limit 80] [--dry-run]
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402
import hotels as H  # noqa: E402

G = "https://graph.facebook.com/v21.0"
MAX_AGE_DAYS = 30
POSTS_PER_ACCOUNT = 12
DORMANT_DAYS = 60
HINT = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\b\d{1,2}(st|nd|rd|th)\b|\b\d{1,2}[./]\d{1,2}\b|"
                  r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*day\b|tonight|this weekend|aed|tickets?|book now|\bpm\b", re.I)


# Oszczędność: jeden odczyt AI na post. Event tylko przy konkretnej dacie; oferta stała (co tydzień itp.) – tylko oferty.
_M = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
# 2.01.2027: miasto za granicą jako miejsce wydarzenia w poście („📍 Cinema Ain, Amman”, „…, Amman” na końcu linii)
_ABROAD_CITY = r"(amman|beirut|cairo|riyadh|jeddah|doha|muscat|kuwait city|manama(?!,? ?ajman)|istanbul|london|paris|mumbai|karachi)"
ABROAD_LOC = re.compile(r"(📍[^\n]{0,60}\b" + _ABROAD_CITY + r"\b|,[ \t]*" + _ABROAD_CITY + r"[ \t]*(\n|$|[.!]))", re.I)
UAE_WORD = re.compile(r"\b(dubai|abu dhabi|sharjah|ajman|fujairah|ras al khaimah|umm al quwain|al ain|uae|emirates|alserkal|saadiyat|yas island|khor ?fakkan|kalba|hatta)\b", re.I)
DATE_HINT = re.compile(r"\b\d{1,2}(st|nd|rd|th)?\s*(-|–|to|&)?\s*(\d{1,2}(st|nd|rd|th)?\s*)?" + _M + r"\b|\b" + _M +


                       r"\.?\s+\d{1,2}(st|nd|rd|th)?\b|\b\d{1,2}[./]\d{1,2}([./]\d{2,4})?\b|\btonight\b|\btomorrow\b|this (weekend|friday|saturday|sunday)", re.I)
RECUR = re.compile(r"\bevery\b|\bweekly\b|\bdaily\b|\beach\b|\b(mon|tues|wednes|thurs|fri|satur|sun)days\b|all week|7 days", re.I)

# 4.12.2026 (Bartosz: „tak”): daty po arabsku też liczą się jako data w opisie
AR_DATE = re.compile(r"يناير|فبراير|مارس|أبريل|ابريل|مايو|يونيو|يوليو|أغسطس|اغسطس|سبتمبر|أكتوبر|اكتوبر|نوفمبر|ديسمبر|"
                     r"الاثنين|الثلاثاء|الأربعاء|الخميس|الجمعة|السبت|الأحد|[٠-٩]{1,2}\s*/\s*[٠-٩]{1,2}")

# --- 4.12.2026 (decyzja Bartosza „tak”): CZYTANIE PLAKATÓW ---
# Konta (urzędy, hotele, organizatorzy) podają datę, godzinę i miejsce na GRAFICE, a pod postem piszą „Join us!” albo po arabsku.
# Gdy opis nie ma daty, AI (ten sam model, z obrazem) przepisuje tekst z plakatu; przepisany tekst dokleja się do opisu
# i idzie dalej zwykłą drogą (cytaty sprawdzane są wobec opisu + tekstu z plakatu). Limit: MAX_POSTERS obrazków na przebieg
# (~0,003–0,004 USD za obrazek, ok. 0,40 USD na noc).
PSTATS: dict = {}  # konto -> [przeczytane plakaty, nowe pozycje z plakatów] – statystyka opłacalności (Bartosz 4.12)
POSTER_STATS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit", "ig_poster_stats.csv")
VENUE_STOP = {"dubai", "abu", "dhabi", "sharjah", "ajman", "ras", "al", "khaimah", "fujairah", "uae", "the", "hotel", "resort", "beach",
              "restaurant", "bar", "lounge", "club", "and", "by", "at", "spa", "island", "mall", "city", "official", "ae", "dxb", "auh"}
MATCH = os.environ.get("IG_MATCH", "").strip()
MAX_POSTERS = int(os.environ.get("IG_MAX_POSTERS", "200"))  # 11.12.2026 (Bartosz „tak, masz to włączyć”): 120 → 200
# 11.12.2026: hotele wrzucają cały świąteczny program jako karuzelę (10–15 zdjęć) z opisem „Discover our festive calendar”.
# Gdy opis wygląda na program, czytamy do CAROUSEL_MAX zdjęć karuzeli (wcześniej tylko pierwsze), nawet jeśli opis ma datę.
CAROUSEL_MAX = int(os.environ.get("IG_CAROUSEL_MAX", "8"))
CAL_HINT = re.compile(r"calendar|programme|program\b|schedule|line-?up|festive|what'?s on|happenings|season|agenda|"
                      r"swipe|events? (this|for|at)|برنامج|جدول|فعاليات", re.I)
POSTER_PROMPT = ("Transcribe ALL text visible on this Instagram image exactly as written, line by line (titles, dates, times, "
                 "venue, prices, phone numbers). For every Arabic line, write the Arabic text and then an English translation "
                 "in square brackets, keeping numbers and dates exact. Do not add anything that is not on the image. "
                 "If the image has no readable text, answer NO TEXT.")


def poster_url(p: dict) -> str | None:
    t = p.get("media_type")
    if t == "IMAGE":
        return p.get("media_url")
    if t == "VIDEO":
        return p.get("thumbnail_url")
    if t == "CAROUSEL_ALBUM":
        for ch in ((p.get("children") or {}).get("data") or []):
            if ch.get("media_type") == "IMAGE" and ch.get("media_url"):
                return ch["media_url"]
    return None


def carousel_urls(p: dict, n: int) -> list:
    if p.get("media_type") != "CAROUSEL_ALBUM":
        return []
    return [ch["media_url"] for ch in ((p.get("children") or {}).get("data") or [])
            if ch.get("media_type") == "IMAGE" and ch.get("media_url")][:n]


def read_poster(client, url: str, usage: dict) -> str:
    import base64
    try:
        r = requests.get(url, timeout=30)
        if r.status_code != 200 or len(r.content) < 2000:
            return ""
        mt = (r.headers.get("content-type") or "image/jpeg").split(";")[0]
        if mt not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
            mt = "image/jpeg"
        resp = client.messages.create(model=R.MODEL, max_tokens=900, messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": mt, "data": base64.b64encode(r.content).decode()}},
            {"type": "text", "text": POSTER_PROMPT}]}])
    except Exception as e:
        print(f"   [plakat] błąd: {type(e).__name__}: {str(e)[:120]}")
        return ""
    usage["input"] += resp.usage.input_tokens
    usage["output"] += resp.usage.output_tokens
    usage["calls"] += 1
    usage["posters"] = usage.get("posters", 0) + 1
    try:
        R.cachefix.add_cost(resp.usage.input_tokens, resp.usage.output_tokens)
    except Exception:
        pass
    txt = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
    return "" if not txt or txt.upper().startswith("NO TEXT") else txt


OFFER_HINT = re.compile(r"brunch|happy hour|ladies|business lunch|set menu|breakfast|day pass|pool pass|beach pass|staycation|"
                        r"quiz|unlimited|free.?flow|\bdeal\b|offer|aed|dhs", re.I)


def ig_user_id(tok: str) -> str:
    r = requests.get(f"{G}/me/accounts", params={"fields": "instagram_business_account{id}", "access_token": tok}, timeout=30).json()
    for pg in r.get("data", []):
        ig = (pg.get("instagram_business_account") or {}).get("id")
        if ig:
            return ig
    raise SystemExit(f"Brak konta Instagram przy stronie Facebook: {str(r)[:300]}")


_waited: dict = {}
_usage = {"calls": 0, "max": 0}


def _pace(resp) -> None:
    """14.12.2026: tempo według nagłówka X-App-Usage (procent limitu aplikacji: liczba zapytań, czas CPU, czas łączny).
    Zamiast uderzać w limit i czekać po 20 min (2 noce przerwane po 350 min), bot zwalnia, zanim limit się skończy."""
    try:
        u = json.loads(resp.headers.get("x-app-usage") or "{}")
    except ValueError:
        u = {}
    m = max([int(v) for v in u.values() if isinstance(v, (int, float))] or [0])
    _usage["calls"] += 1
    _usage["max"] = m
    if _usage["calls"] % 25 == 0:
        print(f"[limit Instagrama] zużycie {u} po {_usage['calls']} zapytaniach", flush=True)
    if m >= 90:
        time.sleep(300)
    elif m >= 75:
        time.sleep(60)
    elif m >= 50:
        time.sleep(12)


def recent_posts(tok: str, ig: str, username: str) -> tuple[dict | None, str]:
    fields = (f"business_discovery.username({username})"
              f"{{username,name,followers_count,media.limit({POSTS_PER_ACCOUNT}){{caption,timestamp,permalink,media_type,media_url,thumbnail_url,children{{media_type,media_url}}}}}}")
    for tries in range(4):
        r = {"error": {"message": "brak odpowiedzi"}}
        for attempt in range(3):
            try:
                resp = requests.get(f"{G}/{ig}", params={"fields": fields, "access_token": tok}, timeout=40)
                _pace(resp)
                r = resp.json()
                break
            except (requests.RequestException, ValueError) as e:
                time.sleep(5 * (attempt + 1))
                r = {"error": {"message": str(e)}}
        if "error" not in r:
            return r.get("business_discovery"), ""
        msg = r["error"].get("message", "błąd")
        if "request limit" not in msg:
            return None, msg[:160]
        # limit mimo tempa: krótsze, powtarzane czekanie (10 min, do 3 razy), zamiast jednego 20-min i pominięcia konta
        print(f"[limit Instagrama] czekam 10 min przy @{username} (próba {tries + 1})", flush=True)
        time.sleep(600)
    return None, msg[:160]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=500, help="ile kont")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--redo", action="store_true", help="przeczytaj ponownie posty z ostatnich 30 dni")
    ap.add_argument("--only", default="", help="tylko te konta (po przecinku)")
    ap.add_argument("--active", type=int, default=0, help="tylko N najaktywniejszych kont (przebieg w południe)")
    a = ap.parse_args()
    tok = os.environ["IG_ACCESS_TOKEN"].strip()
    accounts = json.load(open(os.path.join(os.path.dirname(__file__), "..", "sources", "instagram.json")))["accounts"]
    if a.only:
        want = {x.strip().lstrip("@").lower() for x in a.only.split(",") if x.strip()}
        accounts = [x for x in accounts if x["username"].lower() in want]
    # --- REGUŁA (25.11.2026, decyzja właściciela): KONTA UŚPIONE ---
    # Konto, które nic nie daje, czytamy raz w tygodniu (w poniedziałek) zamiast codziennie:
    #  a) jego najnowszy post jest starszy niż 30 dni (bot i tak nie czyta starszych postów), albo
    #  b) jest na liście od co najmniej 60 dni i przez 60 dni nie dało ani jednego wydarzenia ani oferty.
    # Stan kont: audit/ig_state.json (first = od kiedy na liście, last_post = data najnowszego posta).
    state_path = os.path.join(os.path.dirname(__file__), "..", "audit", "ig_state.json")
    try:
        state = json.load(open(state_path))
    except Exception:
        state = {}
    today0 = R.today_uae()
    last_yield: dict = {}
    try:
        db0 = R.DB(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"].strip())
        for t in ("events", "deals"):
            for r in db0.get(t, {"select": "source_name,created_at", "source_name": "like.*Instagram bot*", "limit": "40000"}):
                k = R.src_key(r.get("source_name"))
                if k.startswith("ig:"):
                    last_yield[k[3:]] = max(last_yield.get(k[3:], ""), (r.get("created_at") or "")[:10])
    except Exception as e:
        print(f"[konta uśpione] nie mogę policzyć wyników kont ({e}) – czytam wszystkie")
        last_yield = None

    def dormant(u: str) -> bool:
        if last_yield is None:
            return False
        st = state.get(u.lower()) or {}
        ago = lambda d: (today0 - dt.date.fromisoformat(d)).days
        if st.get("last_post") and ago(st["last_post"]) > MAX_AGE_DAYS:
            return True
        ly = last_yield.get(u.lower())
        return bool(st.get("first")) and ago(st["first"]) >= DORMANT_DAYS and (not ly or ago(ly) >= DORMANT_DAYS)

    for x in accounts:
        state.setdefault(x["username"].lower(), {"first": today0.isoformat()})
    if not a.only and not a.redo and today0.weekday() != 0:   # poniedziałek: czytamy wszystkie
        asleep = [x["username"] for x in accounts if dormant(x["username"])]
        if asleep:
            print(f"[konta uśpione] pomijam dziś {len(asleep)} kont (czytane w poniedziałki): {', '.join(asleep[:40])}{' …' if len(asleep) > 40 else ''}")
            accounts = [x for x in accounts if x["username"] not in set(asleep)]
    # 13.12.2026 (Bartosz „Tak”): przebieg w południe czyta tylko N najaktywniejszych kont – dwa pełne przebiegi dziennie
    # (913 kont) przekraczały limit zapytań Instagrama (przebieg 13.12 przerwany po 350 min; ig-time bez limitu).
    # Najaktywniejsze = najświeższe wydarzenie/oferta z konta, potem najświeższy post. Pełny przebieg zostaje w nocy.
    if a.active and not a.only:
        def act_key(x):
            u = x["username"].lower()
            return ((last_yield or {}).get(u, ""), (state.get(u) or {}).get("last_post", ""))
        accounts = sorted(accounts, key=act_key, reverse=True)[: a.active]
        print(f"[najaktywniejsze] czytam {len(accounts)} kont")
    # 14.12.2026: nocny pełny przebieg (913 kont) dwie noce z rzędu przerwany po 350 min – limit Instagrama to ok. 200
    # zapytań na godzinę. Noc czyta połowę kont (na zmianę: parzyste/nieparzyste dni), każde konto co 2 dni;
    # 150 najaktywniejszych i tak czyta przebieg w południe. IG_HALF=0 wyłącza podział.
    elif not a.only and os.environ.get("IG_HALF", "1") != "0":
        day = (dt.datetime.utcnow() + dt.timedelta(hours=4)).date().toordinal() % 2
        accounts = [x for x in accounts if int(hashlib.md5(x["username"].lower().encode()).hexdigest(), 16) % 2 == day]
        print(f"[połowa nocna] czytam {len(accounts)} kont (część {day})")
    accounts = accounts[: max(a.limit, 1000)]   # 25.11.2026: kont jest ponad 500 – codzienne zadanie podaje limit 500, a czytać trzeba wszystkie (koszt AI rośnie tylko z nowymi postami)

    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=6)
    usage = {"input": 0, "output": 0, "calls": 0}
    client_h, usage_h = H.client_usage()
    db = R.DB(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"].strip())
    today = R.today_uae()
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    existing = db.get("events", {"select": "id,title,start_date,start_time,status,bot_key,venue,official_url,city", "start_date": f"gte.{(today - dt.timedelta(days=7)).isoformat()}",
                                 "limit": "5000"})
    seen = {p["url"] for p in db.get("bot_pages", {"select": "url", "url": "like.https://www.instagram.com/*", "limit": "20000"})}
    if a.redo:
        seen = set()
    deals = db.get("deals", {"select": "title,venue,city,deal_type,days_of_week,start_time,price_text,status", "limit": "10000"})
    deals_added = 0
    ig = ig_user_id(tok)

    report, bad_accounts = [], []
    added = 0
    conflicts = []
    for acc in accounts:
        u = acc["username"]
        bd, err = recent_posts(tok, ig, u)
        if not bd:
            bad_accounts.append((u, err))
            print(f"@{u}: {err}")
            continue
        if (bd.get("followers_count") or 0) < 1000:
            bad_accounts.append((u, f"za mało obserwujących ({bd.get('followers_count')}), pewnie nie oficjalne"))
            continue
        posts = (bd.get("media") or {}).get("data", [])
        stamps = sorted((p.get("timestamp") or "")[:10] for p in posts if p.get("timestamp"))
        state[u.lower()]["last_post"] = stamps[-1] if stamps else "2000-01-01"
        name = bd.get("name") or u
        new_here = 0
        for p in posts:
            url, cap = p.get("permalink"), (p.get("caption") or "").strip()
            try:
                posted = dt.datetime.fromisoformat(p["timestamp"].replace("+0000", "+00:00")).date()
            except (KeyError, ValueError):
                continue
            if not url or url in seen or (today - posted).days > MAX_AGE_DAYS:
                continue
            if MATCH and not re.search(MATCH, cap, re.I):  # IG_MATCH: przy --redo czytaj tylko posty na dany temat (tańsze)
                continue
            h = hashlib.sha1(cap.encode()).hexdigest()
            if not a.dry_run:
                db.upsert("bot_pages", {"url": url, "content_hash": h, "last_fetched_at": now_iso, "last_status": "instagram"}, "url")
            seen.add(url)
            poster_used = False
            _pst = PSTATS.setdefault(u, [0, 0])
            slides = carousel_urls(p, CAROUSEL_MAX) if CAL_HINT.search(cap) else []
            carousel_used = False
            if len(slides) > 1 and usage.get("posters", 0) < MAX_POSTERS:
                parts = []
                for i, img in enumerate(slides, 1):
                    if usage.get("posters", 0) >= MAX_POSTERS:
                        break
                    t = read_poster(client, img, usage)
                    _pst[0] += 1
                    if t:
                        parts.append(f"Slide {i}:\n{t}")
                if parts:
                    poster_used = carousel_used = True
                    print(f"   [karuzela] @{u} {url}: {len(parts)} z {len(slides)} zdjęć przeczytane")
                    cap = (cap + "\n\nText on the post's images (carousel, each slide may be a separate event):\n" + "\n\n".join(parts)).strip()
            elif not (DATE_HINT.search(cap) or AR_DATE.search(cap)) and not RECUR.search(cap) and usage.get("posters", 0) < MAX_POSTERS:
                img = poster_url(p)
                ptxt = read_poster(client, img, usage) if img else ""
                if img:
                    _pst[0] += 1
                if ptxt:
                    poster_used = True
                    print(f"   [plakat] @{u} {url}: {ptxt[:160].replace(chr(10), ' / ')}")
                    cap = (cap + "\n\nText on the post's image (poster):\n" + ptxt).strip()
            if len(cap) < 40:
                continue
            text = f"Instagram post by @{u} ({name}), posted on {posted.isoformat()}.\n\n{cap}"
            # karuzela z programem = lista wydarzeń z datami, nie stała oferta (11.12.2026)
            is_offer = not carousel_used and bool(OFFER_HINT.search(cap)) and (bool(RECUR.search(cap)) or not DATE_HINT.search(cap))
            if is_offer:
                page_norm = R.norm(text)
                venue_name = acc.get("venue") or name
                for o in H.ask_offers(client_h, {"name": venue_name, "city": acc["city"]}, text, url, usage_h):
                    off, why = H.check_offer(o, page_norm)
                    if not off:
                        report.append((u, f"[oferta] {o.get('title')}", f"odrzucone: {why}"))
                        continue
                    outlet = off.pop("outlet", None)
                    venue = f"{outlet}, {venue_name}" if outlet and R.norm(outlet) not in R.norm(venue_name) else venue_name
                    full = bool(off.get("price_text") or (off.get("days_of_week") and off.get("start_time")))
                    row = {**off, "venue": venue, "city": acc["city"], "official_url": url,
                           "status": "approved" if full else "pending",
                           "source_name": f"OutToday Instagram bot (@{u}, {'official account' if full else 'to verify'})"}
                    row = {k: v for k, v in row.items() if v not in (None, "", [])}
                    if H.sharjah_alcohol(row):
                        report.append((u, f"[oferta] {row['title']}", "odrzucone: alkohol w Szardży"))
                        continue
                    if H.is_dup(row, deals) or any(R.titles_match(e["title"], row["title"]) for e in existing):
                        report.append((u, f"[oferta] {row['title']}", "już jest w bazie"))
                        continue
                    if not a.dry_run:
                        try:
                            db.insert("deals", row)
                        except RuntimeError as e:
                            report.append((u, f"[oferta] {row['title']}", f"błąd zapisu: {str(e)[:80]}"))
                            continue
                    deals.append(row)
                    deals_added += 1
                    usage["from_poster"] = usage.get("from_poster", 0) + (1 if poster_used else 0)
                    if poster_used:
                        _pst[1] += 1
                    new_here += 1
                    report.append((u, f"[oferta] {row['title']}", f"✓ {venue} — {row.get('price_text') or 'bez ceny'}"))
            if is_offer or not DATE_HINT.search(cap):
                continue
            src = {"id": f"ig_{u}", "name": f"Instagram @{u}", "city": acc["city"], "default_venue": acc.get("venue"),
                   "single_venue": bool(acc.get("venue")), "trusted": False}
            out = R.call_model(client, text, [], src, url, None, usage)
            page_norm = R.norm(text)
            for raw in out.get("events", []):
                item, why = R.check_item(raw, page_norm, set(), src, url)
                if not item:
                    report.append((u, raw.get("title"), f"odrzucone: {why}"))
                    continue
                if not item.get("start_date"):
                    report.append((u, item["title"], "odrzucone: brak daty w poście"))
                    continue
                # 2.01.2027 03:07 (część I): po Nowym Roku grudniowe posty (sylwestry, brunche świąteczne) wracały z rokiem 2027 –
                # data już minęła, więc model dopisał następny rok (40 kart w jedną dobę; bramka je zatrzymywała). Post zapowiada
                # najbliższe tygodnie: gdy ta sama data rok wcześniej wypada między (dzień posta − 30 dni) a dziś, to miniony termin.
                try:
                    _prev = item["start_date"].replace(year=item["start_date"].year - 1)
                except ValueError:
                    _prev = item["start_date"] - dt.timedelta(days=365)
                if (item["start_date"] - posted).days > 300 and posted - dt.timedelta(days=30) <= _prev <= today:
                    report.append((u, item["title"], f"odrzucone: miniony termin z dopisanym rokiem ({item['start_date'].isoformat()}, post z {posted.isoformat()})"))
                    continue
                # 2.01.2027 03:07 (część I): post @cinemaakil o pokazie w Ammanie („Cinema Ain, Amman”) wszedł jako Dubaj z miejscem
                # konta. Miasto za granicą podane jako MIEJSCE (po pinezce albo po przecinku na końcu linii) i brak nazwy z ZEA w poście.
                if ABROAD_LOC.search(cap) and not UAE_WORD.search(cap):
                    report.append((u, item["title"], "odrzucone: miejsce za granicą w poście"))
                    continue
                key = R.bot_key(src["id"], item)
                sd = item["start_date"].isoformat()
                # 1.12.2026 (Bartosz: „OK”): post oficjalnego konta podaje INNĄ datę/godzinę niż karta tego samego wydarzenia →
                # zgłoszenie do sprawdzenia (audit/content_issues_ig.txt, czyta kontrola 03:07). Bot niczego sam nie zmienia.
                # 12.12.2026 (nocna kontrola: jeden post @nourarjaan dopasowany do 25 kolacji wigilijnych w innych hotelach): porównujemy
                # tylko z kartą tego samego miejsca – wspólne słowo nazwy miejsca/konta albo link karty do tego konta. Przy >2 kartach – pomijamy.
                vw = set(R._tokens(" ".join([item.get("venue") or "", src.get("default_venue") or "", src.get("name") or "", u]))) - VENUE_STOP
                def same_place(e):
                    eu = (e.get("official_url") or "").lower()
                    if f"instagram.com/{u.lower()}" in eu:
                        return True
                    # 15.12.2026 (nocna kontrola: 43 fałszywe zgłoszenia – @topgolfdubai przy kartach Topgolf w Abu Zabi, hotele z innych miast):
                    # karta z linkiem do INNEGO konta albo z innego miasta to nie ten lokal.
                    if "instagram.com/" in eu or (e.get("city") and acc.get("city") and e["city"] != acc["city"]):
                        return False
                    return bool(vw & (set(R._tokens(e.get("venue") or "")) - VENUE_STOP))
                same = [e for e in existing if e.get("id") and e.get("status") == "approved" and R.titles_match(e["title"], item["title"]) and same_place(e)]
                if len(same) > 2:
                    same = []
                st = str(item.get("start_time") or "")[:5]
                for e in same:
                    et = str(e.get("start_time") or "")[:5]
                    why = ""
                    if e["start_date"] == sd and st and et and st != et:
                        why = f"src:time | post @{u} podaje godzinę {st}, karta {et}"
                    elif e["start_date"] != sd and not any(x["start_date"] == sd for x in same) and \
                            abs((dt.date.fromisoformat(e["start_date"]) - item["start_date"]).days) <= 21:
                        why = f"src:date | post @{u} podaje datę {sd}{(' ' + st) if st else ''}, karta {e['start_date']}"
                    if why:
                        conflicts.append(f"{today.isoformat()} | event | {e['id']} | {e['title'].replace('|', '/')[:90]} | {why} [{url}] | open")
                if any(e.get("bot_key") == key or (e["start_date"] == sd and R.titles_match(e["title"], item["title"])
                                                     and not R.other_place(e, {**item, "city": item.get("city") or acc.get("city")})) for e in existing):
                    report.append((u, item["title"], "już jest w bazie"))
                    continue
                row = R.to_row(item, src, key, now_iso)
                g = set(item.get("gaps") or [])
                full = not (g - {"price", "start_time"})  # data i miejsce pewne -> od razu w apce
                if full:  # wszystkie szczegóły potwierdzone cytatem z oficjalnego konta -> od razu w apce
                    row.update(status="approved", verified_at=now_iso, source_name=f"OutToday Instagram bot (@{u}, official account)")
                else:
                    row.update(status="pending", verified_at=None, source_name=f"OutToday Instagram bot (@{u}, missing: {', '.join(sorted(g))})")
                row["evidence"] = {k: v for k, v in row["evidence"].items() if k != "auto"}
                if not a.dry_run:
                    try:
                        db.insert("events", row)
                    except RuntimeError as e:
                        report.append((u, item["title"], "już jest w bazie" if "23505" in str(e) else f"błąd zapisu: {str(e)[:80]}"))
                        continue
                existing.append({"title": item["title"], "start_date": sd, "bot_key": key, "venue": item.get("venue"), "city": item.get("city") or acc.get("city")})
                added += 1
                usage["from_poster"] = usage.get("from_poster", 0) + (1 if poster_used else 0)
                if poster_used:
                    _pst[1] += 1
                new_here += 1
                report.append((u, item["title"], f"{'[z plakatu] ' if poster_used else ''}{'✓' if full else '?'} {sd} {item.get('start_time') or ''} {item.get('venue') or ''} {item.get('price_text') or ''}".strip()))
            time.sleep(1)
        print(f"@{u} ({name}): postów {len(posts)}, nowych eventów/ofert {new_here}")

    if conflicts and not a.dry_run:
        cp = os.path.join(os.path.dirname(state_path), "content_issues_ig.txt")
        old_l = set(open(cp, encoding="utf-8").read().splitlines()) if os.path.exists(cp) else set()
        new_l = [c for c in dict.fromkeys(conflicts) if not any(c.split(" | ")[2] in o and c.split(" | ")[4] in o for o in old_l)]
        if new_l:
            open(cp, "a", encoding="utf-8").write("\n".join(new_l) + "\n")
        print(f"[rozbieżności z postami] {len(new_l)} nowych → audit/content_issues_ig.txt")
    if not a.dry_run and PSTATS:
        # statystyka plakatów: data | konto | przeczytane | nowe z plakatów – decyzja, czy czytać obrazki tylko tam, gdzie się opłaca
        new_file = not os.path.exists(POSTER_STATS)
        with open(POSTER_STATS, "a", encoding="utf-8") as f:
            if new_file:
                f.write("date,account,posters_read,found_from_posters\n")
            for acc, (rd, fd) in sorted(PSTATS.items()):
                if rd:
                    f.write(f"{dt.date.today().isoformat()},{acc},{rd},{fd}\n")
    if not a.dry_run:
        try:
            json.dump(state, open(state_path, "w"), indent=0, sort_keys=True)
        except Exception as e:
            print(f"[konta uśpione] nie zapisano stanu: {e}")
    print("\n| Konto | Event | Wynik |\n|---|---|---|")
    for u, t, res in report:
        print(f"| @{u} | {t} | {res} |")
    if bad_accounts:
        print("\nKonta niedostępne (zła nazwa albo konto prywatne/osobiste):")
        for u, e in bad_accounts:
            print(f"- @{u}: {e}")
    c = usage["input"] / 1e6 * 1.0 + usage["output"] / 1e6 * 5.0 + H.cost(usage_h)
    print(f"\nKonta: {len(accounts)}. Nowe eventy (do zatwierdzenia): {added}. Nowe oferty (do zatwierdzenia): {deals_added}. AI: {usage['calls']} wywołań, koszt ok. ${c:.2f}"
          + f", plakaty przeczytane: {usage.get('posters', 0)}, nowe z plakatów (eventy+oferty): {usage.get('from_poster', 0)}"
          + (" [próba – nic nie zapisano]" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
