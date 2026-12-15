"""Bez AI (Bartosz 15.12.2026): zgłoszenia użytkowników z karty w apce („Report a problem” → tabela suggestions, tytuł „Report: …”)
trafiają do audit/content_issues.txt jako linie `open` z polem `user:<powód>` – sprawdza i poprawia je kontrola treści (część A),
a poprawka idzie do rejestru błędów (część I). Bez danych osobowych: tylko id karty, tytuł i powód z listy."""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
since = (dt.datetime.utcnow() - dt.timedelta(hours=72)).strftime("%Y-%m-%dT%H:%M:%S")
rows = db.get("suggestions", {"select": "title,note,created_at", "title": "like.Report:*", "created_at": f"gte.{since}", "limit": "500"})
path = os.path.join(os.path.dirname(__file__), "..", "audit", "content_issues.txt")
have = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
REASONS = {"Wrong date or time", "Wrong price", "Cancelled or sold out", "Wrong place", "Photo does not fit", "Something else"}
add, seen = [], set()
for r in rows:
    m = re.search(r"Problem: (.+?)\. Item: (event|deal|place):([0-9a-f-]{36})", r.get("note") or "")
    if not m or m.group(1) not in REASONS:
        continue
    reason, kind, cid = m.groups()
    tag = f"| {cid} |"
    if (cid, reason) in seen or any(tag in l and f"user:{reason}" in l for l in have.splitlines()):
        continue
    seen.add((cid, reason))
    title = re.sub(r"\s+", " ", (r.get("title") or "")[8:]).replace("|", "/").strip()
    add.append(f"{R.today_uae()} | {kind} | {cid} | {title} | user:{reason} | Zgłoszenie użytkownika z apki – sprawdzić u źródła i poprawić albo zdjąć kartę. | open")
if add:
    with open(path, "a", encoding="utf-8") as f:
        f.write(("" if have.endswith("\n") or not have else "\n") + "\n".join(add) + "\n")
print(f"UR|zgłoszeń z 72 h: {len(rows)}|nowych linii: {len(add)}")
