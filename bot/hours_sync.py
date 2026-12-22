"""22.12.2026: miejsce ma DWA pola godzin – hours_text (tekst na karcie) i hours (z niego apka liczy „otwarte teraz”). Muszą mówić to samo.
parse(tekst) -> hours (0 = niedziela) albo None, gdy tekst nie jest prostym zapisem godzin. Bez AI."""
import re
D = {"sun": 0, "mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6}
_DAY = r"(?:sun|mon|tue|wed|thu|fri|sat)(?:day|s|sday|nesday|rsday|urday)?"
_HEAD = re.compile(rf"^(daily|{_DAY}(?:\s*[–-]\s*{_DAY})?(?:\s*[,&]\s*{_DAY}(?:\s*[–-]\s*{_DAY})?)*)\s*:?\s+(.+)$", re.I)
_SPAN = re.compile(r"^(\d{1,2}):(\d{2})\s*[–-]\s*(\d{1,2}):(\d{2})$")


def _days(h):
    if h.lower() == "daily":
        return list(range(7))
    out = []
    for part in re.split(r"\s*[,&]\s*", h):
        a = [D[x.strip().lower()[:3]] for x in re.split(r"\s*[–-]\s*", part)]
        i = a[0]
        out.append(i)
        while i != a[-1]:
            i = (i + 1) % 7
            out.append(i)
    return out


def parse(text):
    t = (text or "").strip().rstrip(".")
    if re.fullmatch(r"(open|daily,?)?\s*24 hours( a day)?(, 7 days a week)?", t, re.I):
        return {str(i): [["00:00", "24:00"]] for i in range(7)}
    out = {}
    for seg in re.split(r"\s*;\s*", t):
        m = _HEAD.match(seg)
        if not m:
            return None
        days, rest = _days(m.group(1)), m.group(2).strip()
        if rest.lower() == "closed":
            continue
        spans = []
        for x in re.split(r"\s*(?:,|&|\band\b)\s*", rest):
            s = _SPAN.match(x)
            if not s:
                return None
            e = f"{int(s[3]):02d}:{s[4]}"
            spans.append([f"{int(s[1]):02d}:{s[2]}", "24:00" if e == "00:00" else e])
        for d in days:
            if str(d) in out:
                return None
            out[str(d)] = spans
    return out or None


def norm(h):
    return {str(k): sorted([a, "24:00" if b in ("00:00", "23:59") else b] for a, b in v) for k, v in (h or {}).items() if v}
