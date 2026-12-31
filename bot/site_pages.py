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
# 19.12.2026: apka wydana w obu sklepach. Przycisk sklepu pojawia się sam, gdy strona sklepu naprawdę pokazuje apkę
# (Apple: wyszukiwarka iTunes zwraca wynik; Google Play: strona apki odpowiada 200) – do tego czasu „Coming soon”.
PLAY_LIVE = "https://play.google.com/store/apps/details?id=ae.outtoday.app"
APPSTORE_LIVE = "https://apps.apple.com/app/id6837590273"


def _store_live() -> tuple[str, str]:
    play = apple = ""
    try:
        r = requests.get(PLAY_LIVE + "&hl=en&gl=AE", timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and "ae.outtoday.app" in r.text:
            play = PLAY_LIVE
    except Exception as ex:
        print(f"SITE|WARN|play: {ex}")
    try:
        j = requests.get("https://itunes.apple.com/lookup?id=6837590273&country=ae", timeout=20).json()
        if j.get("resultCount"):
            apple = APPSTORE_LIVE
        else:  # 20.12: wyszukiwarka iTunes potrafi się spóźniać o dni – sprawdź też samą stronę sklepu
            r = requests.get("https://apps.apple.com/ae/app/id6837590273", timeout=20,
                             headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and "OutToday" in r.text:
                apple = APPSTORE_LIVE
    except Exception as ex:
        print(f"SITE|WARN|appstore: {ex}")
    print(f"SITE|STORES|play={'tak' if play else 'nie'}|appstore={'tak' if apple else 'nie'}")
    return play, apple


PLAY_URL, APPSTORE_URL = _store_live()
_SOON = "Coming soon to Google Play and the App Store."
_NOW = ("Free on Google Play and the App Store." if PLAY_URL and APPSTORE_URL else
        "Free on Google Play. Coming soon to the App Store." if PLAY_URL else
        "Free on the App Store. Coming soon to Google Play." if APPSTORE_URL else _SOON)


def store_text(h: str) -> str:
    return h.replace(_SOON, _NOW)
# 5.12 Bartosz: jedna duża belka (logo + OutToday + opis + Coming soon) zamiast dwóch podobnych linii
HEAD_STYLE = ('<main>\n  <style>.getapp{padding:14px 16px;gap:16px;margin-bottom:20px}.getapp img{width:64px;height:64px;border-radius:14px}'
              '.getapp div{font-size:15px}.getapp b{font-size:32px;font-weight:900;letter-spacing:-0.5px;line-height:1.1;margin-bottom:2px}'
              '.getapp .soon{font-size:14px}@media(max-width:480px){.getapp{gap:12px;padding:12px}.getapp img{width:52px;height:52px}.getapp b{font-size:26px}.getapp div{font-size:13px}.getapp .soon{font-size:12px;max-width:56px;text-align:center}}</style>')
AFF_REF = "mzjhmgi"  # 24.12.2026: linki Platinumlist z kodem partnerskim; ta sama reguła co app/src/affiliate.ts


# 24.12.2026: Viator i GetYourGuide – te same parametry co w app/src/affiliate.ts, etykieta outtoday-web
AFF_PARAMS = ((r"https?://(?:www\.)?viator\.com/", "pid=P00340158&mcid=42383&medium=link&medium_version=selector&campaign=outtoday-web"),
              (r"https?://(?:www\.)?getyourguide\.com/", "partner_id=BTTHXDR&utm_medium=online_publisher&cmp=outtoday-web"),
              (r"https?://(?:www\.)?tiqets\.com/", "partner=outtoday_advertising_services-192557"))


def aff(url):
    for pat, q in AFF_PARAMS:
        if re.match(pat, url, re.I):
            if re.search(r"[?&](?:pid|partner_id|partner)=", url, re.I):
                return url
            base, _, frag = url.partition("#")
            return base + ("&" if "?" in base else "?") + q + ("#" + frag if frag else "")
    if not AFF_REF or not re.match(r"https?://(?:(?!queue\.)[a-z0-9-]+\.)?platinumlist\.net/(?!aff(?:[/?]|$))", url, re.I):
        return url
    from urllib.parse import quote
    return f"https://platinumlist.net/aff/?ref={AFF_REF}&link=" + (quote(url, safe="") if re.search(r"[?&#]", url) else url)


TIX = re.compile(r"https://(?:(?:[a-z-]+\.)?platinumlist\.net|(?:www\.)?getyourguide\.com|(?:www\.)?viator\.com|(?:www\.)?tiqets\.com)/", re.I)


def off_label(off):
    """31.12.2026 (uwaga Cycle Safe Dubai): „& tickets” tylko przy sprzedawcach biletów; strona organizatora = samo „Official page”."""
    return "Official page &amp; tickets" if TIX.match(off) or re.search(r"platinumlist|feverup|eventbrite|sevenrooms|ticketmaster|virginmegastore", off, re.I) else "Official page"


def tix_btn(x, off):
    """24.12.2026: drugi przycisk „Tickets” jak w apce – gdy pole url to bilet partnera, a główny link to strona oficjalna."""
    t = x.get("url") or ""
    if t == off or not off.startswith("http") or not TIX.match(t) or re.search("platinumlist|feverup|eventbrite|sevenrooms|getyourguide|viator|tiqets", off, re.I):
        return ""
    return f' <a class="btn ghost" href="{html.escape(aff(t), quote=True)}" target="_blank" rel="{rel_of(t)}">Tickets</a>'


def rel_of(url):
    return "sponsored noopener" if aff(url) != url else "noopener"


GETAPP = (" ".join(f'<a href="{u}">{n}</a>' for n, u in (("Google Play", PLAY_URL), ("App Store", APPSTORE_URL)) if u)
          or '<span class="soon">Coming soon</span>')
today = dt.datetime.now(dt.timezone(dt.timedelta(hours=4))).date().isoformat()

# ---- reguły zdjęć z app/src/photos.ts (jedno źródło prawdy z apką)
ts = open(os.path.join(ROOT, "app/src/photos.ts"), encoding="utf-8").read()
lm_block = ts[ts.index("const LANDMARKS"):ts.index("const RULES")]
_tb = ts[ts.index("const TILE_PHOTO"):ts.index("export function tilePhoto")]
TILE = dict(re.findall(r"(\w+): '([\w-]+)'", re.sub(r"//[^\n]*", "", _tb)))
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


# 6.12.2026 (Bartosz: „taka sytuacja nie może się powtarzać”): na stronie NIGDY ikonka zamiast zdjęcia.
# 1) zdjęcia, które apka bierze z Unsplash (photos_remote.gen.ts), pobieramy przy budowie strony;
# 2) karta spoza mapy albo bez pasującego zdjęcia dostaje zdjęcie swojej kategorii.
REMOTE_RAW = dict(re.findall(r'"name": "([\w-]+)", "raw": "([^"]+)"', open(os.path.join(ROOT, "app/src/photos_remote.gen.ts"), encoding="utf-8").read()))
_fetched: set[str] = set()


def _remote(name: str) -> str | None:
    f = name + ".jpg"
    dst = os.path.join(photo_dir, "full", f)
    if os.path.exists(dst):
        return f
    if name not in REMOTE_RAW or name in _fetched:
        return None
    _fetched.add(name)
    try:
        import io, urllib.request
        from PIL import Image
        url = REMOTE_RAW[name] + "&w=400&h=600&fit=crop&crop=entropy&fm=jpg&q=80"
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "outtoday"}), timeout=20).read()
        Image.open(io.BytesIO(data)).convert("RGB").save(dst, quality=85)
        files.append(f)
        return f
    except Exception as e:
        print("REMOTE_FAIL", name, e)
        return None


KIND_DEFAULT = {"event": ["festivals", "concert", "culture"], "deal": ["dinner", "brunch", "day_pass"], "place": ["parks", "attractions", "beaches"]}


def _fallback(kind: str, key: str, cat: str, city: str, avoid: str | None) -> str | None:
    suf = CITY_SUFFIX.get(city)
    for keys in (CAT.get(cat, []), KIND_DEFAULT.get(kind, [])):
        pool = []
        for k in keys:
            pool += FILES.get(k, [])
            if suf:
                pool += FILES.get(f"{k}_{suf}", [])
        if pool:
            i = fnv(key) % len(pool)
            if len(pool) > 1 and pool[i] == avoid:
                i = (i + 1) % len(pool)
            return pool[i]
    return None


def photo_for(kind: str, key: str, title: str, place_text: str, cat: str, city: str, avoid: str | None = None) -> str | None:
    f = _photo_rules(kind, key, title, place_text, cat, city, avoid)
    if f is None:
        f = _fallback(kind, key, cat, city, avoid)
        if f is None:
            print("NO_PHOTO", key, title[:60])
    return f


def _photo_rules(kind: str, key: str, title: str, place_text: str, cat: str, city: str, avoid: str | None = None) -> str | None:
    if key in PMAP and PMAP[key] not in ("", "-"):
        f = PMAP[key] + ".jpg"
        return f if f in files else _remote(PMAP[key])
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


_SNAP = None


def _snap() -> dict:
    """24.12.2026 (limit transferu Supabase): te same zatwierdzone karty z pliku apki na GitHubie; baza tylko, gdy plik jest stary albo zły."""
    global _SNAP
    if _SNAP is None:
        try:
            j = requests.get("https://raw.githubusercontent.com/bartoszmarcinkosek/outtoday-bots/data/snapshot.json", timeout=60).json()
            age = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(j["generatedAt"].replace("Z", "+00:00"))).total_seconds() / 3600
            _SNAP = j if age < 6 and all(len(j[t]) > 100 for t in ("events", "places", "deals")) else {}
        except Exception as e:
            print("snapshot niedostępny:", str(e)[:100]); _SNAP = {}
    return _SNAP


def get(table: str, cols: str, extra: str = "") -> list:
    rows = _snap().get(table)
    if rows and all(c in rows[0] for c in cols.split(",")):
        return [r for r in rows if table != "events" or (r.get("end_date") or r["start_date"]) >= today]
    print(f"{table}: odczyt z bazy")
    out, off = [], 0
    while True:
        r = requests.get(f"{URL}/rest/v1/{table}?status=eq.approved&select={cols}{extra}&limit=1000&offset={off}", headers=H, timeout=60)
        r.raise_for_status()
        rows = r.json()
        out += rows
        if len(rows) < 1000:
            return out
        off += 1000


ev = get("events", "id,title,category,start_date,end_date,start_time,end_time,venue,area,city,price_text,is_free,kid_friendly,description,official_url,url,days_of_week",
         f"&or=(end_date.gte.{today},and(end_date.is.null,start_date.gte.{today}))")
pl = get("places", "id,name,category,area,city,hours_text,price_text,is_free,description,official_url,url")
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
TH_FALLBACK = {"label": "Other", "card": "#3F5478", "title": "#EDF2F9", "sub": "#C2CEDF", "accent": "#B3C1D6"}
EMO = {"music": "🎵", "nightlife": "🌙", "sport": "🏅", "family": "👨‍👩‍👧", "culture": "🎨", "food": "🍽️", "festivals": "🎉",
       "community": "🤝", "classes": "🎓", "market": "🛍️", "markets": "🛍️", "nature": "🌿", "wellness": "🧘", "brunch": "🥂",
       "happy_hour": "🍹", "ladies_night": "💃", "day_pass": "🏖️", "night_out": "🌃", "breakfast": "🥐", "lunch": "🍱", "dinner": "🍝",
       "quiz": "❓", "staycation": "🏨"}
APP_CSS = """
  .brand { display:flex; align-items:center; gap:12px; margin:0 0 14px; }
  .brand img { width:46px; height:46px; border-radius:12px; }
  .brand span { font-size:34px; font-weight:900; letter-spacing:-0.5px; color:#EAF1FF; }
  h1 { font-size:24px; } h3 { color:#EAF1FF; font-size:18px; }
  .tabs button { border:1.5px solid #2E4972; background:#1F3961; padding:8px 15px; }
  .tabs button::before { content:"\\1F4CD  "; }
  .tabs button.on { background:#1F3961; color:#EAF1FF; border-color:#8FB4FF; box-shadow:0 0 0 1px #8FB4FF inset; }
  .cats { display:flex; gap:4px; overflow-x:auto; padding:12px 0 4px; scrollbar-width:none; }
  .cats::-webkit-scrollbar { display:none; }
  .cats button { flex:none; width:clamp(96px, calc((100vw - 24px) / 3.5), 132px); background:none; border:0; color:#EAF1FF; font:14px/1.2 -apple-system, "Segoe UI", Roboto, Arial, sans-serif; cursor:pointer; padding:0; }
  .cats i { display:flex; align-items:center; justify-content:center; width:78px; height:78px; margin:0 auto 6px; border-radius:22px;
            font-style:normal; font-size:38px; border:2px solid transparent; }
  .cats button.on i { border-color:#EAF1FF; } .cats button.on { font-weight:700; }
  .ev { align-items:center; gap:14px; padding:12px; border-radius:18px; margin:10px 0; background:var(--c,#1F3961); }
  .ev img, .ev .noimg { width:63px; height:94px; border-radius:12px; }
  .ev b { color:var(--t,#EAF1FF); font-size:17px; line-height:1.25; margin:3px 0 3px; }
  .ev small { color:var(--s,#B7CEFF); font-size:13.5px; }
  .pills { display:flex !important; flex-direction:row !important; flex-wrap:wrap; gap:6px; align-self:flex-start; }
  .pill { flex:none; }
  .pill { font-size:11px; font-weight:700; border-radius:9px; padding:1px 8px; border:1.5px solid var(--a,#A9C6FF); color:var(--a,#A9C6FF); }
  .pill.free { background:#7CF0C0; border-color:#7CF0C0; color:#112141; }
"""
CAT_JS = """<script>
(function () {
  function vis() { return Array.prototype.find.call(document.querySelectorAll('main section'), function (s) { return !s.hidden; }); }
  function apply(c) {
    document.querySelectorAll('.cats button').forEach(function (x) { x.classList.toggle('on', x.dataset.k === c); });
    var sec = vis(); if (!sec) return;
    sec.querySelectorAll('.ev').forEach(function (a) { a.hidden = c !== 'all' && a.dataset.k !== c && !(c === 'family' && a.dataset.kid);  /* Family = też wszystko dla dzieci */ });
    sec.querySelectorAll('h3').forEach(function (h) {
      var n = h.nextElementSibling, any = false;
      while (n && n.tagName !== 'H3') { if (n.classList.contains('ev') && !n.hidden) any = true; n = n.nextElementSibling; }
      h.hidden = !any;
    });
  }
  document.querySelectorAll('.cats button').forEach(function (b) { b.onclick = function () { apply(b.dataset.k); }; });
  document.querySelectorAll('.tabs button').forEach(function (b) { b.addEventListener('click', function () { apply('all'); }); });
  var q = (location.search.match(/[?&]c=([A-Za-z0-9_-]+)/) || [])[1];
  if (q && document.querySelector('.cats button[data-k="' + q + '"]')) apply(q);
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
    out = ['<button class="on" data-k="all"><i style="background:#1F3961;border-color:#EAF1FF">✨</i>All</button>']
    for k in seen:
        t = theme(k)
        out.append(f'<button data-k="{html.escape(k)}"><i style="background:{t["card"]}">{EMO.get(k, "✨")}</i>{html.escape(t["label"])}</button>')
    return "".join(out)


def app_look(page: str, cats: str = "") -> str:
    """Wygląd jak w apce: logo + nazwa, kafelki kategorii pod miastami, kolorowe karty."""
    page = page.replace("</style>", APP_CSS + "</style>", 1)
    page = page.replace("<main>", HEAD_STYLE, 1).replace("<b>OutToday app</b>", "<b>OutToday</b>")
    if cats:
        page = re.sub(r'(<nav class="tabs">.*?</nav>)', lambda m: m.group(1) + f'\n  <nav class="cats">{cats}</nav>', page, count=1, flags=re.S)
        if '<nav class="cats">' not in page:  # strony miast: bez zakładek miast
            page = page.replace("{{CATSLOT}}", f'<nav class="cats">{cats}</nav>')
        page = page.replace("</body>", CAT_JS + "\n</body>", 1)
    return page


def fmt(d: str | None) -> str:
    return dt.date.fromisoformat(d).strftime("%a %d %b %Y").replace(" 0", " ") if d else ""


DAY_NAMES = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")


def weekly(x: dict) -> str:
    """31.12.2026 (Cycle Safe Dubai): wydarzenie w 1–2 stałe dni tygodnia = „Every Saturday” zamiast zakresu dat."""
    days = sorted(set(x.get("days_of_week") or []))
    return "Every " + " and ".join(DAY_NAMES[d] for d in days) if 1 <= len(days) <= 2 and x.get("end_date") and x["end_date"] != x["start_date"] else ""


REMIND = re.compile(r"\s*(Check the official (?:\w+ )?page before travell?ing[^.]*\.)\s*$")


def desc_html(desc: str) -> str:
    """31.12.2026: prośba o sprawdzenie strony organizatora – osobna, wyróżniona ramka zamiast końca opisu."""
    if not desc:
        return ""
    m = REMIND.search(desc)
    body = desc[:m.start()] if m else desc
    box = f'<p class="remind" style="margin:14px 0 0;padding:12px 14px;border-radius:12px;background:#FFD98A;color:#112141;font-weight:700">{html.escape(m.group(1))}</p>' if m else ""
    return (f'<p class="desc">{html.escape(body, quote=True)}</p>' if body else "") + box


def hm(t: str | None) -> str:
    return (t or "")[:5]


e = lambda v: html.escape(str(v or ""), quote=True)  # noqa: E731
TPL = store_text(open(os.path.join(ROOT, "bot/site_page.html"), encoding="utf-8").read()).replace("{{GETAPP}}", GETAPP)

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
            when = weekly(x) or fmt(x["start_date"]) + (f" – {fmt(x['end_date'])}" if x.get("end_date") and x["end_date"] != x["start_date"] else "")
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
                .replace("{{URL}}", f"{SITE}/e/{kind}-{x['id']}.html").replace("{{LABEL}}", e(theme(cat)["label"] if cat else "OutToday"))  # 5.12: te same nazwy kategorii co w apce
                .replace("{{IMG}}", f'<img class="photo" src="../img/{img}" alt="">' if img else "")
                .replace("{{ROWS}}", rows_html).replace("{{DESC}}", desc_html(desc))
                .replace("{{OFFICIAL}}", (f'<a class="btn ghost" href="{e(aff(off))}" target="_blank" rel="{rel_of(off)}">{off_label(off)}</a>' if off.startswith("http") else "") + tix_btn(x, off)))
        # 1.12.2026: dane strukturalne – Google pokazuje wydarzenia w wynikach („Events” w wyszukiwarce)
        url_ = f"{SITE}/e/{kind}-{x['id']}.html"
        img_url = f"{SITE}/img/{img}" if img else f"{SITE}/img/og-default.jpg"
        addr = {"@type": "PostalAddress", "streetAddress": x.get("area") or x.get("venue") or x.get("city") or "", "addressLocality": x.get("city") or "", "addressRegion": x.get("city") or "", "addressCountry": "AE"}  # 5.12: pełniejszy adres (zalecenie Google)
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
if td.weekday() in (5, 6):  # sobota/niedziela: to jest TEN weekend, nie następny (błąd 5.12.2026)
    fri = td
wk = [d for d in (fri + dt.timedelta(days=i) for i in range(3)) if d.weekday() in (4, 5, 6)]


def on(x: dict, day: dt.date) -> bool:
    days = x.get("days_of_week") or []  # 31.12.2026: wydarzenie cotygodniowe tylko w swoje dni (0 = niedziela), jak w apce
    return x["start_date"] <= day.isoformat() <= (x.get("end_date") or x["start_date"]) and (not days or (day.weekday() + 1) % 7 in days)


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
    when = weekly(x) or fmt(x["start_date"]) if weekly(x) or not x.get("end_date") or x["end_date"] == x["start_date"] else f"{fmt(x['start_date'])} – {fmt(x['end_date'])}"
    if x.get("start_time"):
        when += f" · {hm(x['start_time'])}"
    price = (x.get("price_text") or "Free") if x.get("is_free") else (x.get("price_text") or "")
    sub = " · ".join(v for v in (x.get("venue"), price) if v)
    emo = {"music": "🎵", "nightlife": "🌙", "sport": "🏅", "family": "👨‍👩‍👧", "culture": "🎭", "food": "🍽️", "festivals": "🎉",
           "community": "🤝", "classes": "🎨", "market": "🛍️", "nature": "🌿", "wellness": "🧘"}.get(x.get("category") or "", "✨")
    pic = f'<img src="img/{img}" alt="" loading="lazy">' if img else f'<span class="noimg">{emo}</span>'
    cat = x.get("category") or ""
    pills = f'<span class="pill">{e(theme(cat)["label"])}</span>' + ('<span class="pill free">FREE</span>' if x.get("is_free") else "")
    return (f'<a class="ev" data-k="{e(cat)}"{" data-kid=1" if x.get("kid_friendly") else ""} {style_vars(cat)} href="e/event-{x["id"]}.html">{pic}<span><span class="pills">{pills}</span>'
            f'<b>{e(x["title"])}</b><small>{e(when)}</small><small>{e(sub)}</small></span></a>')


# 5.12.2026 (Bartosz: „strona ma być jak ekran główny apki”): te same sekcje co w apce – Today (duże karty w bok),
# Categories (kafelki ze zdjęciami), This weekend, Free today / Deals today / Last chance (kolumny po 3 wiersze), wybór miasta jak w apce.
HOME_CSS = """
  html, body { overflow-x:clip; }
  section:has(> .sec) { display:block; }
  @media (min-width:700px) { .rail:not(:has(> .tile)) { -webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 70px),transparent); mask-image:linear-gradient(90deg,#000 calc(100% - 70px),transparent); } }
  @media (min-width:700px) { html[dir=rtl] .rail:not(:has(> .tile)) { -webkit-mask-image:linear-gradient(270deg,#000 calc(100% - 70px),transparent); mask-image:linear-gradient(270deg,#000 calc(100% - 70px),transparent); } }  /* po arabsku cień z lewej */
  html[dir=rtl] .big b, html[dir=rtl] .big small, html[dir=rtl] .big .pr, html[dir=rtl] .big .acc, html[dir=rtl] .rw b, html[dir=rtl] .rw small, html[dir=rtl] .rw .acc { unicode-bidi:plaintext; text-align:right; }  /* angielskie nazwy: kropki na końcu, nie na początku */  /* 5.12: łagodne wygaszenie zamiast ostrego cięcia karty */
  @media (min-width:700px) { .rail:has(> .tile) { overflow:visible; } .rail > .tile { flex:1 1 0; width:auto; min-width:0; } .rail > .tile b { font-size:13px; line-height:1.15; white-space:normal; word-break:normal; hyphens:none; } }  /* 5.12: na komputerze wszystkie kategorie w jednym rzędzie */
  .brand { display:flex; align-items:center; gap:12px; margin:0 0 12px; }
  .brand img { width:46px; height:46px; border-radius:12px; }
  .brand span { font-size:34px; font-weight:900; letter-spacing:-0.5px; color:#EAF1FF; }
  h1 { font-size:20px; margin-top:24px; }
  .top { display:flex; align-items:center; gap:10px; margin:4px 0 14px; }
  .city { position:relative; display:inline-flex; align-items:center; border:2px solid #8FB4FF; background:#1F3961; border-radius:22px; padding:8px 40px 8px 16px; }
  .city::before { content:"\\1F4CD"; margin-right:8px; }
  .city::after { content:"\\2304"; position:absolute; right:14px; top:2px; font-size:22px; color:#8FB4FF; pointer-events:none; }
  .city select { appearance:none; -webkit-appearance:none; background:none; border:0; color:#EAF1FF; font:800 22px -apple-system, "Segoe UI", Roboto, Arial, sans-serif; cursor:pointer; }
  .city select option { color:#112141; }
  .sec { display:block; width:100%; margin:0 0 26px; }
  .sh { display:flex; align-items:center; margin:0 0 12px; }
  .sh h3 { flex:1; margin:0; font-size:26px; font-weight:800; letter-spacing:-0.5px; color:#EAF1FF; }
  .sh a { color:#8FB4FF; text-decoration:none; font-weight:700; font-size:15px; }
  .rail { container-type:inline-size; box-sizing:border-box; width:calc(100% + 32px); display:flex; gap:14px; overflow-x:auto; scroll-snap-type:x mandatory; scroll-padding:0 16px; margin:0 -16px; padding:0 16px 6px; scrollbar-width:none; }
  .rail::-webkit-scrollbar { display:none; }
  .big { flex:none; display:flex; flex-direction:column; width:max(240px, calc((100cqw - 32px - 42px) / 3.5)); padding-bottom:12px; background:var(--c,#1F3961); border-radius:18px; overflow:hidden; scroll-snap-align:start; color:#EAF1FF; text-decoration:none; }
  .big .ph { position:relative; display:block; flex:none; width:100%; aspect-ratio:3 / 2; border-radius:18px 18px 0 0; overflow:hidden; background:#1F3961; }
  .big .ph img { width:100%; height:100%; object-fit:cover; display:block; }
  .big .ph .noimg { width:100%; height:100%; font-size:48px; background:var(--c,#1F3961); }
  .tag { position:absolute; top:10px; left:10px; max-width:190px; padding:4px 9px; border-radius:8px; color:#0B1020; font-size:12px; font-weight:800; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .heart { position:absolute; top:10px; right:10px; width:40px; height:40px; border-radius:20px; background:rgba(8,12,28,.45); display:flex; align-items:center; justify-content:center; font-size:20px; color:#fff; }
  .big b { display:block; color:#FFFFFF; margin:10px 12px 0 !important; font-size:17px; font-weight:800; line-height:1.2; margin-top:10px; overflow:hidden; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; }
  .big .pr { display:block; color:var(--s,#DCE6FA); margin:3px 12px 0; font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .big small { margin:2px 12px 0 !important; color:var(--s,#C9D6EE) !important; }
  .big .acc { margin:3px 12px 0; color:#FFFFFF !important; }
  .big small, .rw small { display:block; color:#AFC2E2; font-size:14px; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .acc { display:block; font-size:14px; font-weight:700; margin-top:3px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .rw b { -webkit-line-clamp:1 !important; }
  .col { flex:none; width:max(260px, calc((100cqw - 32px - 42px) / 3.5)); scroll-snap-align:start; }  /* 5.12: 3 pełne kolumny + połowa czwartej */
  .rw { display:flex; align-items:center; gap:12px; margin:0 0 12px; padding:8px; width:100%; height:112px; box-sizing:border-box; border-radius:16px; background:var(--c,#1F3961); color:#FFFFFF; text-decoration:none; }
  .rw b { color:#FFFFFF; } .rw small { color:var(--s,#C9D6EE) !important; } .rw .acc { color:#FFFFFF !important; }
  .rw img, .rw .noimg { flex:none; width:96px; height:96px; border-radius:12px; object-fit:cover; background:#1F3961; }
  .rw .noimg { font-size:34px; }
  .rw span { min-width:0; } .rw b { display:block; font-size:16px; font-weight:700; overflow:hidden; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; }
  .tile { flex:none; width:max(104px, calc((100cqw - 32px - 42px) / 3.5)); box-sizing:border-box; background:var(--c,#1F3961); border-radius:16px; padding:8px; text-align:center; color:#EAF1FF; text-decoration:none; scroll-snap-align:start; }
  .tile img, .tile .noimg { width:100%; height:auto; aspect-ratio:4 / 3; border-radius:12px; object-fit:cover; display:block; }
  .tile .noimg { font-size:40px; }
  .tile b { display:block; font-size:15px; margin-top:8px; color:#FFFFFF; }
  .noimg { display:flex; align-items:center; justify-content:center; }
  .bar { position:sticky; bottom:12px; margin:28px auto 0; max-width:520px; display:flex; justify-content:space-around; background:rgba(30,40,70,.86);
         backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px); border-radius:28px; padding:8px 6px; }
  .bar a { flex:1; text-align:center; color:#EAF1FF; text-decoration:none; font-size:12px; font-weight:600; padding:4px 0; border-radius:20px; }
  .bar a i { display:block; font-style:normal; font-size:22px; }
  .bar a.on { background:rgba(143,179,255,.18); color:#8FB4FF; }
"""
DOW = (td.weekday() + 1) % 7  # 0 = niedziela, jak days_of_week w bazie


def pic_of(img, emo, big=False):
    return f'<img src="img/{img}" alt="" loading="lazy">' if img else f'<span class="noimg">{emo}</span>'


def when_of(x):
    w = fmt(x["start_date"]) if not x.get("end_date") or x["end_date"] == x["start_date"] else f"Until {fmt(x['end_date'])}"
    w = w.replace(f" {td.year}", "")
    return w + (f" · {hm(x['start_time'])}" if x.get("start_time") else "")


def big_card(x):
    global prev_img
    cat = x.get("category") or ""
    img = photo_for("event", f"event:{x['id']}", x["title"], f"{x['title']} {x.get('venue') or ''} {x.get('area') or ''}", cat, x.get("city") or "", prev_img)
    prev_img = img
    if img:
        used.add(img)
    t = theme(cat)
    price = "" if x.get("is_free") else (x.get("price_text") or "")
    acc = '<span class="acc" style="color:#7CF0C0">Free</span>' if x.get("is_free") else (f'<span class="acc" style="color:{t["accent"]}">{e(x.get("venue") or "")}</span>' if x.get("venue") else "")
    return (f'<a class="big" {style_vars(cat)} href="e/event-{x["id"]}.html"><span class="ph">{pic_of(img, EMO.get(cat, "✨"))}'
            f'<span class="tag" style="background:{t["accent"]}">{e(t["label"])}</span><span class="heart">♡</span></span>'
            f'<b>{e(x["title"])}</b>' + (f'<span class="pr">{e(price)}</span>' if price else "") + f'<small>{e(when_of(x))}</small>{acc}</a>')


def short_price(t):
    t = re.split(r"\s*(?:;|\(|\s·\s|\s–\s|\s-\s|,\s(?=[A-Z]))", t or "")[0].strip(" ·")
    return t if len(t) <= 34 else t[:32].rsplit(" ", 1)[0] + "…"


def row_card(x, kind="event"):
    global prev_img
    cat = (x.get("deal_type") if kind == "deal" else x.get("category")) or ""
    title = x.get("title") or x.get("name") or ""
    img = photo_for(kind, f"{kind}:{x['id']}", title, f"{title} {x.get('venue') or x.get('area') or ''}", cat, x.get("city") or "", prev_img)
    prev_img = img
    if img:
        used.add(img)
    t = theme(cat)
    if kind == "event":
        sub = when_of(x)
        acc = '<span class="acc" style="color:#7CF0C0">Free</span>' if x.get("is_free") else (f'<span class="acc" style="color:{t["accent"]}">{e(short_price(x.get("price_text")))}</span>' if x.get("price_text") else "")
    elif kind == "place":  # 5.12: darmowe miejsca dopełniają „Free today” (parki, plaże, muzea)
        sub = " · ".join(v for v in (theme(cat)["label"], x.get("area")) if v)
        acc = '<span class="acc" style="color:#7CF0C0">Free</span>'
    else:
        sub = x.get("venue") or ""  # 5.12 Bartosz: za dużo tekstu – tylko miejsce i krótka cena
        acc = f'<span class="acc" style="color:{t["accent"]}">{e(short_price(x.get("price_text")) or t["label"])}</span>'
    href = f"e/{kind}-{x['id']}.html" if kind != "place" or f"place-{x['id']}.html" in keep else (aff(x.get("official_url") or "") or "#")
    return f'<a class="rw" {style_vars(cat)} href="{e(href)}">{pic_of(img, EMO.get(cat, "✨"))}<span><b>{e(title)}</b><small>{e(sub)}</small>{acc}</span></a>'


def rows_sec_mixed(title, pairs, more=""):
    if not pairs:
        return ""
    pairs = pairs[:15]
    cols = "".join('<div class="col">' + "".join(row_card(x, k) for x, k in pairs[i:i + 3]) + "</div>" for i in range(0, len(pairs), 3))
    return f'<div class="sec">{head_of(title, more)}<div class="rail">{cols}</div></div>'


def head_of(title, more=""):
    return f'<div class="sh"><h3>{e(title)}</h3>{more}</div>'


def rows_sec(title, items, kind="event", more=""):
    if not items:
        return ""
    items = items[:15]
    cols = "".join('<div class="col">' + "".join(row_card(x, kind) for x in items[k:k + 3]) + "</div>" for k in range(0, len(items), 3))
    return f'<div class="sec">{head_of(title, more)}<div class="rail">{cols}</div></div>'


options, panels = [], []
prev_img = None
for city in CITIES:
    mine = [x for x in ev if (x.get("city") or "") == city]
    t_list = sorted((x for x in mine if on(x, td)), key=rank)
    t_ids = {x["id"] for x in t_list}
    w_list = sorted((x for x in mine if x["id"] not in t_ids and any(on(x, d) for d in wk if d > td)), key=rank)
    if not t_list and not w_list:
        continue
    slug = city.lower().replace(" ", "-")
    options.append(f'<option value="{slug}">{e(city)}</option>')
    more_city = f'<a href="things-to-do-{slug}.html">See all →</a>'
    body = ""
    prev_img = None
    if t_list:
        body += f'<div class="sec">{head_of("Today", more_city)}<div class="rail">' + "".join(big_card(x) for x in t_list[:12]) + "</div></div>"
    # kategorie z najbliższego tygodnia – najliczniejsze najpierw, kafelek ze zdjęciem
    week_end = (td + dt.timedelta(days=7)).isoformat()
    pool = [x for x in mine if x["start_date"] <= week_end]
    by = {}
    for x in pool:
        by.setdefault(x.get("category") or "", []).append(x)
    keys = sorted((k for k in by if k and len(by[k]) >= 2), key=lambda k: -len(by[k]))[:10]
    if len(keys) >= 3:
        tiles = ""
        tile_used = set()
        for k in keys:
            # 5.12: najpierw ogólne zdjęcie kategorii (jak w apce), potem z wydarzeń; bez powtórek i bez emotek
            lab = theme(k)["label"]
            img = TILE.get(k, "") + ".jpg" if TILE.get(k) and TILE[k] + ".jpg" in files and TILE[k] + ".jpg" not in tile_used else None  # jak w apce (TILE_PHOTO)
            for j, (ttl, txt) in ([] if img else enumerate ([(lab, lab)] + [(x0["title"], f"{x0['title']} {x0.get('venue') or ''}") for x0 in sorted(by[k], key=rank)[:12]])):
                img = photo_for("event", f"tile:{city}:{k}:{j}", ttl, txt, k, city, prev_img)
                if img and img not in tile_used:
                    break
                img = None
            tile_used.add(img)
            prev_img = img
            if img:
                used.add(img)
            tiles += f'<a class="tile" {style_vars(k)} href="things-to-do-{slug}.html?c={e(k)}">{pic_of(img, EMO.get(k, "✨"))}<b>{e(theme(k)["label"])}</b></a>'
        body += f'<div class="sec">{head_of("Categories")}<div class="rail">{tiles}</div></div>'
    if w_list:
        body += f'<div class="sec">{head_of("This weekend", "<a href=weekend.html>See all →</a>")}<div class="rail">' + "".join(big_card(x) for x in w_list[:12]) + "</div></div>"
    free_ev = [x for x in t_list if x.get("is_free")]
    if len(free_ev) < 15:  # 5.12 Bartosz: „co tak mało?” – dopełniamy darmowymi miejscami z tego miasta
        free_pl = sorted((x for x in pl if (x.get("city") or "") == city and x.get("is_free") and x.get("category") in ("parks", "beaches", "museums", "markets", "attractions")),
                         key=lambda x: (["beaches", "parks", "museums", "attractions", "markets"].index(x["category"]), x["name"]))
    body += rows_sec_mixed("Free today", [(x, "event") for x in free_ev] + ([(x, "place") for x in free_pl] if len(free_ev) < 15 else []))
    deals_today = sorted((x for x in dl if (x.get("city") or "") == city and DOW in (x.get("days_of_week") or [])), key=lambda x: (x.get("start_time") or "99", x["title"]))
    body += rows_sec("Deals today", deals_today, "deal")
    ending = sorted((x for x in mine if x.get("end_date") and x["end_date"] != x["start_date"] and td.isoformat() <= x["end_date"] <= (td + dt.timedelta(days=3)).isoformat()), key=lambda x: x["end_date"])
    body += rows_sec("Last chance", ending)
    panels.append(f'<section id="{slug}"{"" if not panels else " hidden"}>{body}</section>')
home = store_text(open(os.path.join(ROOT, "bot/site_home.html"), encoding="utf-8").read())
home = home.replace("</style>", HOME_CSS + "</style>", 1)
home = home.replace('<nav class="tabs">{{TABS}}</nav>', '<div class="top"><label class="city"><select id="city" aria-label="City">{{OPTIONS}}</select></label></div>')
home = home.replace("<main>", HEAD_STYLE, 1).replace("<b>OutToday app</b>", "<b>OutToday</b>")
_m = re.search(r'(\s*<h1>.*?</h1>\s*<p class="date">.*?</p>\s*<p class="date">.*?</p>)', home, flags=re.S)
if _m:  # jak w apce: od razu miasto i sekcje; nagłówek strony i linki do miast niżej; ramka z apką zostaje na górze (5.12.2026)
    home = home.replace(_m.group(1), "", 1).replace("{{PANELS}}", "{{PANELS}}" + _m.group(1), 1)
# 5.12 Bartosz: bez stałego paska na dole (miasta są w wyborze miasta u góry)
home = re.sub(r"<script>\s*document\.querySelectorAll\('\.tabs button'\).*?</script>", """<script>
(function () {
  var sel = document.getElementById('city');
  function show(v) { document.querySelectorAll('main section').forEach(function (s) { s.hidden = s.id !== v; }); try { localStorage.setItem('ot_city', v); } catch (e) {} }
  try { var v = localStorage.getItem('ot_city'); if (v && document.getElementById(v)) sel.value = v; } catch (e) {}
  sel.onchange = function () { show(sel.value); };
  show(sel.value);
})();
</script>""", home, count=1, flags=re.S)
home = (home.replace("{{GETAPP}}", GETAPP).replace("{{DATE}}", td.strftime("%A %d %B %Y").replace(" 0", " "))
        .replace("{{OPTIONS}}", "".join(options)).replace("{{PANELS}}", "".join(panels)))
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
    fh.write(home)

# ---- "This weekend in the UAE" (weekend.html): tygodniowe podsumowanie piątek–niedziela, bez AI (pomysł właściciela 26.11.2026)
from urllib.parse import quote
wdays = {(d.weekday() + 1) % 7 for d in wk}  # 0 = niedziela, jak days_of_week w bazie
rng_txt = (f"{wk[0].strftime('%a %d').replace(' 0', ' ')} – {wk[-1].strftime('%a %d %b').replace(' 0', ' ')}"
           if len(wk) > 1 else wk[0].strftime('%a %d %b').replace(' 0', ' '))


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
        wa_lines.append(f"📍 *{city}*\n" + "\n".join(f"• {x['title'][:60]}" for x in top[:3]))
        if top_img is None:
            top_img = photo_for("event", f"event:{top[0]['id']}", top[0]["title"], f"{top[0]['title']} {top[0].get('venue') or ''}", top[0].get("category") or "", city)
            if top_img:
                used.add(top_img)
# ?d=data: WhatsApp trzyma stary podgląd linku; nowy adres co dzień = świeży podgląd ze zdjęciem
wa = quote(f"🌴 *This weekend in the UAE* · {rng_txt}\n\n" + "\n\n".join(wa_lines) + f"\n\n👉 All picks: {SITE}/weekend.html?d={today}")
weekend = app_look(store_text(open(os.path.join(ROOT, "bot/site_weekend.html"), encoding="utf-8").read()), cat_tiles(PAGE_CATS + ["brunch"]))
weekend = (weekend
           .replace("{{GETAPP}}", GETAPP).replace("{{RANGE}}", e(rng_txt)).replace("{{TABS}}", "".join(w_tabs)).replace("{{PANELS}}", "".join(w_panels))
           .replace("{{WA}}", f"https://wa.me/?text={wa}").replace("{{OGDESC}}", e(" · ".join(re.sub(r"\s*\n•\s*", ", ", re.sub(r"[📍*]", "", l)).replace(",", ":", 1).strip() for l in wa_lines)[:280] or "Things to do this weekend across the UAE."))
           .replace("{{OGIMG}}", f"{SITE}/img/og-{top_img}" if top_img else f"{SITE}/img/og-default.jpg"))
with open(os.path.join(OUT, "weekend.html"), "w", encoding="utf-8") as fh:
    fh.write(weekend)

# ---- 1.12.2026: strony pod wyszukiwarkę „things to do in <miasto>” (dziś + weekend + za darmo + z dziećmi) i mapa strony
WTPL = store_text(open(os.path.join(ROOT, "bot/site_weekend.html"), encoding="utf-8").read())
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
          .replace("{{WA}}", f"https://wa.me/?text={quote(f'📍 *Things to do in {city}* today & this weekend\n👉 {SITE}/things-to-do-{slug}.html?d={today}')}")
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
# ---- 5.12.2026: strony pod konkretne wyszukiwania („free things to do in Dubai”, „brunch Dubai”…), odświeżane codziennie
wdays = set(range(7))  # w kartach ofert pokazuj wszystkie dni (nie tylko weekend)
XMAS = re.compile(r"christmas|xmas|festive|santa|carol|nutcracker|winter wonderland|tree lighting", re.I)
NYE = re.compile(r"new year|\bnye\b|countdown|fireworks", re.I)
until14 = (td + dt.timedelta(days=14)).isoformat()


def place_card(x: dict) -> str:
    cat = x.get("category") or ""
    img = photo_for("place", f"place:{x['id']}", x["name"], f"{x['name']} {x.get('area') or ''}", cat, x.get("city") or "")
    if img:
        used.add(img)
    pic = f'<img src="img/{img}" alt="" loading="lazy">' if img else f'<span class="noimg">{EMO.get(cat, "📍")}</span>'
    sub = " · ".join(v for v in (x.get("area"), x.get("price_text") or ("Free" if x.get("is_free") else "")) if v)
    href = f"e/place-{x['id']}.html" if f"place-{x['id']}.html" in keep else (aff(x.get("official_url") or "") or "#")
    return (f'<a class="ev" data-k="{e(cat)}" {style_vars(cat)} href="{e(href)}">{pic}<span><span class="pills"><span class="pill">{e(theme(cat)["label"])}</span></span>'
            f'<b>{e(x["name"])}</b><small>{e(sub)}</small></span></a>')


def topic_items(topic: str, city: str):
    """Sekcje (nagłówek, html) dla strony tematu w mieście."""
    E = [x for x in ev if (x.get("city") or "") == city and (x.get("end_date") or x["start_date"]) >= today]
    D = [x for x in dl if (x.get("city") or "") == city]
    P = [x for x in pl if (x.get("city") or "") == city]
    soon = lambda x: x["start_date"] <= until14
    txt = lambda x: f"{x.get('title') or ''} {x.get('description') or ''}"
    if topic == "free":
        return [("Free events in the next two weeks", [card(x) for x in sorted((x for x in E if x.get("is_free") and soon(x)), key=rank)[:24]]),
                ("Free places to visit", [place_card(x) for x in P if x.get("is_free")][:12])]
    if topic == "kids":
        return [("Family &amp; kids events", [card(x) for x in sorted((x for x in E if soon(x) and (x.get("category") == "family" or x.get("kid_friendly"))), key=rank)[:24]]),
                ("Places for kids", [place_card(x) for x in P if x.get("category") == "kids"][:16])]
    if topic in ("brunch", "ladies_night", "happy_hour", "day_pass"):
        lst = sorted((x for x in D if x.get("deal_type") == topic), key=lambda x: x["title"])
        return [("", [deal_card(x) for x in lst[:90]])]
    if topic == "christmas":
        return [("Christmas events", [card(x) for x in sorted((x for x in E if XMAS.search(txt(x)) and x["start_date"] <= f"{td.year}-12-31"), key=lambda x: (x["start_date"], rank(x)))[:40]])]
    if topic == "nye":
        return [("New Year's Eve", [card(x) for x in sorted((x for x in E if NYE.search(txt(x)) and (x.get("end_date") or x["start_date"]) >= f"{td.year}-12-31" and x["start_date"] <= f"{td.year + 1}-01-01"), key=rank)[:40]] +
                 [deal_card(x) for x in D if NYE.search(f"{x['title']} {x.get('details') or ''}")][:20])]
    return []


yr = td.year
TOPICS = [  # slug, tytuł (H1/title), opis
    ("free-things-to-do-{c}", "Free things to do in {C}", "Free events, festivals, markets and places to visit in {C}, updated every day."),
    ("kids-activities-{c}", "Kids activities in {C}", "Things to do with kids in {C}: family events, workshops, play areas and days out. Updated daily."),
    ("brunch-{c}", "Brunch in {C}", "Friday and weekend brunches in {C} with prices, days and times, checked with each venue."),
    ("ladies-night-{c}", "Ladies night in {C}", "Ladies nights in {C} by day of the week, with times, drinks and prices."),
    ("happy-hour-{c}", "Happy hour in {C}", "Happy hour deals in {C}: bars, times and prices for every day of the week."),
    ("pool-day-pass-{c}", "Pool &amp; beach day passes in {C}", "Pool and beach day passes in {C} with prices, what is included and opening times."),
    ("christmas-events-{c}-" + str(yr), "Christmas events in {C} " + str(yr), "Christmas markets, tree lightings, festive brunches, Santa visits and carols in {C} this December."),
    ("new-years-eve-{c}-" + str(yr), "New Year's Eve in {C} " + str(yr), "Where to celebrate New Year's Eve in {C}: fireworks, parties, gala dinners and countdowns."),
]
KEY = {"free-things": "free", "kids-activities": "kids", "brunch": "brunch", "ladies-night": "ladies_night", "happy-hour": "happy_hour",
       "pool-day-pass": "day_pass", "christmas-events": "christmas", "new-years-eve": "nye"}
topic_pages = []
for city in CITIES:
    c = city.lower().replace(" ", "-")
    for slug_t, title_t, desc_t in TOPICS:
        topic = next(v for k, v in KEY.items() if slug_t.startswith(k))
        prev_img = None
        PAGE_CATS.clear()
        secs = [(h, items) for h, items in topic_items(topic, city) if items]
        n = sum(len(i) for _, i in secs)
        if n < 4:  # za mało – lepiej brak strony niż pusta (Google nie lubi „cienkich” stron)
            continue
        title = title_t.format(C=city)
        body = "".join((f"<h3>{h}</h3>" if h else "") + "".join(items) for h, items in secs)
        name = slug_t.format(c=c) + ".html"
        desc = desc_t.format(C=city)
        pg = (app_look(WTPL.replace('<nav class="tabs">{{TABS}}</nav>', ''), "")
              .replace("{{GETAPP}}", GETAPP).replace("{{PANELS}}", f"<section>{body}</section>")
              .replace("{{WA}}", f"https://wa.me/?text={quote(f'📍 *{html.unescape(title)}*\n👉 {SITE}/{name}?d={today}')}")
              .replace("{{OGDESC}}", e(desc)).replace("{{OGIMG}}", f"{SITE}/img/og-default.jpg"))
        pg = re.sub(r"<title>.*?</title>", f"<title>{title} ({td.strftime('%b %Y')}) | OutToday</title>", pg, count=1, flags=re.S)
        pg = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(f"{n} options. {desc}")}">', pg, count=1)
        pg = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{title}">', pg, count=1)
        pg = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{SITE}/{name}">', pg, count=1)
        pg = re.sub(r"<h1>.*?</h1>", f"<h1>{title}</h1>", pg, count=1, flags=re.S)
        pg = re.sub(r"\{\{RANGE\}\}[^<]*", e(f"{n} options · updated {td.strftime('%A %d %B').replace(' 0', ' ')}"), pg, count=1)
        pg = pg.replace("{{RANGE}}", e(td.strftime("%d %B").lstrip("0"))).replace("</head>", f'<link rel="canonical" href="{SITE}/{name}">\n</head>', 1)
        topic_pages.append((city, title, name))
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            fh.write(pg)
# Google Search Console: kod z metatagu „google-site-verification” (nie jest tajny – Google każe go pokazać publicznie).
GSC_CODE = ""  # wpisać, gdy Bartosz poda kod z Search Console
if GSC_CODE:
    fp = os.path.join(OUT, "index.html")
    h = open(fp, encoding="utf-8").read()
    open(fp, "w", encoding="utf-8").write(h.replace("</head>", f'<meta name="google-site-verification" content="{e(GSC_CODE)}">\n</head>', 1))
# linki do tych stron (Google znajduje je po linkach). 6.12.2026 (Bartosz): tylko na stronie głównej, zwinięte (<details>)
for fn in ["index.html"]:
    fp = os.path.join(OUT, fn)
    h = open(fp, encoding="utf-8").read()
    only = None if fn == "index.html" else next((cc for cc in CITIES if fn == f"things-to-do-{cc.lower().replace(' ', '-')}.html"), None)
    links = [(cc, t, nm) for cc, t, nm in topic_pages if only in (None, cc)]
    if not links:
        continue
    grp = {}
    for cc, t, nm in links:
        grp.setdefault(cc, []).append(f'<a href="{nm}">{t}</a>')
    block = ('<nav class="seo" aria-label="Popular searches"><details><summary>Popular searches</summary>'
             + "".join(f"<p>{' · '.join(v)}</p>" for v in grp.values()) + "</details></nav>"
             + "<style>.seo{margin:24px 0 10px;color:#8FA3C6;font-size:13px}.seo summary{cursor:pointer;font-size:14px;color:#AFC2E2}"
               ".seo a{color:#9FB6E0}.seo p{margin:6px 0;line-height:1.7}</style>")
    open(fp, "w", encoding="utf-8").write(h.replace("</main>", block + "\n</main>", 1))

# ---- 5.12.2026: wersje językowe (arabski, rosyjski) stron miast i tematów – bot/site_i18n.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_i18n as I18N
ml_names = set(city_pages) | {nm for _, _, nm in topic_pages} | {"index.html", "weekend.html"}  # 5.12: także strona główna i weekend
shutil.rmtree(os.path.join(OUT, "ru"), ignore_errors=True)  # 5.12: wersja rosyjska wycofana
for lang in I18N.LANGS:
    os.makedirs(os.path.join(OUT, lang), exist_ok=True)
    for f in os.listdir(os.path.join(OUT, lang)):  # usuń strony, których już nie ma po angielsku
        if f.endswith(".html") and f not in ml_names:
            os.remove(os.path.join(OUT, lang, f))
for name in sorted(ml_names):
    fp = os.path.join(OUT, name)
    base = open(fp, encoding="utf-8").read()
    for lang in ("en",) + I18N.LANGS:
        h = base if lang == "en" else I18N.translate(base, lang, name, ml_names, SITE, CITIES, td.year)
        h = h.replace("</head>", I18N.hreflang(name, SITE) + "\n</head>", 1)
        sw = I18N.switcher(lang, name)
        h = h.replace('<div class="getapp">', sw + '<div class="getapp">', 1)  # nad belką z logo, po prawej
        out = fp if lang == "en" else os.path.join(OUT, lang, name)
        open(out, "w", encoding="utf-8").write(h)
# strony pojedynczych wpisów: napisy w języku strony, nazwy i opisy bez zmian (decyzja Bartosza 5.12)
for lang in I18N.LANGS:
    os.makedirs(os.path.join(OUT, lang, "e"), exist_ok=True)
    for f in os.listdir(os.path.join(OUT, lang, "e")):
        if f.endswith(".html") and f not in keep:
            os.remove(os.path.join(OUT, lang, "e", f))
for name in sorted(keep):
    fp = os.path.join(OUT, "e", name)
    base = open(fp, encoding="utf-8").read()
    for lang in ("en",) + I18N.LANGS:
        h = base if lang == "en" else I18N.translate_entry(base, lang, name, SITE, CITIES, td.year)
        h = h.replace("</head>", I18N.hreflang("e/" + name, SITE) + "\n</head>", 1)
        h = h.replace('<div class="getapp">', I18N.switcher(lang, name, entry=True) + '<div class="getapp">', 1)
        open(fp if lang == "en" else os.path.join(OUT, lang, "e", name), "w", encoding="utf-8").write(h)

# ---- 5.12.2026 (Bartosz): Gelasio w tytułach na całej stronie – ta sama czcionka co w apce i kampanii
os.makedirs(os.path.join(OUT, "fonts"), exist_ok=True)
shutil.copyfile(os.path.join(ROOT, "bot/fonts/Gelasio-SemiBold.woff2"), os.path.join(OUT, "fonts/Gelasio-SemiBold.woff2"))
FONT_CSS = ('<link rel="preload" href="/fonts/Gelasio-SemiBold.woff2" as="font" type="font/woff2" crossorigin>'
            '<style>@font-face{font-family:Gelasio;src:url(/fonts/Gelasio-SemiBold.woff2) format("woff2");font-weight:600;font-display:swap}'
            'h1,h2,h3,.big b,.rw b,.ev b,.tile b,.brand span,a.brand,.getapp b,.card h1,.sh h3{font-family:Gelasio,Georgia,serif;font-weight:600;letter-spacing:0}</style>')
for sub in ("", "e", "ar", os.path.join("ar", "e")):
    dd = os.path.join(OUT, sub)
    if not os.path.isdir(dd):
        continue
    for fn in os.listdir(dd):
        if fn.endswith(".html"):
            fp = os.path.join(dd, fn)
            h = open(fp, encoding="utf-8").read()
            if "Gelasio-SemiBold.woff2" not in h:
                open(fp, "w", encoding="utf-8").write(h.replace("</head>", FONT_CSS + "\n</head>", 1))

urls = ["", "weekend.html"] + city_pages + [nm for _, _, nm in topic_pages] + [f"{l}/{n}".replace("/index.html", "/") for l in I18N.LANGS for n in sorted(ml_names)] + [f"{l}/e/{n}" for l in I18N.LANGS for n in sorted(keep)] + [f"e/{n}" for n in sorted(keep)]
# 14.12.2026: prawdziwa data zmiany (lastmod) – dzisiejsza tylko dla stron nowych albo zmienionych od ostatniego commita;
# reszta zachowuje datę z poprzedniej mapy. Do tego mapa podzielona na mniejsze pliki + indeks (Search Console: „Nie udało się pobrać”).
import subprocess
_old_lm = {}
try:
    for m in re.finditer(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", open(os.path.join(OUT, "sitemap.xml"), encoding="utf-8").read()):
        _old_lm[m.group(1)] = m.group(2)
except OSError:
    pass
try:
    _chg = subprocess.run(["git", "-C", OUT, "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True, check=True).stdout
    _changed = {ln[3:].strip().strip('"') for ln in _chg.splitlines()}
except Exception:
    _changed = None  # brak gita – wszystkie z dzisiejszą datą

def _lastmod(u):
    loc = f"{SITE}/{u}"
    f = "index.html" if u == "" else (u + "index.html" if u.endswith("/") else u)
    if _changed is None or f in _changed or loc not in _old_lm:
        return today
    return _old_lm[loc]

def _urlset(us):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{SITE}/{u}</loc><lastmod>{_lastmod(u)}</lastmod></url>\n" for u in us) + "</urlset>\n")

with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as fh:
    fh.write(_urlset(urls))
_parts = {"sitemap-pages.xml": [u for u in urls if not re.match(r"(\w+/)?e/", u)],
          "sitemap-events.xml": [u for u in urls if u.startswith("e/")],
          "sitemap-ar-events.xml": [u for u in urls if re.match(r"\w+/e/", u)]}
for fn, us in _parts.items():
    with open(os.path.join(OUT, fn), "w", encoding="utf-8") as fh:
        fh.write(_urlset(us))
with open(os.path.join(OUT, "sitemap_index.xml"), "w", encoding="utf-8") as fh:
    fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
             + "".join(f"<sitemap><loc>{SITE}/{fn}</loc><lastmod>{today}</lastmod></sitemap>\n" for fn in _parts) + "</sitemapindex>\n")
with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as fh:
    fh.write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap_index.xml\nSitemap: {SITE}/sitemap.xml\n")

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

# 19.12.2026: strona linku „Share” (e.html, stała w repo strony) – to samo zdanie o sklepach co na reszcie strony
_e = os.path.join(OUT, "e.html")
if os.path.exists(_e):
    _h = open(_e, encoding="utf-8").read()
    _n = store_text(_h)
    if _n != _h:
        open(_e, "w", encoding="utf-8").write(_n)
        print("SITE|e.html|zdanie o sklepach podmienione")
