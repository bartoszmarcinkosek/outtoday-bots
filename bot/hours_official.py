"""22.12.2026 (Bartosz: „wprowadź tę regułę na zawsze”): OFICJALNA STRONA WYGRYWA Z GOOGLE.
Powód: Flamingo Beach miało „Open 24h” z Google Maps, a oficjalna strona karty podaje 6:00–20:00.
verdict(tekst strony, hours z Google) -> (ok, powód, godziny znalezione na stronie). Bez AI."""
import html, re
_T = r"(\d{1,2})(?:[:.]([0-5]\d))?\s*(a\.?\s?m\b\.?|p\.?\s?m\b\.?|noon|midnight)?"
RANGE = re.compile(_T + r"\s*(?:to|until|till|and|-|–|—)\s*" + _T, re.I)
# tylko zakresy w pobliżu słów o otwarciu albo dni tygodnia (nie godziny wydarzeń, lotów, różnicy czasu)
NEAR = re.compile(r"\bopen(s|ing|ed)?\b|\bhours\b|\btimings?\b|\bdaily\b|\b(mon|tues|wednes|thurs|fri|satur|sun)days?\b|every day", re.I)
ALWAYS = re.compile(r"(open|daily|hours|timings?)[^.]{0,40}(24\s?(hours|hrs|/\s?7)|around the clock)|24\s?(hours|hrs) a day, 7 days", re.I)
FROM = re.compile(r"\b(open(s|ing)?|from|starts?)\s+(from\s+|at\s+)?\d{1,2}([:.]\d\d)?\s*(a\.?m|p\.?m)\b[^.]{0,15}(daily|every day)?", re.I)
WEBSITE = re.compile(r"website is (normally )?available 24 hours", re.I)


def _m(h, mi, ap):
    h, ap = int(h), (ap or "").lower().replace(".", "").replace(" ", "")
    if ap == "midnight":
        return 0
    if h > 24 or (ap in ("am", "pm") and not 1 <= h <= 12):
        return None
    if ap == "pm" and h != 12 or ap == "noon" and h != 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    return (h % 24) * 60 + int(mi or 0)


# godziny infolinii / recepcji telefonicznej to nie godziny miejsca (BOUNCE: „Call Center Working Hours 11 AM – 9 PM”)
CALL = re.compile(r"call cent(er|re)[^.]{0,60}|\+?971[\d\s,+]{7,40}\([^)]{0,30}\)", re.I)


def ranges(text):
    t = CALL.sub(" ", re.sub(r"\s+", " ", html.unescape(text or "")))
    out = []
    for m in RANGE.finditer(t):
        a, b = m.group(3), m.group(6)
        if not (a or b) and not (m.group(2) and m.group(5)):
            continue                                   # „2 to 4” bez am/pm i bez minut to nie godziny
        if not NEAR.search(t[max(0, m.start() - 80):m.end() + 30]):
            continue
        x, y = _m(m.group(1), m.group(2), a or b), _m(m.group(4), m.group(5), b)
        if x is not None and y is not None and (x, y) not in out:
            out.append((x, y))
    return out


def fmt(rs):
    return ", ".join(f"{a//60:02d}:{a%60:02d}–{b//60:02d}:{b%60:02d}" for a, b in rs[:6])


def verdict(text, hours):
    if len((text or "").strip()) < 300:
        return False, "strona nieczytelna", ""
    spans = {tuple((int(v[:2]) % 24) * 60 + int(v[3:5]) for v in s) for d in (hours or {}).values() for s in d}
    all_day = spans == {(0, 0)}
    rs = ranges(text)
    if all_day and ALWAYS.search(WEBSITE.sub(" ", text)):
        return True, "strona też podaje 24h", ""
    fr = FROM.search(re.sub(r"\s+", " ", text)) if all_day and not rs else None
    if fr:
        return False, "strona podaje godzinę otwarcia", fr.group(0).strip()[:60]
    if not rs:
        return True, "strona nie podaje godzin", ""
    if all_day or not spans & set(rs):
        return False, "inne godziny na oficjalnej stronie", fmt(rs)
    return True, "zgodne ze stroną", fmt(rs)
