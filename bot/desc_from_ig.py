"""12.12.2026 (Bartosz „Rób co trzeba”): opis karty z Instagrama z podpisu posta.
Karty, których jedynym linkiem jest post IG (fill_desc ich nie czyta), dostają 1–2 zdania z podpisu posta (Graph API,
business_discovery – jak bot Instagrama). IDS_FILE = {"events": [...]}; działa też na pending. Koszt ~0,001 USD/kartę."""
import os, re, json, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R
import anthropic
import instagram as IG
from desc_clean import clean_desc

db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"].strip(), max_retries=6)
ids = json.load(open(os.environ["IDS_FILE"])).get("events", [])
rows = db.get("events", {"select": "id,title,venue,city,start_date,official_url,url,source_name,description", "id": f"in.({','.join(ids)})"})
# 13.12.2026: tryb nocny (WEAK_ONLY=1) – tylko karty bez porządnego opisu (pierwszy test 12.12 przekroczył 60 min, bo
# przepisywał wszystkie 197); limit czasu 40 min, reszta następnej nocy.
WEAK = re.compile(r"link in (the )?bio|\bdm\b|direct message|see (the )?post|instagram", re.I)
if os.environ.get("WEAK_ONLY"):
    rows = [e for e in rows if len((e.get("description") or "").strip()) < 60 or WEAK.search(e.get("description") or "")]
    print(f"D|do opisu (słabe opisy): {len(rows)}")
T0 = time.time()
tok = os.environ["IG_ACCESS_TOKEN"].strip()
me = IG.ig_user_id(tok)
code = lambda u: (re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|tv)/([^/?#]+)", u or "") or [None, None])[1]
TOOL = {"name": "describe", "description": "Short description of the event.", "input_schema": {"type": "object", "properties": {
    "found": {"type": "boolean", "description": "True only if the caption clearly describes THIS event."},
    "description": {"type": ["string", "null"], "description": "1-2 sentences in plain English, in your own words, max 280 characters. Only facts from the caption: what it is, who performs or what you can do. No prices, dates, times, hashtags, emojis or hype words. Never mention Instagram, link in bio, DM, booking or the post. If the caption gives no facts beyond the title, set found=false."}},
    "required": ["found", "description"]}}
cache, done, skip, usage = {}, 0, 0, [0, 0]
for e in rows:
    if time.time() - T0 > 40 * 60:
        print("D|limit czasu 40 min – reszta następnej nocy"); break
    m = re.search(r"@([A-Za-z0-9_.]+)", e.get("source_name") or "")
    user = m.group(1).rstrip(".") if m else None
    want = {code(e.get("official_url")), code(e.get("url"))} - {None}
    if not user:
        skip += 1; print("D|- brak konta", e["title"][:60]); continue
    if user not in cache:
        bd, err = IG.recent_posts(tok, me, user)
        cache[user] = (bd or {}).get("media", {}).get("data", []) if bd else []
        if err: print("D|  błąd konta", user, err[:80])
    posts = cache[user]
    cap = next((p.get("caption") or "" for p in posts if code(p.get("permalink")) in want), "")
    if not cap:
        words = [w for w in re.findall(r"[a-z]{4,}", e["title"].lower()) if w not in ("with", "dubai", "abu", "dhabi", "night", "party")]
        best = max(posts, key=lambda p: sum(w in (p.get("caption") or "").lower() for w in words), default=None)
        if best and words and sum(w in (best.get("caption") or "").lower() for w in words) >= max(2, len(words) // 2):
            cap = best.get("caption") or ""
    if len(cap) < 80:
        skip += 1; print("D|- brak podpisu", user, e["title"][:60]); continue
    r = client.messages.create(model=R.MODEL, max_tokens=400, tools=[TOOL], tool_choice={"type": "tool", "name": "describe"},
        messages=[{"role": "user", "content": f"EVENT: {e['title']} at {e.get('venue') or '?'} ({e['city']}) {e.get('start_date') or ''}.\n\nINSTAGRAM CAPTION:\n{cap[:4000]}"}])
    usage[0] += r.usage.input_tokens; usage[1] += r.usage.output_tokens
    d = next((b.input for b in r.content if b.type == "tool_use"), {})
    desc = clean_desc((d.get("description") or "").strip())
    if not d.get("found") or len(desc) < 60 or re.search(r"\b(instagram|link in bio|bio|dm|post|page|listing)\b", desc, re.I):
        skip += 1; print("D|- not sure", e["title"][:60], "|", desc[:80]); continue
    db.update("events", {"id": e["id"]}, {"description": desc[:400]})
    done += 1; print("D|OK", e["title"][:50], "|", desc[:140])
    time.sleep(1)
print(f"D|opisy: {done}, pominięte: {skip}, koszt ok. ${usage[0]/1e6*0.10 + usage[1]/1e6*0.50:.3f}")
