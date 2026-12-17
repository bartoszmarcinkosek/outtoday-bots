"""Wspólne reguły jakości bez AI (kontrola jakości, część I, 16.12.2026 – „błędy nie mogą się powtarzać”).
Używane przez bramkę nowych kart (qa_after_add.py) i przez nocną kontrolę całej bazy (quality_free.py),
żeby ta sama reguła działała i na nowe, i na stare karty.
  strip_notes(text)  – usuwa z opisu zdania-notatki robocze („The page gives no…”, „Tickets are sold via Platinumlist.”).
  child_price(text)  – True, gdy karta sama podaje cenę dla dzieci albo „kids eat free” → flaga kid_friendly ma być włączona.
  strip_clauses(text) – 17.12: usuwa dopiski-notatki na końcu zdania („…, listed with a new date.”, „…, listed under fitness.”).
  clean_title(t)     – 17.12: usuwa emoji z tytułu.
  fix_venue(v, city) – 17.12: zlepek adresu z Meetup („Dubai Dubai, Dubai United Arab Emirates”) → czytelny tekst.
  17.12 (11:07): NOTE_PAT łapie też „No date / venue / time is given…”, a strip_clauses dopisek „…, listed for 25 January 2027”.
  region_city(...)   – 17.12: Al Dhafra / Liwa / Ghayathi… to emirat Abu Zabi (karta „Al Dhafra Falconer Programme” miała Ras Al Khaimah)."""
import re

NOTE_PAT = (r"\bthe (page|post|caption|listing) (gives|lists|shows|marks|says|states|mentions|does not|doesn['’]t|has no)\b"
            r"|\baccording to the (title|page|listing|post|caption)\b|\blisted under [\w\s]{1,30} on the page\b"
            r"|\blink in (the |our |their |the organi[sz]er['’]?s? )?bio\b"
            r"|\btickets are sold (via|through|on) (platinumlist|virgin|ticketmaster|fever)"
            # 17.12.2026 11:07 (część I): „No date is given on the listing.”, „No venue or time is given.” (bot sprzedawców biletów, bot wydarzeń)
            r"|\bno (date|time|venue|price|location|address|details?|line-?up)s?(,? (or|and|nor) (date|time|venue|price|location|address|details?))* (is|are|was|were) (given|stated|listed|provided|mentioned|shown)\b")
NOTE_SENT = re.compile(r"(?:(?<=[.!?])\s+|^)[^.!?]*(?:" + NOTE_PAT + r")[^.!?]*[.!?]", re.I)


# 17.12.2026 (część I): dopisek-notatka na końcu zdania – „A night run in Dubai…, listed with a new date.”, „…, listed under fitness.”,
# „…, listed as an exclusive ticket.” (bot sprzedawców biletów; 3 karty poprawione ręcznie, wzorzec zdań ich nie łapał).
NOTE_CLAUSE = re.compile(r",?\s+(?:and\s+)?(?:is\s+)?listed (?:with a new date|(?:for|on) (?:\d{1,2}(?:st|nd|rd|th)? [A-Z][a-z]+|[A-Z][a-z]+ \d{1,2}(?:st|nd|rd|th)?)(?:,? \d{4})?|under (?:the\s)?[\w&' -]{2,30}?|as an? exclusive ticket|among [\w\s'’-]{3,60}?)(?=\s*[.,;!?]|$)", re.I)


def strip_clauses(text):
    """Opis bez dopisków-notatek na końcu zdania albo None, gdy nic do usunięcia."""
    if not text or not NOTE_CLAUSE.search(text):
        return None
    return re.sub(r"\s{2,}", " ", NOTE_CLAUSE.sub("", text)).strip()


def strip_notes(text, minlen=60):
    """Zwraca opis bez zdań-notatek i dopisków albo None, gdy nie ma czego usuwać lub po usunięciu zostaje za mało (< minlen)."""
    if not text:
        return None
    c = strip_clauses(text)
    base = c if c is not None else text
    if not re.search(NOTE_PAT, base, re.I):
        return c if c is not None and len(c) >= minlen else None
    n = re.sub(r"\s{2,}", " ", NOTE_SENT.sub("", base)).strip()
    return n if len(n) >= minlen and not re.search(NOTE_PAT, n, re.I) else None


_EMOJI = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0000FE0F\U0000200D\U00002B50\U00002B55\U0001F1E6-\U0001F1FF]+")


def clean_title(title):
    """Tytuł bez emoji albo None, gdy nic do zmiany („Rally Social Ride 🚴 No-Drop Group Cycling” → „Rally Social Ride – No-Drop Group Cycling”)."""
    if not title or not _EMOJI.search(title):
        return None
    t = _EMOJI.sub(" – ", title)
    t = re.sub(r"\s*–\s*(?:–\s*)+", " – ", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" –-")
    return t if len(t) >= 4 and t != title else None


_BAD_VENUE = re.compile(r"^\s*([A-Za-z][A-Za-z ]{2,20}?)\s+\1,\s*\1\s+United Arab Emirates\s*$", re.I)


def fix_venue(venue, city):
    """Meetup bez adresu daje „Dubai Dubai, Dubai United Arab Emirates” – zwraca czytelny tekst albo None."""
    if venue and _BAD_VENUE.match(venue):
        return f"{city or _BAD_VENUE.match(venue).group(1).strip()} – meeting point shared by the organiser"
    return None


_AD_REGION = re.compile(r"\b(al dhafra|liwa|ghayathi|al mirfa|al ruwais|al dhannah|sir bani yas|delma island)\b", re.I)


def region_city(title, venue, area, city):
    """„Abu Dhabi”, gdy tytuł/miejsce/obszar wskazuje region Al Dhafra, a karta ma inny emirat; inaczej None."""
    if city in ("Abu Dhabi", "Al Ain") or not city:
        return None
    return "Abu Dhabi" if _AD_REGION.search(f"{title or ''} | {venue or ''} | {area or ''}") else None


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
