"""Sprawdza otwarte zgłoszenia bota treści (audit/content_issues.txt) NA STRONIE ŹRÓDŁOWEJ karty i proponuje poprawkę.
Niczego nie zapisuje – drukuje linie CV|…; poprawki zatwierdza kontrola (plik manual/content-fix-*.json, sekcja fix_ids)."""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re

import requests
import anthropic

import cachefix  # noqa: F401

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
TODAY = (dt.datetime.utcnow() + dt.timedelta(hours=4)).date().isoformat()
URL, KEY = os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36", "Accept-Language": "en"}

RULES = f"""You verify quality flags for OutToday, an app with events, deals and places in the UAE. Today is {TODAY}.
You get one card (JSON from the database), flags raised by a first-pass checker, and the text of the card's official source page (may be empty or unrelated).
For each flag decide:
- "confirmed": the card is wrong AND you can give the corrected value, proven by the source page text or by the card's own other fields;
- "false": the card is fine (the checker was wrong);
- "unsure": cannot be proven from what you see.
Never invent facts. A correction of day, time, date, price, city or venue needs proof in the page text or in the card itself.
Text clean-up needs no page: when description/details/price_text/hours_text contain internal notes ("confirm before you go", "listed in 2024", "no price listed on the page", "sources differ", "dates taken from an Instagram post", "link in bio", raw handles, text about the listing page), rewrite the field in plain English using ONLY facts already in the card, 1–3 sentences, no booking instructions that do not work in an app. Duplicated venue names: keep one clean name.
House rules (these are NOT errors): "New Year's Eve 2027" for 31 Dec 2026 is fine; Al Qana is in Abu Dhabi; Al Mamzer Beach Park is in Dubai; stand-up comedy belongs in category "music"; Friday counts as weekend for brunches; ladies_only means the offer is for women (a ladies' night or ladies' day = true; a brunch that merely has a cheaper ladies' price = false); kid_friendly is false for bars and nightlife; days_of_week uses 0 = Sunday … 6 = Saturday; times are "HH:MM"; an end_time after midnight like "00:00" or "02:00" with an evening start is fine; a time window longer than the package duration is fine.
Allowed deal_type values and categories: use only a value you see is plausible for this database; if unsure about the allowed list, answer "unsure".
If the page shows the event is cancelled, the venue permanently closed, or the offer no longer exists, use verdict "confirmed" with "set": {{}} and "remove": true.
Reply with JSON only: {{"results": [{{"field": "<flag field>", "verdict": "confirmed|false|unsure", "set": {{"<db field>": <new value>}}, "remove": false, "why": "<max 25 words, quote the proof>"}}]}}"""


def sb(table, params):
    r = requests.get(f"{URL}/rest/v1/{table}", headers={"apikey": KEY, "Authorization": f"Bearer {KEY}"}, params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def page(u):
    if not (u or "").startswith("http") or "instagram.com" in u or "facebook.com" in u or "tiktok.com" in u:
        return ""
    try:
        r = requests.get(u, headers=UA, timeout=25)
        if r.status_code != 200:
            return f"[HTTP {r.status_code}]"
        t = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", r.text)
        t = re.sub(r"(?s)<[^>]+>", " ", t)
        return re.sub(r"\s+", " ", t)[:9000]
    except Exception as e:
        return f"[ERR {type(e).__name__}]"


def main():
    todo = {}
    for l in open(os.path.join(ROOT, "audit/content_issues.txt"), encoding="utf-8"):
        p = [x.strip() for x in l.split("|")]
        if len(p) >= 7 and p[-1] == "open":
            todo.setdefault((p[1], p[2]), []).append({"field": p[4], "problem": p[5]})
    cards = {}
    for (kind, cid) in todo:
        rows = sb(kind + "s", {"select": "*", "id": f"eq.{cid}"})
        if rows:
            cards[(kind, cid)] = {k: v for k, v in rows[0].items() if v not in (None, "", []) and k not in ("evidence", "embedding", "raw", "gaps")}
    # 13.12.2026: CV_UNTIL=RRRR-MM-DD – tylko wydarzenia zaczynające się do tej daty (przegląd zaległości przed premierą).
    until = os.environ.get("CV_UNTIL", "")
    if until:
        cards = {k: c for k, c in cards.items() if k[0] == "event" and (c.get("start_date") or "9999") <= until
                 and ((c.get("end_date") or c.get("start_date") or "") >= TODAY)}
    with cf.ThreadPoolExecutor(8) as ex:
        pages = dict(zip(cards, ex.map(lambda c: page(c.get("official_url") or c.get("source_url") or c.get("website") or ""), cards.values())))
    client = anthropic.Anthropic()
    print(f"CV|cards {len(cards)} of {len(todo)}")
    for key, card in cards.items():
        kind, cid = key
        title = (card.get("title") or card.get("name") or "").replace("|", "/")[:60]
        try:
            r = client.messages.create(model=MODEL, max_tokens=2500, system=RULES, messages=[{"role": "user", "content":
                f"KIND: {kind}\nCARD:\n{json.dumps(card, ensure_ascii=False)[:5000]}\n\nFLAGS:\n{json.dumps(todo[key], ensure_ascii=False)}\n\nSOURCE PAGE TEXT:\n{pages.get(key) or '[no page available]'}"}])
            txt = "".join(getattr(b, "text", "") or "" for b in r.content if getattr(b, "type", "") == "text")
            res = json.JSONDecoder().raw_decode(txt[txt.index("{"):])[0].get("results") or []
        except SystemExit:
            raise
        except Exception as e:
            print(f"CV|ERR|{kind}|{cid}|{title}|{e}"); continue
        for x in res:
            print("CV|" + "|".join([kind, cid, title, str(x.get("field", "")), str(x.get("verdict", "")), "REMOVE" if x.get("remove") else "",
                                    json.dumps(x.get("set") or {}, ensure_ascii=False).replace("|", "/"), str(x.get("why", "")).replace("|", "/").replace("\n", " "),
                                    "page:" + ("yes" if len(pages.get(key) or "") > 300 else (pages.get(key) or "none")[:14])]))


main()
