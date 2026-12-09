"""Tylko odczyt, bez AI (Bartosz 8.12: dociągnąć sprawdzenie ofert przed premierą).
Dla zatwierdzonych ofert bez znaczka Verified otwiera oficjalną stronę i sprawdza, czy strona zawiera:
nazwę oferty (co najmniej połowę jej słów) i każdą kwotę z price_text. Dni tygodnia sprawdza, gdy są.
Linie: DC|OK|id|tytuł  – zgodne (można dać verified_deal_ids)
       DC|MISS|id|tytuł|powód|url – do ręcznego sprawdzenia (nocna kontrola)."""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import run as R
LIMIT = int(os.environ.get("LIMIT") or 200)
DAYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
rows = db.get("deals", {"select": "id,title,venue,price_text,days_of_week,official_url,url,verified_at",
                        "status": "eq.approved", "verified_at": "is.null", "limit": "2000"})
rows = [r for r in rows if (r.get("official_url") or r.get("url"))][:LIMIT]
print(f"DC|START|{len(rows)}")
ok_n = miss_n = 0
MISSES = []
with R.Browser() as br:
    for r in rows:
        u = r.get("official_url") or r.get("url")
        why = None
        if "instagram.com" in u:
            why = "instagram (logowanie)"
        elif not R.robots_allows(u)[0]:
            why = "robots.txt"
        else:
            try:
                p = br.fetch(u)
                if (p.get("status") or 0) >= 400:
                    why = f"HTTP {p.get('status')}"
            except Exception as e:
                why = f"błąd {type(e).__name__}"
        if why:
            miss_n += 1; print(f"DC|MISS|{r['id']}|{r['title'][:60]}|{why}|{u}"); MISSES.append((r, why, u)); continue
        pn = R.norm(p.get("full_text") or p.get("text") or "")
        toks = [t for t in R._tokens(r["title"]) if len(t) > 3]
        hit = sum(t in pn for t in toks)
        if toks and hit < max(1, (len(toks) + 1) // 2):
            miss_n += 1; print(f"DC|MISS|{r['id']}|{r['title'][:60]}|nazwa nie na stronie ({hit}/{len(toks)})|{u}"); MISSES.append((r, f"nazwa nie na stronie ({hit}/{len(toks)})", u)); continue
        nums = re.findall(r"\d[\d,]*(?:\.\d+)?", (r.get("price_text") or ""))
        nums = [n.replace(",", "") for n in nums if len(n.replace(",", "")) >= 2]
        flat = pn.replace(",", "")
        lost = [n for n in nums if not re.search(rf"(?<!\d){re.escape(n)}(?!\d)", flat)]
        if lost:
            miss_n += 1; print(f"DC|MISS|{r['id']}|{r['title'][:60]}|kwota {','.join(lost)} nie na stronie|{u}"); MISSES.append((r, f"kwota {','.join(lost)} nie na stronie", u)); continue
        dw = r.get("days_of_week") or []
        if dw and len(dw) < 7 and not any(DAYS[d] in pn or DAYS[d][:3] in pn.split() for d in dw if 0 <= d < 7):
            miss_n += 1; print(f"DC|MISS|{r['id']}|{r['title'][:60]}|dni nie na stronie|{u}"); MISSES.append((r, f"dni nie na stronie", u)); continue
        ok_n += 1; print(f"DC|OK|{r['id']}|{r['title'][:60]}")
        time.sleep(1)
print(f"DC|SUMMARY|ok {ok_n}|miss {miss_n}")
# 9.12.2026 (Bartosz: „na zawsze”): WRITE=1 – różnice ze stroną (bez blokad robotów i Instagrama) idą do audit/content_issues.txt
# dla nocnej kontroli treści; każda oferta raz (jeśli już jest otwarte zgłoszenie diag_deal_check – pomijamy).
if os.environ.get("WRITE") == "1":
    path = os.path.join(os.path.dirname(__file__), "..", "audit", "content_issues.txt")
    have = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    today = R.today_uae().isoformat()
    new = []
    for r, why, u in MISSES:
        if re.match(r"HTTP 403|instagram|robots|błąd", why) or f"| {r['id']} |" in have and "diag_deal_check" in have.split(f"| {r['id']} |", 1)[1].split("\n", 1)[0]:
            continue
        field = "price_text" if why.startswith("kwota") else "days_of_week" if why.startswith("dni") else "official_url" if why.startswith("HTTP") else "title"
        new.append(f"{today} | deal | {r['id']} | {r['title'][:80]} | src:{field} | {why} – sprawdzić u lokalu (diag_deal_check, {u}) | open")
    if new:
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n".join(new) + "\n")
    print(f"DC|WRITE|nowe zgłoszenia {len(new)}")
