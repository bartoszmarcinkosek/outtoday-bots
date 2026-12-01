"""Tylko odczyt: ile zatwierdzonych kart ma znaczek Verified (verified_at) – wydarzenia przyszłe, oferty, miejsca."""
import datetime, os, requests
U, K = os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip()
H = {"apikey": K, "Authorization": f"Bearer {K}"}
today = datetime.date.today().isoformat()
def rows(t, q):
    out, off = [], 0
    while True:
        r = requests.get(f"{U}/rest/v1/{t}?select=id,verified_at{q}&status=eq.approved&limit=1000&offset={off}", headers=H, timeout=60).json()
        out += r; off += 1000
        if len(r) < 1000: return out
for t, q in [("events", f"&or=(end_date.gte.{today},and(end_date.is.null,start_date.gte.{today}))"), ("deals", ""), ("places", "")]:
    r = rows(t, q)
    print(f"VF|{t}|approved {len(r)}|verified {sum(1 for x in r if x.get('verified_at'))}")
