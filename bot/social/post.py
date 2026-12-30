"""OutToday – cotygodniowe posty (plan z 20.12.2026, claude/tygodniowe-posty-plan.md w projekcie).

Rodzaje (czas ZEA):  weekend (czw) · free (pon) · deals (śr) · app (sobota co 7 tygodni od 2.01.2027).
Zasady: mix miast (max 3 z jednego, min. 3 różne), darmowe rozłożone (1: początek; 2: początek+koniec; 3: początek/środek/koniec),
każda pozycja sprawdzona na stronie organizatora (Haiku), zdjęcia tylko x4 / ≥1440 px, brak pewnych pozycji = brak posta.

Użycie: python bot/social/post.py --kind weekend [--date 2026-12-24] [--out /tmp/post] [--no-verify] [--no-sr]
Wynik: katalog z plikami + manifest.json (podpisy, lista pozycji, kolory)."""
import argparse, datetime as dt, json, os, re, shutil, sys
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render as R  # noqa: E402
assert "--no-sr" not in sys.argv or os.environ.get("CI") != "true", "x4 jest obowiązkowe w produkcji"

ROOT = R.ROOT
SNAP = "https://raw.githubusercontent.com/bartoszmarcinkosek/outtoday-bots/data/snapshot.json"
PHOTOS = os.path.join(ROOT, "app/assets/photos/full")
STATE = os.path.join(ROOT, "audit/social_state.json")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
UA = {"User-Agent": "Mozilla/5.0 (compatible; OutTodayBot/1.0; +https://outtodayapp.github.io)"}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CAT_SCORE = {"music": 5, "festivals": 5, "sport": 4, "family": 4, "food": 4, "culture": 3, "market": 3, "nature": 3,
             "community": 2, "classes": 2, "nightlife": 2}
APP_START = dt.date(2027, 1, 2)


def uae_today():
    return (dt.datetime.utcnow() + dt.timedelta(hours=4)).date()


def d(s):
    return dt.date.fromisoformat(s) if s else None


def fmt_day(x: dt.date):
    return f"{DAYS[x.weekday()]} {x.day} {MON[x.month - 1]}"


def fmt_range(a: dt.date, b: dt.date):
    return f"{a.day}–{b.day} {MON[b.month - 1]}" if a.month == b.month else f"{a.day} {MON[a.month - 1]} – {b.day} {MON[b.month - 1]}"


def hhmm(t):
    return t[:5] if t else ""


GENERIC = re.compile(r"^(lobby|hall|room|level|floor|ground floor|gate|gates|main|auditorium|studio|terrace|pool|deck|ballroom|tent)\b", re.I)


def short_venue(v, city):
    parts = [x.strip() for x in (v or "").split(",") if x.strip()]
    while len(parts) > 1 and (GENERIC.match(parts[0]) or len(parts[0]) < 6):
        parts.pop(0)
    v = parts[0] if parts else ""
    return f"{v}, {city}" if city and city.lower() not in v.lower() else v


def is_caps(t):
    letters = [c for c in t if c.isalpha()]
    return letters and sum(c.isupper() for c in letters) / len(letters) > 0.7


# ------------------------------------------------------------------ dane

def load():
    j = requests.get(SNAP, timeout=60).json()
    pm = json.load(open(os.path.join(ROOT, "audit/photo_map.json"), encoding="utf-8"))
    return j, pm


def _symbols():
    """ZASADA Bartosza (30.12.2026): w postach żadnych zdjęć z symbolami ZEA – flaga, godło, kandura/strój emiracki.
    Nazwy z audit/photo_catalog.md (opis każdego zdjęcia); resztę łapie photo_ok."""
    rx = re.compile(r"kandur|kanadur|gutr|abaj|abai|emirackich|emiraccy|emiratcz|flag\w* zea|flagi zea|z flagą|ayy?al|godł|portret (szejk|władc)", re.I)
    out = set()
    for line in open(os.path.join(ROOT, "audit/photo_catalog.md"), encoding="utf-8"):
        if "|" in line and not line.startswith("#"):
            name, desc = [t.strip() for t in line.split("|", 1)]
            if rx.search(desc): out.add(name)
    return out


SYMBOLS = _symbols()


def photo_for(pm, kind, rid):
    name = pm.get(f"{kind}:{rid}")
    if not name:
        return None
    if name in SYMBOLS:   # zamiennik z tej samej puli, bez symboli; brak → pozycja bez zdjęcia
        alt = photo_group(os.path.join(PHOTOS, name + ".jpg"))
        return alt[0] if alt else None
    p = os.path.join(PHOTOS, name + ".jpg")
    return p if os.path.exists(p) else None


HIRES = os.path.join(HERE, "assets", "hires")


def hires(p):
    """Oryginał w wysokiej rozdzielczości (np. zdjęcia Pexels od Julki), jeśli jest – zamiast 600 px z apki."""
    q = os.path.join(HIRES, os.path.basename(p))
    return q if os.path.exists(q) else p


def photo_group(path):
    """Pula zdjęć tego samego tematu: brunch-40.jpg → wszystkie brunch-*.jpg."""
    import glob
    pre = re.sub(r"-\d+$", "", os.path.splitext(os.path.basename(path))[0])
    ps = sorted(glob.glob(os.path.join(PHOTOS, pre + "-*.jpg")) + glob.glob(os.path.join(PHOTOS, pre + ".jpg")))
    return [q for q in ps if os.path.splitext(os.path.basename(q))[0] not in SYMBOLS]


def unique_photos(items, recent, check=None):
    """ZASADA Bartosza (23.12): w jednym poście żadne zdjęcie dwa razy; między postami rotacja
    (zdjęcie z ostatnich postów zamieniane na inne z tej samej puli). Pozycja bez wolnego zdjęcia wypada."""
    used, out = set(), []
    grp = lambda q: re.sub(r"-\d+$", "", os.path.splitext(os.path.basename(q))[0])  # noqa: E731
    for x in items:
        opts = [x["photo"]] + [q for q in photo_group(x["photo"]) if q != x["photo"]]
        if sum(1 for u in used if grp(u) == grp(x["photo"])) >= 2:   # max 2 zdjęcia z jednego tematu – reszta za podobna
            alt = ["brunch", "roast", "dinner", "lunch"] if x["cat"] == "brunch" or re.search(r"brunch|lunch|dinner|feast|roast|buffet|bbq|table", x["title"], re.I) else ["festivals", "market", "santa", "family"]
            opts = [q for g in alt for q in photo_group(os.path.join(PHOTOS, g + "-1.jpg")) if sum(1 for u in used if grp(u) == grp(q)) < 2]
            if not opts:
                print(f"  ODRZ (za podobne zdjęcia – 3. z tematu {grp(x['photo'])}) {x['title'][:45]}"); continue
        fresh = [q for q in opts if q not in used and os.path.basename(q) not in recent]
        stale = [q for q in opts if q not in used and q not in fresh]
        for q in fresh + stale:
            if q != x["photo"] and check and not check(q): continue
            if q != x["photo"]: print(f"  zdjęcie: {os.path.basename(x['photo'])} → {os.path.basename(q)} ({x['title'][:40]})")
            x["photo"] = q; used.add(q); out.append(x); break
        else:
            print(f"  ODRZ (brak wolnego zdjęcia) {x['title'][:50]}")
    return out


def spread_free(items):
    """Zasada Bartosza: darmowe na początku / końcu / w środku."""
    free = [x for x in items if x["free"]]; paid = [x for x in items if not x["free"]]
    n = len(items); slots = {1: [0], 2: [0, n - 1], 3: [0, n // 2, n - 1]}.get(len(free))
    if not slots:
        return items
    out = [None] * n
    for s, x in zip(slots, free): out[s] = x
    it = iter(paid)
    return [o if o else next(it) for o in out]


def pick(cands, n=6, max_city=3, min_cities=3, max_free=None, cat_cap=True):
    cands = sorted(cands, key=lambda x: -x["score"])
    chosen, cats = [], {}
    for c in cands:
        if len(chosen) >= n: break
        if sum(1 for x in chosen if x["city"] == c["city"]) >= max_city: continue
        if any(series(x["title"]) == series(c["title"]) for x in chosen): continue
        if max_free is not None and c["free"] and sum(1 for x in chosen if x["free"]) >= max_free: continue
        pen = cats.get(c["cat"], 0)
        if cat_cap and pen >= (1 if c["cat"] in ("food", "nightlife") else 2): continue
        chosen.append(c); cats[c["cat"]] = pen + 1
    cities = {x["city"] for x in chosen}
    if len(cities) < min_cities:   # wymiana najsłabszych z najczęstszego miasta na inne miasta
        for c in cands:
            if len({x["city"] for x in chosen}) >= min_cities: break
            if c in chosen or c["city"] in {x["city"] for x in chosen}: continue
            top = max({x["city"] for x in chosen}, key=lambda k: sum(1 for x in chosen if x["city"] == k))
            worst = min((x for x in chosen if x["city"] == top), key=lambda x: x["score"])
            chosen[chosen.index(worst)] = c
    return chosen


def series(t):
    return re.split(r"[:–\-|]", t)[0].strip().lower()[:30]


def ev_item(e, pm, when, free_bonus=3, food=False):
    p = photo_for(pm, "event", e["id"])
    if not p or not e.get("official_url") or is_caps(e["title"]):
        return None
    if not food and re.search(r"set menu|tasting menu|menu|dining|brunch|dinner|lunch|afternoon tea|happy hour|ladies.? night", e["title"], re.I):
        return None   # jedzenie i oferty idą w środowym poście
    sc = CAT_SCORE.get(e.get("category"), 2) + (free_bonus if e.get("is_free") else 0) + (1 if e.get("price_text") else 0) + (1 if e.get("start_time") else 0)
    return {"id": e["id"], "table": "events", "title": e["title"], "cat": e.get("category") or "community", "city": e.get("city") or "",
            "free": bool(e.get("is_free")), "photo": p, "url": e["official_url"], "score": sc, "date": when,
            "when": fmt_day(when) + (f" · {hhmm(e.get('start_time'))}" if e.get("start_time") else ""),
            "where": short_venue(e.get("venue"), e.get("city")), "price": "Free" if e.get("is_free") else short_price(e.get("price_text")),
            "verified_at": e.get("verified_at")}


FEST = r"christmas|xmas|festive|boxing day|santa|noel"


def select(kind, snap, pm, today):
    if kind == "fest":
        return select_fest(snap, pm, d(SER["win"][0]), d(SER["win"][1]), SER.get("food"), SER.get("xmas_only"))
    if kind == "mix":   # Święta + weekend razem (Bartosz 23.12: wymieszać)
        o1, r1 = select("weekend", snap, pm, today); o2, _ = select("xmas", snap, pm, today)
        seen = set(); out = []
        for x in o1 + o2:
            if x["id"] not in seen: seen.add(x["id"]); out.append(x)
        return out, r1
    if kind == "xmas":   # Święta: brunche i uczty 25–26.12 (Bartosz 22.12)
        a, b = dt.date(today.year, 12, 25), dt.date(today.year, 12, 26); out = []
        for e in snap["events"]:
            s, en = d(e["start_date"]), d(e.get("end_date") or e["start_date"])
            if not s or en < a or s > b or (en - s).days > 4 or not re.search(FEST, e["title"], re.I): continue
            it = ev_item(e, pm, max(s, a), 1, food=True)
            if it:
                if re.search(r"brunch|feast|roast|lunch|dinner|buffet|bbq|carvery|table", it["title"], re.I): it["score"] += 3
                out.append(it)
        dl, _ = select("deals", snap, pm, today)
        for x in dl:
            if re.search(FEST, x["title"], re.I): x["score"] += 3; out.append(x)
        return out, (a, b)
    if kind in ("weekend", "free", "nye"):
        if kind == "nye":   # Sylwester: od 31.12 do najbliższej niedzieli (decyzja Bartosza 20.12)
            a = dt.date(today.year, 12, 31); b = a + dt.timedelta(days=(6 - a.weekday()) % 7 or 7)
        elif kind == "weekend":
            a = today + dt.timedelta(days=(4 - today.weekday()) % 7); b = a + dt.timedelta(days=2)
        else:
            a = today - dt.timedelta(days=today.weekday()); b = a + dt.timedelta(days=6); a = max(a, today)
        out = []
        for e in snap["events"]:
            s, en = d(e["start_date"]), d(e.get("end_date") or e["start_date"])
            if not s or en < a or s > b or (kind in ("weekend", "nye") and (en - s).days > 4) or (en - s).days > 120: continue
            if kind == "free" and not e.get("is_free"): continue
            dow = e.get("days_of_week")
            day = max(s, a)
            if dow:   # 0 = niedziela
                while day <= min(en, b) and ((day.weekday() + 1) % 7) not in dow: day += dt.timedelta(days=1)
                if day > min(en, b): continue
            it = ev_item(e, pm, day, 1 if kind in ("weekend", "nye") else 3)
            if it:
                if kind == "nye" and re.search(r"new year|nye|countdown|firework|31 dec", it["title"].lower()): it["score"] = it.get("score", 0) + 100
                out.append(it)
        return out, (a, b)
    if kind == "deals":
        fri = today + dt.timedelta(days=(4 - today.weekday()) % 7); sat = fri + dt.timedelta(days=1)
        out = []
        for x in snap["deals"]:
            if x.get("deal_type") != "brunch": continue
            if x.get("valid_until") and d(x["valid_until"]) < fri: continue
            dow = x.get("days_of_week") or [0, 1, 2, 3, 4, 5, 6]
            days = [dd for dd in (fri, sat) if ((dd.weekday() + 1) % 7) in dow]
            if not days or not x.get("official_url") or not x.get("price_text"): continue
            p = photo_for(pm, "deal", x["id"])
            if not p: continue
            out.append({"id": x["id"], "table": "deals", "title": x["title"], "cat": "brunch", "city": x.get("city") or "", "free": False,
                        "photo": p, "url": x["official_url"], "score": 3 + (1 if x.get("start_time") else 0), "date": days[0],
                        "when": " & ".join(DAYS[dd.weekday()] for dd in days) + (f" · {hhmm(x.get('start_time'))}" if x.get("start_time") else ""),
                        "where": short_venue(x.get("venue"), x.get("city")), "price": short_price(x["price_text"]), "verified_at": x.get("verified_at")})
        return out, (fri, sat)
    raise SystemExit("nieznany rodzaj")


# ------------------------------------------------------------------ sprawdzenie u organizatora (Haiku, tanio)

def page_text(u):
    try:
        r = requests.get(u, headers=UA, timeout=25)
        if r.status_code != 200: return None
        t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", r.text)
        return re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", t))[:14000]
    except Exception:
        return None


def ask(prompt, max_tokens=600):
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key: return None
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=90, headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                      json={"model": MODEL, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]})
    if r.status_code != 200:
        raise RuntimeError(f"API {r.status_code}: {r.text[:200]}")
    j = r.json()
    t = "".join(b.get("text", "") for b in j.get("content", []) if b.get("type") == "text")
    if not t: print("  (pusta odpowiedź AI:", str(j)[:300], ")")
    return t


def short_price(p):
    """Krótka cena na slajd – tylko z ceny ze strony organizatora, bez przeliczania (pełna cena zostaje w podpisie/apce)."""
    p = (p or "").strip()
    if len(p) <= 34: return p
    nums = [float(x.replace(",", "")) for x in re.findall(r"AED\s?([\d,]+(?:\.\d+)?)", p)]
    if len(set(nums)) >= 2:
        n = min(nums); return f"From AED {int(n) if n == int(n) else n}"
    for x in [x.strip(" .·") for x in re.split(r"; |, | – | - |\. | · ", p)]:
        if re.search(r"AED|free", x, re.I) and len(x) <= 34: return x
    return p[:32].rsplit(" ", 1)[0] + "…"


def photo_ok(path):
    """Kontrola zdjęcia przed postem (stałe zasady): skromne ubrania (bez strojów kąpielowych z bliska), bez widocznych twarzy dzieci,
    bez napisów/logo, dobrze wygląda. Haiku z obrazem, ok. 0,005 USD."""
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip(): return True, "brak klucza AI"
    import base64, io
    from PIL import Image
    im = Image.open(path).convert("RGB"); im.thumbnail((768, 768)); b = io.BytesIO(); im.save(b, "JPEG", quality=85)
    key = os.environ["ANTHROPIC_API_KEY"].strip()
    q = ("This photo will be posted by a family-friendly UAE events account. Reply ONLY JSON {\"ok\": true/false, \"reason\": \"max 10 words\"}. "
         "ok=false if: people in swimwear/bikini or revealing clothes are prominent; a child's face is clearly visible; the UAE flag, emblem or other national symbols, or people in Emirati national dress (kandura, ghutra, abaya) are visible; readable text, brand logos or watermarks; "
         "the photo is blurry, dark/grey or unattractive.")
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=90, headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                          json={"model": MODEL, "max_tokens": 1500, "messages": [{"role": "user", "content": [
                              {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}},
                              {"type": "text", "text": q}]}]})
        t = "".join(x.get("text", "") for x in r.json().get("content", []) if x.get("type") == "text")
        m = re.search(r"\{.*\}", t, re.S); j = json.loads(m.group(0)) if m else {}
        return bool(j.get("ok", True)), j.get("reason", "")
    except Exception as e:
        return True, f"błąd kontroli zdjęcia: {e}"[:80]


def verify(it):
    """True = strona organizatora potwierdza datę (i cenę, jeśli jest). Brak strony → tylko świeżo sprawdzone (≤ 7 dni)."""
    txt = page_text(it["url"])
    recent = it.get("verified_at") and (dt.datetime.utcnow() - dt.datetime.fromisoformat(it["verified_at"][:19])).days <= 7
    if not txt or len(txt) < 200:
        return bool(recent), "strona niedostępna" + (" – sprawdzone niedawno" if recent else "")
    q = (f"Official page text of a UAE {'event' if it['table'] == 'events' else 'offer'}:\n---\n{txt}\n---\n"
         f"Our listing: title '{it['title']}', date {it['date'].isoformat()} ({it['when']}), venue '{it['where']}', price '{it['price']}'.\n"
         "Answer ONLY JSON: {\"ok\": true/false, \"note\": \"reason, max 12 words\"}. ok=false if the page shows a different date, says cancelled/sold out/postponed, "
         "or shows a different price. If the page simply does not mention the price or time, that is still ok=true when the event/offer and date match.")
    try:
        if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
            return bool(recent), "brak klucza AI"
        a = ask(q, 1500) or ""
        m = re.search(r"\{.*\}", a, re.S); j = json.loads(m.group(0)) if m else {}
        if not m: return bool(recent), "AI bez odpowiedzi: " + a[:80]
        return bool(j.get("ok")), j.get("note", "")
    except Exception as e:
        return bool(recent), f"błąd sprawdzania: {e}"[:120]


# ------------------------------------------------------------------ podpisy

def captions(kind, items, rng):
    lst = "\n".join(f"- {x['title']} ({x['where']}, {x['when']}, {x['price'] or 'see official page'})" for x in items)
    head = {"weekend": "This weekend in the UAE", "nye": "New Year's Eve & weekend in the UAE", "xmas": "Christmas & Boxing Day feasts in the UAE", "mix": "Christmas & this weekend in the UAE", "free": "Free this week in the UAE", "deals": "Brunches & deals this weekend"}.get(kind) or SER.get("head", "")
    q = (f"Write social media captions in English for OutToday (free UAE events app). Post: '{head}', {fmt_range(*rng)}.\nItems:\n{lst}\n"
         "Rules: friendly, short, no exaggeration, no prices other than given, no invented facts, max 3 emoji. Instagram: hook line, one line per item "
         "with a fitting emoji, then 'All of this and more in OutToday – free on the App Store & Google Play. Link in bio.' then 6-8 hashtags "
         "(#UAE #Dubai #AbuDhabi #ThingsToDoUAE etc. matching cities). TikTok: max 150 chars + 'Search \"OutToday\" on the App Store & Google Play' + 4 hashtags. "
         "Facebook: like Instagram but with 'Get the free app: outtodayapp.github.io' instead of link in bio, max 3 hashtags.\n"
         "Answer ONLY JSON: {\"instagram\": \"...\", \"tiktok\": \"...\", \"facebook\": \"...\"}")
    try:
        a = ask(q, 4000)
        m = re.search(r"\{.*\}", a or "", re.S)
        if m: return json.loads(m.group(0))
    except Exception as e:
        print("podpisy: błąd", e)
    body = "\n".join(f"• {x['title']} – {x['where']}, {x['when']}" for x in items)
    return {"instagram": f"{head} ✨ {fmt_range(*rng)}\n\n{body}\n\nAll of this and more in OutToday – free on the App Store & Google Play. Link in bio.\n\n#UAE #Dubai #AbuDhabi #ThingsToDoUAE #OutToday",
            "tiktok": f"{head} ✨ Search \"OutToday\" on the App Store & Google Play #UAE #Dubai #AbuDhabi #OutToday",
            "facebook": f"{head} ✨ {fmt_range(*rng)}\n\n{body}\n\nGet the free app: outtodayapp.github.io\n\n#UAE #OutToday"}


def group_texts(kind, items, rng):
    head = {"weekend": "This weekend in the UAE", "nye": "New Year's Eve & weekend in the UAE", "xmas": "Christmas & Boxing Day feasts in the UAE", "mix": "Christmas & this weekend in the UAE", "free": "Free this week in the UAE", "deals": "Brunches this weekend"}.get(kind) or SER.get("head", "")
    body = "\n".join(f"• {x['title']} – {x['where']}, {x['when']}" for x in items)
    en = f"{head} ({fmt_range(*rng)}) 👇\n{body}\n\nAll events, places and deals in one free app – OutToday: outtodayapp.github.io"
    pl = (f"{'Święta w ZEA – ' + SER.get('head', '') if kind == 'fest' else 'Święta i weekend w ZEA' if kind == 'mix' else 'Święta w ZEA – brunche i uczty' if kind == 'xmas' else 'Sylwester i weekend w ZEA' if kind == 'nye' else 'Weekend w ZEA' if kind != 'free' else 'Za darmo w tym tygodniu w ZEA'} ({fmt_range(*rng)}) 👇\n{body}\n\n"
          "Wszystkie wydarzenia, miejsca i oferty w jednej darmowej apce OutToday: outtodayapp.github.io")
    return {"expats_en": en, "polonia_pl": pl}


# ------------------------------------------------------------------ budowa

RECENT = set(); COVER_SRC = []


def cover_photo(items, pool, hi, do_verify, do_sr):
    """Zdjęcie na okładkę spoza pozycji posta (Bartosz 22.12: w czwartek nie może być 2x to samo zdjęcie)."""
    used = {x["photo"] for x in items} | {os.path.join(PHOTOS, r) for r in RECENT}
    import sr
    ov = dict(kv.split("=", 1) for kv in os.environ.get("SOCIAL_PHOTOS", "").split(",") if "=" in kv)
    if ov.get("cover"):
        q = os.path.join(PHOTOS, ov["cover"] + ".jpg"); dst = os.path.join(hi, "cover_" + os.path.basename(q))
        (sr.upscale if do_sr else shutil.copy)(hires(q), dst); COVER_SRC[:] = [q]; print("  okładka (wybrana):", ov["cover"]); return dst
    for c in pool[:20]:
        if c["photo"] in used or any(c["photo"] == x["photo"] for x in items): continue
        if do_verify and not photo_ok(c["photo"])[0]: continue
        dst = os.path.join(hi, "cover_" + os.path.basename(c["photo"]))
        (sr.upscale if do_sr else shutil.copy)(hires(c["photo"]), dst)
        if not do_sr or sr.sharpness(dst) >= float(os.environ.get("MIN_SHARP", "25")):
            print("  okładka:", c["title"][:50]); COVER_SRC[:] = [c["photo"]]; return dst
    # brak innej pozycji – wolne zdjęcie z tej samej puli tematycznej (nigdy to samo co w poście)
    qs = [q for x in items for q in photo_group(x["photo"])]
    if R.FESTIVE: qs = sorted(set(qs) | set(photo_group(os.path.join(PHOTOS, "xmas-1.jpg"))) | set(photo_group(os.path.join(PHOTOS, "santa-1.jpg"))), key=lambda q: ("xmas" not in q and "santa" not in q, q))
    for q in qs:
        if q in used or (do_verify and not photo_ok(q)[0]): continue
        dst = os.path.join(hi, "cover_" + os.path.basename(q))
        (sr.upscale if do_sr else shutil.copy)(hires(q), dst)
        print("  okładka (z puli):", os.path.basename(q)); COVER_SRC[:] = [q]; return dst
    raise SystemExit("Brak wolnego zdjęcia na okładkę – post nie wychodzi (zasada: bez powtórek).")


def color_start(state):
    return (state.get("next_color", 0) + int(os.environ.get("SOCIAL_COLOR_SHIFT", "0"))) % 5


def build(kind, today, out, do_verify=True, do_sr=True):
    os.makedirs(out, exist_ok=True)
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    used = set(state.get("used_ids", [])[-60:])
    snap, pm = load()
    if kind == "app":
        return build_app(today, out, state)
    SER.clear(); SER.update(SERIES.get(os.environ.get("SOCIAL_PID", ""), {}))
    N = 3 if kind == "fest" else 6
    cands, rng = select(kind, snap, pm, today)
    avoid_ids = set(x for x in os.environ.get("SOCIAL_AVOID_IDS", "").split(",") if x)   # pozycje z innych postów w toku
    only = [x for x in os.environ.get("SOCIAL_ONLY", "").split(",") if x]   # ręcznie wybrane pozycje (np. podział posta)
    if only:
        byid = {c["id"]: c for c in cands}; cands = [byid[i] for i in only if i in byid]
    else:
        cands = [c for c in cands if c["id"] not in used and c["id"] not in avoid_ids] or [c for c in cands if c["id"] not in avoid_ids]
    print(f"{kind}: {len(cands)} kandydatów, {fmt_range(*rng)}")
    items, rejected = [], []
    import random
    rnd = random.Random(today.toordinal())   # przy równej ocenie co tydzień inna kolejność
    for c in cands: c["score"] += rnd.random() * 0.9
    pool = list(cands) if only else sorted(cands, key=lambda x: -x["score"])
    tries = 0
    while only and pool:   # podział: dokładnie te pozycje, w tej kolejności
        x = pool.pop(0); x["check"] = "sprawdzone przy pierwszej wersji"; items.append(x)
    while not only and len(items) < N and pool and tries < 16:
        trial = pick(items + pool, n=N, min_cities=2 if N < 6 else 3, max_free=3 if kind in ("weekend", "nye") else None, cat_cap=kind in ("weekend", "nye"))
        new = [x for x in trial if x not in items]
        if not new: break
        for x in new:
            pool.remove(x); tries += 1
            ok, note = verify(x) if do_verify else (True, "bez sprawdzania")
            if ok and do_verify:
                pok, why = photo_ok(x["photo"])
                if not pok: ok, note = False, "zdjęcie: " + why
            x["check"] = note
            (items if ok else rejected).append(x)
            print(("  OK  " if ok else "  ODRZ") + f" {x['city']:<14} {x['title'][:60]} | {note}")
    if len(items) < 3:
        print("Za mało pewnych pozycji – post nie wychodzi."); json.dump({"kind": kind, "skip": True, "rejected": rejected}, open(os.path.join(out, "manifest.json"), "w"), default=str, indent=1)
        return None
    items = items if only else spread_free(pick(items, n=min(N, len(items)), min_cities=2 if N < 6 else 3, max_free=3 if kind in ("weekend", "nye") else None, cat_cap=kind in ("weekend", "nye")))
    # ręcznie wybrane zdjęcia (np. od Julki): SOCIAL_PHOTOS="id=nazwa,...,cover=nazwa"
    ov = dict(kv.split("=", 1) for kv in os.environ.get("SOCIAL_PHOTOS", "").split(",") if "=" in kv)
    for x in items:
        if x["id"] in ov: x["photo"] = os.path.join(PHOTOS, ov[x["id"]] + ".jpg")
    # każde zdjęcie raz w poście + rotacja między postami
    RECENT.clear(); RECENT.update(state.get("recent_photos", [])); COVER_SRC.clear()
    RECENT.update(x for x in os.environ.get("SOCIAL_AVOID", "").split(",") if x)   # zdjęcia postów jeszcze nieopublikowanych
    if os.environ.get("SOCIAL_KEEP") != "1":   # SOCIAL_KEEP: przebudowa z DOKŁADNIE tymi samymi zdjęciami
        items = unique_photos(items, RECENT, (lambda q: photo_ok(q)[0]) if do_verify else None)
    if len(items) < 3:
        print("Za mało pozycji z różnymi zdjęciami – post nie wychodzi."); return None
    # zdjęcia x4 + kontrola ostrości
    hi = os.path.join(out, "hi"); os.makedirs(hi, exist_ok=True)
    import sr
    MIN_SHARP = float(os.environ.get("MIN_SHARP", "25"))
    keep = []
    for x in items:
        dst = os.path.join(hi, os.path.basename(x["photo"]))
        if do_sr:
            sr.upscale(hires(x["photo"]), dst)
        else:   # tylko do szybkich testów układu – nigdy w produkcji (flow.py zawsze z x4)
            shutil.copy(x["photo"], dst)
        x["hi"] = dst; x["sharp"] = round(sr.sharpness(dst), 1)
        if do_sr and x["sharp"] < MIN_SHARP:
            print(f"  ODRZ (nieostre {x['sharp']}) {x['title'][:50]}"); rejected.append(x); continue
        keep.append(x)
    items = keep
    if len(items) < 3:
        print("Za mało ostrych zdjęć – post nie wychodzi."); return None
    c0 = color_start(state); col = lambda k: R.CYCLE[(c0 + k) % 5]  # noqa: E731
    R.FESTIVE = kind in ("xmas", "mix", "fest")
    off = 1 if (SER.get("tile") or os.environ.get("SOCIAL_TILE")) == "xgreen" else 0   # kolor okładki (szachownica)
    if R.FESTIVE: col = lambda k: ("xred", "xgreen")[(k + off) % 2]  # noqa: E731
    files = {}
    rs = fmt_range(*rng); cities = " · ".join(dict.fromkeys(x["city"] for x in items))
    # okładka NA PRZEMIAN: napis / zdjęcie (Bartosz 22.12 – żeby kafelki na profilu nie były monotonne)
    # format posta po kolei: napis → zdjęcie → rolka (Bartosz 22.12: „raz rolka, raz…” – kafelki na zmianę)
    style = SER.get("fmt") or os.environ.get("SOCIAL_COVER") or state.get("next_format") or state.get("next_cover", "text")
    kick, big, sub = {
        "nye": (f"NEW YEAR'S EVE & WEEKEND · {rs.upper()}", ["New Year's Eve", "in the UAE."], f"{len(items)} picks, checked with the organisers."),
        "fest": (SER.get("kick", ""), SER.get("big", ["", ""]), f"{len(items)} picks, checked with the organisers."),
        "mix": (f"MERRY CHRISTMAS · {rs.upper()}", ["Your festive", "weekend."] if today.day == 24 else ["Christmas", "& this weekend."], f"{len(items)} picks, checked with the organisers."),
        "xmas": (f"MERRY CHRISTMAS · {rs.upper()}", ["Christmas feasts", "& brunches."], f"{len(items)} picks, checked with the organisers."),
        "weekend": (f"THIS WEEKEND · {rs.upper()}", ["This weekend", "in the UAE."], f"{len(items)} picks, checked with the organisers."),
        "free": (f"FREE THIS WEEK · {rs.upper()}", ["Free things", "to do this week."], "No ticket needed."),
        "deals": ("BRUNCHES & DEALS THIS WEEKEND", ["Your weekend", "brunch, sorted."], f"{len(items)} brunches"),
    }[kind]
    if style == "framephoto" or (R.FESTIVE and style == "text" and os.environ.get("SOCIAL_FESTIVE_PHOTO") == "1"):
        cover = R.card_cover(col(0), cover_photo(items, pool, hi, do_verify, do_sr), kick, big, cities, os.path.join(out, "01_cover.jpg"),
                             info=[f"{x['title'][:38]}{'…' if len(x['title']) > 38 else ''}" for x in items[:3]])
    elif style == "custom":   # gotowa grafika jako okładka (Bartosz 24.12: 6/6 = czerwone „Merry Christmas” ze zdjęciem)
        from PIL import Image as _I
        cover = os.path.join(out, "01_cover.jpg"); os.makedirs(out, exist_ok=True)
        _I.open(os.path.join(os.path.dirname(__file__), os.environ["SOCIAL_COVER_IMG"])).convert("RGB").resize((1080, 1350), _I.LANCZOS).save(cover, quality=95)
        _c = _I.open(cover); _d = __import__("PIL.ImageDraw", fromlist=["x"]).Draw(_c); _f = R.sans(30, "SemiBold")
        _d.text((1080 - 60 - _d.textlength("Swipe →", font=_f), 1350 - 90), "Swipe →", font=_f, fill=R.CREAM); _c.save(cover, quality=95)   # jak na innych okładkach
    elif style == "reel":
        cover = R.card_slogan(col(0), kick, big, [sub], cities, os.path.join(out, "01_cover.jpg"))
    elif style == "photo":
        cover = R.card_photo(cover_photo(items, pool, hi, do_verify, do_sr), kick, " ".join(big), f"{len(items)} picks · {cities}", os.path.join(out, "01_cover.jpg"))
    else:
        cover = R.card_slogan(col(0), kick, big, [sub], cities, os.path.join(out, "01_cover.jpg"))
    files["carousel"] = [cover]
    for i, x in enumerate(items):
        files["carousel"].append(R.card_frame(col(i + 1) if kind in ("deals", "xmas", "mix", "fest") else R.CAT_COL.get(x["cat"], col(i + 1)), x["hi"], ("Christmas" if kind == "xmas" or (kind in ("mix", "fest") and re.search(FEST, x["title"], re.I)) else R.CAT_LABEL.get(x["cat"], x["cat"].title())), x["title"],
                                              x["when"], x["where"], x["price"], f"{i + 1} / {len(items)}", os.path.join(out, f"{i + 2:02d}_item.jpg"), free=x["free"]))
    files["carousel"].append(R.card_end(col(0), os.path.join(out, f"{len(items) + 2:02d}_app.jpg")))
    if True:   # rolka zawsze (TikTok, podgląd); na Instagram idzie tylko w formacie „reel” (wtedy bez karuzeli)
        files["reel"] = R.reel((col(0), kick, big, cities),
                               [(x["hi"], R.CAT_LABEL.get(x["cat"], x["cat"]), x["title"], x["when"], x["where"], x["price"]) for x in items],
                               os.path.join(out, "reel.mp4"), os.path.join(out, "reel_cover.jpg"),
                               intro_img=cover if style in ("framephoto", "photo", "custom") else None)
    files["story"] = R.story(col(0), {"weekend": "THIS WEEKEND", "fest": SER.get("kick", "").split(" · ")[0], "mix": "MERRY CHRISTMAS", "xmas": "CHRISTMAS & BOXING DAY", "nye": "NEW YEAR'S EVE", "free": "FREE THIS WEEK", "deals": "BRUNCHES THIS WEEKEND"}[kind] + f" · {rs.upper()}",
                             {"weekend": ["New post:", "this weekend", "in the UAE."], "xmas": ["New post:", "Christmas feasts", "& brunches."], "mix": ["New post:", "Christmas", "& this weekend."], "fest": ["New post:"] + SER.get("big", []), "nye": ["New post:", "New Year's Eve", "in the UAE."], "free": ["New post:", "free things", "to do."], "deals": ["New post:", "weekend", "brunches."]}[kind],
                             [f"{len(items)} picks · {cities}"], os.path.join(out, "story.jpg"))
    # relacja = kilka slajdów (decyzja Bartosza 20.12): okładka → po jednym wydarzeniu → apka
    files["stories"] = [files.pop("story")]
    for i, x in enumerate(items):
        files["stories"].append(R.story_item(col(i + 1) if kind in ("deals", "xmas", "mix", "fest") else R.CAT_COL.get(x["cat"], col(i + 1)), x["hi"], ("Christmas" if kind == "xmas" or (kind in ("mix", "fest") and re.search(FEST, x["title"], re.I)) else R.CAT_LABEL.get(x["cat"], x["cat"].title())),
                                             x["title"], x["when"], x["where"], x["price"], f"{i + 1} / {len(items)}", os.path.join(out, f"story_{i + 1:02d}.jpg"), free=x["free"]))
    files["stories"].append(R.story(col(0), "OUTTODAY", ["All of this", "and more", "in one app."], ["Events, places, brunches & deals", "across all seven emirates."], os.path.join(out, "story_end.jpg")))
    cap = captions(kind, items, rng)
    man = {"kind": kind, "date": today.isoformat(), "range": [rng[0].isoformat(), rng[1].isoformat()], "color_index": c0, "cover": style,
           "photos": [os.path.basename(x["photo"]) for x in items] + ([os.path.basename(COVER_SRC[0])] if COVER_SRC else []),
           "items": [{k: v for k, v in x.items() if k not in ("photo",)} for x in items], "rejected": [{k: v for k, v in x.items() if k in ("title", "city", "url", "check")} for x in rejected],
           "files": files, "captions": cap, "groups": group_texts(kind, items, rng), "colors_used": 1}
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), default=str, indent=1, ensure_ascii=False)
    print(json.dumps(cap, ensure_ascii=False, indent=1))
    return man


def build_app(today, out, state):
    n = (today - APP_START).days // 7 if today >= APP_START else 0
    variant = "phone" if (n // 7) % 2 == 0 else "scroll"
    c0 = color_start(state); col = R.CYCLE[c0]
    shot_full = os.path.join(out, "site_full.png"); shot = os.path.join(out, "site.png")
    screenshot(shot, shot_full)
    files = {}
    if variant == "phone":
        topics = [("TODAY · EVENTS · DEALS", ["Every concert,", "brunch and market.", "One free app."]), ("PLACES", ["Beaches, parks", "and day trips.", "All in one app."]),
                  ("DEALS", ["Brunches, pool passes", "and happy hours.", "All in one app."])]
        k, lines = topics[(n // 14) % len(topics)]
        files["image"] = R.card_phone(col, k, lines, shot, os.path.join(out, "app_phone.jpg"))
    else:
        files["reel"] = R.scroll_video(col, shot_full, os.path.join(out, "app_scroll.mp4"))
    cap = {"instagram": "Everything on today in the UAE – events, places, brunches & deals in one free app 🌅\n\nFree on the App Store & Google Play. Link in bio.\n\n#UAE #Dubai #AbuDhabi #ThingsToDoUAE #OutToday",
           "tiktok": "What's on today in the UAE? 🌅 Search \"OutToday\" on the App Store & Google Play #UAE #Dubai #AbuDhabi #OutToday",
           "facebook": "Everything on today in the UAE – events, places, brunches & deals in one free app 🌅\n\nGet the free app: outtodayapp.github.io"}
    man = {"kind": "app", "variant": variant, "date": today.isoformat(), "color_index": c0, "files": files, "captions": cap, "items": [], "colors_used": 1}
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), indent=1, ensure_ascii=False)
    return man


def screenshot(path, full_path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
        pg.goto("https://outtodayapp.github.io/", wait_until="networkidle", timeout=60000); pg.wait_for_timeout(2500)
        pg.screenshot(path=path); pg.screenshot(path=full_path, full_page=True); b.close()


# Świąteczna seria kafelków 24–27.12 (Bartosz 23.12): 3 posty dziennie 12:00 / 17:00 / 21:00 ZEA, krótkie (3 pozycje),
# okładki-kolory czerwony/zielony na przemian (szachownica na profilu). tile: kolor okładki; fmt: text = karuzela, reel = sama rolka.
SERIES = {   # Bartosz 23.12 10:12: 6 kafelków – dziś 3 i jutro 3 (14/17/21 dziś, 12/17/21 jutro), kolory na przemian:
             # śr14 ziel., śr17 czerw. (2026-12-23-weekend), śr21 ziel., czw12 czerw., czw17 ziel. (2026-12-24-weekend), czw21 czerw.
    "2026-12-23-am":  dict(hour=16, win=("2026-12-23", "2026-12-23"), tile="xgreen", fmt="text", food=True,
                           kick="TODAY · 23 DEC", big=["Christmas week", "in the UAE."], head="Christmas week in the UAE – what's on today"),
    "2026-12-23-eve": dict(hour=21, win=("2026-12-24", "2026-12-24"), tile="xgreen", fmt="text", food=True,
                           kick="TOMORROW · CHRISTMAS EVE", big=["Christmas Eve", "plans."], head="Christmas Eve plans in the UAE – tomorrow"),
    "2026-12-24-am":  dict(hour=12, win=("2026-12-24", "2026-12-24"), tile="xred", fmt="text", food=True,
                           kick="CHRISTMAS EVE · TODAY", big=["Christmas Eve", "in the UAE."], head="Christmas Eve in the UAE – today"),
    "2026-12-24-eve": dict(hour=21, win=("2026-12-25", "2026-12-25"), tile="xred", fmt="text", food=True, xmas_only=True,
                           kick="TOMORROW · CHRISTMAS DAY", big=["Christmas Day", "brunches."], head="Christmas Day brunches in the UAE – tomorrow"),
}
SER = {}   # bieżący wpis serii (ustawiany przez flow.py przez SOCIAL_PID)


def select_fest(snap, pm, a, b, food, xmas_only=False):
    out = []
    for e in snap["events"]:
        s0, en = d(e["start_date"]), d(e.get("end_date") or e["start_date"])
        if not s0 or en < a or s0 > b or (en - s0).days > 30: continue
        if xmas_only and not re.search(FEST, e["title"], re.I): continue
        dow = e.get("days_of_week"); day = max(s0, a)
        if dow:
            while day <= min(en, b) and ((day.weekday() + 1) % 7) not in dow: day += dt.timedelta(days=1)
            if day > min(en, b): continue
        it = ev_item(e, pm, day, 2, food=food and bool(re.search(FEST, e["title"], re.I)))
        if it:
            if re.search(FEST, it["title"], re.I): it["score"] += 2
            out.append(it)
    if food:
        for x in snap["deals"]:
            if x.get("deal_type") != "brunch" or not x.get("official_url") or not x.get("price_text"): continue
            if xmas_only and not re.search(FEST, x["title"], re.I): continue
            if x.get("valid_until") and d(x["valid_until"]) < a: continue
            dow = x.get("days_of_week") or [0, 1, 2, 3, 4, 5, 6]
            days = [a + dt.timedelta(days=k) for k in range((b - a).days + 1) if ((a + dt.timedelta(days=k)).weekday() + 1) % 7 in dow]
            p = photo_for(pm, "deal", x["id"])
            if not days or not p: continue
            out.append({"id": x["id"], "table": "deals", "title": x["title"], "cat": "brunch", "city": x.get("city") or "", "free": False,
                        "photo": p, "url": x["official_url"], "score": 4 + (2 if re.search(FEST, x["title"], re.I) else 0), "date": days[0],
                        "when": fmt_day(days[0]) + (f" · {hhmm(x.get('start_time'))}" if x.get("start_time") else ""),
                        "where": short_venue(x.get("venue"), x.get("city")), "price": short_price(x["price_text"]), "verified_at": x.get("verified_at")})
    return out, (a, b)


# Wyjątki świąteczne (decyzje Bartosza): None = tego dnia bez posta
SPECIAL = {dt.date(2026, 12, 23): "weekend", dt.date(2026, 12, 24): None,   # pierwszy post weekendowy w środę 23.12 zamiast czw (Bartosz 22.12)
           dt.date(2026, 12, 29): "nye",   # Sylwester w czwartek → post sylwestrowo-weekendowy we wtorek 29.12
           dt.date(2026, 12, 31): None}


def due_kind(today):
    """Który post wypada dziś (pon free, śr deals, czw weekend, sob app co 7 tygodni)."""
    if today in SPECIAL: return SPECIAL[today]
    wd = today.weekday()
    if wd == 0: return "free"
    if wd == 2: return "deals"
    if wd == 3: return "weekend"
    if wd == 5 and today >= APP_START and (today - APP_START).days % 49 == 0: return "app"
    return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", default="auto"); ap.add_argument("--date"); ap.add_argument("--out", default="/tmp/post")
    ap.add_argument("--no-verify", action="store_true"); ap.add_argument("--no-sr", action="store_true")
    a = ap.parse_args()
    today = d(a.date) if a.date else uae_today()
    kind = due_kind(today) if a.kind == "auto" else a.kind
    if not kind:
        print("Dziś nie ma posta."); sys.exit(0)
    build(kind, today, a.out, not a.no_verify, not a.no_sr)
