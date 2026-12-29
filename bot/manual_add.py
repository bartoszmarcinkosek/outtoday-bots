"""Wpisy ze zrzutów ekranu (np. z grup WhatsApp, Instagrama) przesłanych w czacie.
Claude zapisuje je w manual/*.json; ten skrypt dodaje je do bazy jako pending (trafiają do porannego e-maila).
Ten sam wpis nie zostanie dodany dwa razy."""
import datetime as dt
import glob
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

EVENT_FIELDS = ("title", "category", "start_date", "end_date", "start_time", "end_time", "venue", "city", "price_text",
                "price_min_aed", "is_free", "kid_friendly", "registration_required", "description", "official_url", "url")


def main() -> int:
    db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
    db.guard = False  # ręczne wpisy są sprawdzone – ocena źródeł ich nie wstrzymuje
    # BRAMKA JAKOŚCI (decyzja właściciela 26.11.2026: „cokolwiek jest wstawiane musi od razu przejść kontrolę jakości”).
    # Przy QA_GATE=1 nowe pozycje oznaczone "approved" trafiają do bazy jako "pending" (niewidoczne w apce);
    # qa_after_add.py zatwierdza je dopiero, gdy przejdą kontrolę. Lista id → plik QA_GATE_FILE.
    if os.environ.get("QA_GATE") == "1":
        import atexit
        gate = {"events": [], "deals": [], "places": []}
        _ins = db.insert

        def _gated(table, rows):
            lst = [rows] if isinstance(rows, dict) else rows
            want = [table in gate and r.get("status") == "approved" for r in lst]
            for r, w in zip(lst, want):
                if w:
                    r["status"] = "pending"
            res = _ins(table, rows)
            for r, w in zip(res, want):
                if w:
                    gate[table].append(r["id"])
            return res
        db.insert = _gated
        atexit.register(lambda: json.dump(gate, open(os.environ.get("QA_GATE_FILE", "/tmp/qa_gate.json"), "w")))
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    added = skipped = 0
    # WAŻNE (25.11.2026): każdy plik stosujemy RAZ – tylko pliki z bieżącego pusha (env FILES).
    # Wcześniej każdy push stosował od nowa wszystkie pliki w kolejności alfabetycznej: stare poprawki nadpisywały
    # nowsze, a pozycje, którym zmieniono nazwę, były dodawane drugi raz.
    files = [f for f in os.environ.get("FILES", "").split() if f.startswith("manual/") and f.endswith(".json") and os.path.exists(f)]
    if os.environ.get("ALL") == "1":
        files = sorted(glob.glob("manual/*.json"))
    print(f"files: {files}")
    for path in files:
        data = json.load(open(path, encoding="utf-8"))
        for e in data.get("events", []):
            key = "manual:" + hashlib.sha1(f"{R.norm(e['title'])}|{e['start_date']}|{R.norm(e.get('venue'))}".encode()).hexdigest()[:20]
            if db.get("events", {"select": "id", "bot_key": f"eq.{key}"}):
                skipped += 1
                continue
            row = {k: e[k] for k in EVENT_FIELDS if k in e and e[k] not in (None, "")}
            row.setdefault("city", "Abu Dhabi")
            row.setdefault("category", "community")
            gaps = [g for g, f in (("start_time", "start_time"), ("venue", "venue"), ("price", "price_text")) if not row.get(f)]
            if row.get("is_free"):
                gaps = [g for g in gaps if g != "price"]
            # 12.12.2026 (Bartosz: „taka zasada jest nie od dziś”): nowa karta z pliku ZAWSZE wchodzi ukryta (pending),
            # także gdy plik mówi "approved". Do apki wypuszcza ją dopiero approve_*_ids – po obejrzeniu zdjęcia i otwarciu linku.
            st = "pending"
            if st == "approved":
                row["verified_at"] = now
            row.update({"status": st, "bot_key": key, "gaps": gaps, "last_seen_at": now,
                        "source_name": e.get("source_name") or "Zrzut ekranu",
                        "evidence": {"page": "zrzut ekranu przesłany przez właściciela", "note": e.get("note") or os.path.basename(path)}})
            db.insert("events", row)
            added += 1
            print(f"+ {row['title']} ({row['start_date']})")
        for d in data.get("deals", []):
            if db.get("deals", {"select": "id", "title": f"eq.{d['title']}", "venue": f"eq.{d.get('venue')}"}):
                skipped += 1
                continue
            row = {k: d[k] for k in ("title", "details", "venue", "area", "city", "days_of_week", "start_time", "end_time",
                                     "price_text", "valid_until", "official_url", "deal_type", "ladies_only", "kid_friendly",
                                     "pet_friendly") if k in d and d[k] not in (None, "")}
            row.update({"status": "pending",  # 12.12.2026: zawsze ukryte do sprawdzenia zdjęcia i linku (approve_deal_ids)
                        "source_name": d.get("source_name") or "Zrzut ekranu"})
            db.insert("deals", row)
            added += 1
            print(f"+ deal: {row['title']}")
        for pl in data.get("places", []):
            if db.get("places", {"select": "id", "name": f"eq.{pl['name']}"}):
                skipped += 1
                continue
            row = {k: pl[k] for k in ("name", "description", "category", "area", "city", "hours_text", "price_text",
                                      "is_free", "official_url", "url", "kid_friendly", "is_indoor", "lat", "lng") if k in pl and pl[k] not in (None, "")}
            row.update({"status": "pending",  # 12.12.2026: zawsze ukryte do sprawdzenia zdjęcia i linku (approve_place_ids)
                        "source_name": pl.get("source_name") or "Zrzut ekranu"})
            db.insert("places", row)
            added += 1
            print(f"+ place: {row['name']}")
        for r in data.get("approve", []):
            q = {"select": "id,title,status,gaps", "title": f"ilike.{r['title']}"}
            if r.get("start_date"):
                q["start_date"] = f"eq.{r['start_date']}"
            rows = db.get("events", q)
            # "set": poprawki pól sprawdzone na oficjalnej stronie (np. venue "Various venues across Sharjah").
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in ("venue", "price_text", "is_free", "start_time", "end_time", "description", "official_url", "category", "city")}
            for row in rows:
                if row["status"] == "rejected":
                    continue  # odrzucone ręcznie (np. w mailu) – stary plik nie może tego cofnąć
                if row["status"] != "approved" or fix:
                    upd = {"status": "approved", "verified_at": now, "updated_at": now, **fix}
                    if fix:
                        filled = {"venue" if "venue" in fix else None, "price" if ("price_text" in fix or "is_free" in fix) else None,
                                  "start_time" if "start_time" in fix else None}
                        upd["gaps"] = [g for g in (row.get("gaps") or []) if g not in filled]
                    db.update("events", {"id": row["id"]}, upd)
                    print(f"✓ zatwierdzone: {row['title']} ({r.get('start_date', '')}) {fix or ''}")
        for r in data.get("reject", []):
            rows = db.get("events", {"select": "id,title,status", "title": f"ilike.{r['title']}", "start_date": f"eq.{r['start_date']}"})
            for row in rows:
                if row["status"] != "rejected":
                    db.update("events", {"id": row["id"]}, {"status": "rejected", "updated_at": now})
                    print(f"- odrzucone: {row['title']} ({r['start_date']})")
        # "fix_by_title": [{"title": "...", "start_date": "YYYY-MM-DD", "set": {...}}] – poprawka pól wydarzenia po tytule (bez zmiany statusu).
        for r in data.get("fix_by_title", []):
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in ("title", "venue", "price_text", "description", "start_time", "end_time", "is_free", "kid_friendly")}
            if (r.get("set") or {}).get("status") in ("pending", "rejected"):  # zdjęcie z apki karty, której oficjalna strona nie potwierdza
                fix["status"] = r["set"]["status"]
            for row in (db.get("events", {"select": "id", "title": f"ilike.{r['title']}", "start_date": f"eq.{r['start_date']}"}) if fix else []):
                db.update("events", {"id": row["id"]}, {**fix, "updated_at": now})
                print(f"FIX|events|{row['id']}|{','.join(fix)}")
        # "fix_ids": [{"table": "events|deals|places", "id": "...", "set": {...}}] – poprawki pól po kontroli jakości (bot treści).
        for r in data.get("fix_ids", []):
            if r.get("table") not in ("events", "deals", "places"):
                continue
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in (
                "title", "name", "venue", "area", "city", "category", "deal_type", "price_text", "is_free", "kid_friendly", "ladies_only",
                "start_date", "end_date", "start_time", "end_time", "days_of_week", "description", "details", "hours_text", "valid_until", "official_url", "url",
                "is_indoor", "price_min_aed")}  # 21.12.2026: is_indoor; 23.12.2026: price_min_aed (kwota w USD zapisana jako AED)
            _skip = [k for k in (r.get("set") or {}) if k not in fix and k not in ("status", "lat", "lng")]
            if _skip:  # żadne pole nie znika już bez śladu
                print(f"FIX|SKIP|{r['table']}|{r['id']}|pola nieobsługiwane: {','.join(_skip)}")
            if (r.get("set") or {}).get("status") in ("rejected", "pending"):  # 15.12.2026: "pending" (ukryj do potwierdzenia) było po cichu pomijane
                fix["status"] = r["set"]["status"]
            # pinezka (30.11.2026): lat/lng po sprawdzeniu w mapach; null = usuń złą pinezkę (apka szuka wtedy po nazwie)
            st = r.get("set") or {}
            if "lat" in st and "lng" in st:
                la, lo = st["lat"], st["lng"]
                if la is None and lo is None:
                    fix.update({"lat": None, "lng": None})
                elif isinstance(la, (int, float)) and isinstance(lo, (int, float)) and 22.5 <= la <= 26.5 and 51.0 <= lo <= 56.6:
                    fix.update({"lat": round(float(la), 6), "lng": round(float(lo), 6)})
                else:
                    print(f"FIX|SKIP|{r['table']}|{r['id']}|pinezka poza ZEA: {la},{lo}")
            # 18.12.2026 (kontrola jakości, część I): ręcznie wpisany nowy link bywał martwy (Hopasports 16.12, Sofitel 17.12 – 404).
            # Link, który odpowiada 404/410, nie jest zapisywany (reszta poprawki tak) – w logu FIX|SKIP|…|martwy link.
            for _lk in ("official_url", "url"):
                if isinstance(fix.get(_lk), str) and fix[_lk].startswith("http"):
                    try:
                        import requests as _rq
                        _st = _rq.get(fix[_lk], timeout=20, allow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (OutToday link check)"}).status_code
                    except Exception:
                        _st = 0
                    if _st in (404, 410):
                        print(f"FIX|SKIP|{r['table']}|{r['id']}|martwy link ({_st}): {fix[_lk][:120]}")
                        fix.pop(_lk)
            # 18.12.2026 (Bartosz „tak”, po pomyłce z 17.12 – poprawka trafiła w kartę „Fanzone” zamiast „ANZU”): gdy poprawka zmienia
            # tytuł, nazwę, miejsce albo miasto, plik MUSI podać "expect": fragment obecnego tytułu/nazwy karty. Brak albo niezgodność
            # → poprawka pominięta (FIX|SKIP). Dla pozostałych pól "expect" jest opcjonalne, ale gdy jest – też musi się zgadzać.
            _nm = "name" if r["table"] == "places" else "title"
            _row = db.get(r["table"], {"select": f"id,{_nm}", "id": f"eq.{r['id']}"})
            _cur = ((_row[0].get(_nm) if _row else "") or "")
            _exp = r.get("expect")
            if fix and _row and (_exp or any(k in fix for k in ("title", "name", "venue", "city"))):
                if not _exp:  # tylko ostrzeżenie: nocna kontrola bierze id wprost z raportów i jeszcze nie podaje "expect"
                    print(f"FIX|WARN|{r['table']}|{r['id']}|brak \"expect\" przy zmianie tytułu/miejsca/miasta – zmieniana karta: {_cur[:70]}")
                elif str(_exp).lower() not in _cur.lower():
                    print(f"FIX|SKIP|{r['table']}|{r['id']}|tytuł się nie zgadza: oczekiwano „{_exp}”, karta to „{_cur[:60]}”")
                    continue
            if r["table"] == "places" and "hours_text" in fix:   # 23.12.2026: razem z tekstem zmienia się pole „otwarte teraz”
                import hours_sync as _hs
                fix["hours"] = _hs.parse(fix["hours_text"])       # None = tekst nietypowy, przeliczy go hours.py
            if r["table"] == "deals" and "is_free" in fix:   # 30.12.2026: oferty nie mają kolumny is_free – jedno takie pole wywracało cały plik poprawek
                fix.pop("is_free")
                print(f"FIX|SKIP|deals|{r['id']}|pola nieobsługiwane: is_free (oferty nie mają tej kolumny)")
            if fix and _row:
                try:
                    db.update(r["table"], {"id": r["id"]}, {**fix, "updated_at": now})
                    print(f"FIX|{r['table']}|{r['id']}|{','.join(fix)}")
                except RuntimeError as _e:   # 30.12.2026: błąd jednej poprawki (np. nieznana kolumna) nie zatrzymuje pozostałych
                    print(f"FIX|SKIP|{r['table']}|{r['id']}|błąd bazy: {str(_e)[:160]}")
        # "update_deals": [{"title":..., "venue":..., "set": {...}}] – poprawki z oficjalnej strony.
        for r in data.get("update_deals", []):
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in ("price_text", "details", "official_url", "start_time", "end_time", "days_of_week")}
            for row in db.get("deals", {"select": "id,title", "title": f"eq.{r['title']}", "venue": f"eq.{r['venue']}"}):
                db.update("deals", {"id": row["id"]}, {**fix, "updated_at": now})
                print(f"~ deal poprawiony: {row['title']} {fix}")
        # "approve_place_ids" / "approve_event_ids": ["uuid", ...] – przywraca do apki pozycje ukryte (pending), np. po fałszywym
        # alarmie bramki jakości (Time Out Market Dubai, 26.11.2026 – wcześniej nie było jak zatwierdzić miejsca przez plik).
        for tbl, key, nm in (("places", "approve_place_ids", "name"), ("events", "approve_event_ids", "title")):
            for pid in data.get(key, []):
                if not isinstance(pid, str):
                    continue  # {"id", "set"} obsługuje niżej pętla approve_event_ids z poprawkami (30.11.2026)
                for row in db.get(tbl, {"select": f"id,{nm},status", "id": f"eq.{pid}"}):
                    if row["status"] == "pending":
                        db.update(tbl, {"id": pid}, {"status": "approved"})
                        print(f"✓ {tbl} zatwierdzone: {row[nm]}")
        # "restore_place_ids" / "restore_event_ids" (12.12.2026): przywraca pozycje ukryte tymczasowo przez "rejected"
        # (np. nowe miejsca ukryte do czasu dobrania zdjęć). Działa tylko na status rejected → approved.
        for tbl, key, nm in (("places", "restore_place_ids", "name"), ("events", "restore_event_ids", "title")):
            for pid in data.get(key, []):
                for row in db.get(tbl, {"select": f"id,{nm},status", "id": f"eq.{pid}"}):
                    if row["status"] in ("rejected", "pending"):
                        db.update(tbl, {"id": pid}, {"status": "approved"})
                        print(f"✓ {tbl} przywrócone: {row[nm]}")
        # "approve_deal_ids": ["uuid" lub {"id": ..., "set": {...}}] – zatwierdza oczekujące oferty (opcjonalnie z poprawką).
        for r in data.get("approve_deal_ids", []):
            did, fix = (r, {}) if isinstance(r, str) else (r["id"], r.get("set") or {})
            fix = {k: v for k, v in fix.items() if k in ("venue", "deal_type", "price_text", "city", "days_of_week", "start_time", "end_time")}
            for row in db.get("deals", {"select": "id,title,status", "id": f"eq.{did}"}):
                if row["status"] == "pending":
                    db.update("deals", {"id": did}, {**fix, "status": "approved"})
                    print(f"✓ deal zatwierdzony: {row['title']} {fix or ''}")
        # "reject_deal_ids": ["uuid"] – odrzuca oferty po id.
        for did in data.get("reject_deal_ids", []):
            for row in db.get("deals", {"select": "id,title,status", "id": f"eq.{did}"}):
                if row["status"] != "rejected":
                    db.update("deals", {"id": did}, {"status": "rejected"})
                    print(f"- deal ukryty: {row['title']}")
        # "reject_deals": [{"title":..., "venue":...}] – np. duplikaty.
        for r in data.get("reject_deals", []):
            q = {"select": "id,title,status", "title": f"ilike.{r['title']}"}
            if r.get("venue"):
                q["venue"] = f"eq.{r['venue']}"
            if r.get("venue_like"):
                q["venue"] = f"ilike.*{r['venue_like']}*"
            rows = db.get("deals", q)
            for row in rows:
                if row["status"] != "rejected":
                    db.update("deals", {"id": row["id"]}, {"status": "rejected"})
                    print(f"- deal ukryty: {row['title']}")
        # "reject_places": lista id miejsc do ukrycia (np. zwykłe centra handlowe).
        for pid in data.get("reject_places", []):
            rows = db.get("places", {"select": "id,name,status", "id": f"eq.{pid}"})
            for row in rows:
                if row["status"] != "rejected":
                    db.update("places", {"id": row["id"]}, {"status": "rejected"})
                    print(f"- miejsce ukryte: {row['name']}")
        # "approve_event_ids" / "reject_event_ids": listy id eventów
        for r in data.get("approve_event_ids", []):
            eid, fix = (r, {}) if isinstance(r, str) else (r["id"], r.get("set") or {})
            fix = {k: v for k, v in fix.items() if k in ("venue", "start_time", "city", "title", "price_text",
                                                    "start_date", "end_date", "end_time", "description", "kid_friendly")}
            cur = db.get("events", {"select": "status,gaps", "id": f"eq.{eid}"})
            if not cur or cur[0]["status"] != "pending":
                continue
            gaps = [g for g in (cur[0].get("gaps") or []) if g not in fix]
            db.update("events", {"id": eid}, {**fix, "gaps": gaps, "status": "approved", "verified_at": now, "updated_at": now})
            print(f"✓ zatwierdzone id {eid} {fix or ''}")
        # "restore_event_ids": przywróć odrzucone omyłkowo (rejected -> approved)
        for eid in data.get("restore_event_ids", []):
            cur = db.get("events", {"select": "status", "id": f"eq.{eid}"})
            if cur and cur[0]["status"] == "rejected":
                db.update("events", {"id": eid}, {"status": "approved", "updated_at": now})
                print(f"↺ przywrócone id {eid}")
        for eid in data.get("reject_event_ids", []):
            cur = db.get("events", {"select": "status", "id": f"eq.{eid}"})
            if not cur or cur[0]["status"] == "rejected":
                continue
            db.update("events", {"id": eid}, {"status": "rejected", "updated_at": now})
            print(f"- odrzucone id {eid}")
        # "verified_deal_ids" / "verified_place_ids": ["uuid" lub {"id":..., "date": "YYYY-MM-DD"}] – pozycja porównana ze stroną
        # źródłową i zgodna (po ewentualnej poprawce). Apka pokazuje wtedy "Verified with the organiser · <miesiąc>".
        for tbl, key in (("deals", "verified_deal_ids"), ("places", "verified_place_ids"), ("events", "verified_event_ids")):
            for r in data.get(key, []):
                vid, day = (r, None) if isinstance(r, str) else (r["id"], r.get("date"))
                db.update(tbl, {"id": vid}, {"verified_at": f"{day}T12:00:00+00:00" if day else now})
            if data.get(key):
                print(f"✓ {tbl} sprawdzone u źródła: {len(data[key])}")
        # "checked_place_ids": ["uuid" lub {"id", "date"}] – miejsce bez organizatora/oficjalnej strony sprawdzone przez tester kart
        # (istnieje, pinezka/opis/zdjęcie pasują, nie zamknięte). Apka: „Checked by OutToday · <miesiąc>” (decyzja Bartosza 1.12.2026).
        for r in data.get("checked_place_ids", []):
            vid, day = (r, None) if isinstance(r, str) else (r["id"], r.get("date"))
            db.update("places", {"id": vid}, {"checked_at": f"{day}T12:00:00+00:00" if day else now})
        if data.get("checked_place_ids"):
            print(f"✓ places sprawdzone przez OutToday: {len(data['checked_place_ids'])}")
        # "update_deal_ids" / "update_place_ids": [{"id":..., "set": {...}}] – poprawki nazw i miejsc
        for r in data.get("update_deal_ids", []):
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in ("title", "venue", "city", "details", "price_text", "deal_type", "days_of_week", "start_time", "end_time", "official_url", "valid_until")}
            if fix:
                db.update("deals", {"id": r["id"]}, {**fix, "updated_at": now})
                print(f"~ deal poprawiony: {r['id']} {fix}")
        # "hide_deal_ids": [...] – ukryj (pending) do potwierdzenia u lokalu; nie odrzuca na stałe (27.11.2026)
        for i in data.get("hide_deal_ids", []):
            db.update("deals", {"id": i}, {"status": "pending"})
            print(f"~ deal ukryty do potwierdzenia: {i}")
        # "hide_place_ids": [...] – ukryj miejsce (pending), np. ta sama rzecz jest już wydarzeniem (22.12.2026)
        for i in data.get("hide_place_ids", []):
            db.update("places", {"id": i}, {"status": "pending"})
            print(f"HIDE|places|{i}")
        # "hide_event_ids": [...] – ukryj (pending): data niepotwierdzona u organizatora; nie odrzuca na stałe (27.11.2026)
        for i in data.get("hide_event_ids", []):
            db.update("events", {"id": i}, {"status": "pending"})
            print(f"~ event ukryty do potwierdzenia: {i}")
        for r in data.get("update_place_ids", []):
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in ("name", "area", "city", "description", "hours_text", "hours", "official_url", "price_text", "is_free")}
            if "hours_text" in fix and "hours" not in fix:   # 23.12.2026: jak w fix_ids
                import hours_sync as _hs
                fix["hours"] = _hs.parse(fix["hours_text"])
            if fix:
                db.update("places", {"id": r["id"]}, {**fix, "updated_at": now})
                print(f"~ miejsce poprawione: {r['id']} {fix}")
        # "update_event_ids": [{"id":..., "set": {...}}] – poprawki tytułu/miejsca/opisu eventu
        for r in data.get("update_event_ids", []):
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in ("title", "venue", "city", "start_date", "end_date", "start_time", "end_time", "description", "category", "official_url", "price_text", "price_min_aed", "is_free", "kid_friendly")}
            if fix and db.get("events", {"select": "id", "id": f"eq.{r['id']}"}):
                db.update("events", {"id": r["id"]}, {**fix, "updated_at": now})
                print(f"~ event poprawiony: {r['id']} {fix}")
        # "accept_change_ids" / "ignore_change_ids": decyzje o zmianach z e-maila (tabela bot_changes)
        WD = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        for cid in data.get("accept_change_ids", []):
            ch = db.get("bot_changes", {"select": "*", "id": f"eq.{cid}", "handled": "eq.false"})
            if not ch:
                continue
            c = ch[0]
            table, field, new = c.get("table_name") or "events", c["field"], c.get("new_value")
            val = new
            if field == "days_of_week":
                val = sorted({WD.index(d.strip()) for d in (new or "").split(",") if d.strip() in WD}) or None
            if field in ("days_of_week", "price_text", "start_time", "venue", "official_url", "hours_text") and val not in ("", None):
                db.update(table, {"id": c["row_id"]}, {field: val})
                db.update("bot_changes", {"id": cid}, {"handled": True})
                print(f"~ zmiana przyjęta: {table}.{field} {c['row_id']} -> {val}")
        for cid in data.get("ignore_change_ids", []):
            db.update("bot_changes", {"id": cid}, {"handled": True})
            print(f"~ zmiana pominięta: {cid}")
        # "update_places": [{"name":..., "city":..., "set": {...}}] – poprawki ceny/godzin/telefonu
        for r in data.get("update_places", []):
            fix = {k: v for k, v in (r.get("set") or {}).items() if k in ("price_text", "hours_text", "is_free", "phone", "official_url")}
            q = {"select": "id,name", "name": f"eq.{r['name']}"}
            if r.get("city"):
                q["city"] = f"eq.{r['city']}"
            for row in db.get("places", q):
                db.update("places", {"id": row["id"]}, {**fix, "updated_at": now})
                print(f"~ miejsce poprawione: {row['name']} {fix}")
    print(f"Dodane: {added}, już były: {skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
