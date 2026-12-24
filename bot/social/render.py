"""Grafiki i filmy postów OutToday (wzory zatwierdzone 20.12.2026). Granat #112141, Gelasio + Inter, kolory kategorii."""
import os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FD = os.path.join(ROOT, "app/assets/fonts/")
AS = os.path.join(HERE, "assets/")
NAVY = (17, 33, 65)
CREAM = (247, 245, 250)
PAL = {"xred": (150, 28, 40), "xgreen": (22, 84, 58), "purple": (132, 102, 179), "blue": (62, 122, 157), "terracotta": (185, 88, 61), "green": (66, 126, 114), "pink": (190, 77, 123)}
CYCLE = ["purple", "blue", "terracotta", "green", "pink"]
CAT_COL = {"music": "purple", "festivals": "pink", "food": "terracotta", "sport": "green", "family": "blue", "culture": "purple",
           "nightlife": "blue", "classes": "green", "market": "terracotta", "community": "blue", "nature": "green",
           "brunch": "terracotta", "day_pass": "blue", "dinner": "terracotta", "lunch": "green", "night_out": "purple",
           "happy_hour": "pink", "ladies_night": "pink", "breakfast": "terracotta", "staycation": "blue", "quiz": "purple"}
CAT_LABEL = {"music": "Music & Shows", "festivals": "Festivals", "food": "Food", "sport": "Sport", "family": "Family & Kids",
             "culture": "Culture", "nightlife": "Nightlife", "classes": "Classes", "market": "Markets", "community": "Community",
             "nature": "Outdoors", "brunch": "Brunch", "day_pass": "Day pass", "dinner": "Dinner", "lunch": "Lunch",
             "night_out": "Night out", "happy_hour": "Happy hour", "ladies_night": "Ladies' night", "breakfast": "Breakfast",
             "staycation": "Staycation", "quiz": "Quiz night"}
W, H = 1080, 1350
RW, RH, FPS = 1080, 1920, 30
STORES = "Free on the App Store & Google Play"


def serif(s): return ImageFont.truetype(FD + "Gelasio-SemiBold.ttf", s)
def sans(s, w="Medium"): return ImageFont.truetype(AS + f"Inter-{w}.otf", s)
def light(c, k=0.78): return tuple(int(v + (255 - v) * k) for v in c)


_LOGO = None


def logo(img, x, y, size=84):
    global _LOGO
    if _LOGO is None:
        _LOGO = Image.open(os.path.join(ROOT, "app/assets/icon.png")).convert("RGBA")
    l = _LOGO.resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, size, size], size // 4, fill=255)
    img.paste(l, (x, y), m)


def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in str(text).split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    lines.append(cur); return lines


def fit_lines(d, text, maxw, size, min_size, max_lines):
    """Zmniejsza czcionkę, aż tekst zmieści się w max_lines wierszach."""
    s = size
    while s >= min_size:
        ls = wrap(d, text, serif(s), maxw)
        if len(ls) <= max_lines: return ls, s
        s -= 4
    ls = wrap(d, text, serif(min_size), maxw)
    return ls[:max_lines - 1] + [" ".join(ls[max_lines - 1:])[:40].rstrip() + "…"], min_size


def cover(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def grad(w, h, h0, color, a1=245):
    g = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for y in range(h0, h):
        a = int(a1 * min(1, (y - h0) / (h - h0) * 1.4)); d.line([(0, y), (w, y)], fill=color + (a,))
    return g


FESTIVE = False   # świąteczny wygląd (Bartosz 23.12: „ma być bardziej świątecznie”)
GOLD = (226, 186, 104)


def snow(img):
    """(Bez złotej ramki – Bartosz 23.12 13:20) Śnieżynki i gwiazdki w rogach – nie zasłaniają tekstu ani zdjęcia."""
    import random, math
    img = img.convert("RGBA"); w, h = img.size; lay = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(lay)
    rnd = random.Random(w * 7 + h)
    oy = 170 if h > 1500 else 0   # relacja: pod licznikiem slajdów
    spots = [(w - 90, 110 + oy), (w - 200, 62 + oy), (w - 140, 205 + oy), (w - 290, 130 + oy), (w - 380, 60 + oy)]
    for (x, y) in spots:
        r = rnd.randint(14, 30); a = rnd.randint(150, 220)
        for k in range(6):
            ang = math.pi / 3 * k; x2, y2 = x + r * math.cos(ang), y + r * math.sin(ang)
            d.line([x, y, x2, y2], fill=(255, 255, 255, a), width=3)
            for f in (0.55,):
                bx, by = x + r * f * math.cos(ang), y + r * f * math.sin(ang)
                for s2 in (-1, 1):
                    a2 = ang + s2 * math.pi / 4; d.line([bx, by, bx + r * .35 * math.cos(a2), by + r * .35 * math.sin(a2)], fill=(255, 255, 255, a), width=2)
    for _ in range(14):
        x, y = rnd.randint(w // 2, w - 40), rnd.randint(36, 260) + oy
        r = rnd.randint(3, 6); d.ellipse([x - r, y - r, x + r, y + r], fill=GOLD + (200,))
    img.alpha_composite(lay); return img


def save(img, path):
    if FESTIVE: img = snow(img)
    img.convert("RGB").save(path, quality=95, subsampling=0)
    return path


# ------------------------------------------------------------------ okładki i slajdy (1080×1350)

def card_slogan(col, kicker, lines, sub, foot, path, swipe=True):
    c = PAL[col]; img = Image.new("RGB", (W, H), c); d = ImageDraw.Draw(img)
    logo(img, 80, 80)
    y = 520
    d.text((80, y), kicker, font=sans(30, "SemiBold"), fill=light(c, .7)); y += 70
    for ln in lines: d.text((80, y), ln, font=serif(104), fill=CREAM); y += 124
    y += 30
    for ln in sub: d.text((80, y), ln, font=sans(36, "Regular"), fill=light(c, .75)); y += 50
    d.text((80, H - 120), foot, font=sans(30, "Medium"), fill=light(c, .7))
    if swipe:
        t = "Swipe →"; d.text((W - 80 - d.textlength(t, font=sans(30, "SemiBold")), H - 120), t, font=sans(30, "SemiBold"), fill=CREAM)
    return save(img, path)


def card_photo(photo, kicker, title, meta, path):
    img = cover(Image.open(photo).convert("RGB"), W, H).convert("RGBA")
    img.alpha_composite(grad(W, H, int(H * .42), NAVY)); d = ImageDraw.Draw(img)
    logo(img, 80, 80)
    lines, fs = fit_lines(d, title, W - 160, 92, 64, 3)
    lh = int(fs * 1.17); y = H - 150 - len(lines) * lh - 80
    d.text((80, y), kicker, font=sans(30, "SemiBold"), fill=(200, 210, 230)); y += 64
    for ln in lines: d.text((80, y), ln, font=serif(fs), fill=CREAM); y += lh
    d.text((80, y + 20), meta, font=sans(34, "Regular"), fill=(205, 212, 228))
    return save(img, path)


def card_frame(col, photo, cat, title, when, where, price, idx, path, free=False):
    c = PAL[col]; img = Image.new("RGB", (W, H), c); d = ImageDraw.Draw(img)
    pw, ph = W - 120, 760
    pim = cover(Image.open(photo).convert("RGB"), pw, ph)
    m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw, ph], 36, fill=255)
    img.paste(pim, (60, 60), m)
    fch = sans(30, "SemiBold"); tw = d.textlength(cat, font=fch)
    d.rounded_rectangle([90, 90, 90 + tw + 44, 146], 28, fill=light(c, .8)); d.text((112, 98), cat, font=fch, fill=NAVY)
    if free:
        tw2 = d.textlength("FREE", font=fch)
        d.rounded_rectangle([W - 90 - tw2 - 44, 90, W - 90, 146], 28, fill=CREAM); d.text((W - 90 - tw2 - 22, 98), "FREE", font=fch, fill=NAVY)
    d.text((W - 90 - d.textlength(idx, font=sans(28, "SemiBold")), 770), idx, font=sans(28, "SemiBold"), fill=CREAM)
    lines, fs = fit_lines(d, title, W - 160, 66, 50, 2)
    y = 870
    for ln in lines: d.text((80, y), ln, font=serif(fs), fill=CREAM); y += int(fs * 1.2)
    y += 24
    for t in (when, where, price):
        if t: d.text((80, y), t[:60], font=sans(36, "Regular"), fill=light(c, .78)); y += 52
    logo(img, W - 80 - 64, H - 80 - 64, 64)
    return save(img, path)


def card_cover(col, photo, kicker, lines, foot, path, info=()):
    """Okładka świąteczna ze zdjęciem – układ jak slajdy wydarzeń (Bartosz 23.12: „tego typu są ok – wielkość zdjęcia, napis, więcej info”)."""
    c = PAL[col]; img = Image.new("RGB", (W, H), c); d = ImageDraw.Draw(img)
    pw, ph = W - 120, 760
    pim = cover(Image.open(photo).convert("RGB"), pw, ph)
    m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw, ph], 36, fill=255)
    img.paste(pim, (60, 60), m)
    logo(img, 90, 90, 72)
    y = 850
    d.text((80, y), kicker, font=sans(28, "SemiBold"), fill=light(c, .72)); y += 46
    ls, fs = fit_lines(d, " ".join(lines), W - 160, 66, 50, 2)
    for ln in ls: d.text((80, y), ln, font=serif(fs), fill=CREAM); y += int(fs * 1.18)
    y += 14
    fi = sans(32, "Regular")
    for t in list(info)[:3]:
        t = "• " + t
        while d.textlength(t, font=fi) > W - 160 and len(t) > 10: t = t[:-2]
        if t != "• " + t[2:]: pass
        d.text((80, y), t, font=fi, fill=light(c, .8)); y += 46
    d.text((80, H - 84), foot, font=sans(26, "Medium"), fill=light(c, .72))
    t = "Swipe →"; d.text((W - 80 - d.textlength(t, font=sans(26, "SemiBold")), H - 84), t, font=sans(26, "SemiBold"), fill=CREAM)
    return save(img, path)


def card_end(col, path, line1="All of this and more", line2="in the OutToday app."):
    c = PAL[col]; img = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(img)
    logo(img, (W - 200) // 2, 380, 200)
    for i, t in enumerate([line1, line2]):
        f = serif(78); d.text(((W - d.textlength(t, font=f)) / 2, 640 + i * 96), t, font=f, fill=CREAM)
    f = sans(38, "Regular"); t = "Events, deals & places. All in one app."
    d.text(((W - d.textlength(t, font=f)) / 2, 860), t, font=f, fill=(200, 210, 230))
    f = sans(36, "SemiBold"); tw = d.textlength(STORES, font=f)
    d.rounded_rectangle([(W - tw) / 2 - 36, 950, (W + tw) / 2 + 36, 1030], 40, fill=light(c, .2))
    d.text(((W - tw) / 2, 970), STORES, font=f, fill=CREAM)
    return save(img, path)


# ------------------------------------------------------------------ telefon z apką

def phone_frame(screen, sw):
    sh = int(screen.height * sw / screen.width)
    scr = screen.resize((sw, sh), Image.LANCZOS); bz, R = 22, 70
    ph = Image.new("RGBA", (sw + 2 * bz, sh + 2 * bz), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle([0, 0, ph.width - 1, ph.height - 1], R + bz, fill=(12, 16, 28, 255))
    m = Image.new("L", (sw, sh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, sw, sh], R, fill=255)
    ph.paste(scr, (bz, bz), m)
    d.rounded_rectangle([ph.width // 2 - 70, bz + 18, ph.width // 2 + 70, bz + 52], 17, fill=(0, 0, 0, 255))
    return ph


def shadow(img, ph, x, y):
    s = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle([x + 10, y + 30, x + ph.width + 10, y + ph.height + 30], 90, fill=(0, 0, 0, 90))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(30))); img.alpha_composite(ph, (x, y))


def card_phone(col, kicker, lines, screen_path, path):
    c = PAL[col]; img = Image.new("RGBA", (W, H), c + (255,)); d = ImageDraw.Draw(img)
    logo(img, W - 80 - 72, 80, 72)
    d.text((80, 96), kicker, font=sans(30, "SemiBold"), fill=light(c, .7)); y = 150
    for ln in lines: d.text((80, y), ln, font=serif(78), fill=CREAM); y += 92
    d.text((80, y + 14), STORES, font=sans(34, "Medium"), fill=light(c, .75))
    s0 = Image.open(screen_path).convert("RGB"); scr = Image.new("RGB", (s0.width, s0.height + 150), NAVY); scr.paste(s0, (0, 150))
    scr = scr.crop((0, 0, scr.width, int(scr.width * 2.1)))
    shadow(img, phone_frame(scr, 540), (W - 584) // 2, y + 110)
    return save(img, path)


# ------------------------------------------------------------------ wideo (CRF 17, preset medium – stała reguła jakości)

def _ff(path, w=RW, h=RH):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)


def bgr(p): return cv2.cvtColor(np.array(p.convert("RGB")), cv2.COLOR_RGB2BGR)
def ease(t): return t * t * (3 - 2 * t)


def reel(intro, items, path, cover_path, intro_img=None):
    """intro = (kolor, kicker, [linie], stopka); items = [(zdjęcie, kategoria, tytuł, kiedy, gdzie, cena)].
    intro_img: okładka posta (np. ze zdjęciem) – staje się pierwszą klatką, więc TikTok pokaże ją jako okładkę (Bartosz 24.12)."""
    col, kicker, lines, foot = intro
    p = _ff(path)
    im = Image.new("RGBA", (RW, RH), PAL[col] + (255,)); d = ImageDraw.Draw(im)
    if intro_img:
        ci = Image.open(intro_img).convert("RGB"); ci = ci.resize((RW, int(ci.height * RW / ci.width)), Image.LANCZOS)
        im.paste(ci, (0, (RH - ci.height) // 2))
        ib = bgr(im); cv2.imwrite(cover_path, ib, [cv2.IMWRITE_JPEG_QUALITY, 95])
        for _ in range(int(2.2 * FPS)): p.stdin.write(ib.tobytes())
        prev = ib
        tc = os.environ.get("SOCIAL_REEL_TITLE")   # np. "xgreen": po grafice-okładce jeszcze slajd z tytułem posta (Bartosz 24.12, 6/6)
        if not tc: return _reel_items(p, items, prev, path)
        col = tc; im = Image.new("RGBA", (RW, RH), PAL[col] + (255,)); d = ImageDraw.Draw(im); cover_path = cover_path[:-4] + "_title.jpg"
    logo(im, 80, 250, 84)   # strefa bezpieczna TikTok/IG Reels: góra ~230 px i dół ~500 px zasłania interfejs
    d.text((80, 700), kicker, font=sans(36, "SemiBold"), fill=light(PAL[col], .7)); y = 770
    ls, fs = fit_lines(d, " ".join(lines), RW - 260, 116, 80, 3)
    for ln in ls: d.text((80, y), ln, font=serif(fs), fill=CREAM); y += int(fs * 1.19)
    d.text((80, y + 40), foot, font=sans(40, "Medium"), fill=light(PAL[col], .75))
    ib = bgr(im); cv2.imwrite(cover_path, ib, [cv2.IMWRITE_JPEG_QUALITY, 95])
    for _ in range(int(1.8 * FPS)): p.stdin.write(ib.tobytes())
    prev = ib
    return _reel_items(p, items, prev, path)


def _reel_items(p, items, prev, path):
    for n, (ph, cat, t, wn, wh, pr) in enumerate(items):
        big = bgr(cover(Image.open(ph).convert("RGB"), int(RW * 1.07), int(RH * 1.07)))
        o = Image.new("RGBA", (RW, RH), (0, 0, 0, 0)); o.alpha_composite(grad(RW, RH, int(RH * .62), NAVY, 250)); od = ImageDraw.Draw(o)
        ls, fs = fit_lines(od, t, RW - 260, 86, 60, 3); lh = int(fs * 1.17)
        nl = sum(1 for tt in (wn, wh, pr) if tt)
        yy = 1400 - (100 + len(ls) * lh + 20 + nl * 56)   # cały tekst kończy się na 1400 px (nad podpisem TikToka/IG)
        bh = 100 + len(ls) * lh + 20 + nl * 56   # półprzezroczyste tło pod tekstem – czytelne na jasnym zdjęciu
        od.rounded_rectangle([50, yy - 30, RW - 130, yy + bh + 20], 36, fill=NAVY + (175,))
        fch = sans(34, "SemiBold"); tw = od.textlength(cat, font=fch); cc = PAL[CYCLE[n % 5]]
        od.rounded_rectangle([80, yy, 80 + tw + 48, yy + 62], 31, fill=light(cc, .8)); od.text((104, yy + 9), cat, font=fch, fill=NAVY); yy += 100
        for ln in ls: od.text((80, yy), ln, font=serif(fs), fill=CREAM); yy += lh
        yy += 20
        for tt in (wn, wh, pr):
            if tt: od.text((80, yy), tt[:42], font=sans(40, "Regular"), fill=(210, 216, 232)); yy += 56
        idx = f"{n + 1} / {len(items)}"
        iw = od.textlength(idx, font=sans(32, "SemiBold")); od.rounded_rectangle([176, 266, 200 + iw, 320], 27, fill=NAVY + (190,))
        od.text((188, 276), idx, font=sans(32, "SemiBold"), fill=CREAM)
        logo(o, 80, 250, 84)
        oa = np.array(o); a = oa[..., 3:].astype(np.float32) / 255; oc = cv2.cvtColor(oa[..., :3], cv2.COLOR_RGB2BGR).astype(np.float32)
        N = int(2.4 * FPS); last = prev
        for i in range(N):
            s = 1.0 + 0.06 * (i / N)
            M = cv2.getRotationMatrix2D((big.shape[1] / 2, big.shape[0] / 2), 0, s)
            M[0, 2] -= (big.shape[1] - RW) / 2; M[1, 2] -= (big.shape[0] - RH) / 2
            fr = cv2.warpAffine(big, M, (RW, RH), flags=cv2.INTER_LANCZOS4)
            fr = (fr * (1 - a) + oc * a).astype(np.uint8)
            if i < 8: fr = cv2.addWeighted(prev, 1 - i / 8, fr, i / 8, 0)
            p.stdin.write(fr.tobytes()); last = fr
        prev = last
    out = Image.new("RGBA", (RW, RH), NAVY + (255,)); d = ImageDraw.Draw(out)
    logo(out, (RW - 220) // 2, 640, 220)
    t = "OutToday"; d.text(((RW - d.textlength(t, font=serif(110))) / 2, 900), t, font=serif(110), fill=CREAM)
    for j, t in enumerate(["Events, deals & places.", "All in one app.", "", STORES]):
        d.text(((RW - d.textlength(t, font=sans(44, "Regular"))) / 2, 1060 + j * 62), t, font=sans(44, "Regular"), fill=(200, 210, 230))
    ob = bgr(out)
    for i in range(int(2.2 * FPS)):
        p.stdin.write((cv2.addWeighted(prev, 1 - i / 8, ob, i / 8, 0) if i < 8 else ob).tobytes())
    p.stdin.close(); p.wait()
    return path


def story(col, kicker, lines, sub, path):
    """Relacja 1080×1920 (statyczna)."""
    c = PAL[col]; img = Image.new("RGB", (RW, RH), c); d = ImageDraw.Draw(img)
    logo(img, 80, 140, 96)
    y = 700
    d.text((80, y), kicker, font=sans(38, "SemiBold"), fill=light(c, .7)); y += 80
    for ln in lines: d.text((80, y), ln, font=serif(118), fill=CREAM); y += 140
    y += 30
    fs = sans(42, "Regular")
    for ln in [w for t in sub for w in wrap(d, t, fs, RW - 160)]: d.text((80, y), ln, font=fs, fill=light(c, .75)); y += 60
    d.text((80, RH - 240), "Link in bio · " + STORES, font=sans(34, "Medium"), fill=light(c, .7))
    return save(img, path)


def story_item(col, photo, cat, title, when, where, price, idx, path, free=False):
    """Slajd relacji 1080×1920: jedno wydarzenie (zdjęcie x4 + opis). Dół zostawiony pod naklejkę z linkiem, jeśli Julka doda ręcznie."""
    c = PAL[col]; img = Image.new("RGB", (RW, RH), c); d = ImageDraw.Draw(img)
    pw, ph = RW - 120, 1000
    pim = cover(Image.open(photo).convert("RGB"), pw, ph)
    m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw, ph], 40, fill=255)
    img.paste(pim, (60, 200), m)
    logo(img, 60, 70, 84)
    fi = sans(32, "SemiBold"); d.text((RW - 60 - d.textlength(idx, font=fi), 96), idx, font=fi, fill=light(c, .75))
    fch = sans(32, "SemiBold"); tw = d.textlength(cat, font=fch)
    d.rounded_rectangle([90, 230, 90 + tw + 48, 290], 30, fill=light(c, .8)); d.text((114, 238), cat, font=fch, fill=NAVY)
    if free:
        tw2 = d.textlength("FREE", font=fch)
        d.rounded_rectangle([RW - 90 - tw2 - 48, 230, RW - 90, 290], 30, fill=CREAM); d.text((RW - 90 - tw2 - 24, 238), "FREE", font=fch, fill=NAVY)
    lines, fs = fit_lines(d, title, RW - 160, 80, 56, 3)
    y = 1260
    for ln in lines: d.text((80, y), ln, font=serif(fs), fill=CREAM); y += int(fs * 1.18)
    y += 26
    for t in (when, where, price):
        if t: d.text((80, y), t[:60], font=sans(40, "Regular"), fill=light(c, .8)); y += 58
    return save(img, path)


def scroll_video(col, full_png, path, title=("What's on today?", "Just scroll."), kicker="TODAY IN THE UAE"):
    full = Image.open(full_png).convert("RGB")
    pad = Image.new("RGB", (full.width, full.height + 150), NAVY); pad.paste(full, (0, 150)); full = pad
    sw = 620; k = sw / full.width
    fullr = cv2.resize(bgr(full), (sw, int(full.height * k)), interpolation=cv2.INTER_AREA)
    sh = int(sw * 2.1); bz, R = 24, 76; px, py = (RW - sw - 2 * bz) // 2, 560
    bg = Image.new("RGBA", (RW, RH), PAL[col] + (255,)); d = ImageDraw.Draw(bg)
    logo(bg, RW - 80 - 80, 90, 80)
    d.text((80, 110), kicker, font=sans(34, "SemiBold"), fill=light(PAL[col], .7)); y = 170
    for ln in title: d.text((80, y), ln, font=serif(96), fill=CREAM); y += 112
    d.text((80, y + 16), STORES, font=sans(38, "Medium"), fill=light(PAL[col], .75))
    fr = Image.new("RGBA", (sw + 2 * bz, sh + 2 * bz), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle([0, 0, fr.width - 1, fr.height - 1], R + bz, fill=(12, 16, 28, 255))
    shadow(bg, fr, px, py); base = bgr(bg)
    m = Image.new("L", (sw, sh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, sw, sh], R, fill=255)
    vis = min(sh, RH - (py + bz)); mk = (np.array(m)[:vis].astype(np.float32) / 255)[..., None]
    x0, y0, x1, y1 = RW // 2 - 85, py + bz + 22, RW // 2 + 85, py + bz + 66; r = (y1 - y0) // 2
    maxs = max(0, min(int(6150 * k), fullr.shape[0] - vis))
    stops = [0, int(maxs * .28), int(maxs * .48), int(maxs * .69), maxs]
    segs = [(0, 0, 1.2)]
    for a, b in zip(stops, stops[1:]): segs += [(a, b, 1.6), (b, b, 0.9)]
    segs.append((maxs, 0, 1.4))
    p = _ff(path)
    for a, b, dur in segs:
        n = int(dur * FPS)
        for i in range(n):
            off = int(a + (b - a) * ease(i / max(1, n - 1))); f = base.copy()
            win = fullr[off:off + vis]
            if win.shape[0] < vis: win = np.vstack([win, np.zeros((vis - win.shape[0], sw, 3), np.uint8)])
            roi = f[py + bz:py + bz + vis, px + bz:px + bz + sw]
            f[py + bz:py + bz + vis, px + bz:px + bz + sw] = (win * mk + roi * (1 - mk)).astype(np.uint8)
            cv2.rectangle(f, (x0 + r, y0), (x1 - r, y1), (0, 0, 0), -1, cv2.LINE_AA)
            cv2.circle(f, (x0 + r, y0 + r), r, (0, 0, 0), -1, cv2.LINE_AA); cv2.circle(f, (x1 - r, y0 + r), r, (0, 0, 0), -1, cv2.LINE_AA)
            p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    return path
