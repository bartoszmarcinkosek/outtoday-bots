"""Tylko odczyt: jacy nadawcy przysyłają maile do folderu Newsletters (outtodayapp.uae@gmail.com) i których
z listy notes/newslettery-recznie.html brakuje. Bez AI, bez zapisu, bez treści maili (tylko domeny, liczby, daty)."""
import collections
import datetime as dt
import email
import email.utils
import imaplib
import os

ACCOUNT = "outtodayapp.uae@gmail.com"
DAYS = int(os.environ.get("DAYS", "60"))
# oczekiwane (lista ręcznych zapisów + zapisane automatycznie) – słowa kluczowe szukane w domenie i nazwie nadawcy
EXPECTED = {
    "Jumeirah": ["jumeirah"], "McGettigan's": ["mcgettigan"], "The Blacksmith": ["blacksmith"], "Bar du Port": ["barduport", "bar du port"],
    "Soluna Beach Club": ["soluna"], "JamJars": ["jamjar"], "Ting Irie": ["tingirie", "ting irie"], "Grand Cosmopolitan": ["cosmopolitan"],
    "Millennium Hotels": ["millennium"], "Saadiyat Beach Club": ["saadiyatbeach", "saadiyat beach"], "Kai Beach": ["kaibeach", "kai beach"],
    "Al Maya Island": ["almaya", "al maya"], "Viya Golf": ["viya", "yaslinks", "yas links"], "Sandy Beach Fujairah": ["sandybeach", "sandy beach"],
    "Dubai Golf": ["dubaigolf", "dubai golf"], "Surf Club": ["surfclub", "surf club"], "The Lighthouse": ["lighthouse"], "Del Mar": ["delmar", "del mar"],
    "Gitano": ["gitano"], "Hutong": ["hutong"], "Zoya": ["zoya"], "HMH (Coral, Bahi)": ["hmh", "coral", "bahi"], "Mirage Bab Al Bahr": ["babalbahr", "bab al bahr", "mirage"],
    "Naäma": ["naama", "naäma"], "BM Hotels": ["bmhotels", "bm hotels"],
}

M = imaplib.IMAP4_SSL("imap.gmail.com")
M.login(ACCOUNT, os.environ["GMAIL_APP_PASSWORD"])
M.select('"Newsletters"', readonly=True)
since = (dt.date.today() - dt.timedelta(days=DAYS)).strftime("%d-%b-%Y")
_, data = M.search(None, "SINCE", since)
ids = data[0].split()
cnt = collections.Counter()
last = {}
names = {}
for i in ids:
    _, d = M.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM DATE)])")
    h = email.message_from_bytes(d[0][1])
    name, addr = email.utils.parseaddr(h.get("From", ""))
    dom = addr.split("@")[-1].lower()
    cnt[dom] += 1
    names.setdefault(dom, str(email.header.make_header(email.header.decode_header(name)))[:40] if name else "")
    try:
        dd = email.utils.parsedate_to_datetime(h.get("Date")).date().isoformat()
        last[dom] = max(last.get(dom, ""), dd)
    except Exception:
        pass
print(f"Maili w Newsletters z {DAYS} dni: {len(ids)}, nadawców (domen): {len(cnt)}")
for dom, n in cnt.most_common():
    print(f"  {n:4d}  ostatni {last.get(dom, '?')}  {dom}  ({names.get(dom, '')})")
hay = " ".join(f"{d} {names.get(d, '')}".lower() for d in cnt)
print("\nZ listy oczekiwanych – BRAK maili:")
for k, kws in EXPECTED.items():
    if not any(kw in hay for kw in kws):
        print("  -", k)
print("\nZ listy oczekiwanych – są:")
for k, kws in EXPECTED.items():
    if any(kw in hay for kw in kws):
        print("  +", k)
