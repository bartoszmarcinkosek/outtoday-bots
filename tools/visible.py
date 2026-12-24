#!/usr/bin/env python3
"""Czy karta jest NAPRAWDĘ widoczna w apce? (Bartosz 18.12.2026: „jest w apce” dopiero po sprawdzeniu trzech rzeczy.)
Użycie: python3 tools/visible.py <id albo początek id> [...]   – bez sekretów (klucz publiczny apki), działa wszędzie.
Sprawdza: 1) zatwierdzona w bazie, 2) przechodzi bramkę kompletności apki (app/src/gate.ts: świeża < 30 h bez pinezki /
z krótkim opisem / bez ceny jest ukryta; wydarzenie na dziś lub jutro nie czeka), 3) jest w paczce snapshot.json na CDN."""
import datetime as dt, json, sys, urllib.request, urllib.parse
U = "https://ibpuispeimyyqiailjfy.supabase.co/rest/v1/"; K = "sb_publishable_2SPY_zl7rAw7K5D1T2TzwQ_mxpzYrCS"
CDN = "https://raw.githubusercontent.com/bartoszmarcinkosek/outtoday-bots/data/snapshot.json"  # 18.12.2026: apka czyta najpierw GitHub raw, potem jsDelivr
def get(url, headers=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=40))
now = dt.datetime.now(dt.timezone.utc)
snap = get(CDN); gen = snap.get("generatedAt", "")
age = (now - dt.datetime.fromisoformat(gen.replace("Z", "+00:00"))).total_seconds() / 60
print(f"paczka na CDN: {gen} ({age:.0f} min temu)")
tomorrow = (now + dt.timedelta(hours=4, days=1)).date().isoformat()
bad = 0
for arg in sys.argv[1:]:
    found = False
    for tb, text, nm in (("events", "description", "title"), ("deals", "details", "title"), ("places", "description", "name")):
        p8 = arg[:8]
        rows = [r for r in get(U + tb + f"?select=*&and=(id.gte.{p8}-0000-0000-0000-000000000000,id.lte.{p8}-ffff-ffff-ffff-ffffffffffff)",
                               {"apikey": K, "Authorization": "Bearer " + K}) if r["id"].startswith(arg)] if len(arg) >= 8 else []
        for r in rows:
            found = True
            fresh = (now - dt.datetime.fromisoformat(r["created_at"])).total_seconds() < 30 * 3600 if r.get("created_at") else False
            why = []
            if r.get("lat") is None and r.get("category") != "daytrips": why.append("brak pinezki")
            if len((r.get(text) or "").strip()) < (30 if tb == "deals" else 60): why.append("krótki opis")
            if tb == "events" and not r.get("is_free") and not (r.get("price_text") or "").strip(): why.append("brak ceny")
            held = fresh and bool(why) and not (tb == "events" and r["start_date"] <= tomorrow)
            in_cdn = any(x["id"] == r["id"] for x in snap.get(tb, []))
            ok = r.get("status") == "approved" and not held and in_cdn
            bad += 0 if ok else 1
            print(f"{'WIDOCZNA' if ok else 'NIEWIDOCZNA'} | {tb} {r['id'][:8]} | {r.get(nm)} | status {r.get('status')} | "
                  f"bramka: {'UKRYTA (' + ', '.join(why) + ')' if held else 'przechodzi'} | na CDN: {'tak' if in_cdn else 'NIE (czeka na odświeżenie)'}")
    if not found:
        bad += 1; print(f"NIEWIDOCZNA | {arg} | nie ma zatwierdzonej karty o tym id (czeka, odrzucona albo złe id)")
sys.exit(1 if bad else 0)
