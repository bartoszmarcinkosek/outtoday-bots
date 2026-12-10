"""Słowa dla diag_whatson2 (kopia reguł z diag_whatson.py)."""
import re

WORD = re.compile(r"what'?s[\s-]*on|whatson|events?(?!\s*(space|venue|hall|room|planning|enquir|package))|happenings|calendar|programme|agenda|live[\s-]music|entertainment", re.I)
BAD = re.compile(r"meeting|wedding|corporate|conference|banquet|private|book|enquir|mice|careers|press|blog|news|privacy|terms|login|facebook|instagram|twitter|youtube|linkedin|tiktok|mailto:|tel:|\.pdf", re.I)
