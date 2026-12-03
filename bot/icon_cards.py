"""Karty z ikonką zamiast zdjęcia (app/src/photoOff.ts), które są aktywne w apce.
Decyzja Bartosza 3.12.2026: trzeba to wiedzieć na bieżąco (raport w e-mailu, alarm > 30)
i każda taka karta trafia do kolejki zdjęć GPT (photos/gpt_gen.py, PREFIX=off-).
Czyta bazę kluczem publicznym albo SUPABASE_SECRET_KEY."""
import datetime as dt
import json
import os
import re
import subprocess
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OFF = os.path.join(ROOT, "app/src/photoOff.ts")
ALARM = 30
LINE = re.compile(r"^\s*'([0-9a-f-]{36})',\s*//\s*(.*)$", re.M)


def parse(text: str) -> dict:
    return {m.group(1): m.group(2).strip() for m in LINE.finditer(text)}


def picked() -> set:
    """Id kart z ręcznie wybranym zdjęciem (PHOTO_PICK w photos.ts) – wygrywa z photoOff, więc to nie ikonka."""
    src = open(os.path.join(ROOT, "app/src/photos.ts"), encoding="utf-8").read()
    i = src.find("const PHOTO_PICK")
    if i < 0:
        return set()
    body = src[i:src.find("]);", i)]
    return set(re.findall(r"\[\s*'([0-9a-f-]{36})'", body))


def off_ids() -> dict:
    pk = picked()
    return {k: v for k, v in parse(open(OFF, encoding="utf-8").read()).items() if k not in pk}


def off_ids_before(hours: int = 25) -> dict | None:
    """Stan photoOff.ts sprzed `hours` godzin (z historii git); None, gdy historii brak."""
    try:
        rev = subprocess.run(["git", "rev-list", "-1", f"--before={hours} hours ago", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
        if not rev:
            return None
        txt = subprocess.run(["git", "show", f"{rev}:app/src/photoOff.ts"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        pk = picked()
        return {k: v for k, v in parse(txt).items() if k not in pk}
    except Exception:
        return None


def _get(table: str, params: str) -> list:
    url = (os.environ.get("SUPABASE_URL") or "https://ibpuispeimyyqiailjfy.supabase.co").rstrip("/")
    key = os.environ.get("SUPABASE_SECRET_KEY") or "sb_publishable_2SPY_zl7rAw7K5D1T2TzwQ_mxpzYrCS"
    req = urllib.request.Request(f"{url}/rest/v1/{table}?{params}", headers={"apikey": key, "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def active(ids: dict) -> list[dict]:
    """Aktywne karty z ikonką: wydarzenia zatwierdzone i niezakończone, miejsca i oferty zatwierdzone (oferty nieprzeterminowane)."""
    today = dt.date.today().isoformat()
    out = []
    keys = sorted(ids)
    for i in range(0, len(keys), 60):
        chunk = ",".join(keys[i:i + 60])
        for e in _get("events", f"select=id,title,category,venue,city,description,start_date,end_date,status&id=in.({chunk})"):
            if e["status"] == "approved" and (e.get("end_date") or e.get("start_date") or "") >= today:
                out.append(dict(e, kind="event"))
        for p in _get("places", f"select=id,name,category,area,city,description,status&id=in.({chunk})"):
            if p["status"] == "approved":
                out.append(dict(p, kind="place", title=p["name"], venue=p.get("area")))
        for d in _get("deals", f"select=id,title,deal_type,venue,city,details,valid_until,status&id=in.({chunk})"):
            if d["status"] == "approved" and (d.get("valid_until") or "9999") >= today:
                out.append(dict(d, kind="deal", category=d.get("deal_type"), description=d.get("details")))
    for c in out:
        c["why"] = ids.get(c["id"], "")
    return out


def prompt_for(c: dict) -> str:
    """Prompt GPT Image dla karty: rodzaj aktywności + miejsce, bez nazw marek (zakaz logo)."""
    desc = re.sub(r"\s+", " ", (c.get("description") or "")).strip().rstrip(".")[:260]
    why = c.get("why", "")
    # wskazówka tylko z angielskiej oceny AI („AI 2026-12-03: …”), bez polskich notatek testerów
    m = re.search(r"AI \d{4}-\d{2}-\d{2}: (.*?)(\(było|$)", why)
    hint = f" Avoid this mistake: {m.group(1).strip()[:200]}" if m else ""
    city = c.get("city") or "the UAE"
    return (f"Photorealistic vertical photo that clearly shows what this {c['kind']} is about: \"{c['title']}\""
            f" ({c.get('category') or ''}) in {city}, UAE. Details: {desc}.{hint}"
            " Show the real activity, food or setting, people seen naturally, children only from behind or far away,"
            " warm natural light, no brand names, no logos, no text, no signage")


if __name__ == "__main__":
    ids = off_ids()
    act = active(ids)
    print(f"ikonki: w pliku {len(ids)}, aktywne {len(act)}")
    for c in act:
        print(c["kind"], c["id"][:8], c["title"])
