"""Jednorazowy pełny przegląd jakości całej bazy (Bartosz 23.12.2026: „zróbmy to dziś. Raz a porządnie”).
Etap 1 (Haiku): każda karta porównana z pełnym tekstem strony źródłowej albo z postem i grafiką na Instagramie.
Etap 2 (Sonnet): każde zgłoszenie sprawdzone drugi raz na tym samym źródle; dopiero to jest propozycją poprawki.
PART=events|deals|places|ig – porównanie ze źródłem; PART=cards – sama treść wszystkich kart (Sonnet).
NICZEGO nie zmienia w bazie: wynik w /tmp/fa/<part>.json, do przejrzenia. Budżet na część: MAX_USD."""
import concurrent.futures as cf
import base64, collections, datetime as dt, io, json, os, re, sys, threading, time

import anthropic
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cachefix  # noqa: E402
import run as R  # noqa: E402

PART = os.environ.get("PART", "")
MAX_USD = float(os.environ.get("MAX_USD") or 1)
LIMIT = int(os.environ.get("LIMIT") or 0)
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-6"
TODAY = R.today_uae().isoformat()
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
cl = anthropic.Anthropic(max_retries=6)
LOCK = threading.Lock()
SONNET_ON = True

FALSE = """NOT problems (never report): details the source does not mention; small wording differences; a price that is one of several prices on the source;
the card's doors time when the source has doors and a later start; times that fit inside the source's times; end time after midnight with end_date equal to start_date;
a start date in the past for a series that still runs; a package shorter than the time window; "NYE 2027" for 31 December 2026; vendor fees; an early-bird price that has ended when the card gives the normal price;
is_free false with "Free to join on Meetup…"; official company hotlines' hours; a missing year; Al Qana = Abu Dhabi; Al Mamzer Beach Park = Dubai; Khor Fakkan, Kalba, Dibba Al Hisn = Sharjah; Al Ain is its own city;
Al Dhafra, Liwa and Sir Bani Yas = Abu Dhabi. days_of_week: 0 = Sunday … 6 = Saturday."""
USD = """CURRENCY: many hotel sites show "from" amounts in USD (or behind a currency selector). If the card says AED but the amount on the source is in another currency, that IS a problem. BUT ticket shops (e.g. Platinumlist) show visitors USD while the real price is in AED: 1 USD = 3.6725 AED. If the card's AED amount equals the source's USD amount × 3.6725 within 4%, the card is RIGHT (not a problem). It is WRONG only when the card's AED number is the same number as the USD one, or matches neither. If you must correct a price and no AED amount is written, set price_text to null; never write a converted amount."""

R1 = f"""You compare one card of OutToday (an app with events, deals and places in the UAE) with its official source: a web page, or an Instagram post (caption and images). Today is {TODAY}.
Check every filled field against the source: title, dates, weekdays, start and end time, venue, city, price, free or paid, whether it still runs, whether it is over / cancelled / postponed / sold out / permanently closed, and whether the description says anything the source contradicts.
{FALSE}
{USD}
Also list MISSING facts: fields that are empty on the card although the source clearly states them for THIS item (start_time, end_time, price_text, days_of_week, venue).
Every problem and every missing fact needs an exact quote from the source.
Reply with JSON only: {{"match": "same|other|absent", "problems": [{{"field": "...", "card": "...", "source": "...", "quote": "<max 15 words>"}}], "missing": [{{"field": "...", "value": "...", "quote": "<max 15 words>"}}]}}
match: same = the source shows this item; other = the source is clearly about something else, a past edition or shows that this item was replaced; absent = the source is a home page, blocked, generic, or does not mention the item."""

R2 = f"""You are the senior editor of OutToday (an app with events, deals and places in the UAE). A junior checker flagged a card after comparing it with its official source. About a third of the flags are wrong. Today is {TODAY}.
Read the source yourself and decide. {FALSE}
{USD}
Reply with JSON only: {{"action": "ok|fix|remove|unsure", "set": {{}}, "reason": "<max 25 words>", "quote": "<exact words from the source, max 15 words>", "sure": 0-100}}
ok = the card is right. fix = give in "set" ONLY the fields to change or fill, with final values. remove = the source proves it is over, cancelled, sold out for good, closed for good, not in the UAE, or no longer offered. unsure = the source does not settle it.
Fields for "set": title, name, venue, city, category, deal_type, price_text, price_min_aed (events, number), is_free, start_date, end_date (YYYY-MM-DD), start_time, end_time (HH:MM), days_of_week, valid_until, description (events, places), details (deals), hours_text (places), kid_friendly, ladies_only.
price_text style: "AED 150 per person", "From AED 95", several prices joined with " · ". Descriptions: 1-2 plain factual sentences in English about what people do there; no prices, dates, booking or remarks about the page. Never invent anything."""

R3 = f"""You are the senior editor of OutToday, an app with events, deals and places in the United Arab Emirates. Today is {TODAY}. You get cards as JSON. Report only problems a careful reader would notice on the card itself:
- fields contradict each other or the text (weekday, dates, times, prices, free/paid, city vs venue, kids/ladies);
- a price that cannot be right for this kind of thing in the UAE (e.g. a five-star hotel night for AED 278: probably an amount in USD), or price_min_aed that does not match price_text;
- wrong category or deal_type; not a reason to go out in the UAE (product, sale, registration, online, abroad, press event); alcohol in Sharjah;
- text that is cut, a note about a page or post, a placeholder, wrong or clumsy English, or a title nobody would understand;
- two cards in this list that are clearly the same thing.
{FALSE}
Reply with JSON only: {{"issues": [{{"id": "...", "field": "...", "problem": "<max 20 words>", "set": {{}}, "sure": 0-100}}]}} — "set" holds the corrected field only when it follows from the card itself. Empty list when all is fine."""


def ask(model, system, content, max_tokens):
    if cachefix.COST["usd"] >= MAX_USD:
        raise RuntimeError("BUDGET")
    r = cl.messages.create(model=model, max_tokens=max_tokens, system=system, messages=[{"role": "user", "content": content}])
    if model == SONNET:  # cachefix liczy po cenach Haiku (0,10/0,50) – dopłata do cen Sonneta (2/10)
        with LOCK:
            cachefix.COST["usd"] += r.usage.input_tokens * 1.9e-6 + r.usage.output_tokens * 9.5e-6
    t = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text")
    return json.JSONDecoder().raw_decode(t[t.index("{"):])[0]


def excerpt(txt, card, n):
    """Długa strona: początek + okolice słów z tytułu i nazwy miejsca."""
    if len(txt) <= n:
        return txt
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'&-]{4,}", f"{card.get('title') or card.get('name')} {card.get('venue') or ''}")]
    keep, low = [(0, n // 3)], txt.lower()
    for w in dict.fromkeys(x.lower() for x in words):
        for m in list(re.finditer(re.escape(w), low))[:4]:
            keep.append((max(0, m.start() - 500), m.start() + 900))
    out, size, last = [], 0, 0
    for a, b in sorted(keep):
        a = max(a, last)
        if b <= a or size >= n:
            continue
        b = min(b, a + n - size)
        out.append(txt[a:b]); size += b - a; last = b
    return " […] ".join(out)


COLS = {"events": "id,title,category,description,venue,area,city,start_date,end_date,start_time,end_time,days_of_week,price_text,price_min_aed,is_free,kid_friendly,official_url,source_name",
        "deals": "id,title,deal_type,details,venue,area,city,days_of_week,start_time,end_time,price_text,valid_until,kid_friendly,ladies_only,official_url,source_name",
        "places": "id,name,category,description,area,city,hours_text,price_text,is_free,kid_friendly,official_url,source_name"}


def load(t):
    q = {"select": COLS[t], "status": "eq.approved", "order": "id"}
    if t == "events":
        q["or"] = f"(end_date.gte.{TODAY},and(end_date.is.null,start_date.gte.{TODAY}))"
    out = db.get(t, {**q, "limit": "6000"})  # DB.get sam stronicuje
    return [{**x, "_t": t} for x in out]


ONLY = set()
if os.environ.get("RETRY") == "1":  # druga tura: tylko karty niedokończone (audit/full_audit_ids.json)
    _j = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audit", "full_audit_ids.json"), encoding="utf-8"))
    ONLY = set(_j["cards"] if PART == "cards" else _j["www"])
    _load0 = load
    load = lambda t: [x for x in _load0(t) if x["id"] in ONLY]  # noqa: E731


def slim(x):
    return {k: v for k, v in x.items() if v not in (None, "", []) and k not in ("id", "_t", "source_name", "official_url")}


def judge(x, src):
    """src: tekst strony albo lista bloków (obrazki + tekst)."""
    head = f"KIND: {x['_t'][:-1]}\nCARD: {json.dumps(slim(x), ensure_ascii=False)}\n"
    mk = lambda n, extra="": (f"{head}{extra}\nSOURCE ({x.get('official_url')}):\n{excerpt(src, x, n)}" if isinstance(src, str)  # noqa: E731
                              else src + [{"type": "text", "text": head + extra}])
    out = {"id": x["id"], "t": x["_t"], "name": x.get("title") or x.get("name"), "url": x.get("official_url"), "card": slim(x)}
    try:
        a = ask(HAIKU, R1, mk(24000), 1500)
        out["h"] = a
        miss = [m for m in a.get("missing") or [] if x["_t"] != "places" and m.get("field") in ("start_time", "price_text", "days_of_week") and not slim(x).get(m["field"])]
        a["missing"] = miss
        if SONNET_ON and (a.get("match") == "other" or a.get("problems") or miss):
            out["s"] = ask(SONNET, R2, mk(9000, f"JUNIOR CHECKER SAID: {json.dumps(a, ensure_ascii=False)[:1500]}\n"), 1200)
    except Exception as e:  # noqa: BLE001
        out["err"] = f"{type(e).__name__}: {str(e)[:120]}"
    return out


def www(t):
    items = [x for x in load(t) if str(x.get("official_url") or "").startswith("http") and not re.search(r"instagram\.com|facebook\.com|tiktok\.com|wa\.me", x["official_url"])]
    if LIMIT:
        items = items[:: max(1, len(items) // LIMIT)][:LIMIT]
    urls = list(dict.fromkeys(x["official_url"] for x in items))
    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}
    robots, pages = {}, {}

    def allowed(u):
        h = u.split("/")[2]
        if h not in robots:
            try:
                robots[h] = R.robots_allows(u)
            except Exception as e:  # noqa: BLE001
                robots[h] = (False, type(e).__name__)
        try:
            return R.robots_allows(u) if robots[h][0] else robots[h]
        except Exception:  # noqa: BLE001
            return (False, "robots")

    def get(u):
        ok, why = allowed(u)
        if not ok:
            return u, 0, f"ROBOTS {why}"
        try:
            r = requests.get(u, headers=ua, timeout=25)
            ld = " ".join(re.findall(r'(?is)<script[^>]+ld\+json[^>]*>(.*?)</script>', r.text))[:3000]
            s = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", r.text)
            s = re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", s))
            s = R.Browser.CCY_LIST.sub("[currency selector: the next amount may be AED or USD]", s)
            return u, r.status_code, (s + (f" [structured data] {ld}" if ld else "")) if r.status_code == 200 else ""
        except Exception:  # noqa: BLE001
            return u, 0, ""
    with cf.ThreadPoolExecutor(1 if ONLY else 10) as ex:
        for u, st, s in ex.map(get, urls):
            for _ in range(3):  # Platinumlist przy ruchu stawia w kolejce („You are in the queue”)
                if "in the queue" not in s[:600].lower():
                    break
                time.sleep(20); u, st, s = get(u)
            pages[u] = (st, "" if "in the queue" in s[:600].lower() else s)
    weak = [u for u, (st, s) in pages.items() if len(s) < 900 and not s.startswith("ROBOTS")]
    print(f"FA|{t}|kart {len(items)}|stron {len(urls)}|robots {sum(s.startswith('ROBOTS') for _, s in pages.values())}|do przeglądarki {len(weak)}", flush=True)
    t0 = time.time()
    with R.Browser() as br:
        for u in weak:
            if time.time() - t0 > 75 * 60:
                print("FA|przeglądarka: koniec czasu"); break
            try:
                p = br.fetch(u)
                s = re.sub(r"\s+", " ", p.get("full_text") or p.get("text") or "")
                if len(s) > len(pages[u][1]):
                    pages[u] = (p.get("status"), s)
            except Exception:  # noqa: BLE001
                pass
    res, todo = [], []
    for x in items:
        st, s = pages[x["official_url"]]
        if len(s) < 300 or s.startswith("ROBOTS"):
            res.append({"id": x["id"], "t": t, "name": x.get("title") or x.get("name"), "url": x["official_url"], "nopage": s[:60] if s.startswith("ROBOTS") else f"{st}"})
        else:
            todo.append((x, s))
    with cf.ThreadPoolExecutor(10) as ex:
        res += list(ex.map(lambda p: judge(*p), todo))
    return res


def ig():
    from instagram import G, ig_user_id, _pace
    code = lambda u: (re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([^/?#]+)", u or "") or [None, None])[1]  # noqa: E731
    items = [x for t in ("events", "deals", "places") for x in load(t) if code(x.get("official_url"))]
    by = collections.defaultdict(list)
    for x in items:
        m = re.search(r"@([A-Za-z0-9_.]+)", x.get("source_name") or "")
        by[m.group(1).rstrip(".") if m else ""].append(x)
    print(f"FA|ig|kart {len(items)}|kont {len(by)}", flush=True)
    from PIL import Image
    tok = os.environ["IG_ACCESS_TOKEN"].strip(); me = ig_user_id(tok)

    def shrink(u):
        try:
            im = Image.open(io.BytesIO(requests.get(u, timeout=30).content)).convert("RGB"); im.thumbnail((900, 900))
            o = io.BytesIO(); im.save(o, "JPEG", quality=80)
            return base64.b64encode(o.getvalue()).decode()
        except Exception:  # noqa: BLE001
            return None
    res, todo, n = [], [], 0
    no = lambda x, w: res.append({"id": x["id"], "t": x["_t"], "name": x.get("title") or x.get("name"), "url": x["official_url"], "nopage": w})  # noqa: E731
    ex, fut, t0 = cf.ThreadPoolExecutor(6), [], time.time()
    soon = lambda x: x.get('start_date') if (x.get('start_date') or '') >= TODAY else TODAY if x['_t'] == 'events' else '2026-12-28'  # noqa: E731  (najpierw najbliższe wydarzenia, potem oferty)
    for h, xs in sorted(by.items(), key=lambda kv: (min(soon(x) for x in kv[1]), -len(kv[1]))):
        n += 1
        if time.time() - t0 > float(os.environ.get('IG_MIN') or 130) * 60:
            [no(x, 'czas') for x in xs]; continue
        if LIMIT and len(todo) >= LIMIT:
            break
        if not h:
            [no(x, "brak konta") for x in xs]; continue
        posts, err = {}, ""
        for lim in ((50, 25, 12) if PART == "ig_nightly" else (25, 12)):
            resp = requests.get(f"{G}/{me}", params={"fields": f"business_discovery.username({h}){{media.limit({lim}){{caption,timestamp,permalink,media_type,media_url,thumbnail_url,children{{media_type,media_url}}}}}}", "access_token": tok}, timeout=60)
            r = resp.json()
            if "error" not in r:
                posts = {code(m.get("permalink")): m for m in ((r["business_discovery"].get("media") or {}).get("data") or [])}; break
            err = r["error"].get("message", "")[:80]
        _pace(resp)
        if "request limit" in err:
            print(f"FA|ig|limit po {n} kontach"); [no(x, "limit") for x in xs]; continue
        for x in xs:
            p = posts.get(code(x["official_url"]))
            if not p:
                no(x, err or "posta nie ma wśród 25 ostatnich"); continue
            us = [c.get("media_url") for c in ((p.get("children") or {}).get("data") or []) if c.get("media_type") == "IMAGE"][:4] or [p.get("media_url") if p.get("media_type") == "IMAGE" else p.get("thumbnail_url")]
            im = [s for s in (shrink(u) for u in us if u) if s]
            fut.append(ex.submit(judge, x, [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": s}} for s in im]
                         + [{"type": "text", "text": f"SOURCE: Instagram post of @{h}, posted {p.get('timestamp', '')[:10]} (a year or month not written in the post follows from this date).\nCAPTION: {(p.get('caption') or '')[:2500]}"}]))
        if n % 20 == 0:
            print(f"FA|ig|{n} kont|{len(fut)} kart|{(time.time() - t0) / 60:.0f} min", flush=True)
    res += [f.result() for f in fut]
    return res


def cards():
    items = [x for t in ("events", "deals", "places") for x in load(t)]
    items.sort(key=lambda x: (x["_t"], x.get("city") or "", re.sub(r"\W+", "", (x.get("venue") or x.get("area") or "").lower())[:12], x.get("start_date") or ""))  # to samo miejsce obok siebie – łatwiej o duplikaty
    if LIMIT:
        items = items[:LIMIT]
    B = [items[i:i + 14] for i in range(0, len(items), 14)]

    def one(b):
        try:
            c = [{"id": x["id"], "kind": x["_t"][:-1], **{k: (v[:600] if isinstance(v, str) else v) for k, v in slim(x).items()}} for x in b]
            iss = ask(SONNET, R3, "Cards:\n" + json.dumps(c, ensure_ascii=False), 3000).get("issues") or []
            by = {x["id"]: x for x in b}
            return [{**i, "t": by[i["id"]]["_t"], "name": by[i["id"]].get("title") or by[i["id"]].get("name"), "card": slim(by[i["id"]]), "url": by[i["id"]].get("official_url")} for i in iss if i.get("id") in by]
        except Exception as e:  # noqa: BLE001
            return [{"err": f"{type(e).__name__}: {str(e)[:120]}", "ids": [x["id"] for x in b]}]
    with cf.ThreadPoolExecutor(6) as ex:
        return [y for r in ex.map(one, B) for y in r]


def ig_nightly():
    """Co noc (23.12.2026, Bartosz: „trzeba dodać do stałych reguł sprawdzania”): karty z linkiem do posta, jeszcze nieporównane z postem i plakatem –
    najbliższe wydarzenia najpierw, sam Haiku (ok. 0,0005 USD za kartę). Zgłoszenia idą do audit/content_issues.txt (open), poprawia je kontrola treści."""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    sf = os.path.join(root, "audit/ig_source_checked.json")
    st = json.load(open(sf, encoding="utf-8")) if os.path.exists(sf) else {}
    global load, SONNET_ON
    SONNET_ON, l0 = False, load
    old = (R.today_uae() - dt.timedelta(days=30)).isoformat()
    todo = [x for t in ("events", "deals", "places") for x in l0(t) if re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/", x.get("official_url") or "") and st.get(x["id"], "") < old]
    todo.sort(key=lambda x: (st.get(x["id"], ""), max(x.get("start_date") or "2026-12-28", TODAY)))
    ids = {x["id"] for x in todo[:int(os.environ.get("IG_CARDS") or 60)]}
    load = lambda t: [x for x in l0(t) if x["id"] in ids]  # noqa: E731
    out, n = [], 0
    for r in ig():
        if r.get("nopage") in ("limit", "czas") or r.get("err"):
            continue  # nieprzeczytane z powodu limitu – wróci następnej nocy
        st[r["id"]] = TODAY
        h = r.get("h") or {}
        for q in (h.get("problems") or []) + [{"field": m["field"], "source": f"brak na karcie, źródło podaje: {m.get('value')}", "quote": m.get("quote")} for m in h.get("missing") or []
                                                   # 29.12.2026 (kontrola, część I): wydarzenie z datą nie ma dni tygodnia – 19 fałszywych zgłoszeń „ig:days_of_week”
                                                   if not (r["t"] == "events" and m.get("field") == "days_of_week")]:
            n += 1
            c = lambda v: re.sub(r"[|\n]", "/", str(v or ""))  # noqa: E731
            out.append(f"{TODAY} | {r['t'][:-1]} | {r['id']} | {c(r['name'])} | ig:{c(q.get('field'))} | {c(q.get('source'))[:200]} [post: „{c(q.get('quote'))[:120]}”] | open")
    if out:
        open(os.path.join(root, "audit/content_issues.txt"), "a", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump(st, open(sf, "w", encoding="utf-8"), indent=0, sort_keys=True)
    print(f"FA|ig_nightly|kart {len(ids)}|zgłoszeń {n}|{cachefix.COST['usd']:.3f} USD")


def main():
    if PART == "ig_nightly":
        return ig_nightly()
    res = cards() if PART == "cards" else ig() if PART == "ig" else www(PART)
    os.makedirs("/tmp/fa", exist_ok=True)
    json.dump(res, open(f"/tmp/fa/{PART}.json", "w", encoding="utf-8"), ensure_ascii=False)
    c = collections.Counter("err" if r.get("err") else "nopage" if r.get("nopage") else ("s:" + str((r["s"] or {}).get("action"))) if r.get("s") else ("h:" + str((r.get("h") or {}).get("match"))) if r.get("h") else "issue" for r in res)
    print(f"FA|{PART}|SUMA|{len(res)}|{dict(c)}|{cachefix.COST['usd']:.2f} USD")
    for r in [r for r in res if r.get("err")][:5]:
        print("FA|ERR|", r["err"])


if __name__ == "__main__":
    main()
