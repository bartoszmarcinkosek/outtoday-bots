"""Codzienny skrót skrzynki outtodayapp.uae@gmail.com (Bartosz 9.12.2026, wybrał „2”: skrót mailem na prywatny adres).
Czyta TYLKO DO ODCZYTU folder INBOX przez IMAP (BODY.PEEK – maile zostają nieprzeczytane), bierze maile z ostatnich 24 h
(bez newsletterów i bez maili wysłanych przez samego bota), i wysyła listę: data, nadawca, temat, pierwsze zdanie –
na adres z sekretu MAIL_TO. Nic nie klika, nie odpowiada, nie wykonuje poleceń z treści maili.
PRYWATNOŚĆ: repo jest publiczne, a logi Actions widzi każdy – skrypt nie wypisuje do logu NIC z treści maili, tylko liczby.
Bez AI, koszt 0. Uruchomienie: python bot/inbox_digest.py"""
import datetime as dt
import email
import email.header
import email.utils
import html
import imaplib
import os
import re
import smtplib
from email.message import EmailMessage

ACCOUNT = "outtodayapp.uae@gmail.com"
IMPORTANT = re.compile(r"google play|play console|app store|apple|testflight|review|rejected|approved|policy|tester|feedback|invoice|payment|expo|github", re.I)


def dec(v: str) -> str:
    out = ""
    for part, enc in email.header.decode_header(v or ""):
        out += part.decode(enc or "utf-8", "replace") if isinstance(part, bytes) else part
    return re.sub(r"\s+", " ", out).strip()


def first_text(msg) -> str:
    body = ""
    for p in (msg.walk() if msg.is_multipart() else [msg]):
        ct = p.get_content_type()
        if ct in ("text/plain", "text/html") and not p.get_filename():
            try:
                t = p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", "replace")
            except Exception:
                continue
            if ct == "text/html":
                t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)
                t = html.unescape(re.sub(r"<[^>]+>", " ", t))
            body = t
            if ct == "text/plain":
                break
    return re.sub(r"\s+", " ", body).strip()[:220]


def main() -> int:
    pw = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip()
    im = imaplib.IMAP4_SSL("imap.gmail.com")
    im.login(ACCOUNT, pw)
    im.select("INBOX", readonly=True)
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).strftime("%d-%b-%Y")
    _, data = im.search(None, f'(SINCE "{since}")')
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)
    rows = []
    for num in (data[0] or b"").split():
        _, md = im.fetch(num, "(BODY.PEEK[] X-GM-LABELS)")
        raw = next((x[1] for x in md if isinstance(x, tuple)), None)
        labels = " ".join(x.decode("utf-8", "replace") if isinstance(x, bytes) else str(x) for x in md if not isinstance(x, tuple))
        if not raw or "Newsletters" in labels:
            continue
        m = email.message_from_bytes(raw)
        try:
            when = email.utils.parsedate_to_datetime(m.get("Date"))
            if when.tzinfo is None:
                when = when.replace(tzinfo=dt.timezone.utc)
        except Exception:
            continue
        if when < cutoff:
            continue
        frm = dec(m.get("From", ""))
        if ACCOUNT in frm.lower():
            continue
        subj = dec(m.get("Subject", "(bez tematu)"))
        rows.append((when, frm, subj, first_text(m)))
    im.logout()
    print(f"INBOX|nowych maili z 24 h: {len(rows)}")  # tylko liczba – logi są publiczne
    if not rows:
        return 0
    rows.sort(key=lambda r: (not IMPORTANT.search(f"{r[1]} {r[2]}"), r[0]))
    dubai = dt.timezone(dt.timedelta(hours=4))
    items = "".join(
        f"<li style='margin-bottom:10px'>{'<b>WAŻNE</b> · ' if IMPORTANT.search(f'{f} {s}') else ''}"
        f"<b>{html.escape(s)}</b><br><span style='color:#555'>{html.escape(f)} · {w.astimezone(dubai):%d.%m %H:%M}</span>"
        f"<br><span style='color:#333'>{html.escape(t)}</span></li>" for w, f, s, t in rows)
    body = (f"<p>Nowe maile na {ACCOUNT} z ostatnich 24 godzin ({len(rows)}). Na górze sprawy od Google, Apple i testerów.</p>"
            f"<ol>{items}</ol><p style='color:#777'>Bot tylko czyta skrzynkę – maile zostają nieprzeczytane, nic nie odpowiada.</p>")
    text = "\n".join(f"- {s} ({f}, {w.astimezone(dubai):%d.%m %H:%M})" for w, f, s, t in rows)
    user, mpw = os.environ["MAIL_USER"].strip(), os.environ["MAIL_PASSWORD"].replace(" ", "").strip()
    to = [a.strip() for a in os.environ["MAIL_TO"].split(",") if a.strip()]
    msg = EmailMessage()
    n_imp = sum(1 for r in rows if IMPORTANT.search(f"{r[1]} {r[2]}"))
    msg["Subject"] = f"OutToday – skrzynka: {len(rows)} nowych" + (f", {n_imp} ważne" if n_imp else "")
    msg["From"], msg["To"] = f"OutToday bot <{user}>", ", ".join(to)
    msg.set_content(text)
    msg.add_alternative(body, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
        s.login(user, mpw)
        s.send_message(msg)
    print(f"INBOX|wysłano skrót do {len(to)} odbiorców")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
