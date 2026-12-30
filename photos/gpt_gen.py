"""Generuje zdjęcia przez API OpenAI (GPT Image) z listy photos/lista_gpt.txt (decyzja Bartosza 3.12.2026: „róbmy płatne w GPT”).
Linie: <nazwa> | <prompt>. Pomija nazwy, które już są w apce (app/assets/photos/<nazwa>.jpg).
Zdjęcia NIE trafiają same do apki: zapisuje PNG do katalogu wyjściowego (artefakt przebiegu); Claude je ogląda
i dopiero wybrane wstawia (photos/apply.py).
Zmienne: OPENAI_API_KEY (sekret), LIMIT (domyślnie 10, max 200), QUALITY (low/medium/high), MODEL, OUT."""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
KEY = os.environ.get("OPENAI_API_KEY", "").strip()
LIMIT = min(int(os.environ.get("LIMIT") or 10), 200)
QUALITY = os.environ.get("QUALITY") or "high"
MODEL = os.environ.get("MODEL") or "gpt-image-2.5-flare"
OUT = os.environ.get("OUT") or "/tmp/gpt_out"
ONLY = {x.strip() for x in (os.environ.get("ONLY") or "").split(",") if x.strip()}
SUFFIX = ", natural colours, candid documentary photography, no text, no logos"

# ZASADA Bartosza (30.12.2026): żadnych nowych zdjęć z symbolami ZEA (flaga, godło, kandura, portrety władców).
NO_SYMBOLS = ", no flags, no national emblems or symbols, no kandura, ghutra or other Emirati national dress, no portraits of rulers"
SYMBOL_RX = re.compile(r"\bflags?\b|kandura|kandoora|ghutra|abaya|ayy?ala|national day|emirati (men|man|woman|women|famil|people)|sheikh", re.I)

if not KEY:
    print("BRAK sekretu OPENAI_API_KEY – nic nie generuję.")
    sys.exit(1)
os.makedirs(OUT, exist_ok=True)
have = {f[:-4] for f in os.listdir(os.path.join(ROOT, "app/assets/photos")) if f.endswith(".jpg")}
todo = []
for line in open(os.path.join(ROOT, "photos/lista_gpt.txt"), encoding="utf-8"):
    if line.startswith("#") or "|" not in line:
        continue
    name, prompt = [x.strip() for x in line.split("|", 1)]
    if ONLY and name not in ONLY:
        continue
    if name in have and not ONLY:
        continue
    if SYMBOL_RX.search(prompt):
        print(f"POMIJAM (symbole ZEA) {name}")
        continue
    todo.append((name, prompt))
# 3.12.2026 (Bartosz: „1 2 3 włączyć”): kolejka kart bez pasującego zdjęcia (photoOff.ts) – QUEUE_OFF=1.
# Nazwy off-<8 znaków id>; plik off_manifest.json w artefakcie mówi, która karta. Pomija karty, które już mają taki plik.
if os.environ.get("QUEUE_OFF") in ("1", "true"):  # 5.12: z ręcznego uruchomienia przychodzi "true"
    sys.path.insert(0, os.path.join(ROOT, "bot"))
    import icon_cards
    cards = icon_cards.active(icon_cards.off_ids())
    sk = os.path.join(ROOT, "photos/off_skip.txt")  # karty, dla których zdjęcie już odrzucono – nie generować co tydzień od nowa
    skip = {l.split()[0] for l in open(sk, encoding="utf-8") if l.strip() and not l.startswith("#")} if os.path.exists(sk) else set()
    cards = [c for c in cards if c["id"] not in skip and c["id"][:8] not in skip]
    todo, manifest = [], {}
    for c in cards:
        name = "off-" + c["id"][:8]
        if name in have:
            continue
        todo.append((name, icon_cards.prompt_for(c)))
        manifest[name] = {"id": c["id"], "kind": c["kind"], "title": c["title"], "city": c.get("city"), "why": c.get("why")}
    print(f"kolejka kart bez zdjęcia: {len(cards)} aktywnych, do zrobienia {len(todo)}")
    todo = todo[:LIMIT]
    json.dump({n: manifest[n] for n, _ in todo}, open(os.path.join(OUT, "off_manifest.json"), "w"), ensure_ascii=False, indent=1)
todo = todo[:LIMIT]
print(f"do zrobienia: {len(todo)} (model {MODEL}, jakość {QUALITY})")
done, usage = [], []
for name, prompt in todo:
    text = prompt if prompt.lower().startswith("photorealistic") else "Photorealistic photo of " + prompt
    if "no text" not in text:
        text += SUFFIX
    if "Burj" not in text:
        text += ", no Burj Khalifa, no recognisable landmarks or skylines, no visible children's faces"
    text += NO_SYMBOLS
    body = json.dumps({"model": MODEL, "prompt": text, "size": "1024x1536", "quality": QUALITY, "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        msg = e.read().decode()[:400]
        print(f"GPT|ERR|{name}|{e.code}|{msg}")
        if e.code in (401, 403, 429) and ("quota" in msg or "billing" in msg or e.code in (401, 403)):
            break  # brak kredytów / zły klucz – nie próbuj dalej
        continue
    b64 = (res.get("data") or [{}])[0].get("b64_json")
    if not b64:
        print(f"GPT|ERR|{name}|brak obrazu w odpowiedzi")
        continue
    open(os.path.join(OUT, name + ".png"), "wb").write(base64.b64decode(b64))
    done.append(name)
    usage.append(res.get("usage") or {})
    print(f"GPT|OK|{name}|{json.dumps(res.get('usage') or {})}")
# szacunek kosztu: 30 USD / 1M tokenów obrazu wyjściowego, 5 USD / 1M tokenów tekstu wejściowego
out_t = sum((u.get("output_tokens") or 0) for u in usage)
in_t = sum((u.get("input_tokens") or 0) for u in usage)
print(f"GPT|SUMMARY|zrobione {len(done)}/{len(todo)}|tokeny wej {in_t} wyj {out_t}|koszt ok. {in_t * 5e-6 + out_t * 30e-6:.2f} USD")
