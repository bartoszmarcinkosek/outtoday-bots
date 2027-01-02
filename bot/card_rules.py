"""Wspólne reguły jakości bez AI (kontrola jakości, część I, 16.12.2026 – „błędy nie mogą się powtarzać”).
Używane przez bramkę nowych kart (qa_after_add.py) i przez nocną kontrolę całej bazy (quality_free.py),
żeby ta sama reguła działała i na nowe, i na stare karty.
  strip_notes(text)  – usuwa z opisu zdania-notatki robocze („The page gives no…”, „Tickets are sold via Platinumlist.”).
  child_price(text)  – True, gdy karta sama podaje cenę dla dzieci albo „kids eat free” → flaga kid_friendly ma być włączona.
  strip_clauses(text) – 17.12: usuwa dopiski-notatki na końcu zdania („…, listed with a new date.”, „…, listed under fitness.”).
  clean_title(t)     – 17.12: usuwa emoji z tytułu.
  fix_venue(v, city) – 17.12: zlepek adresu z Meetup („Dubai Dubai, Dubai United Arab Emirates”) → czytelny tekst.
  26.12: bad_venue_city (emirat z tego zlepku), not_english (opis cyrylicą/po arabsku), skel (ta sama nazwa w innej transliteracji),
  dup_venue także dla powtórzenia w dalszym członie.
  17.12 (11:07): NOTE_PAT łapie też „No date / venue / time is given…”, a strip_clauses dopisek „…, listed for 25 January 2027”.
  19.12 (11:07): strip_clauses – dopisek „listed for 02.05.2027” (data cyframi) i urwane „…, and the race starts.” (źródło: Premier Online).
  20.12: NOTE_PAT (presents / also mentions / invites, „Booking is done online”, „details are on the event page”, „an Instagram post”),
         NOTE_CLAUSE „listed by <Nazwa>”, CHILD_CONTENT (treść dla dzieci → kid_friendly), STAY_PACK (pakiet pobytu).
  20.12 (11:07): NOTE_PAT „Tickets are listed from…”, NOTE_CLAUSE „…, listed as new on the page” (źródło: Platinumlist Dubai).
  18.12: NOTE_PAT + notatki o Meetup / ocenach / „listed by”; DANGLING – urwana końcówka zdania („ringing in.”); not_outing(title).
  18.12 (11:07): race_part(title) – pojedyncza gonitwa; dup_date_pairs – ten sam link i tytuł, inna data.
  28.12 (11:07): trials_day(title, desc) – dzień samych prób koni zapisany jako „Race Meeting”.
  region_city(...)   – 17.12: Al Dhafra / Liwa / Ghayathi… to emirat Abu Zabi (karta „Al Dhafra Falconer Programme” miała Ras Al Khaimah)."""
import re

NOTE_PAT = (r"\bthe (page|post|caption|listing) (also |only |just |simply )?(gives|lists|shows|marks|says|states|mentions|presents|invites|does not|doesn['’]t|has no)\b"
            # 20.12.2026 03:07 (część I): notatki, których wzorzec nie znał (9 kart z Instagrama i stron): „The page presents it as…”,
            # „The page also mentions…”, „The caption also lists…”, „The post invites followers…”, „Booking is done online.”,
            # „(Further) details are on the event page.”, „…with an Instagram post sharing what attendees need to know…”
            # 2.01.2027 11:07 (część I): „…listed in the Dubai Calendar for early January. Further details are not given on this page.” (Visit Dubai)
            r"|\b(further |more |other |additional )?details are not (given|provided|shown|stated|available)\b|\blisted in the [\w\s]{1,30}calendar\b"
            r"|\bbooking is done online\b|\b(further |more |full )?details are on the (event |ticket |booking )?page\b"
            r"|\b(an|the|this) instagram (post|reel|caption)\b"
            r"|\baccording to the (title|page|listing|post|caption)\b|\blisted under [\w\s]{1,30} on the page\b"
            r"|\blink in (the |our |their |the organi[sz]er['’]?s? )?bio\b"
            r"|\btickets are sold (via|through|on) (platinumlist|virgin|ticketmaster|fever)"
            # 17.12.2026 11:07 (część I): „No date is given on the listing.”, „No venue or time is given.” (bot sprzedawców biletów, bot wydarzeń)
            r"|\bno (date|time|venue|price|location|address|details?|line-?up)s?(,? (or|and|nor) (date|time|venue|price|location|address|details?))* (is|are|was|were) (given|stated|listed|provided|mentioned|shown)\b"
            # 18.12.2026 03:07 (część I): notatki, które wróciły trzeci dzień z rzędu na starych kartach – „It is listed on the Meetup Sharjah
            # sports and hobbies page.”, „Listed with a rating of 4.6 from 43 reviews.”, „Listed by Winner dinner.”, „Date and price not shown
            # in the listing.”, „The page promises…”, „…, listed as a new event on the page.”, „The post is a promotional teaser…”
            r"|\blisted (on|under [\w\s]{1,30} on) the meetup\b|\blisted with a rating\b|\brating of \d(\.\d)? from \d+ reviews\b|\blisted by \w"
            r"|\bnot (shown|given|stated|listed|mentioned) (in|on) the (listing|page|post|caption)\b"
            r"|\bthe (page|post|caption|listing) (promises|is a (promotional )?teaser)\b|\blisted as a new event\b"
            # 19.12.2026 03:07 (część I): karty z postu-zestawienia konta-przewodnika (@abu_dhabi_uncovered: „…, listed for Dec 18–20 in the
            # weekend roundup.”, „…, as listed in a weekend roundup from the Abu Dhabi Uncovered account.”) – 4 karty, 2 duplikaty ze złym zakresem dat
            r"|\b(listed|featured|mentioned|included)( for [^.]{1,25})? in (the|a|this) [^.]{0,30}round-?up\b"
            r"|\b(round-?up|post|reel) from the [^.]{1,40} account\b"
            # 20.12.2026 11:07 (część I): „Tickets are listed from 55 AED.” (bot sprzedawców biletów, karta Drop Day) – cena jest w polu karty
            r"|\b(tickets?|prices?|entry) (is|are) listed (from|at|for|as)\b"
            # 21.12.2026 03:07 (część I): „Tickets are sold on the venue's website.” (Cinema Akil, Instagram), „…, announced in a 'save the date'
            # post. No further details such as time, format or tickets are given on the page.” (TAPASAKE) oraz zdanie o zniżce „early bird”
            # z terminem, który minął (Toshi: „booking before 20 December gets a 25% early bird discount”) – ceny i terminy sprzedaży nie należą do opisu
            r"|\btickets? (is|are) (sold|available|on sale) (on|at|via|through) (the|its|their) (venue|organi[sz]er|cinema|theatre|theater|club|restaurant|hotel)?['’]?s? ?(own |official )?(web)?site\b"
            r"|\bannounced in an? ['‘’\"“]?save the date['’\"”]? (post|reel|story)\b"
            r"|\bno (further|other|more) (details|information)\b[^.]*\b(given|stated|provided|shared|available)\b"
            r"|\bearly[- ]bird (discount|offer|price|pricing|rate|tickets?|deal|savings?)\b"
            # 21.12.2026 11:07 (część I): notatki w kartach z pliku manual (zadanie „małe emiraty”, 3 z 4 kart): „Daily times have not been
            # published.”, „The venue and spectator details have not been published on the federation's page.”, „Times and prices are on the
            # hotel's offer page; booking is needed.” – brak danych to nie opis, a godziny i ceny są w polach karty
            r"|\b(has|have) (not|yet to) (yet )?be(en)? (published|announced|released|confirmed|shared|disclosed)\b"
            r"|\b(times?|timings?|prices?|pricing|details|menus?|schedules?)( and (times?|timings?|prices?|pricing|details|menus?|schedules?))? (is|are) on the [^.;]{0,40}\b(page|website|site)\b"
            # 22.12.2026 03:07 (część I): notatki, które wróciły 7. dzień (10 kart: Premier Online, Platinumlist, strony organizatorów,
            # Instagram): „The hotel has not published a start time.”, „Registration is open for the 2027 edition.”, „Registration for
            # presale access is open.”, „A triathlon in Ras Al Khaimah listed for 2027 on Premier Online.”, „Tickets are sold via a Find
            # Tickets link.”, „Priced at 850 AED.” – zapisy, sprzedawca i cena nie są opisem wydarzenia (cena jest w polu karty)
            r"|\b(has|have) (not|yet to) (yet )?(publish|announce|release|confirm|share|disclose)(ed|d)?\b"
            # 23.12.2026 11:07 (część I): urwane zdanie po czyszczeniu ceny – „…part of the DIMC race calendar. It on the page.” (DIMC,
            # wyścig dhow 2.01; z „It is listed as free on the page.” zostało samo „It on the page.”) – wypada całe zdanie, także pełna wersja
            r"|\b(it|this) on the (page|listing|site|website)\b|\blisted as [\w -]{1,25} on the (page|listing|site|website)\b"
            r"|\bregistrations?( for [^.;,]{1,40})? (is|are) (now |currently |already )?open\b"
            r"|\blisted (for [^.;,]{1,30} )?on (premier ?online|platinumlist|meetup|eventbrite|fever|q-?tickets|hopasports)\b"
            r"|\btickets? (is|are) sold (via|through) (a|an|the) [^.;]{0,40}\b(link|button|page)\b"
            r"|^\s*priced (at|from) (aed ?)?\d[\d,.]*( ?aed)?\.?\s*$|(?<=[.!?] )priced (at|from) (aed ?)?\d[\d,.]*( ?aed)?(?=\.)"
            # 23.12.2026 03:07 (część I): notatki 8. dzień (9 kart: Instagram, Platinumlist Dubai, Visit Sharjah): „The post only gives
            # opening hours.”, „Guests can book by DM or by calling 04 275 9989.”, „A separate 3 PM to 11 PM option with a buffet is listed
            # for the same day.”, „Guests can get 20% off when booking before December 20, 2026.” (po terminie), „Check conditions and book
            # via the official website.”, „Tickets start at AED 99.”, „A Pilates class offered on Platinumlist Dubai over a run of dates…”
            r"|\b(guests|visitors|diners|you) can (book|reserve)( a table| tickets| a spot)? (by|via|through) (dm|direct message|whatsapp|phone|calling|email|the link)\b"
            r"|\b(is|are) listed for the same (day|date|night|evening)\b"
            r"|\b\d{1,2} ?% off (when|if|for) (you )?book(ing|ings|ed)?( made)? (before|by|until)\b"
            r"|\bbook (via|through|on) the official (web)?site\b"
            r"|\btickets? (start|begin)s? (at|from) (aed ?)?\d"
            r"|\b(offered|available|sold|listed) on platinumlist\b"
            # 28.12.2026 03:07 (część I): notatki, których wzorzec nie znał (6 kart: Meetup, strona klubu Al Ain, Instagram) – „The listing
            # describes it as free.”, „The listing asks people to check the description…”, „It is the next home fixture on the club's
            # fixtures page.”, „Tickets are booked through the link in the festival's bio.”, „Tables are reserved by phone.”
            r"|\bthe (page|post|caption|listing) (describes it as|asks (people|guests|attendees|members|you|everyone))\b"
            r"|\bon the club['’]s fixtures page\b"
            r"|\b(tickets?|tables?|seats|places|spots|bookings?) (are|is|can be) (booked|reserved|sold|made|taken) (through|via|by|on|over) (the |a )?(link in [^.!?]{0,40}\bbio|phone|whatsapp|dm|direct message)\b"
            # 29.12.2026 03:07 (część I): notatki, które przeszły (5 kart): „Reservations are made through the link in the restaurant's
            # bio.”, „Reservations are required by phone (or email).”, „Tables must be reserved.”, „Booking a spot is required.”,
            # „…performs at Coca-Cola Arena on the date listed on the arena's upcoming events page.”
            r"|\breservations? (are|is) (made|required|taken|accepted|essential)( (through|via|by|on|over) [^.!?]{0,60})?(?=\s*[.!?])"
            r"|\btables? must be (reserved|booked)\b|\bbooking (a spot|a table|a seat|ahead) is required\b"
            r"|\bon the date listed on\b"
            # 30.12.2026 03:07 (część I): notatki, które przeszły (6 kart): „The post only announces the date for now.”, „Tickets are sold
            # through Platinum List.”, „Book with the resort: +971…” / „Book with the hotel and ask about the time and price.”
            r"|\bthe (post|page|caption|listing) (only|just|simply) announces\b"
            r"|\btickets (are|can be) (sold|bought|booked) (through|via) [^.!?]{0,60}(?=\s*[.!?])"
            r"|\bbook with the (hotel|resort|venue|restaurant|club|organi[sz]er)\b"
            # 31.12.2026 03:07 (część I): 4 nowe wzorce z kart Instagrama i strony klubu – „Guests are asked to book a table through
            # the link in the Instagram bio.” (Nammos), „Guests can check the full menu on the post.” (The Bay), „Bookings are made by
            # call or WhatsApp, and it is offered at several malls.” (Kidz Factory), „Kick-off is listed at 4:55 pm.” (Al Ain FC).
            r"|\bguests (are asked|are invited|are encouraged|can|may|should) (to )?(book|reserve|check|see|find)\b[^.!?]{0,60}\b(bio|post|caption|reel|whatsapp|dm)\b"
            r"|\bbookings? (are|is) (made|taken|done) (by|via|through|over) (call|phone|whatsapp|dm|email)"
            r"|\b(kick-?off|start|doors?|the time|the date) (is|are) listed (at|as|for)\b")
NOTE_SENT = re.compile(r"(?:(?<=[.!?])\s+|^)[^.!?]*(?:" + NOTE_PAT + r")[^.!?]*[.!?]", re.I)


# 20.12.2026 03:07 (część I): „…, listed by BADMINTON ACTIVE-DUBAI.” i „A comedy show listed by Mad Cat Comedy at The Clavichord” – nocna bramka
# cofała przez to dopisek do pending 7 dobrych, nadchodzących kart (badminton ×5, Mad Cat ×2). Dopisek „listed by <Nazwa>” wypada, zdanie zostaje.
# 17.12.2026 (część I): dopisek-notatka na końcu zdania – „A night run in Dubai…, listed with a new date.”, „…, listed under fitness.”,
# „…, listed as an exclusive ticket.” (bot sprzedawców biletów; 3 karty poprawione ręcznie, wzorzec zdań ich nie łapał).
NOTE_CLAUSE = re.compile(r",?\s+(?:and\s+)?(?:is\s+)?listed (?:with a new date|with a run from [^.,;]{3,50}?|(?:for|on) (?:\d{1,2}[./]\d{1,2}[./]\d{4}|\d{1,2}(?:st|nd|rd|th)?(?: ?(?:to|and|[-–]) ?\d{1,2}(?:st|nd|rd|th)?)? [A-Z][a-z]+|[A-Z][a-z]+ \d{1,2}(?:st|nd|rd|th)?)(?:,? \d{4})?|under (?:the\s)?[\w&' -]{2,30}?|as an? exclusive ticket|as (?:a )?new(?: event)?(?: on the (?:page|listing|site|website))?|among [\w\s'’-]{3,60}?|by (?-i:[A-Z][\w&'’-]*(?:[ -]+(?-i:[A-Z][\w&'’-]*)){0,5}))(?=\s*[.,;!?]|\s+(?:at|in|on)\s|$)", re.I)


# 18.12.2026 03:07 (część I): zdanie urwane po wycięciu roku albo godziny z opisu – „…ringing in.” (było „ringing in 2027”),
# „…a midnight countdown to.”, „…in Dubai, starting.” (5 kart: Lava Beach Club, Cinque Trattoria, Yas dhow cruise, Kunal Kamra).
# Urwana końcówka wypada, zdanie zostaje: „…, ringing in.” → „.”, „countdown to.” → „countdown.”
# 21.12.2026 03:07 (część I): dopisek o zniżce z terminem rezerwacji w środku zdania – „Packages start at AED 1,800 per person, with 10% off
# for bookings made by 10 December.” (Turtle Bay, wisiało 11 dni po terminie), „…; kids' discounts are available and booking before
# 20 December gets a 25% early bird discount.” (Toshi). Wypada sam dopisek (od przecinka / średnika do końca zdania), zdanie zostaje.
# 22.12.2026 03:07 (część I): dopisek o cenie albo zapisach na końcu zdania – „…at Mleiha in Sharjah, priced from 850 AED.”,
# „…for 2026-2027, priced at 300 AED.”, „…returns on Saturday 18 December 2027, with registrations now open.”, „…at Yas Links in
# Abu Dhabi, with registration of interest open for the 2027 edition.” – wypada sam dopisek, zdanie zostaje.
# 30.12.2026 03:07 (część I): dopiski „…, with more details to follow”, „…, and can book spots by direct message”, „…, and booking is
# done via WhatsApp or phone”, „…, pitched as a get-together with friends” (Reel Palestine, Flipped Popup, Wadi Wurayah, Little Christmas).
PROMO_CLAUSE = re.compile(r"[,;]\s*[^,;.!?]*\b(?:guests are advised to book\b|with more details to (?:follow|come)\b|pitched as (?:a|an|the)\b|(?:can|may) book (?:spots?|tables?|seats?|places?|tickets?)?\s*(?:by|via|through|over)\b|booking is (?:done|made|taken) (?:via|by|through|over)\b|(?:with )?tickets (?:are )?(?:booked|sold) (?:through|via) (?:the )?[\w'’ -]{2,40}?(?=\s*[.!?])|described as (?:a|an|the)\b|priced (?:at|from) (?:AED ?)?\d[\d,.]*(?: ?AED)?(?=\s*[.!?])|(?:with )?tickets (?:from|at) (?:AED ?)?\d[\d,.]*(?: ?AED)?(?=\s*[.!?])|with registrations?(?: of interest)?(?: now| currently| already)? open\b|early[- ]bird (?:discount|offer|price|pricing|rate|tickets?|deal|savings?)|book(?:ings?|ing)? (?:made |placed )?(?:before|by) (?:the )?\d{1,2}(?:st|nd|rd|th)?\b)[^.!?]*(?=[.!?](?:\s|$))", re.I)
DANGLING = re.compile(r"(?:,?\s+(?:and\s+)?(?:ringing in|starting(?: at| from| on)?|beginning(?: at| on)?|kicking off(?: at)?)|,?\s+and\s+the (?:race|event|show|run|ride|walk|hike|session|concert|party) (?:starts|begins|kicks off)(?: at| on| from)?|(?<=\bcountdown)\s+to|,?\s+as (?:guests|you|they|we) (?:dance|head|count down|step|move) into)(?=\.(?:\s|$))", re.I)  # 31.12.2026: „…as guests dance into.” (urwane „into 2027”)


# 18.12.2026 (przegląd paczki danych przed premierą): 34 opisy miały zdania o stronie źródłowej, których NOTE_PAT nie znał.
# 28.12.2026 03:07 (część I): PROMO_CLAUSE wycina też „…, and guests are advised to book early by phone”, „…, with tickets booked
# through the beach club / sold through the events page” i „…, described as a thrilling start to 2027”.
# NOTE_FLAG tylko zgłasza (QF|NOTE) – zdanie często niesie fakt (godzinę, datę sprzedaży), więc poprawia się je ręcznie, nie wycina.
NOTE_FLAG = re.compile(r"\bthe (page|post|caption|listing|homepage) (invites|frames|notes|announces|bills|describes|promises)\b|\bper the (page|post|listing)\b"
                       r"|\b(is|are) listed (as|on|by|under|with)\b|\blisted (on|by) [\w' .-]{2,40}?(calendar|line-?up|bill|page|website)\b"
                       r"|\bon the (page|homepage|listing)\b|\bcomment on the post\b|\bschedule not stated\b"
                       # 18.12.2026 (11:07): opis, który tylko powtarza rodzaj, datę i miejsce („A workshop listed for 23 December 2026 at Al Shuwaiheen Studios.”)
                       r"|^(an?|the) [\w' -]{3,40}? (listed |held |scheduled |taking place )?(for|on) (\w+day,? )?\d{1,2}(st|nd|rd|th)? "
                       r"(january|february|march|april|may|june|july|august|september|october|november|december)( \d{4})?,? (at|in) (?:(?! with | featuring )[^.,]){3,45}\.\s*$"
                       r"|^(an?|the) [\w' -]{3,40}? (at|in) [^.,]{3,45} on (\w+day,? )?\d{1,2}(st|nd|rd|th)? "
                       r"(january|february|march|april|may|june|july|august|september|october|november|december)( \d{4})?\.\s*$", re.I)


def norm_price(p):
    """„225.00 AED” → „AED 225”, „AED 100.00” → „AED 100”. Tylko zapis – kwoty i waluty się nie zmieniają (walut nie przeliczamy). None = bez zmian."""
    if not p or not re.search(r"\d\.00(?!\d)|\b\d[\d,]* AED\b", p):
        return None
    q = re.sub(r"(\d)\.00(?!\d)", r"\1", p)
    # zamiana „80 AED” → „AED 80” tylko gdy cena nie ma już zapisu „AED 80” (inaczej „kids 6–12 AED 175” psuło się na „6–AED 12 175”)
    # i nie jest zakresem („100 - 200 AED” zostaje)
    if not re.search(r"AED\s?\d", q) and not re.search(r"\d\s?[-–]\s?\d[\d,]* AED", q):
        q = re.sub(r"(?<![\d.,])(\d[\d,]*) AED\b", r"AED \1", q)
    return q if q != p else None


# 22.12.2026 03:07 (część I): cena „162” bez waluty („Christmas Tasting Menu at Beach House” – strona Anantary pokazuje „FROM <lista walut>
# 162”, czyli kwotę z przelicznika, a prawdziwa cena to AED 595). Sama liczba bez waluty i słów nie jest ceną – pole czyści się
# (bramka: QA|AUTOFIX, co noc cała baza: QF|AUTOFIX_PRICE); cenę uzupełnia potem bot cen albo kontrola ze strony organizatora.
def bare_price(p):
    """True, gdy cena to sama liczba bez waluty i słów („162”, „52.50”)."""
    return bool(p) and bool(re.fullmatch(r"\s*\d[\d,]*(\.\d+)?\s*", p))


# 18.12.2026 (Bartosz „tak”): duplikaty – ta sama data startu, to samo miejsce i wspólne słowo w tytule (dwa źródła tego samego wydarzenia).
_STOP = set("the and for with from at in on of a an to by live night show event festival edition dubai abu dhabi sharjah ajman fujairah uae day evening party "
            "christmas eve new year years nye brunch dinner lunch family festive special presents featuring concert tour 2026 2027".split())


def _toks(t):
    return {w for w in re.findall(r"[a-z0-9]+", (t or "").lower().replace("’", "").replace("'", "")) if len(w) > 2}


def dup_pairs(events, ok_file=None):
    """Pary (a, b) kart wydarzeń, które wyglądają na to samo wydarzenie. Tylko zgłoszenie – decyduje kontrola (część B), nic nie znika samo.
    ok_file (audit/dup_ok.txt): pary już sprawdzone jako RÓŻNE wydarzenia – „id8 id8 # opis” w linii – nie wracają w zgłoszeniach."""
    ok = set()
    try:
        for ln in open(ok_file, encoding="utf-8") if ok_file else ():
            w = ln.split("#")[0].split()
            if len(w) == 2:
                ok.add(frozenset(w))
    except OSError:
        pass
    by = {}
    for e in events:
        if e.get("venue"):
            by.setdefault((e["start_date"], e.get("city") or ""), []).append(e)
    res = []
    for grp in by.values():
        for i, a in enumerate(grp):
            va, ta = _toks(a["venue"]), _toks(a.get("title"))
            for b in grp[i + 1:]:
                vb, tb = _toks(b["venue"]), _toks(b.get("title"))
                if not va or not vb or len(va & vb) / len(va | vb) < 0.6:
                    continue
                if (a.get("end_date") or a["start_date"]) != (b.get("end_date") or b["start_date"]):
                    continue
                if a.get("start_time") and b.get("start_time") and a["start_time"] != b["start_time"]:
                    continue
                if frozenset((a["id"][:8], b["id"][:8])) in ok:
                    continue
                # 29.12.2026: karta z samym ogólnym tytułem („New Year's Eve”, „Gala at <lokal>”) albo ten sam link na obu kartach
                # (Iris Dubai, Soul St., Liwa – 3 pary sylwestrów stały obok siebie, bo tytuły nie miały wspólnego słowa).
                ua, ub = _url_key(a.get("official_url")), _url_key(b.get("official_url"))
                _g = _STOP | {"gala", "celebration", "countdown"}  # tylko gdy jedno miejsce zawiera się w drugim (nie: dwie restauracje hotelu)
                generic = (va <= vb or vb <= va) and (not (ta - _g - va - vb) or not (tb - _g - va - vb))
                if (ta & tb) - _STOP - (va | vb) or generic or (ua and ua == ub and (va <= vb or vb <= va)):
                    res.append((a, b))
    return res


# 18.12.2026 (kontrola 11:07): „duplikat ze złą datą” wrócił 4. dzień (Le Porteur D'Histoire 5.01 obok 5–7.02 – ten sam link biletu).
# Bramka łapie to tylko przy nowych kartach; ta reguła sprawdza co noc CAŁĄ bazę: ten sam link (bez parametrów) i ten sam tytuł,
# a inna data startu. Tylko zgłoszenie (QF|DUP), pary różne → audit/dup_ok.txt.
_SERIES_HOST = re.compile(r"meetup\.com|instagram\.com|facebook\.com", re.I)


def _url_key(u):
    u = (u or "").split("?")[0].split("#")[0].rstrip("/").lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    # 24.12.2026: ten sam bilet Platinumlist z numerem i bez numeru w adresie to jeden klucz
    u = re.sub(r"(platinumlist\.net/event-tickets)/\d+/", r"\1/", u)
    return u if u.count("/") >= 1 and not _SERIES_HOST.search(u) else ""


def dup_date_pairs(events, ok_file=None):
    """Pary (a, b): ten sam link do strony wydarzenia i ten sam tytuł, ale inna data startu (jedna z kart ma złą datę)."""
    ok = set()
    try:
        for ln in open(ok_file, encoding="utf-8") if ok_file else ():
            w = ln.split("#")[0].split()
            if len(w) == 2:
                ok.add(frozenset(w))
    except OSError:
        pass
    by = {}
    for e in events:
        k = _url_key(e.get("official_url"))
        t = re.sub(r"[^a-z0-9]", "", (e.get("title") or "").lower())
        if k and len(t) >= 8:
            by.setdefault((k, t), []).append(e)
    res = []
    for grp in by.values():
        if not 2 <= len(grp) <= 3:      # 4+ kart z jednym linkiem i tytułem = seria terminów, nie pomyłka
            continue
        for i, a in enumerate(grp):
            for b in grp[i + 1:]:
                if a["start_date"] != b["start_date"] and frozenset((a["id"][:8], b["id"][:8])) not in ok:
                    res.append((a, b))
    return res


def strip_clauses(text):
    """Opis bez dopisków-notatek na końcu zdania i bez urwanych końcówek albo None, gdy nic do usunięcia."""
    if not text or not (NOTE_CLAUSE.search(text) or DANGLING.search(text) or PROMO_CLAUSE.search(text)):
        return None
    return re.sub(r"\s{2,}", " ", DANGLING.sub("", NOTE_CLAUSE.sub("", PROMO_CLAUSE.sub("", text)))).strip()


# 18.12.2026 03:07 (część I): bramka odrzuca produkty, transmisje i wydarzenia na zaproszenie tylko przy NOWYCH kartach – stare karty
# (indyk na wynos, Yule Log Cake, Bûche de Noël, baton czekoladowy, transmisja online, „Invitation Holders”) wisiały w apce do 5 dni,
# bo zgłoszenie bota treści czekało w kolejce jako „kategoria”. Ten sam wzorzec sprawdza co noc CAŁĄ bazę (quality_free: QF|NOT_OUTING).
NOT_OUTING = re.compile(r"\b(take ?away|takeout|hampers?|yule log|b[ûu]che de no[ëe]l|galette des rois|chocolate bar|live broadcast|live ?stream(ed|ing)?"
                        r"|invitation holders|by invit(e|ation) only|invitation[- ]only"
                        # 22.12.2026 03:07 (część I): „Sharjah Sports Club Season Cards 2026 - 2027” (Platinumlist) – karnet na sezon to produkt,
                        # nie wydarzenie; bramka zatwierdziła kartę z terminem 19.08–28.05 (pokazywałaby się codziennie przez 9 miesięcy)
                        r"|season (cards?|tickets?))\b"
                        # 29.12.2026 03:07 (część I): „New Year's Eve Parking” (Coca-Cola Arena) – miejsce parkingowe to usługa, nie wyjście.
                        # Tylko tytuł KOŃCZĄCY się słowem „Parking” („Car Park Cinema”, „Parking Lot Party” przechodzą).
                        r"|\bparking\s*$", re.I)


# 18.12.2026 (kontrola 11:07): kalendarz wyścigów konnych dał 6 kart „… Sponsored by Emaar (Race 7)” – każda gonitwa jednego wieczoru
# jako osobne wydarzenie (wcześniej 9.12 „Trial 1 - Thoroughbred (Maiden)”). Wyjściem jest cały dzień wyścigowy, nie jedna gonitwa.
# 30.12.2026 03:07 (część I): „Autism in Racing Sponsored Race” (post Meydan, 1.01) – jedna sponsorowana gonitwa; tytuł KOŃCZĄCY się na „Sponsored Race”.
RACE_PART = re.compile(r"\(\s*race\s*\d{1,2}\s*\)\s*$|^\s*race\s*\d{1,2}\s*[-–:]|^\s*trial\s*\d{1,2}\s*[-–:]\s*(thoroughbred|purebred)|\bsponsored race\s*$", re.I)


def race_part(title):
    """Powód (tekst), gdy tytuł to pojedyncza gonitwa z programu dnia wyścigowego; inaczej None."""
    return "pojedyncza gonitwa z programu dnia wyścigowego – kartą jest cały dzień wyścigów, nie jedna gonitwa" if RACE_PART.search(title or "") else None


# 28.12.2026 (kontrola 11:07): kalendarz wyścigów dał kartę „Jebel Ali Race Meeting” na 30.12, a strona tego dnia ma same próby
# („Trial 1–7”, 10:15–11:45, bez gonitw). Pojedyncze próby były już zdejmowane 1.12, 9.12 i 16.12 – dzień samych prób to nie wyjście.
TRIALS_DAY = re.compile(r"\b(programme|program|card|session|morning|day|series|set) of (\w+ )?trials\b|\bbarrier trials\b|\btrials (only|on the (dirt|turf))", re.I)


def trials_day(title, desc):
    """Powód (tekst), gdy karta z toru wyścigowego opisuje dzień samych prób koni (trials), a nie gonitwy; inaczej None."""
    d = desc or ""
    if TRIALS_DAY.search(d) and re.search(r"\b(thoroughbred|purebred|racecourse|race meeting)\b", f"{title or ''} {d}", re.I):
        return "dzień prób koni (trials) bez gonitw – to nie dzień wyścigowy"
    return None


def not_outing(title):
    """Powód (tekst), gdy tytuł karty to produkt / transmisja / tylko na zaproszenie / pojedyncza gonitwa; inaczej None."""
    if race_part(title):
        return race_part(title) + " – sprawdzić i zdjąć"
    m = NOT_OUTING.search(title or "")
    return f"tytuł wygląda na produkt, transmisję albo wydarzenie na zaproszenie („{m.group(0)}”) – sprawdzić i zdjąć" if m else None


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


_FREE_PLACE = re.compile(r"\b(corniche|sou[kq]|fish market|gold market|camel market|central market|friday market|mosque|masjid|public beach|promenade|dam|murals|waterfront market|"
                         r"wadi|lakes?|flower market)\b", re.I)
_PAID_PLACE = re.compile(r"kayak|paddle|horse|equestrian|tours?\b|cruise|safari|resort|hotel|adventure|bounce|maniax|waterpark|museum|centre\b|center\b|zip ?line|abra|boat|park\b(?!ing)|"
                         r"tickets?|entry fee|admission|by permit|guided visits?|per (?:person|adult|child)|AED|Dhs|food hall|time out|grand mosque|jumeirah mosque|shawka", re.I)


def free_place(name, category, price_text, desc):
    """23.12.2026 (pełny przegląd): ok. 25 otwartych miejsc (corniche, souki, meczety, tamy) miało is_free = false bez żadnej ceny i nie było ich
    w filtrze „Free”. True tylko dla nazw miejsc ogólnodostępnych, gdy ani cena, ani opis nie mówią o opłacie."""
    if price_text or not _FREE_PLACE.search(name or "") or category in ("kids", "active"):
        return False
    return not _PAID_PLACE.search(f"{name} {desc or ''}")


def dup_venue(v):
    """23.12.2026 (pełny przegląd): „Cooper's Gastrobar, Cooper's”, „Zuma Dubai (lounge), Zuma Dubai” – ta sama nazwa dwa razy.
    Zostaje dłuższy z dwóch PIERWSZYCH członów, gdy jeden zawiera się w drugim od początku; adres po przecinku zostaje. None = bez zmian."""
    p = [x.strip() for x in (v or "").split(",")]
    n = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())  # noqa: E731
    if len(p) >= 2 and len(n(p[0])) >= 4 and len(n(p[1])) >= 4 and (n(p[0]).startswith(n(p[1])) or n(p[1]).startswith(n(p[0]))):
        if re.match(r"(?:al|liwa)\b", p[1], re.I) or n(p[1]) in ("dubai", "abudhabi", "sharjah", "ajman", "fujairah", "alain", "rasalkhaimah", "ummalquwain"):
            return None
        return ", ".join([p[0] if len(p[0]) >= len(p[1]) else p[1]] + p[2:])
    # 26.12.2026 03:07 (część I): ta sama nazwa wraca w DALSZYM członie – „Soul St., FIVE Jumeirah Village, The Mansion, FIVE Jumeirah
    # Village”, „woo-hoo!, X Distrikt, Dubai Festival City Mall, Woo-hoo Kids Museum” (bot Instagrama, 4 karty w 3 dni). Powtórzony człon
    # wypada; gdy dalszy człon jest pełniejszą nazwą pierwszego (zaczyna się od niego), zastępuje pierwszy.
    if len(p) >= 3:
        q, ch = [p[0]], False
        for x in p[1:]:
            if n(x) and any(n(x) == n(y) for y in q):
                ch = True
            elif len(q) >= 2 and len(n(q[0])) >= 5 and n(x).startswith(n(q[0])) and not re.match(r"(?:al|liwa)\b", x, re.I):
                q[0], ch = x, True
            else:
                q.append(x)
        if ch:
            return ", ".join(q)
    return None


def price_min_fix(text, cur):
    """23.12.2026: price_min_aed (filtr ceny) niezgodne z tekstem ceny (735 USD przy „From AED 6,000”). Tylko pewny zapis: tekst zaczyna się od
    „AED X” / „From AED X”, a zapisana kwota nie występuje w tekście. Zwraca X albo None."""
    if cur is None or not text:
        return None
    nums = [float(a.replace(",", "")) for a in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    m = re.match(r"\s*(?:prices? )?(?:starting )?(?:from )?(?:just )?AED\s?(\d[\d,]*(?:\.\d+)?)", text, re.I)
    if not m or any(abs(float(cur) - x) < 1 for x in nums):
        return None
    return float(m.group(1).replace(",", ""))


def fix_venue(venue, city):
    """Najpierw podwojona nazwa (dup_venue). Meetup bez adresu daje „Dubai Dubai, Dubai United Arab Emirates” – zwraca czytelny tekst albo None."""
    if dup_venue(venue):
        return dup_venue(venue)
    if venue and _BAD_VENUE.match(venue):
        # 26.12.2026 03:07 (część I): pierwszeństwo ma emirat z adresu, nie miasto źródła – „Dubai Dubai, Dubai United Arab Emirates”
        # ze źródła „Meetup Sharjah” dawało „Sharjah – meeting point…”, a to słowo blokowało potem poprawkę miasta wg strony Meetup.
        return f"{bad_venue_city(venue) or city or _BAD_VENUE.match(venue).group(1).strip()} – meeting point shared by the organiser"
    return None


_EMIRATES = {"dubai": "Dubai", "abu dhabi": "Abu Dhabi", "sharjah": "Sharjah", "ajman": "Ajman", "fujairah": "Fujairah",
             "ras al khaimah": "Ras Al Khaimah", "umm al quwain": "Umm Al Quwain", "al ain": "Al Ain"}


def bad_venue_city(venue):
    """Emirat ze zlepku adresu Meetup („Dubai Dubai, Dubai United Arab Emirates” → „Dubai”) albo None."""
    m = _BAD_VENUE.match(venue or "")
    return _EMIRATES.get(m.group(1).strip().lower()) if m else None


_NONLATIN = re.compile("[\u0400-\u04FF\u0600-\u06FF\u0900-\u097F\u4E00-\u9FFF]")


def not_english(text):
    """True, gdy ponad 30% liter opisu to cyrylica / arabski / dewanagari / chiński – opis skopiowany ze strony, nie po angielsku."""
    t = [c for c in (text or "") if c.isalpha()]
    return len(t) >= 20 and sum(1 for c in t if _NONLATIN.match(c)) > 0.3 * len(t)


def skel(word):
    """Szkielet spółgłoskowy słowa („muhandis” i „mohandis” → „mhnds”) – ta sama nazwa w innej transliteracji."""
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouy]", "", (word or "").lower()))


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
NO_KIDS = re.compile(r"adults?[- ]only|\b(?:18|21)\s?\+|\b(?:over|above) (?:18|21)s?\b|(?:under|children under) 1\d (?:will )?not|\bno (?:kids|children)\b|(?:kids|children)[^.;|\n]{0,20}\bnot (?:allowed|permitted|admitted)", re.I)


# 20.12.2026 03:07 (część I): 7 kart z kid_friendly = false, choć opis mówi wprost o dzieciach („A workshop for children aged 3 to 5”,
# „Kids' Corner and a special kids' buffet”, „a children's package for ages 6–13”, „kids' activities and a visit from Santa”).
CHILD_CONTENT = re.compile(
    r"\bfor (?:children|kids) aged\b|\b(?:workshop|camp|class|session|show) for (?:young |little )?(?:children|kids)\b"
    r"|\bkids['’]? (?:corner|buffet|club|activities|zone|area|menu)\b|\bchildren['’]s (?:package|menu|buffet|activities|corner)\b"
    r"|\bactivities for (?:younger guests|children|kids|little ones)\b"
    # 23.12.2026 (pełny przegląd: ponad 80 kart bez oznaczenia dla dzieci)
    r"|\b(?:whole|all the) family\b|\bfamily[- ]friendly\b|\bfamily (?:day|fun|brunch|event|activities)\b|\bkids['’]? (?:run|race|rides?|package|station|arena)\b"
    r"|\bchildren['’]s (?:fun run|ticket|area|show|workshops?)\b|\b(?:under|below)[- ]\d{1,2}s? (?:go|eat|dine|enter|are|get)?\s?(?:for )?(?:free|complimentary)\b", re.I)


def child_price(text):
    """True, gdy karta sama podaje cenę dla dzieci albo treść wprost dla dzieci (i nie jest „adults only”)."""
    return bool(text) and bool(CHILD_PRICE.search(text) or CHILD_CONTENT.search(text)) and not NO_KIDS.search(text)


# 20.12.2026 03:07 (część I): pakiety pobytu w hotelu jako wydarzenia – 5 kart jednej nocy (Fairmont Ajman „Seaside Romantic Getaway”,
# „Family Beach Escape”, „Ultimate Resort Experience”; „Christmas Festive Escape” Grand Millennium Al Wahda; LEGOLAND „VIP Elf Wake-Up
# Experience” – niespodzianki w pokoju dla gości hotelu). Reguła z 30.11 wymagała słowa „stay” w TYTULE.
_STAY_TITLE = re.compile(r"\b(stay|staycation|room package|getaway|escape(?!\s+(?:room|rooms|game|games|hunt|quest|challenge)))\b", re.I)
_STAY_DESC = re.compile(r"\bbook (?:a|your) stay\b|\bper night\b|\b(?:in-)?room\b|\bstay\b|\bbest available rate\b|\bbreakfast\b", re.I)
_STAY_SURE = re.compile(r"\b(?:resort|hotel|beach|seaside|holiday|one-night|two-night|\d-night) stay\b|\b(?:one|two|three|\d)[- ]night stay\b|\boff the best available rate\b", re.I)


def stay_pack(title, description):
    """Powód (tekst), gdy karta wydarzenia to pakiet pobytu w hotelu; inaczej None."""
    t, d = title or "", description or ""
    if _STAY_SURE.search(d) or (_STAY_TITLE.search(t) and _STAY_DESC.search(d)):
        return "pakiet pobytu w hotelu – to oferta noclegu (staycation), nie wydarzenie"
    return None
