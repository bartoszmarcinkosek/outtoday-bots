"""Tylko odczyt, bez AI: które zatwierdzone miejsca (places) nie mają jeszcze prawdziwego zdjęcia.
Prawdziwe = klucz landmarku (lm_*) z reguł app/src/photos.ts, który ma zdjęcie z podpisem (photos/credits.json) albo z Unsplash (photos/unsplash.txt).
Wypisuje PR|miasto|nazwa|kategoria|klucz|status (AI = zdjęcie kategorii z AI, LM-AI = własny klucz, ale tylko zdjęcia z AI, LM-0 = klucz bez zdjęć)."""
import os, re, sys, json
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
import run as R
B = os.path.join(os.path.dirname(__file__), "..")
src = open(os.path.join(B, "app", "src", "photos.ts")).read()
def pairs(block):
    return [(re.compile(m.group(1), re.I), m.group(2)) for m in re.finditer(r"\[/(.+?)/i, '([a-z_0-9]+)'\]", block)]
LM = pairs(src[src.index("const LANDMARKS"):src.index("const VENUES")])
RU = pairs(src[src.index("const RULES"):src.index("const CAT")])
CAT = dict(re.findall(r"(\w+): \['(\w+)'\]", src[src.index("const CAT"):src.index("const CITY_SUFFIX")]))
real = {re.sub(r"-\d+$", "", k) for k in json.load(open(os.path.join(B, "photos", "credits.json")))}
real |= {re.sub(r"-\d+$", "", l.split("|")[0].strip()) for l in open(os.path.join(B, "photos", "unsplash.txt")) if "|" in l and not l.startswith("#")}
files = {re.sub(r"-\d+\.jpg$", "", f) for f in os.listdir(os.path.join(B, "app", "assets", "photos")) if f.endswith(".jpg")}
top = open(os.path.join(B, "app", "src", "top10.ts")).read().lower() if os.path.exists(os.path.join(B, "app", "src", "top10.ts")) else ""
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
pl = db.get("places", {"select": "name,category,city", "status": "eq.approved", "limit": "9000"})
def key(title, cat):
    for re_, k in LM:
        if re_.search(title): return k
    for re_, k in RU:
        if re_.search(title): return k
    return CAT.get(cat, f"(brak:{cat})")
c, out = Counter(), []
for p in pl:
    k = key(p["name"], p.get("category"))
    if k in real:
        c["REAL"] += 1; continue
    st = ("LM-AI" if k in files else "LM-0") if k.startswith("lm_") else "AI"
    c[st] += 1
    t = "TOP" if p["name"].lower()[:18] in top else ""
    out.append((0 if t else 1, p.get("city") or "", p["name"], p.get("category") or "", k, st, t))
print(f"PR|razem {len(pl)} | {dict(c)}")
for x in sorted(out):
    print("PR|" + "|".join(x[1:]))
