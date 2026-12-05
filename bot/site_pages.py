"""Strony udostępnianych wpisów na outtodayapp.github.io (uruchamiane z repo strony, co kilka godzin, koszt 0 USD).
Dla każdego zatwierdzonego, aktualnego eventu / miejsca / oferty tworzy e/<rodzaj>-<id>.html z tagami Open Graph,
dzięki którym WhatsApp, Instagram itd. pokazują w wiadomości tytuł, opis i ZDJĘCIE (to samo co w apce).
Dane: publiczny klucz bazy (tylko zatwierdzone wpisy). Zdjęcia: app/assets/photos/full. Reguły doboru zdjęć czytane z app/src/photos.ts.
Użycie: python bot/site_pages.py <katalog_strony>"""
import datetime as dt
import html
import json
import os
import re
import shutil
import sys

import requests

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = sys.argv[1]
SITE = "https://outtodayapp.github.io"
URL = "https://ibpuispeimyyqiailjfy.supabase.co"
KEY = "sb_publishable_2SPY_zl7rAw7K5D1T2TzwQ_mxpzYrCS"  # publiczny klucz apki (tylko odczyt zatwierdzonych wpisów)
H = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}
# Linki do sklepów: wpisz, gdy apka będzie publicznie dostępna (wtedy na stronach pojawi się przycisk "Get the app").
PLAY_URL = ""      # np. https://play.google.com/store/apps/details?id=ae.outtoday.app
APPSTORE_URL = ""  # np. https://apps.apple.com/app/id...
GETAPP = (" ".join(f'<a href="{u}">{n}</a>' for n, u in (("Google Play", PLAY_URL), ("App Store", APPSTORE_URL)) if u)
          or '<span class="soon">Coming soon</span>')
today = dt.datetime.now(dt.timezone(dt.timedelta(hours=4))).date().isoformat()

# ---- reguły zdjęć z app/src/photos.ts (jedno źródło prawdy z apką)
ts = open(os.path.join(ROOT, "app/src/photos.ts"), encoding="utf-8").read()
lm_block = ts[ts.index("const LANDMARKS"):ts.index("const RULES")]
rules_block = ts[ts.index("const RULES"):ts.index("const CAT")]
cat_block = ts[ts.index("const CAT"):ts.index("const CITY_SUFFIX")]
pat = re.compile(r"\[/(.+?)/i, '(\w+)'\]")
LANDMARKS = [(re.compile(a.replace("\\/", "/"), re.I), b) for a, b in pat.findall(lm_block)]
RULES = [(re.compile(a.replace("\\/", "/"), re.I), b) for a, b in pat.findall(rules_block)]
CAT = {k: re.findall(r"'(\w+)'", v) for k, v in re.findall(r"(\w+): \[([^\]]*)\]", cat_block)}
NO_FALLBACK = set(re.findall(r"'(\w+)'", ts[ts.index("const NO_FALLBACK"):].split("\n")[0]))
CITY_SUFFIX = {"Dubai": "dubai", "Abu Dhabi": "abudhabi", "Sharjah": "sharjah", "Ras Al Khaimah": "rak"}

photo_dir = os.path.join(ROOT, "app/assets/photos")
_dis = ts[ts.index("const DISABLED"):]
DISABLED = set(re.findall(r"'([\w-]+)'", _dis[:_dis.index("]);")]))  # jak w apce: wyłączone zdjęcia
files = sorted(f for f in os.listdir(photo_dir) if f.endswith(".jpg") and f[:-4] not in DISABLED)
FILES: dict[str, list[str]] = {}
for f in files:
    FILES.setdefault(re.sub(r"-\d+\.jpg$", "", f), []).append(f)


def fnv(s: str) -> int:  # to samo co hash() w photos.ts
    h = 2166136261
    for ch in s.encode("utf-16-le").decode("utf-16-le"):
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


# Mapa z apki (audit/photo_map.json, robi ją workflow photo-audit tą samą logiką co telefon): strona pokazuje to samo zdjęcie co apka.
# Karta spoza mapy (dodana po ostatnim audycie) – uproszczone reguły poniżej.
try:
    PMAP = json.load(open(os.path.join(ROOT, "audit/photo_map.json"), encoding="utf-8"))
except Exception:
    PMAP = {}


def photo_for(kind: str, key: str, title: str, place_text: str, cat: str, city: str, avoid: str | None = None) -> str | None:
    if key in PMAP:
        f = PMAP[key] + ".jpg"
        return f if f in files else None
    lm = next((k for r, k in LANDMARKS if r.search(place_text)), None)
    if lm and lm in FILES:
        pool = FILES[lm]
    else:
        keys = None
        if kind != "deal" or not cat or cat == "other":
            hit = next((k for r, k in RULES if r.search(title)), None)
            if hit and hit in FILES:
                keys = [hit]
            elif hit in NO_FALLBACK:
                return None
        if not keys and kind == "event":
            return None  # jak w apce: event bez rozpoznanego rodzaju = ikonka, nie zdjęcie kategorii
        keys = keys or CAT.get(cat, [])
        suf = CITY_SUFFIX.get(city)
        pool = []
        for k in keys:
            pool += FILES.get(k, [])
            if suf:
                pool += FILES.get(f"{k}_{suf}", [])
    if not pool:
        return None
    i = fnv(key) % len(pool)
    if len(pool) > 1 and pool[i] == avoid:  # jak w apce: inne niż poprzednia karta
        i = (i + 1) % len(pool)
    return pool[i]


def _font(size: int, black: bool = False):
    from PIL import ImageFont
    names = ([os.path.join(ROOT, "bot/fonts/InterDisplay-Black.otf")] if black else [os.path.join(ROOT, "bot/fonts/Inter-SemiBold.otf")]) + [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"]
    for f in names:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def share_card(src: str | None, out: str) -> None:
    """Obrazek podglądu linku (WhatsApp, Instagram, Facebook) 1200x630.
    4.12.2026 (Bartosz wybrał wariant A): zdjęcie u góry, granatowy pas u dołu z dużym logo i nazwą."""
    from PIL import Image, ImageDraw
    W, H, TOP = 1200, 630, 370
    NAVY, GOLD = (30, 40, 70), (255, 179, 107)
    im = Image.new("RGB", (W, H), NAVY)
    if src:
        ph = Image.open(src).convert("RGB")
        k = max(W / ph.width, TOP / ph.height)
        ph = ph.resize((round(ph.width * k) + 1, round(ph.height * k) + 1), Image.LANCZOS)
        x, y = (ph.width - W) // 2, (ph.height - TOP) // 3
        im.paste(ph.crop((x, y, x + W, y + TOP)), (0, 0))
    if not src:  # bez zdjęcia: logo i nazwa na środku granatowego tła
        S = 260
        logo = Image.open(os.path.join(ROOT, "app/assets/icon.png")).convert("RGBA").resize((S, S), Image.LANCZOS)
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=56, fill=255)
        im.paste(logo, ((W - S) // 2, 60), mask)
        dr = ImageDraw.Draw(im)
        for txt, fn, col, y in (("OutToday", _font(110, black=True), (255, 255, 255), 350), ("What's on in the UAE · free app", _font(40), GOLD, 495)):
            dr.text(((W - dr.textlength(txt, font=fn)) / 2, y), txt, font=fn, fill=col)
        im.save(out, "JPEG", quality=72, optimize=True, progressive=True)
        return
    S = 230
    logo = Image.open(os.path.join(ROOT, "app/assets/icon.png")).convert("RGBA").resize((S, S), Image.LANCZOS)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=50, fill=255)
    im.paste(logo, (50, 330), mask)
    dr = ImageDraw.Draw(im)
    dr.text((310, 400), "OutToday", font=_font(110, black=True), fill=(255, 255, 255))
    dr.text((316, 535), "What's on in the UAE · free app", font=_font(40), fill=GOLD)
    im.save(out, "JPEG", quality=72, optimize=True, progressive=True)


def get(table: str, cols: str, extra: str = "") -> list:
    out, off = [], 0
    while True:
        r = requests.get(f"{URL}/rest/v1/{table}?status=eq.approved&select={cols}{extra}&limit=1000&offset={off}", headers=H, timeout=60)
        r.raise_for_status()
        rows = r.json()
        out += rows
        if len(rows) < 1000:
            return out
        off += 1000


ev = get("events", "id,title,category,start_date,end_date,start_time,end_time,venue,area,city,price_text,is_free,description,official_url,url",
         f"&or=(end_date.gte.{today},and(end_date.is.null,start_date.gte.{today}))")
pl = get("places", "id,name,category,area,city,hours_text,price_text,is_free,description,official_url")
dl = get("deals", "id,title,deal_type,venue,area,city,price_text,details,start_time,end_time,official_url,days_of_week")

LABEL = {"music": "Music & Shows", "culture": "Culture & Art", "sport": "Sport & Fitness", "food": "Food & Drinks", "festivals": "Festivals",
         "nightlife": "Nightlife", "classes": "Classes & Workshops", "nature": "Nature & Outdoors", "community": "Community", "family": "Family",
         "market": "Markets", "beaches": "Beaches & Pools", "parks": "Parks & Nature", "museums": "Museums & Culture", "attractions": "Attractions",
         "active": "Sport & Active", "kids": "Kids & Play", "markets": "Markets & Malls", "studios": "Classes & Studios", "daytrips": "Day Trips",
         "day_pass": "Day pass", "brunch": "Brunch", "ladies_night": "Ladies' night", "happy_hour": "Happy hour", "night_out": "Night out",
         "lunch": "Business lunch", "dinner": "Dinner deal", "quiz": "Quiz night", "breakfast": "Breakfast", "staycation": "Staycation"}


# 5.12.2026 (Bartosz: „strona za sucha, bliżej apki”): kolory kart kategorii z app/src/theme.ts – jedno źródło z apką
_th = open(os.path.join(ROOT, "app/src/theme.ts"), encoding="utf-8").read()
THEME = {}
for _k, *_v in re.findall(r"(\w+): \{ label: '([^']*)', card: '(#[0-9A-Fa-f]{6})', title: '(#[0-9A-Fa-f]{6})', sub: '(#[0-9A-Fa-f]{6})', accent: '(#[0-9A-Fa-f]{6})' \}", _th):
    THEME.setdefault(_k, dict(zip(("label", "card", "title", "sub", "accent"), _v)))
TH_FALLBACK = {"label": "Other", "card": "#33425A", "title": "#EDF2F9", "sub": "#C2CEDF", "accent": "#B3C1D6"}
EMO = {"music": "🎵", "nightlife": "🌙", "sport": "🏅", "family": "👨‍👩‍👧", "culture": "🎨", "food": "🍽️", "festivals": "🎉",
       "community": "🤝", "classes": "🎓", "market": "🛍️", "markets": "🛍️", "nature": "🌿", "wellness": "🧘", "brunch": "🥂",
       "happy_hour": "🍹", "ladies_night": "💃", "day_pass": "🏖️", "night_out": "🌃", "breakfast": "🥐", "lunch": "🍱", "dinner": "🍝",
       "quiz": "❓", "staycation": "🏨"}
APP_CSS = """
  .brand { display:flex; align-items:center; gap:12px; margin:0 0 14px; }
  .brand img { width:46px; height:46px; border-radius:12px; }
  .brand span { font-size:34px; font-weight:900; letter-spacing:-0.5px; color:#EAF1FF; }
  h1 { font-size:24px; } h3 { color:#EAF1FF; font-size:18px; }
  .tabs button { border:1.5px solid #24385C; background:#1B2D4F; padding:8px 15px; }
  .tabs button::before { content:"\\1F4CD  "; }
  .tabs button.on { background:#1B2D4F; color:#EAF1FF; border-color:#8FB4FF; box-shadow:0 0 0 1px #8FB4FF inset; }
  .cats { display:flex; gap:4px; overflow-x:auto; padding:12px 0 4px; scrollbar-width:none; }
  .cats::-webkit-scrollbar { display:none; }
  .cats button { flex:none; width:70px; background:none; border:0; color:#EAF1FF; font:12px/1.2 -apple-system, "Segoe UI", Roboto, Arial, sans-serif; cursor:pointer; padding:0; }
  .cats i { display:flex; align-items:center; justify-content:center; width:46px; height:46px; margin:0 auto 4px; border-radius:13px;
            font-style:normal; font-size:22px; border:2px solid transparent; }
  .cats button.on i { border-color:#EAF1FF; } .cats button.on { font-weight:700; }
  .ev { align-items:center; gap:14px; padding:12px; border-radius:18px; margin:10px 0; background:var(--c,#1C3A7A); }
  .ev img, .ev .noimg { width:63px; height:94px; border-radius:12px; }
  .ev b { color:var(--t,#EAF1FF); font-size:17px; line-height:1.25; margin:3px 0 3px; }
  .ev small { color:var(--s,#B7CEFF); font-size:13.5px; }
  .pills { display:flex !important; flex-direction:row !important; flex-wrap:wrap; gap:6px; align-self:flex-start; }
  .pill { flex:none; }
  .pill { font-size:11px; font-weight:700; border-radius:9px; padding:1px 8px; border:1.5px solid var(--a,#A9C6FF); color:var(--a,#A9C6FF); }
  .pill.free { background:#7CF0C0; border-color:#7CF0C0; color:#0D1B33; }
"""
CAT_JS = """<script>
(function () {
  function vis() { return Array.prototype.find.call(document.querySelectorAll('main section'), function (s) { return !s.hidden; }); }
  function apply(c) {
    document.querySelectorAll('.cats button').forEach(function (x) { x.classList.toggle('on', x.dataset.k === c); });
    var sec = vis(); if (!sec) return;
    sec.querySelectorAll('.ev').forEach(function (a) { a.hidden = c !== 'all' && a.dataset.k !== c; });
    sec.querySelectorAll('h3').forEach(function (h) {
      var n = h.nextElementSibling, any = false;
      while (n && n.tagName !== 'H3') { if (n.classList.contains('ev') && !n.hidden) any = true; n = n.nextElementSibling; }
      h.hidden = !any;
    });
  }
  document.querySelectorAll('.cats button').forEach(function (b) { b.onclick = function () { apply(b.dataset.k); }; });
  document.querySelectorAll('.tabs button').forEach(function (b) { b.addEventListener('click', function () { apply('all'); }); });
})();
</script>"""


def theme(cat: str) -> dict:
    return THEME.get(cat) or TH_FALLBACK


def style_vars(cat: str) -> str:
    t = theme(cat)
    return f'style="--c:{t["card"]};--t:{t["title"]};--s:{t["sub"]};--a:{t["accent"]}"'


def cat_tiles(keys) -> str:
    seen = []
    for k in keys:
        if k and k not in seen:
            seen.append(k)
    out = ['<button class="on" data-k="all"><i style="background:#1B2D4F;border-color:#EAF1FF">✨</i>All</button>']
    for k in seen:
        t = theme(k)
        out.append(f'<button data-k="{html.escape(k)}"><i style="background:{t["card"]}">{EMO.get(k, "✨")}</i>{html.escape(t["label"])}</button>')
    return "".join(out)


def app_look(page: str, cats: str = "") -> str:
    """Wygląd jak w apce: logo + nazwa, kafelki kategorii pod miastami, kolorowe karty."""
    page = page.replace("</style>", APP_CSS + "</style>", 1)
    page = page.replace("<main>", '<main>\n  <div class="brand"><img src="apple-touch-icon.png" alt=""><span>OutToday</span></div>', 1)
    if cats:
        page = re.sub(r'(<nav class="tabs">.*?</nav>)', lambda m: m.group(1) + f'\n  <nav class="cats">{cats}</nav>', page, count=1, flags=re.S)
        if '<nav class="cats">' not in page:  # strony miast: bez zakładek miast
            page = page.replace("{{CATSLOT}}", f'<nav class="cats">{cats}</nav>')
        page = page.replace("</body>", CAT_JS + "\n</body>", 1)
    return page


def fmt(d: str | None) -> str:
    return dt.date.fromisoformat(d).strftime("%a %d %b %Y").replace(" 0", " ") if d else ""


def hm(t: str | None) -> str:
    return (t or "")[:5]


e = lambda v: html.escape(str(v or ""), quote=True)  # noqa: E731
TPL = open(os.path.join(ROOT, "bot/site_page.html"), encoding="utf-8").read().replace("{{GETAPP}}", GETAPP)

os.makedirs(os.path.join(OUT, "e"), exist_ok=True)
os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
used = set()
keep = set()
for kind, rows in (("event", ev), ("place", pl), ("deal", dl)):
    for x in rows:
        title = x.get("title") or x.get("name") or ""
        cat = x.get("category") or x.get("deal_type") or ""
        where = " · ".join(v for v in (x.get("venue"), x.get("area"), x.get("city")) if v)
        if kind == "event":
            when = fmt(x["start_date"]) + (f" – {fmt(x['end_date'])}" if x.get("end_date") and x["end_date"] != x["start_date"] else "")
            if x.get("start_time"):
                when += f" · {hm(x['start_time'])}" + (f"–{hm(x['end_time'])}" if x.get("end_time") else "")
        elif kind == "place":
            when = x.get("hours_text") or ""
        else:
            when = f"{hm(x.get('start_time'))}–{hm(x.get('end_time'))}" if x.get("start_time") else ""
        price = (x.get("price_text") or "Free") if x.get("is_free") else (x.get("price_text") or "")
        desc = x.get("description") or x.get("details") or ""
        key = f"{kind}:{x['id']}"
        img = photo_for(kind, key, title, f"{title} {where}", cat, x.get("city") or "")
        if img:
            used.add(img)
        summary = " · ".join(v for v in (when, where, price) if v)
        off = x.get("official_url") or x.get("url") or ""
        rows_html = "".join(f'<p class="row"><b>{k}</b> {e(v)}</p>' for k, v in (("When", when), ("Where", where), ("Price", price)) if v)
        page = (TPL.replace("{{TITLE}}", e(title)).replace("{{OG_DESC}}", e((summary + (" — " + desc if desc else ""))[:280]))
                .replace("{{OG_IMAGE}}", f"{SITE}/img/og-{img}" if img else f"{SITE}/img/og-default.jpg")
                .replace("{{URL}}", f"{SITE}/e/{kind}-{x['id']}.html").replace("{{LABEL}}", e(LABEL.get(cat, "OutToday")))
                .replace("{{IMG}}", f'<img class="photo" src="../img/{img}" alt="">' if img else "")
                .replace("{{ROWS}}", rows_html).replace("{{DESC}}", f'<p class="desc">{e(desc)}</p>' if desc else "")
                .replace("{{OFFICIAL}}", f'<a class="btn ghost" href="{e(off)}" target="_blank" rel="noopener">Official page &amp; tickets</a>' if off.startswith("http") else ""))
        # 1.12.2026: dane strukturalne – Google pokazuje wydarzenia w wynikach („Events” w wyszukiwarce)
        url_ = f"{SITE}/e/{kind}-{x['id']}.html"
        img_url = f"{SITE}/img/{img}" if img else f"{SITE}/img/og-default.jpg"
        addr = {"@type": "PostalAddress", "addressLocality": x.get("city") or "", "addressCountry": "AE"}
        if kind == "event":
            def stamp(d, t):
                return f"{d}T{hm(t)}:00+04:00" if t else d
            ld = {"@context": "https://schema.org", "@type": "Event", "name": title, "url": url_, "image": [img_url],
                  "startDate": stamp(x["start_date"], x.get("start_time")),
                  "endDate": (stamp(x["start_date"], x.get("end_time") or x.get("start_time")) if not x.get("end_date") or x["end_date"] == x["start_date"]
                              else x["end_date"]),
                  "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                  "location": {"@type": "Place", "name": x.get("venue") or x.get("area") or x.get("city") or "", "address": addr},
                  "description": (desc or summary)[:500]}
            if x.get("is_free"):
                ld["isAccessibleForFree"] = True
                ld["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": "AED", "url": off or url_, "availability": "https://schema.org/InStock"}
            else:
                m = re.search(r"AED\s*([\d,]+)", x.get("price_text") or "")
                if m:
                    ld["offers"] = {"@type": "Offer", "price": m.group(1).replace(",", ""), "priceCurrency": "AED", "url": off or url_, "availability": "https://schema.org/InStock"}
        elif kind == "place":
            ld = {"@context": "https://schema.org", "@type": "TouristAttraction", "name": title, "url": url_, "image": [img_url],
                  "address": addr, "description": (desc or summary)[:500]}
        else:
            ld = None
        page = page.replace("{{LD}}", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>" if ld else "")
        name = f"{kind}-{x['id']}.html"
        keep.add(name)
        with open(os.path.join(OUT, "e", name), "w", encoding="utf-8") as fh:
            fh.write(page)

# ---- strona główna "What's on in the UAE today": najważniejsze eventy na dziś i na weekend w każdym mieście (bez całej bazy)
BIG = re.compile(r"etihad arena|etihad park|coca[- ]cola arena|louvre|dubai opera|expo city|global village|yas marina|yas island|yas bay|"
                 r"ferrari world|warner bros|qasr al watan|sheikh zayed festival|liwa|al dhafra|mother of the nation|zayed sports city|"
                 r"museum of the future|cultural foundation|manarat|sharjah light|al majaz|al qasba|meydan|grand prix|marathon|festival|national day|eid al etihad", re.I)
CITIES = ["Dubai", "Abu Dhabi", "Sharjah", "Al Ain", "Ras Al Khaimah", "Ajman", "Fujairah", "Umm Al Quwain"]
td = dt.date.fromisoformat(today)
fri = td + dt.timedelta(days=(4 - td.weekday()) % 7)  # piątek tego tygodnia (albo dziś)
wk = [fri + dt.timedelta(days=i) for i in range(3)]


def on(x: dict, day: dt.date) -> bool:
    return x["start_date"] <= day.isoformat() <= (x.get("end_date") or x["start_date"])


def rank(x: dict) -> tuple:
    big = bool(BIG.search(f"{x['title']} {x.get('venue') or ''}"))
    single = not x.get("end_date") or x["end_date"] == x["start_date"]
    return (not big, not single, x.get("start_time") or "99", x["title"])


PAGE_CATS: list = []


def card(x: dict) -> str:
    PAGE_CATS.append(x.get("category") or "")
    key = f"event:{x['id']}"
    global prev_img
    img = photo_for("event", key, x["title"], f"{x['title']} {x.get('venue') or ''} {x.get('area') or ''}", x.get("category") or "", x.get("city") or "", prev_img)
    prev_img = img
    if img:
        used.add(img)
    when = fmt(x["start_date"]) if not x.get("end_date") or x["end_date"] == x["start_date"] else f"{fmt(x['start_date'])} – {fmt(x['end_date'])}"
    if x.get("start_time"):
        when += f" · {hm(x['start_time'])}"
    price = (x.get("price_text") or "Free") if x.get("is_free") else (x.get("price_text") or "")
    sub = " · ".join(v for v in (x.get("venue"), price) if v)
    emo = {"music": "🎵", "nightlife": "🌙", "sport": "🏅", "family": "👨‍👩‍👧", "culture": "🎭", "food": "🍽️", "festivals": "🎉",
           "community": "🤝", "classes": "🎨", "market": "🛍️", "nature": "🌿", "wellness": "🧘"}.get(x.get("category") or "", "✨")
    pic = f'<img src="img/{img}" alt="" loading="lazy">' if img else f'<span class="noimg">{emo}</span>'
    cat = x.get("category") or ""
    pills = f'<span class="pill">{e(theme(cat)["label"])}</span>' + ('<span class="pill free">FREE</span>' if x.get("is_free") else "")
    return (f'<a class="ev" data-k="{e(cat)}" {style_vars(cat)} href="e/event-{x["id"]}.html">{pic}<span><span class="pills">{pills}</span>'
            f'<b>{e(x["title"])}</b><small>{e(when)}</small><small>{e(sub)}</small></span></a>')


tabs, panels = [], []
prev_img = None
for i, city in enumerate(CITIES):
    mine = [x for x in ev if (x.get("city") or "") == city]
    t_list = sorted((x for x in mine if on(x, td)), key=rank)[:10]
    t_ids = {x["id"] for x in t_list}
    w_list = sorted((x for x in mine if x["id"] not in t_ids and any(on(x, d) for d in wk if d > td)), key=rank)[:10]
    if not t_list and not w_list:
        continue
    slug = city.lower().replace(" ", "-")
    tabs.append(f'<button data-c="{slug}"{" class=on" if not tabs else ""}>{e(city)}</button>')
    body = ""
    if t_list:
        body += f"<h3>Today in {e(city)}</h3>" + "".join(card(x) for x in t_list)
    if w_list:
        body += f"<h3>This weekend in {e(city)}</h3>" + "".join(card(x) for x in w_list)
    panels.append(f'<section id="{slug}"{"" if len(panels) == 0 else " hidden"}><h2>What\'s on in {e(city)}</h2>{body}</section>')
home = app_look(open(os.path.join(ROOT, "bot/site_home.html"), encoding="utf-8").read(), cat_tiles(PAGE_CATS))
home = (home
        .replace("{{GETAPP}}", GETAPP).replace("{{DATE}}", td.strftime("%A %d %B %Y").replace(" 0", " ")).replace("{{TABS}}", "".join(tabs)).replace("{{PANELS}}", "".join(panels)))
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
    fh.write(home)

# ---- "This weekend in the UAE" (weekend.html): tygodniowe podsumowanie piątek–niedziela, bez AI (pomysł właściciela 26.11.2026)
from urllib.parse import quote
wdays = {(d.weekday() + 1) % 7 for d in wk}  # 0 = niedziela, jak days_of_week w bazie
rng_txt = f"{wk[0].strftime('%a %d %b').replace(' 0', ' ')} – {wk[-1].strftime('%a %d %b').replace(' 0', ' ')}"


def deal_card(x: dict) -> str:
    img = photo_for("deal", f"deal:{x['id']}", x["title"], f"{x['title']} {x.get('venue') or ''}", x.get("deal_type") or "", x.get("city") or "")
    if img:
        used.add(img)
    days = ", ".join(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][d] for d in sorted(set(x.get("days_of_week") or []) & wdays, key=lambda d: (d + 2) % 7))
    when = days + (f" · {hm(x['start_time'])}" if x.get("start_time") else "")
    sub = " · ".join(v for v in (x.get("venue"), x.get("price_text")) if v)
    pic = f'<img src="img/{img}" alt="" loading="lazy">' if img else '<span class="noimg">🥂</span>'
    dt_ = x.get("deal_type") or "brunch"
    return (f'<a class="ev" data-k="{e(dt_)}" {style_vars(dt_)} href="e/deal-{x["id"]}.html">{pic}<span><span class="pills"><span class="pill">{e(theme(dt_)["label"])}</span></span>'
            f'<b>{e(x["title"])}</b><small>{e(when)}</small><small>{e(sub)}</small></span></a>')


w_tabs, w_panels, wa_lines, top_img = [], [], [], None
PAGE_CATS.clear()
for city in CITIES:
    mine = [x for x in ev if (x.get("city") or "") == city and any(on(x, d) for d in wk)]
    top = sorted(mine, key=rank)[:8]
    seen = {x["id"] for x in top}
    free = sorted((x for x in mine if x.get("is_free") and x["id"] not in seen), key=rank)[:5]
    seen |= {x["id"] for x in free}
    fam = sorted((x for x in mine if (x.get("category") == "family") and x["id"] not in seen), key=rank)[:5]
    br = sorted((x for x in dl if (x.get("city") or "") == city and x.get("deal_type") == "brunch" and set(x.get("days_of_week") or []) & wdays),
                key=lambda x: (len(x.get("days_of_week") or []) > 3, x["title"]))[:5]  # najpierw brunche tylko weekendowe
    if not top and not br:
        continue
    slug = city.lower().replace(" ", "-")
    w_tabs.append(f'<button data-c="{slug}"{" class=on" if not w_tabs else ""}>{e(city)}</button>')
    prev_img = None
    body = ""
    for head, lst in (("Top picks", top), ("Free this weekend", free), ("With the kids", fam)):
        if lst:
            body += f"<h3>{head}</h3>" + "".join(card(x) for x in lst)
    if br:
        body += "<h3>Weekend brunches</h3>" + "".join(deal_card(x) for x in br)
    w_panels.append(f'<section id="{slug}"{"" if not w_panels else " hidden"}><h2>This weekend in {e(city)}</h2>{body}</section>')
    if top and city in ("Dubai", "Abu Dhabi", "Sharjah"):
        wa_lines.append(f"{city}: " + "; ".join(x["title"] for x in top[:3]))
        if top_img is None:
            top_img = photo_for("event", f"event:{top[0]['id']}", top[0]["title"], f"{top[0]['title']} {top[0].get('venue') or ''}", top[0].get("category") or "", city)
            if top_img:
                used.add(top_img)
wa = quote(f"This weekend in the UAE ({rng_txt}):\n" + "\n".join(wa_lines) + f"\nMore: {SITE}/weekend.html")
weekend = app_look(open(os.path.join(ROOT, "bot/site_weekend.html"), encoding="utf-8").read(), cat_tiles(PAGE_CATS + ["brunch"]))
weekend = (weekend
           .replace("{{GETAPP}}", GETAPP).replace("{{RANGE}}", e(rng_txt)).replace("{{TABS}}", "".join(w_tabs)).replace("{{PANELS}}", "".join(w_panels))
           .replace("{{WA}}", f"https://wa.me/?text={wa}").replace("{{OGDESC}}", e(" · ".join(wa_lines)[:280] or "Things to do this weekend across the UAE."))
           .replace("{{OGIMG}}", f"{SITE}/img/og-{top_img}" if top_img else f"{SITE}/img/og-default.jpg"))
with open(os.path.join(OUT, "weekend.html"), "w", encoding="utf-8") as fh:
    fh.write(weekend)

# ---- 1.12.2026: strony pod wyszukiwarkę „things to do in <miasto>” (dziś + weekend + za darmo + z dziećmi) i mapa strony
WTPL = open(os.path.join(ROOT, "bot/site_weekend.html"), encoding="utf-8").read()
city_pages = []
for city in CITIES:
    mine = [x for x in ev if (x.get("city") or "") == city]
    t_list = sorted((x for x in mine if on(x, td)), key=rank)[:12]
    seen = {x["id"] for x in t_list}
    w_list = sorted((x for x in mine if x["id"] not in seen and any(on(x, d) for d in wk if d > td)), key=rank)[:12]
    seen |= {x["id"] for x in w_list}
    free = sorted((x for x in mine if x.get("is_free") and x["id"] not in seen and x["start_date"] <= (td + dt.timedelta(days=14)).isoformat()), key=rank)[:8]
    seen |= {x["id"] for x in free}
    fam = sorted((x for x in mine if x.get("category") == "family" and x["id"] not in seen and x["start_date"] <= (td + dt.timedelta(days=14)).isoformat()), key=rank)[:8]
    if not (t_list or w_list or free):
        continue
    slug = city.lower().replace(" ", "-")
    prev_img = None
    PAGE_CATS.clear()
    body = ""
    for head, lst in ((f"Today in {city}", t_list), (f"This weekend in {city}", w_list), ("Free in the next two weeks", free), ("With the kids", fam)):
        if lst:
            body += f"<h3>{e(head)}</h3>" + "".join(card(x) for x in lst)
    n_today = len([x for x in mine if on(x, td)])
    title = f"Things to do in {city} today &amp; this weekend"
    pg = (app_look(WTPL.replace('<nav class="tabs">{{TABS}}</nav>', '{{CATSLOT}}'), cat_tiles(PAGE_CATS))
          .replace("{{GETAPP}}", GETAPP).replace("{{PANELS}}", f"<section>{body}</section>")
          .replace("{{WA}}", f"https://wa.me/?text={quote(f'Things to do in {city}: {SITE}/things-to-do-{slug}.html')}")
          .replace("{{OGDESC}}", e(f"{n_today} events on today in {city}, plus this weekend, free things to do and family days out. Updated daily."))
          .replace("{{OGIMG}}", f"{SITE}/img/og-default.jpg"))
    pg = re.sub(r"<title>.*?</title>", f"<title>{title} ({td.strftime('%b %Y')}) | OutToday</title>", pg, count=1, flags=re.S)
    pg = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(f"{n_today} things on today in {city}, plus the best events this weekend, free things to do and family days out. Updated every day.")}">', pg, count=1)
    pg = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{title}">', pg, count=1)
    pg = re.sub(r"<h1>.*?</h1>", f"<h1>{title}</h1>", pg, count=1, flags=re.S)
    pg = pg.replace("{{RANGE}} · top picks, free things to do, family days out and brunches", "{{RANGE}} · updated every day")
    pg = pg.replace("{{RANGE}}", e(td.strftime("%A %d %B").replace(" 0", " "))).replace("</head>", f'<link rel="canonical" href="{SITE}/things-to-do-{slug}.html">\n</head>', 1)
    name = f"things-to-do-{slug}.html"
    city_pages.append(name)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(pg)
urls = ["", "weekend.html"] + city_pages + [f"e/{n}" for n in sorted(keep)]
with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as fh:
    fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
             + "".join(f"<url><loc>{SITE}/{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as fh:
    fh.write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")

OG_MARK = os.path.join(OUT, "img", "og-v3.txt")  # zmiana wyglądu podglądu → wszystkie obrazki od nowa
# usuń strony wpisów, które już się skończyły albo zostały wycofane
for f in os.listdir(os.path.join(OUT, "e")):
    if f.endswith(".html") and f not in keep:
        os.remove(os.path.join(OUT, "e", f))
for f in used:
    src = os.path.join(photo_dir, "full", f) if os.path.exists(os.path.join(photo_dir, "full", f)) else os.path.join(photo_dir, f)
    shutil.copyfile(src, os.path.join(OUT, "img", f))
    og = os.path.join(OUT, "img", "og-" + f)
    if not os.path.exists(og) or os.path.getmtime(og) < os.path.getmtime(src) or not os.path.exists(OG_MARK):
        share_card(src, og)
og_def = os.path.join(OUT, "img", "og-default.jpg")
if not os.path.exists(og_def) or not os.path.exists(OG_MARK):
    share_card(None, og_def)
open(OG_MARK, "w").write("v2 – większe logo 26.11.2026")
print(json.dumps({"pages": len(keep), "images": len(used)}))
