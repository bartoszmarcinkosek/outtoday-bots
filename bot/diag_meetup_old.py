"""Tylko odczyt, bez AI (25.12.2026, kontrola jakości część I): zatwierdzone i czekające NADCHODZĄCE wydarzenia z linkiem Meetup
o numerze wydarzenia – do sprawdzenia, czy stare (minione) wydarzenie nie weszło z dopisanym przyszłym rokiem.
Linie: MO|numer Meetup|id|status|start_date|city|tytuł|źródło"""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = db.get("events", {"select": "id,status,start_date,city,title,official_url,source_name,created_at", "status": "in.(approved,pending)",
                         "start_date": f"gte.{R.today_uae().isoformat()}", "official_url": "ilike.*meetup.com*", "limit": "5000"})
out = []
for r in rows:
    m = re.search(r"/events/(\d{6,})", r.get("official_url") or "")
    if m:
        out.append((int(m.group(1)), r))
for n, r in sorted(out, key=lambda x: x[0]):
    print(f"MO|{n}|{r['id']}|{r['status']}|{r['start_date']}|{r.get('city')}|{(r.get('title') or '')[:60]}|{(r.get('source_name') or '')[:50]}|{(r.get('created_at') or '')[:10]}")
print(f"MO|SUM|{len(out)}")
