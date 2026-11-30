"""Tylko odczyt (30.11.2026): to, co pokazuje e-mail dzienny – oczekujące wydarzenia (DG|ready / DG|gaps) i nieobsłużone zmiany (DC|)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import digest as D
db = D.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
d = D.load(db)
for e in d["pending"]:
    k = "gaps" if e.get("gaps") else "ready"
    print(f"DG|{k}|{e['id']}|{e['start_date']}|{e.get('end_date') or ''}|{e.get('start_time') or ''}|{e['title']}|{e.get('venue') or ''}|{e.get('city') or ''}|{e.get('price_text') or ''}|{e.get('source_name') or ''}|{e.get('official_url') or e.get('url') or ''}|{json.dumps(e.get('gaps'), ensure_ascii=False)}")
for c in d["changes"]:
    t = d["events_by_id"].get(c["row_id"], {})
    print(f"DC|{c['id']}|{c.get('table_name')}|{c['row_id']}|{t.get('title') or ''}|{c.get('field')}|{str(c.get('old_value'))[:80]}|{str(c.get('new_value'))[:120]}|{str(c.get('evidence'))[:160]}")
print(f"DZ|pending {len(d['pending'])}|changes {len(d['changes'])}")
