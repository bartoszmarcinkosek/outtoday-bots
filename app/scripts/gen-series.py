#!/usr/bin/env python3
"""Zdjęcia dla kolejnych terminów tego samego wydarzenia (27.12.2026, zgoda Bartosza na zmianę reguł zdjęć).
PHOTO_PICK w photos.ts jest przypięty do id karty, a cotygodniowy bieg czy koncert co termin dostaje nowe id i zostawał z ikonką.
Skrypt bierze tytuł i miejsce kart z PHOTO_PICK i zapisuje app/src/photoSeries.gen.ts: „tytuł|miejsce|miasto” → zdjęcie.
Plik jest KUMULACYJNY (stare karty znikają z bazy po miesiącu, wpis zostaje). Pobiera tylko id, których jeszcze nie widział."""
import json, os, re, unicodedata, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(H, "..", "src")
U = "https://ibpuispeimyyqiailjfy.supabase.co/rest/v1/"; K = "sb_publishable_2SPY_zl7rAw7K5D1T2TzwQ_mxpzYrCS"
OUT = os.path.join(SRC, "photoSeries.gen.ts"); STATE = os.path.join(H, "..", "..", "audit", "photo_series_seen.json")


def norm(s):  # to samo co seriesNorm() w photos.ts
    s = unicodedata.normalize("NFD", (s or "").lower())
    return re.sub(r"[^a-z]+", " ", re.sub(r"[\u0300-\u036f]", "", s)).strip()


src = open(os.path.join(SRC, "photos.ts"), encoding="utf-8").read()
blk = src[src.index("const PHOTO_PICK = new Map"):]
blk = blk[:blk.index("\n]);")]
picks = {m[0]: re.findall(r"'([^']+)'", m[1]) for m in re.findall(r"^\s*\['([0-9a-f-]{36})', \[([^\]]*)\]\]", blk, re.M)}
state = json.load(open(STATE)) if os.path.exists(STATE) else {}
new = [i for i in picks if i not in state]
for k in range(0, len(new), 80):
    part = new[k:k + 80]
    req = urllib.request.Request(f"{U}events?select=id,title,venue,city&id=in.({','.join(part)})", headers={"apikey": K})
    got = {r["id"]: r for r in json.load(urllib.request.urlopen(req, timeout=40))}
    for i in part:
        r = got.get(i)
        state[i] = f"{norm(r['title'])}|{norm(r['venue'])}|{r['city']}" if r else ""
ser = {}
for i, key in state.items():
    if key and i in picks:
        ser.setdefault(key, []).append((i, picks[i]))
old = dict(re.findall(r"^  \[(\"(?:[^\"\\]|\\.)*\"), (\[.*\])\],$", open(OUT, encoding="utf-8").read(), re.M)) if os.path.exists(OUT) else {}
rows = {json.loads(k): json.loads(v) for k, v in old.items()}
for key, v in ser.items():
    t, ven, _ = key.split("|")
    if len(t) >= 6 and (ven or (len(t) >= 12 and " " in t)):   # bez miejsca i z krótkim tytułem nie wiadomo, czy to ta sama seria
        rows[key] = v[0][1]           # pierwszy wpis w PHOTO_PICK = najnowszy wybór
    else:
        rows.pop(key, None)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("// PLIK GENEROWANY przez app/scripts/gen-series.py – nie edytować ręcznie\nexport const PHOTO_SERIES = new Map<string, string[]>([\n")
    for key in sorted(rows):
        f.write(f"  [{json.dumps(key)}, {json.dumps(rows[key])}],\n")
    f.write("]);\n")
json.dump(state, open(STATE, "w"), indent=0, sort_keys=True)
print(f"SERIES|picks {len(picks)}|nowe {len(new)}|serie {len(rows)}")
