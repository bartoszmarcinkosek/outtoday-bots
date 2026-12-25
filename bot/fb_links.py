"""Znajduje strony Facebooka podane na oficjalnych stronach miejsc i organizatorów. Tylko odczyt."""
import re, concurrent.futures as cf, requests
SITES = """Visit Dubai|https://www.visitdubai.com/en/
Visit Abu Dhabi|https://visitabudhabi.ae/en
Visit Sharjah|https://www.visitsharjah.com/
Visit Ras Al Khaimah|https://visitrasalkhaimah.com/
Visit Ajman|https://visitajman.ae/
Fujairah Tourism|https://fujairahtourism.ae/
Experience Abu Dhabi culture|https://dct.gov.ae/en/
Dubai Culture|https://dubaiculture.gov.ae/en
Dubai Opera|https://www.dubaiopera.com/en-US/home
Coca-Cola Arena|https://www.coca-cola-arena.com/
Etihad Arena|https://www.etihadarena.ae/en/
Expo City Dubai|https://www.expocitydubai.com/en/
Global Village|https://www.globalvillage.ae/en
Alserkal Avenue|https://alserkal.online/
Jameel Arts Centre|https://jameelartscentre.org/
Louvre Abu Dhabi|https://www.louvreabudhabi.ae/en
Manarat Al Saadiyat|https://manaratalsaadiyat.ae/en/
Cultural Foundation|https://culturalfoundation.ae/en
Yas Island|https://www.yasisland.com/en
Yas Marina Circuit|https://www.yasmarinacircuit.com/en
SeaWorld Yas Island|https://www.seaworldabudhabi.com/en
Ferrari World|https://www.ferrariworldabudhabi.com/en
Saadiyat Island|https://www.saadiyatisland.ae/
Al Qana|https://alqana.ae/
Sheikh Zayed Festival|https://www.zayedfestival.ae/en/
Abu Dhabi Festival|https://www.abudhabifestival.ae/
Umsiyat ADMAF|https://www.admaf.org/
Berklee Abu Dhabi|https://berkleeabudhabi.berklee.edu/
NYUAD Arts Center|https://www.nyuad-artscenter.org/en_US/
ADNEC|https://www.adnec.ae/en
Zayed Sports City|https://www.zsc.ae/
Al Ain Zoo|https://www.alainzoo.ae/en
Al Ain Adventure|https://www.alainadventure.com/
Sharjah Museums|https://www.sharjahmuseums.ae/en-US
Sharjah Art Foundation|https://sharjahart.org/
Sharjah Book Authority|https://sba.gov.ae/en
Discover Shurooq|https://discovershurooq.ae/
Al Qasba|https://alqasba.ae/
Al Majaz Waterfront|https://almajaz.ae/
Al Noor Island|https://alnoorisland.ae/
Expo Centre Sharjah|https://www.expo-centre.ae/
Jebel Jais|https://visitjebeljais.com/
Al Hamra|https://www.alhamra.ae/
Al Marjan Island|https://www.almarjanisland.com/
RAK Half Marathon|https://www.therakhalfmarathon.com/
RAK Art|https://www.rakart.ae/
Dreamland Aqua Park|https://www.dreamlanduae.com/
Platinumlist|https://platinumlist.net/
Virgin Megastore Tickets|https://tickets.virginmegastore.me/
Live Nation Middle East|https://www.livenation.me/
Time Out Dubai|https://www.timeoutdubai.com/
Time Out Abu Dhabi|https://www.timeoutabudhabi.com/
What's On|https://whatson.ae/
Yalla Abu Dhabi|https://yallaabudhabi.ae/
Ripe Market|https://www.ripeme.com/
Dubai World Trade Centre|https://www.dwtc.com/en/
The Laughter Factory|https://www.thelaughterfactory.com/
Dubomedy|https://www.dubomedy.com/
The Courtyard Playhouse|https://www.courtyardplayhouse.com/
Theatre by QE2|https://www.theatrebyqe2.com/
La Perle|https://www.laperle.com/en
Dubai Fitness Challenge|https://www.dubaifitnesschallenge.com/
Dubai Marathon|https://www.dubaimarathon.org/
ADNOC Abu Dhabi Marathon|https://www.adnocabudhabimarathon.com/
Premier Online|https://www.premieronline.com/
Hopasports|https://www.hopasports.com/
Race ME Events|https://www.race-me-events.com/
Dubai Sports Council|https://www.dubaisc.ae/en
Dubai Safari Park|https://dubaisafari.ae/
Dubai Parks and Resorts|https://www.dubaiparksandresorts.com/en
OliOli|https://olioli.ae/
Hatta|https://www.visithatta.com/en
Alliance Francaise Dubai|https://www.afdubai.org/en/
Alliance Francaise Abu Dhabi|https://www.af-aboudabi.net/en/
McGettigan's|https://www.mcgettigans.com/
Barasti|https://www.barastibeach.com/
The Irish Village|https://theirishvillage.com/
Museum of the Future|https://museumofthefuture.ae/en
Dubai Frame|https://www.dubaiframe.ae/
Dubai Miracle Garden|https://www.dubaimiraclegarden.com/
Art Dubai|https://www.artdubai.ae/
Emirates Lit Fest|https://www.emirateslitfest.com/
Dubai Garden Glow|https://www.dubaigardenglow.com/""".splitlines()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
BAD = re.compile(r"facebook\.com/(tr\b|sharer|share\b|plugins|dialog|v\d|policy|help|2008|legal|login|privacy)", re.I)
def one(l):
    n, u = l.split("|")
    try:
        r = requests.get(u, headers=UA, timeout=25); h = r.text.replace("\\/", "/")
    except Exception as e:
        return n, type(e).__name__, []
    f = []
    for m in re.findall(r"(?:www\.|m\.|web\.)?facebook\.com/[^\"'\s<>\\)]+", h):
        if not BAD.search(m):
            m = re.sub(r"^(www|m|web)\.", "", m)
            m = m if "profile.php" in m else m.split("?")[0]
            m = m.rstrip("/&;,")
            if m not in f: f.append(m)
    return n, r.status_code, f[:5]
with cf.ThreadPoolExecutor(8) as ex:
    for n, s, f in ex.map(one, SITES): print("FBL", n, "|", s, "|", ", ".join(f))
print("FBL-KONIEC")
