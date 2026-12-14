"""Krótkie opisy dla kart bez opisu albo z opisem krótszym niż MINLEN znaków (domyślnie 40; 9.12.2026: przebieg z 60).
Opis tylko na podstawie strony oficjalnej / sprzedawcy biletów, własnymi słowami. Brak pewności = zostaje, jak było.
Linki do Instagrama/Facebooka pomijamy (wymagają logowania). LIMIT = najwyżej tyle stron (koszt ok. 0,004 USD za kartę)."""
import os, sys, re, json, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R
import anthropic
import cachefix  # noqa: F401  (prompt caching)
from desc_clean import clean_desc

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=6)
FROM = os.environ.get("FROM", "2026-12-01")
DRY = bool(os.environ.get("DRY"))
TABLE = os.environ.get("TABLE", "events") or "events"  # events | deals | places (27.11.2026: opisy też dla ofert i miejsc)
MINLEN = int(os.environ.get("MINLEN") or 40)
LIMIT = int(os.environ.get("LIMIT") or 400)
SOCIAL = ("instagram.com", "facebook.com", "tiktok.com", "x.com", "wa.me", "linktr.ee")
FIELD = {"events": "description", "deals": "details", "places": "description"}[TABLE]
KIND = {"events": "EVENT", "deals": "OFFER (restaurant/hotel/leisure deal)", "places": "PLACE (venue or attraction)"}[TABLE]
if TABLE == "events":
    ev = db.get("events", {"select": "id,title,venue,city,start_date,end_date,official_url,url,description", "status": "eq.approved",
                           "or": f"(end_date.gte.{FROM},and(end_date.is.null,start_date.gte.{FROM}))", "limit": "8000"})
elif TABLE == "deals":
    ev = [dict(r, start_date="", description=r.get("details")) for r in db.get("deals", {"select": "id,title,venue,city,official_url,details", "status": "eq.approved", "limit": "8000"})]
else:
    ev = [dict(r, title=r["name"], venue=r["name"], start_date="") for r in db.get("places", {"select": "id,name,city,official_url,description", "status": "eq.approved", "limit": "8000"})]
# 12.12.2026 (Bartosz „Rób co trzeba”): IDS_FILE = lista kart czekających (pending), które kontrola zatrzymała za opis
# (brak, za krótki albo „link in bio”) – opis piszemy od nowa także dla pending; potem QA pending je sprawdza.
IDS_FILE = os.environ.get("IDS_FILE", "")
FORCE = set()
if IDS_FILE:
    import json as _j
    FORCE = set(_j.load(open(IDS_FILE)).get(TABLE, []))
    ev = db.get(TABLE, {"select": "id,title,venue,city,start_date,end_date,official_url,url,description", "id": f"in.({','.join(FORCE)})"}) if FORCE else []
short = [e for e in ev if e["id"] in FORCE or len((e.get("description") or "").strip()) < MINLEN]
short.sort(key=lambda e: e.get("start_date") or "")  # najbliższe wydarzenia najpierw (LIMIT obcina resztę)
# 10.12.2026 (Bartosz „tak”, ok. 2,4 USD/mies.): tryb nocny – TRIED=audit/desc_tried.txt pamięta karty już sprawdzone,
# żeby co noc nie płacić drugi raz za te same karty bez faktów na stronie; bierze tylko nowe.
TRIED = os.environ.get("TRIED", "")
tried = set()
if TRIED and os.path.exists(TRIED):
    tried = {l.split("|")[0].strip() for l in open(TRIED, encoding="utf-8") if l.strip()}
short = [e for e in short if e["id"] not in tried]
todo = [e for e in short if (e.get("official_url") or e.get("url")) and not any(h in (e.get("official_url") or e.get("url") or "") for h in SOCIAL)][:LIMIT]
print(f"L|{TABLE}: opis krótszy niż {MINLEN} znaków: {len(short)}, z czytelnym linkiem (do sprawdzenia): {len(todo)}, tylko social/bez linku: {len(short) - len([e for e in short if (e.get('official_url') or e.get('url')) and not any(h in (e.get('official_url') or e.get('url') or '') for h in SOCIAL)])}")
if DRY:
    for e in todo: print("L|  ", e["start_date"], e["title"][:60], "|", (e.get("description") or "")[:60])
    sys.exit(0)
TOOL = {"name": "describe", "description": "Short description of the event.", "input_schema": {"type": "object", "properties": {
    "found": {"type": "boolean", "description": "True only if the page clearly describes THIS item (event, offer or place)."},
    "description": {"type": ["string", "null"], "description": "1-2 sentences in plain English, in your own words, max 280 characters. Only facts from the page: what it is, who performs or what you can do. No prices, dates, times or hype words. No filler: if the page gives no facts beyond the title, set found=false. Describe the event itself, never the web page: do not write words like page, listing, post, website or tickets. If the page says almost nothing about the event, set found=false."}},
    "required": ["found", "description"]}}
usage = {"in": 0, "out": 0}; done = skip = 0
with R.Browser() as br:
    R._BROWSER = br
    for e in todo:
        url = e.get("official_url") or e.get("url")
        ok, why = R.robots_allows(url)
        if not ok: skip += 1; print("L|- robots", e["title"][:50]); continue
        try:
            pg = br.fetch(url)
        except Exception as ex:
            skip += 1; print("L|- fetch", e["title"][:50], type(ex).__name__); continue
        text = (pg["text"] or "")[:12000]
        if pg["status"] >= 400 or len(text) < 200:
            skip += 1; print("L|- page", pg["status"], e["title"][:50]); continue
        r = client.messages.create(model=R.MODEL, max_tokens=400, tools=[TOOL], tool_choice={"type": "tool", "name": "describe"},
            messages=[{"role": "user", "content": f"{KIND}: {e['title']} at {e.get('venue') or '?'} ({e['city']}) {e.get('start_date') or ''}.\n\nPAGE TEXT:\n{text}"}])
        usage["in"] += r.usage.input_tokens; usage["out"] += r.usage.output_tokens
        d = next((b.input for b in r.content if b.type == "tool_use"), {})
        desc = clean_desc((d.get("description") or "").strip())  # bez cen, biletów, godzin i dat; całe zdania
        old = "" if e["id"] in FORCE else (e.get("description") or "").strip()
        if len(desc) <= len(old) + 15:
            skip += 1; print("L|- nic nowego", e["title"][:50]); continue
        if not d.get("found") or len(desc) < 30 or re.search(r"\b(page|listing|post|website|ticketing)\b", desc, re.I):
            skip += 1; print("L|- not sure", e["title"][:50]); continue
        db.update(TABLE, {"id": e["id"]}, {FIELD: desc[:400]})
        done += 1; print("L|OK", e["title"][:50], "|", desc[:120])
        time.sleep(1)
if TRIED and todo:
    with open(TRIED, "a", encoding="utf-8") as f:
        f.write("".join(f"{e['id']} | {TABLE} | {R.today_uae().isoformat()}\n" for e in todo))
print(f"L|opisy: {done}, pominięte: {skip}, koszt wg cennika licznika budżetu ok. ${usage['in']/1e6*0.10 + usage['out']/1e6*0.50:.3f}")
