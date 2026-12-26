"""Ocena kandydatów na duplikaty przez AI (decyzja właściciela 30.11.2026). Wejście (stdin): linie D1/D2/D3 z diag_dupes2.py.
Każdą parę ocenia raz (stan audit/dupes_judged.json). Wyjście: DUP|… tylko dla prawdziwych duplikatów. Niczego nie zmienia."""
import json
import os
import re
import sys

import anthropic

import cachefix  # noqa: F401

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STATE = os.path.join(ROOT, "audit/dupes_judged.json")
MODEL = os.environ.get("BOT_MODEL", "claude-haiku-5-5")
RULES = """Each numbered line shows two cards (separated by "<>") from OutToday, an app with events, deals and places in the UAE.
Return the numbers of lines where both cards are THE SAME thing listed twice (same event at the same venue on the same or overlapping dates; same offer at the same venue; same place).
NOT duplicates: a festival and one of its sub-events; different venues or branches; different dates/sessions of a series; a place and an activity at that place;
two different offers at one venue; Christmas Eve vs Christmas Day; similar names of different things; two different parties, workshops, films or shows at one venue.
SAME: one offer or event posted twice with other wording, another start time or price, or one card that already covers the other card's day.
Reply with JSON only: {"dup": [numbers]}"""


def main():
    lines = [l.strip() for l in sys.stdin if re.match(r"D[123]\|", l)]
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    todo = []
    # 27.12.2026 03:07 (kontrola jakości, część I): pary sprawdzone ręcznie jako RÓŻNE (audit/dup_ok.txt, not_dups.txt,
    # qa_not_dupes.txt) wracały co noc jako DUP| – dwa rejsy sylwestrowe z jednej przystani 3 noce z rzędu, Leo & Loona,
    # dwie kręgielnie, Burj Khalifa At the Top / SKY. Ocena AI zapisana w dupes_judged.json nie znała tych plików.
    ok = set()
    for fn in ("dup_ok.txt", "not_dups.txt", "qa_not_dupes.txt"):
        try:
            for ln in open(os.path.join(ROOT, "audit", fn), encoding="utf-8"):
                m = re.match(r"\s*([0-9a-f]{8})[0-9a-f-]*\s+([0-9a-f]{8})[0-9a-f-]*", ln)
                if m:
                    ok.add(frozenset(m.groups()))
        except OSError:
            pass
    for l in lines:
        ids = sorted(re.findall(r"#([0-9a-f-]{36})", l))
        if len(ids) == 2 and frozenset(i[:8] for i in ids) in ok:
            continue
        if len(ids) == 2:
            k = "|".join(ids)
            if k in state:
                if state[k]:
                    print("DUP|" + l)
            else:
                todo.append((k, l))
    client = anthropic.Anthropic() if todo else None
    # 15.12.2026 (przegląd przed premierą): paczka 20 par, w której model pisał rozważania zamiast JSON-a, kończyła się ValueError
    # i te same pary (właśnie prawdziwe duplikaty, 86 par) wracały co noc nieocenione. Teraz: paczki po 10, więcej miejsca
    # na odpowiedź, a gdy paczka padnie – ocena mniejszych kawałków, na końcu pojedynczo.
    def ask(b):
        r = client.messages.create(model=MODEL, max_tokens=2500, system=RULES, messages=[{"role": "user", "content": "\n".join(f"{n + 1}. {re.sub(r' #[0-9a-f-]{36}', '', l)}" for n, (_, l) in enumerate(b))}])
        t = "".join(getattr(x, "text", "") or "" for x in r.content if getattr(x, "type", "") == "text")
        m = re.findall(r'\{\s*"dup"\s*:\s*\[[^\]]*\]\s*\}', t)
        return {int(x) for x in json.loads(m[-1])["dup"]}  # ostatni JSON w odpowiedzi

    queue = [todo[i:i + 10] for i in range(0, len(todo), 10)]
    while queue:
        b = queue.pop(0)
        try:
            dup = ask(b)
        except SystemExit:
            raise
        except Exception as e:
            if len(b) > 1:
                h = len(b) // 2
                queue[:0] = [b[:h], b[h:]]
            else:
                print(f"DUP|ERR|{type(e).__name__}|{b[0][0]}")
            continue
        for n, (k, l) in enumerate(b):
            state[k] = (n + 1) in dup
            if state[k]:
                print("DUP|" + l)
    # 2.12.2026: ile osób zapisało każdy wpis w ulubionych (app_stats item=favid:<kind>:<id>) – przy scalaniu zostaje zapisany
    try:
        sys.path.insert(0, os.path.dirname(__file__))
        import run as R
        db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
        favn = {}
        for r in db.get("app_stats", {"select": "value", "name": "eq.item", "value": "like.favid:*", "limit": "50000"}):
            i = r["value"].split(":")[-1]
            favn[i] = favn.get(i, 0) + 1
        dup_ids = {i for k, v in state.items() if v for i in k.split("|")}
        for i in sorted(dup_ids):
            if favn.get(i):
                print(f"DUP|FAV|{i}|{favn[i]} zapisów – przy scalaniu zostaw ten wpis")
    except Exception as e:
        print(f"DUP|FAV|ERR|{type(e).__name__}")
    json.dump(state, open(STATE, "w", encoding="utf-8"), indent=0, sort_keys=True)
    print(f"DUP|SUMMARY|candidates {len(lines)}|new judged {len(todo)}|duplicates {sum(1 for v in state.values() if v)}")


main()
