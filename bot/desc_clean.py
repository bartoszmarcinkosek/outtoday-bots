"""Czyszczenie opisu karty (9.12.2026): bez cen, biletów, godzin i dat – te są w polach karty i mogą się zmienić.
Zostają całe zdania z faktami, najwyżej 300 znaków. Bez AI. Używa bot/fill_desc.py."""
import re
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?"
DAY = r"(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day"
T = r"\d{1,2}(?:[:.]\d{2})?\s?(?:am|pm)|\d{1,2}:\d{2}"
DATE = rf"(?:{DAY},?\s+)?\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}(?:,?\s+\(?20\d\d\)?)?|(?:{DAY},?\s+)?{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\(?20\d\d\)?)?"
STRIP = [
    re.compile(rf",?\s+with (?:the\s+)?(?:doors|gates|match|show|event|kick-?off|first ball)[^.;]*?(?:{T})(?:\s+and\s+[^.;,]*?(?:{T}))?", re.I),
    re.compile(rf",?\s+(?:(?:held|taking place|scheduled|running|happening)\s+)?(?:on|for|from)\s+(?:{DATE})(?:\s+(?:to|–|-|until)\s+(?:{DATE}))?", re.I),
    re.compile(rf",?\s+(?:held|taking place|scheduled|happening)\s+(?:{DATE})", re.I),
    re.compile(rf",?\s+(?:running|held|served|open)\s+(?:{T})\s*(?:to|–|-|until)\s*(?:{T})", re.I),
    re.compile(rf",\s+(?:{DATE})(?=[,.;])", re.I),
    re.compile(rf",?\s+(?:(?:running|held|served|open)\s+)?(?:from|at|between)\s+(?:{T})(?:\s*(?:to|–|-|until|and)\s*(?:{T}))?", re.I),
    re.compile(rf",\s+(?:{T})\s*(?:to|–|-)\s*(?:{T})(?=[,.;])", re.I),
    re.compile(r"\s+\(?20(?:26|27)\)?(?=[\s,.;])"),
]
BAD = re.compile(rf"\bAED\b|\bDhs?\b|\bdirhams?\b|\bUSD\b|\$\s?\d|\btickets?\b|\bpric(?:e|ed|es|ing)\b|\bnon-refundable\b|\bfree entry\b|\bentry (?:is )?free\b"
                 rf"|\b(?:{T})\b|\b\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}\b|\b{MONTH}\s+\d{{1,2}}\b|\b20(?:26|27)\b"
                 r"|\blisted\b|\blisting\b|\bwebsite\b|\bvendors?\b|\bset-up\b|\bstalls?\b|\bregistration is\b|\bwhatsapp\b|\bbook(?:ing)? (?:via|through|online)\b", re.I)


LOGISTICS = re.compile(r"^(?:the\s+)?(?:gates?|doors?|match|kick-?off|pricing|tickets?|entry|admission|registration|booking)\b", re.I)


def clean_desc(text: str, limit: int = 300) -> str:
    """Opis bez cen, biletów, godzin i dat (są w polach karty i mogą się zmienić); całe zdania, najwyżej `limit` znaków."""
    out = ""
    for s in [x.strip() for x in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if x.strip()]:
        for p in STRIP:
            s = p.sub("", s)
        s = re.sub(r"\s+([,.;])", r"\1", re.sub(r"\s{2,}", " ", s)).strip()
        if s and s[-1] not in ".!?":
            s += "."
        if BAD.search(s) or len(s) < 25 or LOGISTICS.match(s):
            continue
        if len(out) + len(s) + 1 > limit:
            break
        out = (out + " " + s).strip()
    return out
