"""PORZĄDNA KONTROLA ZDJĘĆ (29.11.2026) – plansze do obejrzenia: każda karta razem z CAŁĄ pulą zdjęć, które może dostać w apce.
Użycie (bez AI, koszt 0):
  1. uruchom workflow photo-audit.yml (wypisuje linie PA|… i PP|rodzaj|id|pula zdjęć), zapisz log do pliku, np. /tmp/pa.txt
  2. python3 bot/photo_check_sheets.py /tmp/pa.txt /tmp/pc   → /tmp/pc/page_NN.jpg
Wiersz planszy = karty o identycznej puli zdjęć + miniatury tej puli. Każde zdjęcie w wierszu musi pasować do każdej karty w wierszu.
Błąd naprawia się REGUŁĄ w app/src/photos.ts (albo wpisem w photoOff.ts → ikonka), nie pojedynczą kartą.
Zdjęcia zdalne (Unsplash) nie mają miniatur – są wypisane w nagłówku wiersza."""
import collections
import os
import sys
import textwrap

from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
log, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
pool, card = {}, {}
for line in open(log):
    p = line.rstrip("\n").split("|")
    if p[0] == "PP" and len(p) > 3 and p[3]:
        pool[(p[1], p[2])] = tuple(sorted(p[3].split(",")))
    if p[0] == "PA":
        card[(p[1], p[2])] = p
groups = collections.defaultdict(list)
for k, pl in pool.items():
    if k in card:
        groups[pl].append(card[k])
rows = []
for pl in sorted(groups):
    path = lambda n: os.path.join(ROOT, "app/assets/photos/full", n + ".jpg")
    fs = [n for n in pl if os.path.exists(path(n))]
    rem = [n for n in pl if n not in fs]
    titles = " ; ".join(f"[{p[1][0].upper()} {p[3]} / {p[4]}] {p[6]}" + (f" @ {p[7]}" if len(p) > 7 and p[7] else "") for p in groups[pl])
    lines = textwrap.wrap(titles, width=250)
    nrow = (len(fs) + 13) // 14 or 1
    im = Image.new("RGB", (1560, 16 + nrow * 177 + 12 * len(lines) + 24), "white")
    d = ImageDraw.Draw(im)
    d.text((4, 2), (f"ROW {len(rows) + 1}   photos: {', '.join(fs)}")[:250] + (f"   (+{len(rem)} remote: {', '.join(rem)})" if rem else ""), fill="red")
    for i, f in enumerate(fs):
        x, y = 4 + (i % 14) * 110, 16 + (i // 14) * 177
        im.paste(Image.open(path(f)).resize((106, 159)), (x, y))
        d.text((x + 2, y + 160), f[-22:], fill="blue")
    for j, ln in enumerate(lines):
        d.text((4, 16 + nrow * 177 + 4 + 12 * j), ln, fill="black")
    rows.append(im)
pages, cur, h = [], [], 0
for im in rows:
    if h + im.size[1] > 1800 and cur:
        pages.append(cur); cur = []; h = 0
    cur.append(im); h += im.size[1]
if cur:
    pages.append(cur)
for n, pg in enumerate(pages, 1):
    s = Image.new("RGB", (1560, sum(i.size[1] for i in pg)), "white")
    y = 0
    for i in pg:
        s.paste(i, (0, y)); y += i.size[1]
    s.save(os.path.join(out, f"page_{n:02d}.jpg"), quality=82)
print(f"{len(rows)} wierszy, {len(pages)} stron, {sum(len(v) for v in groups.values())} kart ze zdjęciem")
