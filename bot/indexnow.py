"""IndexNow (6.12.2026, decyzja Bartosza): po każdej przebudowie strony WWW powiadamia Binga (i inne wyszukiwarki
z IndexNow: Yandex, Seznam, Naver) o zmienionych, nowych i usuniętych stronach. Bez kosztów, bez AI.
Uruchamiane w repo outtodayapp.github.io (pages.yml) po commicie: python indexnow.py <katalog_repo>.
Klucz jest publiczny z założenia – leży w pliku <KEY>.txt w katalogu głównym strony."""
import os, subprocess, sys, json, re
import requests

SITE = "https://outtodayapp.github.io"
HOST = "outtodayapp.github.io"
KEY = "62ac082f0322fc71b5bbbaa513ce5dbb"
repo = sys.argv[1] if len(sys.argv) > 1 else "."

kf = os.path.join(repo, f"{KEY}.txt")
if not os.path.exists(kf):  # plik z kluczem musi być na stronie (IndexNow sprawdza go przy zgłoszeniu)
    open(kf, "w").write(KEY)
    print("IndexNow: brak pliku klucza – dodany (zgłoszenie przy następnym przebiegu)")
    sys.exit(0)

try:
    out = subprocess.run(["git", "-C", repo, "diff", "--name-status", "HEAD~1", "HEAD"], capture_output=True, text=True, check=True).stdout
except Exception as e:
    print(f"IndexNow: brak poprzedniego commita ({type(e).__name__}) – pomijam"); sys.exit(0)

sm = open(os.path.join(repo, "sitemap.xml"), encoding="utf-8").read()
in_map = set(re.findall(r"<loc>([^<]+)</loc>", sm))
urls = []
for line in out.splitlines():
    parts = line.split("\t")
    st, path = parts[0], parts[-1]
    if not path.endswith(".html"):
        continue
    u = f"{SITE}/" if path == "index.html" else f"{SITE}/{path}"
    if path.endswith("/index.html"):
        u = f"{SITE}/{path[:-10]}"
    # zmienione i nowe: tylko strony z mapy strony; usunięte: strony wpisów (żeby wyszukiwarka je zdjęła)
    if (st.startswith("D") and re.match(r"(ar/)?e/", path)) or (not st.startswith("D") and u in in_map):
        urls.append(u)
urls = sorted(set(urls))
if not urls:
    print("IndexNow: brak zmian do zgłoszenia"); sys.exit(0)
for i in range(0, len(urls), 9000):
    part = urls[i:i + 9000]
    r = requests.post("https://api.indexnow.org/indexnow", timeout=60,
                      headers={"Content-Type": "application/json; charset=utf-8"},
                      data=json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt", "urlList": part}))
    print(f"IndexNow: zgłoszono {len(part)} adresów → HTTP {r.status_code} {r.text[:200]}")
