"""Tylko odczyt: pełne karty dla zgłoszeń 'unsure' z audit/content_issues.txt."""
import json, os, requests
U, K = os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip()
for l in open(os.path.join(os.path.dirname(__file__), "..", "audit", "content_issues.txt"), encoding="utf-8"):
    p = [x.strip() for x in l.split("|")]
    if len(p) >= 7 and p[-1] == "unsure":
        r = requests.get(f"{U}/rest/v1/{p[1]}s", headers={"apikey": K, "Authorization": f"Bearer {K}"}, params={"select": "*", "id": f"eq.{p[2]}"}, timeout=60).json()
        if r:
            c = {k: v for k, v in r[0].items() if v not in (None, "", []) and k in ("id", "title", "name", "venue", "area", "city", "category", "deal_type", "start_date", "end_date", "start_time", "end_time", "days_of_week", "price_text", "is_free", "official_url", "url", "website", "description", "details", "hours_text", "status")}
            print("UN|" + p[1] + "|" + p[4] + "|" + json.dumps(c, ensure_ascii=False)[:900])
