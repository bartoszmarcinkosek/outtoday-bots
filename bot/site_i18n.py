"""Wersje językowe stron miast i stron tematów (5.12.2026): /ar/ (arabski, od prawej do lewej) i /ru/ (rosyjski).
Tłumaczone są tylko teksty strony (nagłówki, opisy, przyciski, kategorie, daty). Nazwy wydarzeń, miejsc i ceny zostają
w oryginale (tak podają organizatorzy). Słownik przetłumaczony ręcznie – bez płatnego AI."""
import re

LANGS = ("ar",)  # 5.12 Bartosz: bez wersji rosyjskiej
LANG_NAME = {"en": "EN", "ar": "العربية", "ru": "RU"}

CITY = {
    "ar": {"Dubai": "دبي", "Abu Dhabi": "أبوظبي", "Sharjah": "الشارقة", "Al Ain": "العين", "Ras Al Khaimah": "رأس الخيمة",
           "Ajman": "عجمان", "Fujairah": "الفجيرة", "Umm Al Quwain": "أم القيوين"},
    "ru": {"Dubai": "Дубай", "Abu Dhabi": "Абу-Даби", "Sharjah": "Шарджа", "Al Ain": "Аль-Айн", "Ras Al Khaimah": "Рас-эль-Хайма",
           "Ajman": "Аджман", "Fujairah": "Фуджейра", "Umm Al Quwain": "Умм-эль-Кайвайн"},
}
# „в Дубае” – miejscownik po rosyjsku
CITY_IN = {"ru": {"Dubai": "в Дубае", "Abu Dhabi": "в Абу-Даби", "Sharjah": "в Шардже", "Al Ain": "в Аль-Айне", "Ras Al Khaimah": "в Рас-эль-Хайме",
                  "Ajman": "в Аджмане", "Fujairah": "в Фуджейре", "Umm Al Quwain": "в Умм-эль-Кайвайне"}}

CAT = {
    "ar": {"Active": "أنشطة رياضية", "Art": "فن", "Attractions": "معالم", "Beaches": "شواطئ", "Breakfast": "فطور", "Brunch": "برانش",
           "Business": "أعمال", "Classes": "ورش عمل", "Community": "مجتمع", "Day Trips": "رحلات يومية", "Day pass": "يوم في المسبح",
           "Dinner": "عشاء", "Family &amp; Kids": "العائلة والأطفال", "Festivals": "مهرجانات", "Food": "طعام", "Happy hour": "ساعة سعيدة",
           "Lunch": "غداء", "Markets": "أسواق", "Museums": "متاحف", "Music": "موسيقى", "Night out": "سهرة", "Nightlife": "حياة ليلية",
           "Other": "أخرى", "Other deal": "عروض أخرى", "Outdoors": "في الهواء الطلق", "Parks": "حدائق", "Quiz night": "ليلة مسابقات",
           "Shopping": "تسوق", "Sport": "رياضة", "Staycation": "إقامة فندقية", "Studios": "استوديوهات", "All": "الكل", "Ladies night": "ليلة السيدات"},
    "ru": {"Active": "Активный отдых", "Art": "Искусство", "Attractions": "Достопримечательности", "Beaches": "Пляжи", "Breakfast": "Завтрак",
           "Brunch": "Бранч", "Business": "Бизнес", "Classes": "Мастер-классы", "Community": "Сообщество", "Day Trips": "Поездки на день",
           "Day pass": "Дневной пропуск", "Dinner": "Ужин", "Family &amp; Kids": "Семья и дети", "Festivals": "Фестивали", "Food": "Еда",
           "Happy hour": "Счастливые часы", "Lunch": "Обед", "Markets": "Рынки", "Museums": "Музеи", "Music": "Музыка", "Night out": "Вечер в городе",
           "Nightlife": "Ночная жизнь", "Other": "Другое", "Other deal": "Другие предложения", "Outdoors": "На природе", "Parks": "Парки",
           "Quiz night": "Квиз", "Shopping": "Шопинг", "Sport": "Спорт", "Staycation": "Стейкейшн", "Studios": "Студии", "All": "Все",
           "Ladies night": "Ladies night"},
}

DOW = {"ar": dict(zip("Mon Tue Wed Thu Fri Sat Sun".split(), "الاثنين الثلاثاء الأربعاء الخميس الجمعة السبت الأحد".split())),
       "ru": dict(zip("Mon Tue Wed Thu Fri Sat Sun".split(), "Пн Вт Ср Чт Пт Сб Вс".split()))}
DOW_FULL = {"ar": dict(zip("Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(), "الاثنين الثلاثاء الأربعاء الخميس الجمعة السبت الأحد".split())),
            "ru": dict(zip("Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(), "понедельник вторник среда четверг пятница суббота воскресенье".split()))}
MON = {"ar": dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split())),
       "ru": dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), "янв фев мар апр мая июн июл авг сен окт ноя дек".split()))}
MON_FULL = {"ar": dict(zip("January February March April May June July August September October November December".split(), MON["ar"].values())),
            "ru": dict(zip("January February March April May June July August September October November December".split(),
                           "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()))}

# stałe teksty stron (dokładne frazy z szablonów i site_pages.py)
FIXED = {
    "ar": {
        "Share on WhatsApp": "شارك عبر واتساب", "What's on today": "ماذا يحدث اليوم", "Coming soon": "قريباً",
        "Events, deals &amp; places. All in one app.": "فعاليات وعروض وأماكن. كل شيء في تطبيق واحد.",
        "See everything in the OutToday app": "شاهد كل شيء في تطبيق OutToday",
        "All events, places, brunches, happy hours and day passes, with maps and filters. Coming soon to Google Play and the App Store.":
            "كل الفعاليات والأماكن والبرانش والعروض مع الخرائط والفلاتر. قريباً على Google Play وApp Store.",
        "Free in the next two weeks": "مجاناً خلال الأسبوعين القادمين", "With the kids": "مع الأطفال",
        "Free events in the next two weeks": "فعاليات مجانية خلال الأسبوعين القادمين", "Free places to visit": "أماكن مجانية للزيارة",
        "Family &amp; kids events": "فعاليات للعائلة والأطفال", "Places for kids": "أماكن للأطفال", "Christmas events": "فعاليات عيد الميلاد",
        "New Year's Eve": "ليلة رأس السنة", "Popular searches": "عمليات بحث شائعة", "updated every day": "يُحدَّث يومياً",
        "What's on in the UAE today": "ماذا يحدث في الإمارات اليوم", "Things to do in:": "أنشطة في:", "Weekend guide →": "دليل عطلة نهاية الأسبوع ←",
        "the top picks for today and this weekend": "أفضل الاختيارات لليوم وعطلة نهاية الأسبوع",
        "This weekend in the UAE": "عطلة نهاية الأسبوع في الإمارات", "Top picks": "أبرز الاختيارات", "Free this weekend": "مجاناً في عطلة نهاية الأسبوع",
        "Weekend brunches": "برانش عطلة نهاية الأسبوع", "top picks, free things to do, family days out and brunches": "أبرز الفعاليات والأنشطة المجانية والعائلية والبرانش",
        "Official page &amp; tickets": "الصفحة الرسمية والتذاكر",
        "Official page": "الصفحة الرسمية",
        "OutToday shows what's on across the UAE today: events, places and deals.": "يعرض OutToday ما يحدث في الإمارات اليوم: فعاليات وأماكن وعروض.",
        "Coming soon to Google Play and the App Store.": "قريباً على Google Play وApp Store.", "Support": "الدعم", "Privacy": "الخصوصية",
        "options": "خيار", "updated": "آخر تحديث", "Until": "حتى", "FREE": "مجاني", "Free": "مجاني",
    },
    "ru": {
        "Share on WhatsApp": "Поделиться в WhatsApp", "What's on today": "Что сегодня", "Coming soon": "Скоро",
        "Events, deals &amp; places. All in one app.": "События, акции и места. Всё в одном приложении.",
        "See everything in the OutToday app": "Всё это — в приложении OutToday",
        "All events, places, brunches, happy hours and day passes, with maps and filters. Coming soon to Google Play and the App Store.":
            "Все события, места, бранчи, счастливые часы и дневные пропуска — с картой и фильтрами. Скоро в Google Play и App Store.",
        "Free in the next two weeks": "Бесплатно в ближайшие две недели", "With the kids": "С детьми",
        "Free events in the next two weeks": "Бесплатные события в ближайшие две недели", "Free places to visit": "Бесплатные места",
        "Family &amp; kids events": "События для семьи и детей", "Places for kids": "Места для детей", "Christmas events": "Рождественские события",
        "New Year's Eve": "Новый год", "Popular searches": "Популярные запросы", "updated every day": "обновляется каждый день",
        "What's on in the UAE today": "Что происходит в ОАЭ сегодня", "Things to do in:": "Чем заняться:", "Weekend guide →": "Гид на выходные →",
        "the top picks for today and this weekend": "лучшее на сегодня и выходные",
        "This weekend in the UAE": "Выходные в ОАЭ", "Top picks": "Лучшее", "Free this weekend": "Бесплатно на выходных",
        "Weekend brunches": "Бранчи выходного дня", "top picks, free things to do, family days out and brunches": "лучшие события, бесплатное, для детей и бранчи",
        "Official page &amp; tickets": "Официальная страница и билеты",
        "Official page": "Официальная страница",
        "OutToday shows what's on across the UAE today: events, places and deals.": "OutToday показывает, что происходит в ОАЭ сегодня: события, места и акции.",
        "Coming soon to Google Play and the App Store.": "Скоро в Google Play и App Store.", "Support": "Поддержка", "Privacy": "Конфиденциальность",
        "options": "вариантов", "updated": "обновлено", "Until": "До", "FREE": "БЕСПЛАТНО", "Free": "Бесплатно",
    },
}


# 19.12.2026: apka wydana w sklepach – nowe zdania o sklepach (site_pages.store_text podmienia „Coming soon…”, gdy strona sklepu działa)
for _l, _v in {
    "ar": {"All events, places, brunches, happy hours and day passes, with maps and filters.": "كل الفعاليات والأماكن والبرانش والعروض مع الخرائط والفلاتر.",
           "Free on Google Play and the App Store.": "مجاناً على Google Play وApp Store.",
           "Free on Google Play. Coming soon to the App Store.": "مجاناً على Google Play. قريباً على App Store.",
           "Free on the App Store. Coming soon to Google Play.": "مجاناً على App Store. قريباً على Google Play."},
    "ru": {"All events, places, brunches, happy hours and day passes, with maps and filters.": "Все события, места, бранчи, счастливые часы и дневные пропуска — с картой и фильтрами.",
           "Free on Google Play and the App Store.": "Бесплатно в Google Play и App Store.",
           "Free on Google Play. Coming soon to the App Store.": "Бесплатно в Google Play. Скоро в App Store.",
           "Free on the App Store. Coming soon to Google Play.": "Бесплатно в App Store. Скоро в Google Play."},
}.items():
    FIXED[_l].update(_v)


def titles(lang: str, city: str, yr: int) -> dict:
    """Tytuły stron (EN → język) dla miasta."""
    c = CITY[lang][city]
    if lang == "ar":
        return {
            f"Things to do in {city} today &amp; this weekend": f"ماذا تفعل في {c} اليوم وفي عطلة نهاية الأسبوع",
            f"Today in {city}": f"اليوم في {c}", f"This weekend in {city}": f"عطلة نهاية الأسبوع في {c}",
            f"Free things to do in {city}": f"أنشطة مجانية في {c}", f"Kids activities in {city}": f"أنشطة للأطفال في {c}",
            f"Brunch in {city}": f"برانش في {c}", f"Ladies night in {city}": f"ليلة السيدات في {c}",
            f"Happy hour in {city}": f"ساعة سعيدة في {c}", f"Pool &amp; beach day passes in {city}": f"تذاكر يومية للمسابح والشواطئ في {c}",
            f"Christmas events in {city} {yr}": f"فعاليات عيد الميلاد في {c} {yr}", f"New Year's Eve in {city} {yr}": f"ليلة رأس السنة في {c} {yr}",
        }
    ci = CITY_IN["ru"][city]
    return {
        f"Things to do in {city} today &amp; this weekend": f"Чем заняться {ci} сегодня и на выходных",
        f"Today in {city}": f"Сегодня {ci}", f"This weekend in {city}": f"На выходных {ci}",
        f"Free things to do in {city}": f"Бесплатно {ci}", f"Kids activities in {city}": f"Куда пойти с детьми {ci}",
        f"Brunch in {city}": f"Бранчи {ci}", f"Ladies night in {city}": f"Ladies night {ci}",
        f"Happy hour in {city}": f"Счастливые часы {ci}", f"Pool &amp; beach day passes in {city}": f"Дневные пропуска в бассейны и на пляжи {ci}",
        f"Christmas events in {city} {yr}": f"Рождество {ci} {yr}", f"New Year's Eve in {city} {yr}": f"Новый год {ci} {yr}",
    }


def descs(lang: str, city: str) -> dict:
    c = CITY[lang][city] if lang == "ar" else CITY_IN["ru"][city]
    if lang == "ar":
        return {
            f"Free events, festivals, markets and places to visit in {city}, updated every day.": f"فعاليات ومهرجانات وأسواق وأماكن مجانية في {c}، تُحدَّث يومياً.",
            f"Things to do with kids in {city}: family events, workshops, play areas and days out. Updated daily.": f"أنشطة مع الأطفال في {c}: فعاليات عائلية وورش عمل وأماكن لعب. تُحدَّث يومياً.",
            f"Friday and weekend brunches in {city} with prices, days and times, checked with each venue.": f"برانش الجمعة وعطلة نهاية الأسبوع في {c} مع الأسعار والأيام والمواعيد.",
            f"Ladies nights in {city} by day of the week, with times, drinks and prices.": f"ليالي السيدات في {c} حسب أيام الأسبوع مع المواعيد والأسعار.",
            f"Happy hour deals in {city}: bars, times and prices for every day of the week.": f"عروض الساعة السعيدة في {c}: الأماكن والمواعيد والأسعار لكل يوم.",
            f"Pool and beach day passes in {city} with prices, what is included and opening times.": f"تذاكر يومية للمسابح والشواطئ في {c} مع الأسعار وما يشمله العرض.",
            f"Christmas markets, tree lightings, festive brunches, Santa visits and carols in {city} this December.": f"أسواق عيد الميلاد وإضاءة الأشجار والبرانش الاحتفالي ولقاء سانتا في {c} هذا الشهر.",
            f"Where to celebrate New Year's Eve in {city}: fireworks, parties, gala dinners and countdowns.": f"أين تحتفل بليلة رأس السنة في {c}: ألعاب نارية وحفلات وعشاء احتفالي.",
        }
    return {
        f"Free events, festivals, markets and places to visit in {city}, updated every day.": f"Бесплатные события, фестивали, рынки и места {c}. Обновляется каждый день.",
        f"Things to do with kids in {city}: family events, workshops, play areas and days out. Updated daily.": f"Куда пойти с детьми {c}: семейные события, мастер-классы, игровые зоны. Обновляется каждый день.",
        f"Friday and weekend brunches in {city} with prices, days and times, checked with each venue.": f"Бранчи по пятницам и выходным {c}: цены, дни и время, проверено у заведений.",
        f"Ladies nights in {city} by day of the week, with times, drinks and prices.": f"Ladies night {c} по дням недели: время, напитки и цены.",
        f"Happy hour deals in {city}: bars, times and prices for every day of the week.": f"Счастливые часы {c}: бары, время и цены на каждый день недели.",
        f"Pool and beach day passes in {city} with prices, what is included and opening times.": f"Дневные пропуска в бассейны и на пляжи {c}: цены, что входит и часы работы.",
        f"Christmas markets, tree lightings, festive brunches, Santa visits and carols in {city} this December.": f"Рождественские рынки, зажжение ёлок, праздничные бранчи и встречи с Сантой {c} в декабре.",
        f"Where to celebrate New Year's Eve in {city}: fireworks, parties, gala dinners and countdowns.": f"Где встретить Новый год {c}: фейерверки, вечеринки и праздничные ужины.",
    }


def _dates(s: str, lang: str) -> str:
    s = re.sub(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) (\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December)( \d{4})?",
               lambda m: (f"{DOW_FULL[lang][m.group(1)]}، {m.group(2)} {MON_FULL[lang][m.group(3)]}" if lang == "ar"
                          else f"{DOW_FULL[lang][m.group(1)]}, {m.group(2)} {MON_FULL[lang][m.group(3)]}") + (m.group(4) or ""), s)
    s = re.sub(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)( \d{4})?\b",
               lambda m: (f"{DOW[lang][m.group(1)]} {m.group(2)} {MON[lang][m.group(3)]}" if lang == "ar"
                          else f"{DOW[lang][m.group(1)]}, {m.group(2)} {MON[lang][m.group(3)]}") + (m.group(4) or ""), s)
    s = re.sub(r"(?<=[>, ])(Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?=,| ·|<)", lambda m: DOW[lang][m.group(1)], s)
    s = re.sub(r"(?<=>)Until ", FIXED[lang]["Until"] + " ", s)
    return s


HEADS = {"ar": {"Today": "اليوم", "Categories": "الفئات", "This weekend": "عطلة نهاية الأسبوع", "Free today": "مجاناً اليوم",
                "Deals today": "عروض اليوم", "Last chance": "الفرصة الأخيرة", "See all →": "عرض الكل ←"},
         "ru": {"Today": "Сегодня", "Categories": "Категории", "This weekend": "На выходных", "Free today": "Бесплатно сегодня",
                "Deals today": "Акции сегодня", "Last chance": "Последний шанс", "See all →": "Все →"}}


def translate(h: str, lang: str, name: str, ml_names: set, site: str, cities, yr: int) -> str:
    F = FIXED[lang]
    h = h.replace('<html lang="en">', f'<html lang="{lang}"' + (' dir="rtl"' if lang == "ar" else "") + ">", 1)
    # ścieżki: obrazki, wpisy i strony bez tłumaczenia są piętro wyżej
    h = re.sub(r'(src|href)="(img/|favicon|apple-touch-icon)', r'\1="../\2', h)  # e/… zostaje: wpisy też są w tym języku (<lang>/e/)
    h = re.sub(r'href="([a-z0-9-]+\.html)', lambda m: f'href="{m.group(1)}' if m.group(1) in ml_names else f'href="../{m.group(1)}', h)
    h = re.sub(r'href=([a-z0-9-]+\.html)(?=[ >])', lambda m: f'href="{m.group(1)}"' if m.group(1) in ml_names else f'href="../{m.group(1)}"', h)
    # strona główna: nagłówki sekcji, „See all”, miasta w wyborze, znaczki kart i kafelki
    for k, v in HEADS[lang].items():
        h = h.replace(f"<h3>{k}</h3>", f"<h3>{v}</h3>").replace(f">{k}</a>", f">{v}</a>")
    h = re.sub(r'(<option value="[^"]*"[^>]*>)([^<]+)(</option>)', lambda m: m.group(1) + CITY[lang].get(m.group(2), m.group(2)) + m.group(3), h)
    h = re.sub(r'(<span class="tag"[^>]*>)([^<]+)(</span>)', lambda m: m.group(1) + CAT[lang].get(m.group(2), m.group(2)) + m.group(3), h)
    h = re.sub(r'(<a class="tile"[^>]*>(?:<img[^>]*>|<span[^>]*>[^<]*</span>)<b>)([^<]+)(</b>)', lambda m: m.group(1) + CAT[lang].get(m.group(2), m.group(2)) + m.group(3), h)
    h = re.sub(r'(<span class="acc"[^>]*>)Free(</span>)', lambda m: m.group(1) + FIXED[lang]["Free"] + m.group(2), h)
    h = re.sub(r'(?<=>)(Dubai|Abu Dhabi|Sharjah|Al Ain|Ras Al Khaimah|Ajman|Fujairah|Umm Al Quwain)(?=</a>)', lambda m: CITY[lang][m.group(1)], h)
    h = h.replace(f"{site}/{name}", f"{site}/{lang}/{name}")
    # frazy: najpierw długie (tytuły i opisy miast), potem krótkie
    pairs = {}
    for c in cities:
        pairs.update(titles(lang, c, yr))
        pairs.update(descs(lang, c))
    for k in sorted(pairs, key=len, reverse=True):
        h = h.replace(k, pairs[k])
    for k in sorted(F, key=len, reverse=True):
        if k in ("Until", "Free", "FREE", "options", "updated"):
            continue
        h = h.replace(k, F[k])
    # opisy stron miast (liczby w środku)
    h = re.sub(r"(\d+) (?:things|events) on today in ([A-Za-z ]+?), plus [^\"<]*",
               lambda m: (f"{m.group(1)} فعالية اليوم في {CITY['ar'].get(m.group(2), m.group(2))}، وأفضل فعاليات عطلة نهاية الأسبوع والأنشطة المجانية والعائلية. يُحدَّث يومياً."
                          if lang == "ar" else f"Сегодня {CITY_IN['ru'].get(m.group(2), m.group(2))}: {m.group(1)} событий, лучшее на выходных, бесплатное и для детей. Обновляется каждый день."), h)
    h = re.sub(r"(\d+) options(?=[ .·])", lambda m: f"{m.group(1)} {F['options']}", h)
    h = re.sub(r"· updated (?=[A-Z])", f"· {F['updated']} ", h)
    # kategorie: znaczki na kartach i kafelki
    h = re.sub(r'(<span class="pill">)([^<]+)(</span>)', lambda m: m.group(1) + CAT[lang].get(m.group(2), m.group(2)) + m.group(3), h)
    h = re.sub(r'(</i>)([^<]+)(</button>)', lambda m: m.group(1) + CAT[lang].get(m.group(2), m.group(2)) + m.group(3), h)
    h = h.replace('<span class="pill free">FREE</span>', f'<span class="pill free">{F["FREE"]}</span>')
    h = re.sub(r"(?<=· )Free(?=<)", F["Free"], h)
    ROW = {"ar": {"When": "متى", "Where": "أين", "Price": "السعر"}, "ru": {"When": "Когда", "Where": "Где", "Price": "Цена"}}[lang]
    h = re.sub(r'(<p class="row"><b>)(When|Where|Price)(</b>)', lambda m: m.group(1) + ROW[m.group(2)] + m.group(3), h)
    h = re.sub(r'(<p class="row"><b>[^<]*</b> )Free(</p>)', lambda m: m.group(1) + F["Free"] + m.group(2), h)
    h = re.sub(r'(<button data-c="[^"]*"[^>]*>)([^<]+)(</button>)', lambda m: m.group(1) + CITY[lang].get(m.group(2), m.group(2)) + m.group(3), h)
    h = re.sub(r'The best things to do this weekend \(([^)]*)\) in Dubai, Abu Dhabi, Sharjah and across the UAE: top events, free things to do, family days out and brunches\.',
               lambda m: (f"أفضل ما يمكن فعله في عطلة نهاية الأسبوع ({m.group(1)}) في دبي وأبوظبي والشارقة وكل الإمارات." if lang == "ar"
                          else f"Чем заняться на выходных ({m.group(1)}) в Дубае, Абу-Даби, Шардже и по всем ОАЭ."), h)
    h = re.sub(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) – (Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b",
               lambda m: f"{DOW[lang][m.group(1)]} {m.group(2)} – {DOW[lang][m.group(3)]} {m.group(4)} {MON[lang][m.group(5)]}", h)
    h = _dates(h, lang)
    return h


def translate_entry(h: str, lang: str, name: str, site: str, cities, yr: int) -> str:
    """Strona pojedynczego wpisu (e/…): napisy po arabsku, nazwa i opis bez zmian. Plik leży w <lang>/e/."""
    h = h.replace('<html lang="en">', f'<html lang="{lang}"' + (' dir="rtl"' if lang == "ar" else "") + ">", 1)
    h = re.sub(r'(src|href)="\.\./(img/|favicon|apple-touch-icon)', r'\1="../../\2', h)  # ../index.html zostaje → strona główna w tym języku
    h = h.replace(f"{site}/e/{name}", f"{site}/{lang}/e/{name}")
    return translate_fixed(h, lang)


def translate_fixed(h: str, lang: str) -> str:
    F = FIXED[lang]
    for k in sorted(F, key=len, reverse=True):
        if k in ("Until", "Free", "FREE", "options", "updated"):
            continue
        h = h.replace(k, F[k])
    h = re.sub(r'(<span class="pill">)([^<]+)(</span>)', lambda m: m.group(1) + CAT[lang].get(m.group(2), m.group(2)) + m.group(3), h)
    ROW = {"ar": {"When": "متى", "Where": "أين", "Price": "السعر"}, "ru": {"When": "Когда", "Where": "Где", "Price": "Цена"}}[lang]
    h = re.sub(r'(<p class="row"><b>)(When|Where|Price)(</b>)', lambda m: m.group(1) + ROW[m.group(2)] + m.group(3), h)
    h = re.sub(r'(<p class="row"><b>[^<]*</b> )Free(</p>)', lambda m: m.group(1) + F["Free"] + m.group(2), h)
    return _dates(h, lang)


def hreflang(name: str, site: str) -> str:
    out = [f'<link rel="alternate" hreflang="en" href="{site}/{name}">', f'<link rel="alternate" hreflang="x-default" href="{site}/{name}">']
    out += [f'<link rel="alternate" hreflang="{l}" href="{site}/{l}/{name}">' for l in LANGS]
    return "\n".join(out)


def switcher(lang: str, name: str, entry: bool = False) -> str:
    """Przełącznik języka pod nagłówkiem: ta sama strona w innym języku (entry=True: strona wpisu w e/)."""
    links = []
    for l in ("en",) + LANGS:
        if l == lang:
            links.append(f"<b>{LANG_NAME[l]}</b>")
            continue
        if entry:
            href = f"../{l}/e/{name}" if lang == "en" else (f"../../e/{name}" if l == "en" else f"../../{l}/e/{name}")
        else:
            href = (f"{l}/{name}" if l != "en" else name) if lang == "en" else (f"../{name}" if l == "en" else f"../{l}/{name}")
        links.append(f'<a href="{href}" hreflang="{l}">{LANG_NAME[l]}</a>')
    # 5.12 Bartosz: przełącznik wyraźny, jako przyciski nad nagłówkiem
    return ('<nav class="langs" aria-label="Language">' + "".join(links) + "</nav>"
            "<style>.langs{display:flex;justify-content:flex-end;gap:8px;margin:0 0 10px}"
            ".langs a,.langs b{display:inline-block;padding:6px 14px;border-radius:999px;font-size:14px;font-weight:700;text-decoration:none;border:1.5px solid #4A6AA6}"
            ".langs a{color:#B7CEFF;background:#192E53}.langs b{color:#112141;background:#8FB4FF;border-color:#8FB4FF}</style>")
