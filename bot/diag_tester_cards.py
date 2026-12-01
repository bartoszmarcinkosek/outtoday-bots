"""Tylko odczyt, bez AI (dla testera kart): pełniejsze dane kart.
Linie: EC|id|start|end|godz.|cena|free|kids|url|opis (300 zn.)   DC|id|typ|dni|godz.|cena|ważne do|url|szczegóły (200 zn.)   CR|tabela|id|created"""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
c = lambda v, n=300: re.sub(r"\s+", " ", str(v if v is not None else "")).replace("|", "/")[:n]
for e in db.get("events", {"select": "id,start_date,end_date,start_time,end_time,price_text,is_free,kid_friendly,official_url,description,created_at", "status": "eq.approved", "limit": "5000"}):
    print(f"EC|{e['id']}|{e['start_date']}|{c(e.get('end_date'))}|{c(e.get('start_time'))}-{c(e.get('end_time'))}|{c(e.get('price_text'),80)}|{e.get('is_free')}|{e.get('kid_friendly')}|{c(e.get('official_url'),150)}|{c(e.get('description'))}")
    print(f"CR|events|{e['id']}|{(e.get('created_at') or '')[:10]}")
for d in db.get("deals", {"select": "id,deal_type,days_of_week,start_time,end_time,price_text,valid_until,official_url,details,created_at", "status": "eq.approved", "limit": "5000"}):
    print(f"DC|{d['id']}|{d.get('deal_type')}|{c(d.get('days_of_week'),40)}|{c(d.get('start_time'))}-{c(d.get('end_time'))}|{c(d.get('price_text'),80)}|{c(d.get('valid_until'))}|{c(d.get('official_url'),150)}|{c(d.get('details'),200)}")
    print(f"CR|deals|{d['id']}|{(d.get('created_at') or '')[:10]}")
for r in db.get("places", {"select": "id,created_at", "status": "eq.approved", "limit": "5000"}):
    print(f"CR|places|{r['id']}|{(r.get('created_at') or '')[:10]}")
