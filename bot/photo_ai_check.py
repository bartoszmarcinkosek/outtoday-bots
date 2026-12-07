"""Bot AI: czy zdjęcie pasuje do karty (decyzja właściciela 29.11.2026 – „nie chcę mieć więcej wpadek”, start 29.11 w nocy).
Sprawdza tylko NOWE karty (linie PA| z photo-audit z DAYS=2), każdą parę karta+zdjęcie raz (audit/photo_ai_checked.json).
Złe zdjęcie → id karty do app/src/photoOff.ts (karta pokazuje ikonkę) + linia w audit/photo_issues.txt.
Koszt: ok. 0,003–0,01 USD za kartę (Haiku, miniatura 240×360); limit miesięczny pilnuje cachefix.
Użycie: python3 bot/photo_ai_check.py /tmp/pa.txt   (zmienne: ANTHROPIC_API_KEY, SUPABASE_URL, SUPABASE_SECRET_KEY; MAX_CARDS=80)"""
import base64
import datetime as dt
import json
import os
import re
import sys

import requests
import anthropic

import cachefix  # noqa: F401  (budżet miesięczny + zapis kosztu)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
MAX_CARDS = int(os.environ.get("MAX_CARDS") or 80)
MAX_OFF = 12  # bezpiecznik: więcej „złych” w jednym przebiegu = nic nie wyłączam, tylko raport (model mógł zwariować)
STATE = os.path.join(ROOT, "audit/photo_ai_checked.json")
OFF = os.path.join(ROOT, "app/src/photoOff.ts")
ISSUES = os.path.join(ROOT, "audit/photo_issues.txt")

RULES = """You check photos on cards of OutToday, an app with events, deals and places in the United Arab Emirates.
Each card shows one small photo. Photos are generic stock-like pictures chosen by rules, so a generic but fitting picture is FINE.
Answer BAD only when a person looking at the card would say "this is not that":
- a different kind of thing (pottery wheel for a calligraphy workshop, pasta for a chocolate factory, football stadium for a boxing night, a beach for an indoor venue, a hotel bed for afternoon tea, soft-play hall for a museum camp);
- a specific landmark or skyline of another place (Burj Khalifa / Dubai Marina on a card in Abu Dhabi, Sharjah, Al Ain…), or a generic building pretending to be a specific named museum, fort or mosque;
- sea or beach for a clearly inland venue (Al Ain, desert resort, city-centre hotel pool, golf club);
- clearly night picture for a morning/daytime item, or the opposite;
- wrong cuisine (steak for sushi night, sushi for Italian night);
- men or couples on a ladies-only item; alcohol on a card in Sharjah; children's play area for an adults' event;
- text, logos or obviously distorted picture.
Answer WEAK when the picture fits the card but is a poor picture a user would not want to see (decision of the owner 30.11.2026):
too dark or muddy to see the subject, mostly empty (sky, water, bare ground, reeds), hazy/washed out, badly cropped, the subject tiny or cut off,
or a real photo that shows the wrong part of the place (towers at night for a park, a pier for a beach, a parking lot for a venue),
or a detail instead of the place itself (one door, a wall, a shop window or display case instead of the lane, souk, park or venue),
the photographer's shadow, finger or reflection in the frame, glare or reflections on glass hiding the subject, a blurry or tilted shot
(owner's rule 7.12.2026 for ALL photos: the photo must clearly show what the card is about and look good).
A plain but clear and pleasant picture is OK, not WEAK. When unsure, answer OK (an icon is used only for clearly wrong photos).
Reply with JSON only: {"verdict": "OK", "BAD" or "WEAK", "shows": "<what the photo shows, max 12 words>", "reason": "<max 15 words, empty when OK>"}"""


def sb(table, ids, cols):
    url, key = os.environ.get("SUPABASE_URL", "").strip(), os.environ.get("SUPABASE_SECRET_KEY", "").strip()
    if not (url and key and ids):
        return {}
    r = requests.get(f"{url}/rest/v1/{table}", headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=40,
                     params={"select": cols, "id": f"in.({','.join(ids)})"})
    return {x["id"]: x for x in (r.json() if r.ok else [])}


def main():
    cards = []
    for line in open(sys.argv[1], encoding="utf-8"):
        p = line.rstrip("\n").split("|")
        if p[0] == "PA" and len(p) > 6 and p[5] != "-":
            cards.append({"kind": p[1], "id": p[2], "city": p[3], "cat": p[4], "photo": p[5], "title": p[6], "where": p[7] if len(p) > 7 else ""})
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    off_src = open(OFF, encoding="utf-8").read()
    todo = []
    for c in cards:
        f = os.path.join(ROOT, "app/assets/photos", c["photo"] + ".jpg")
        if (state.get(c["id"], {}).get("photo") == c["photo"] and MAX_CARDS < 1000) or c["id"] in off_src or not os.path.exists(f):
            continue
        c["file"] = f
        todo.append(c)
    todo = todo[:MAX_CARDS]
    print(f"PX|cards with photo {len(cards)} | to check {len(todo)}")
    if not todo:
        return
    info = {}
    for kind, table, cols in (("event", "events", "id,title,description,venue,start_time,category"), ("deal", "deals", "id,title,details,venue,start_time,deal_type,ladies_only"),
                              ("place", "places", "id,name,description,area,category,is_indoor")):
        info.update(sb(table, [c["id"] for c in todo if c["kind"] == kind], cols))
    client = anthropic.Anthropic()
    today = dt.date.today().isoformat()
    bad = []
    for c in todo:
        x = info.get(c["id"], {})
        card = {"kind": c["kind"], "title": x.get("title") or x.get("name") or c["title"], "city": c["city"], "category": c["cat"],
                "where": x.get("venue") or x.get("area") or c["where"], "start_time": x.get("start_time"),
                "ladies_only": x.get("ladies_only"), "indoor": x.get("is_indoor"),
                "description": (x.get("description") or x.get("details") or "")[:500]}
        card = {k: v for k, v in card.items() if v not in (None, "")}
        try:
            r = client.messages.create(model=MODEL, max_tokens=1500, system=RULES, messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(open(c["file"], "rb").read()).decode()}},
                {"type": "text", "text": "Card:\n" + json.dumps(card, ensure_ascii=False) + f"\nPhoto file name (a hint of what it was meant to show): {c['photo']}"}]}])
            txt = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text")
            m = re.search(r"\{.*\}", txt, re.S)
            if not m:
                print(f"PX|ERR|{c['id']}|brak odpowiedzi JSON"); continue
            v = json.loads(m.group(0))
        except SystemExit:
            raise
        except Exception as e:
            print(f"PX|ERR|{c['id']}|{e}")
            continue
        verdict = str(v.get("verdict", "")).upper()
        verdict = verdict if verdict in ("BAD", "WEAK") else "OK"
        state[c["id"]] = {"photo": c["photo"], "verdict": verdict, "date": today}
        print(f"PX|{verdict}|{c['kind']}|{c['id']}|{c['photo']}|{c['title'][:60]}|{v.get('shows', '')}|{v.get('reason', '')}")
        if verdict == "BAD":
            bad.append((c, v))
        if verdict == "WEAK":  # słabe zdjęcie: niczego nie wyłącza, trafia na listę do wymiany
            with open(ISSUES, "a", encoding="utf-8") as f:
                f.write(f"{today} | {c['kind']} | {c['id']} | {c['title']} | got {c['photo']} | AI WEAK: {v.get('reason', '')}\n")
    json.dump(state, open(STATE, "w", encoding="utf-8"), indent=0, sort_keys=True)
    if len(bad) > MAX_OFF:
        print(f"PX|HOLD|{len(bad)} złych w jednym przebiegu – nic nie wyłączam, do ręcznego przeglądu")
        for c, _ in bad:
            state.pop(c["id"], None)  # sprawdzi się ponownie po ręcznym przeglądzie
        json.dump(state, open(STATE, "w", encoding="utf-8"), indent=0, sort_keys=True)
        return
    if bad:
        i = off_src.rindex("]);")
        lines = "".join(f"  '{c['id']}', // {c['title'][:70].replace(chr(10), ' ')} – AI {today}: {str(v.get('reason') or v.get('shows') or '')[:110]} (było {c['photo']})\n" for c, v in bad)
        open(OFF, "w", encoding="utf-8").write(off_src[:i].rstrip("\n") + "\n" + lines + off_src[i:])
        with open(ISSUES, "a", encoding="utf-8") as f:
            for c, v in bad:
                f.write(f"{today} | {c['kind']} | {c['id']} | {c['title']} | got {c['photo']} | AI: {v.get('reason', '')}\n")
    print(f"PX|SUMMARY|checked {len(todo)}|bad {len(bad)}")


main()
