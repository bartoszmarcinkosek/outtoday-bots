"""Tylko odczyt: karty (wydarzenia, oferty) wg fragmentu source_name z audit/find_source.txt (jeden w linii) – do części I kontroli jakości
(ocena, czy źródło daje głównie śmieci). Linie BS|fragment|tabela|id|status|miasto|data|data końca|tytuł|miejsce|link|utworzono."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
frags = [l.strip() for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "find_source.txt"), encoding="utf-8") if l.strip() and not l.startswith("#")]
for f in frags[:10]:
    for t, cols in (("events", "id,status,city,start_date,end_date,title,venue,official_url,created_at"), ("deals", "id,status,city,valid_until,title,venue,official_url,created_at")):
        rows = db.get(t, {"select": cols, "source_name": f"ilike.*{f}*", "order": "created_at.desc", "limit": "60"})
        for r in rows:
            print("BS|" + "|".join([f, t] + [str(r.get(c) or "").replace("|", "/")[:90] for c in cols.split(",")]))
