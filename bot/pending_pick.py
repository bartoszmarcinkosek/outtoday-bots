"""12.12.2026 (Bartosz „Tak” 14:31): co noc czekające (pending) nadchodzące wydarzenia wracają do kontroli.
Pomija źródła i typy, które przy przeglądzie 12.12 odpadały (Meetup/społeczności, online, coaching, wyjazdy za granicę,
oferty). Wynik: /tmp/pending_pick.json {"events": [...]} → desc_from_ig.py → qa_after_add.py → Photo AI check."""
import os, re, json
import run as R
db = R.DB(os.environ["SUPABASE_URL"].strip(), os.environ["SUPABASE_SECRET_KEY"].strip())
today = R.today_uae().isoformat()
rows = db.get("events", {"select": "id,title,source_name", "status": "eq.pending",
                         "or": f"(end_date.gte.{today},and(end_date.is.null,start_date.gte.{today}))", "limit": "3000"})
SKIP_SRC = re.compile(r"meetup|mydubai|salsa vibez|premier online|emirates golf federation", re.I)
SKIP_T = re.compile(r"online|zoom|webinar|coaching|hypnosis|q&a|matchmaking|forever match|members meetup|trip to|expedition|trek\b|"
                    r"kilimanjaro|nepal|jordan|oman|kuwait|muscat|salalah|takeaway|to go\b|\bsale\b|giveaway|\boffer\b|poker", re.I)
ids = [r["id"] for r in rows if not SKIP_SRC.search(r.get("source_name") or "") and not SKIP_T.search(r["title"])]
json.dump({"events": ids}, open("/tmp/pending_pick.json", "w"))
print(f"PP|czekające nadchodzące {len(rows)}, do kontroli {len(ids)}")
