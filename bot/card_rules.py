"""Wspólne reguły jakości bez AI (kontrola jakości, część I, 16.12.2026 – „błędy nie mogą się powtarzać”).
Używane przez bramkę nowych kart (qa_after_add.py) i przez nocną kontrolę całej bazy (quality_free.py),
żeby ta sama reguła działała i na nowe, i na stare karty.
  strip_notes(text)  – usuwa z opisu zdania-notatki robocze („The page gives no…”, „Tickets are sold via Platinumlist.”).
  child_price(text)  – True, gdy karta sama podaje cenę dla dzieci albo „kids eat free” → flaga kid_friendly ma być włączona."""
import re

NOTE_PAT = (r"\bthe (page|post|caption|listing) (gives|lists|shows|marks|says|states|mentions|does not|doesn['’]t|has no)\b"
            r"|\baccording to the (title|page|listing|post|caption)\b|\blisted under [\w\s]{1,30} on the page\b"
            r"|\blink in (the |our |their |the organi[sz]er['’]?s? )?bio\b"
            r"|\btickets are sold (via|through|on) (platinumlist|virgin|ticketmaster|fever)")
NOTE_SENT = re.compile(r"(?:(?<=[.!?])\s+|^)[^.!?]*(?:" + NOTE_PAT + r")[^.!?]*[.!?]", re.I)


def strip_notes(text, minlen=60):
    """Zwraca opis bez zdań-notatek albo None, gdy nie ma czego usuwać lub po usunięciu zostaje za mało (< minlen)."""
    if not text or not re.search(NOTE_PAT, text, re.I):
        return None
    n = re.sub(r"\s{2,}", " ", NOTE_SENT.sub("", text)).strip()
    return n if len(n) >= minlen and not re.search(NOTE_PAT, n, re.I) else None


_KID = r"(?:kids?|child(?:ren)?|juniors?)"
_AED = r"(?:AED|Dhs?)\.?\s?\d"
CHILD_PRICE = re.compile(
    r"\b" + _KID + r"\b[^.;|\n]{0,30}?\b" + _AED                                   # „children 6–12 from AED 125”
    + r"|\b" + _AED + r"[\d,.]*\s?(?:per|for|/)\s?(?:a\s)?" + _KID + r"\b"            # „AED 65 per child”
    + r"|\b" + _KID + r"\b[^.;|\n]{0,25}\b(?:eat|dine|go|enter)\s+(?:for\s+)?free\b",  # „kids 6 and under eat free”
    re.I)
NO_KIDS = re.compile(r"adults?[- ]only|\bno (?:kids|children)\b|(?:kids|children)[^.;|\n]{0,20}\bnot (?:allowed|permitted|admitted)", re.I)


def child_price(text):
    return bool(text) and bool(CHILD_PRICE.search(text)) and not NO_KIDS.search(text)
