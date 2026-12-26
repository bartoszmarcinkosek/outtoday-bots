"""Tygodniowy raport dla właściciela – zbiera liczby skryptami, pisze je modelem przez API (Sonnet), wysyła e-mailem.
Zastępuje części 1–5 niedzielnego zadania Claude (decyzja właściciela 1.12.2026). Nie poprawia kart – to robi kontrola 03:07.
Użycie: python3 bot/weekly_report.py   (ANTHROPIC_API_KEY, SUPABASE_*, MAIL_*, GH_TOKEN; SEND=0 = bez e-maila)"""
import datetime as dt, glob, json, os, re, subprocess, sys
import anthropic

MODEL = os.environ.get("BOT_MODEL", "claude-sonnet-5-5")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
TODAY = dt.datetime.now(dt.timezone.utc).astimezone(dt.timezone(dt.timedelta(hours=4))).date()
WEEK = (TODAY - dt.timedelta(days=7)).isoformat()


def run(cmd, limit=5000, timeout=900):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "") + (("\n" + r.stderr[-400:]) if r.returncode else "")
    except Exception as e:
        out = f"BŁĄD {e}"
    return out.strip()[:limit]


def lines(path):
    try:
        return open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return []


def week_counts():
    out = {}
    for pat in ("review", "qc", "weekend", "content-fix", "tester", "upcoming", "filters", "missing"):
        n_files = rej = upd = 0
        for f in glob.glob(f"manual/{pat}-*.json"):
            m = re.search(r"(\d{4}-\d{2}-\d{2})", f)
            if not m or m.group(1) < WEEK:
                continue
            n_files += 1
            try:
                d = json.load(open(f, encoding="utf-8"))
            except Exception:
                continue
            for k, v in d.items():
                if isinstance(v, list):
                    if k.startswith("reject") or k.startswith("hide"):
                        rej += len(v)
                    elif k.startswith("update") or k == "fix_ids":
                        upd += len(v)
        out[pat] = f"plików {n_files}, odrzuconych/ukrytych {rej}, poprawionych {upd}"
    return out


def audit_counts():
    st = {"fixed": 0, "false": 0, "unsure": 0, "open": 0}
    for l in lines("audit/content_issues.txt"):
        p = [x.strip() for x in l.split("|")]
        if len(p) >= 4 and p[0] >= WEEK and p[-1] in st:
            st[p[-1]] += 1
    nt = sum(1 for l in lines("audit/notime_checked.txt") if l[:10] >= WEEK and l.rstrip().endswith("set"))
    rv = json.load(open("audit/reviewed.json")) if os.path.exists("audit/reviewed.json") else {}
    dv = json.load(open("audit/deal_verified.json")) if os.path.exists("audit/deal_verified.json") else {}
    pm = json.load(open("audit/photo_map.json")) if os.path.exists("audit/photo_map.json") else {}
    icons = {}
    for k, v in pm.items():
        if not v or v == "-":
            icons[k.split(":")[0]] = icons.get(k.split(":")[0], 0) + 1
    lk = sum(1 for l in lines("audit/quality_report.txt") if l.startswith("LK|"))
    return {"content_issues_7d": st, "godziny_ustawione_7d": nt, "reviewed_7d": sum(1 for v in rv.values() if str(v) >= WEEK),
            "deals_porownane_7d": sum(1 for v in dv.values() if str(v) >= WEEK), "deals_porownane_razem": len(dv),
            "karty_z_ikonka": icons, "kart_ze_zdjeciem_map": len(pm), "linki_LK_w_raporcie": lk}


def gh_runs():
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    base = f"repos/{os.environ.get('GITHUB_REPOSITORY', 'bartoszmarcinkosek/outtoday-bots')}/actions/runs?per_page=1&created=>={since}"
    return {"wszystkie": run(f"gh api '{base}' --jq .total_count"), "nieudane": run(f"gh api '{base}&status=failure' --jq .total_count")}


def tiqets_sales():
    """Sprzedaż z linków Tiqets z ostatnich 7 dni (26.12.2026, zgoda Bartosza). KWOTY TYLKO DO E-MAILA:
    repo, notes/ i logi są publiczne, więc wyniku nie wolno drukować, zapisywać ani podawać modelowi."""
    import html
    import requests
    key = (os.environ.get("TIQETS_API_TOKEN") or "").strip()
    if not key:
        return "<h3>Sprzedaż z linków partnerskich</h3><p>Tiqets: brak klucza, nie sprawdzono.</p>"
    try:
        rows, page, total = [], 1, None
        while total is None or (len(rows) < total and page < 20):
            r = requests.get("https://api.tiqets.com/v2/reports/orders", timeout=60,
                             headers={"Authorization": "Token " + key, "Accept": "application/json", "User-Agent": "OutToday"},
                             params={"start_date": WEEK, "end_date": TODAY.isoformat(), "page_size": 100, "page": page})
            r.raise_for_status()
            j = r.json()
            if not j.get("success"):
                raise ValueError("success=false")
            got = j["orders"]
            total = (j.get("pagination") or {}).get("total") or len(got)
            rows += got
            page += 1
            if not got:
                break
        if len(rows) < total:
            raise ValueError("niepełna lista")
        names, money, items = {}, {}, {}
        for o in rows:
            pid, cur = str(o.get("product_id")), o.get("currency") or "?"
            if pid not in names:
                x = requests.get(f"https://api.tiqets.com/v2/products/{pid}", timeout=60, params={"lang": "en"},
                                 headers={"Authorization": "Token " + key, "Accept": "application/json", "User-Agent": "OutToday"})
                names[pid] = ((x.json().get("product") or {}).get("title") if x.ok else None) or f"oferta nr {pid}"
            m = money.setdefault(cur, [0.0, 0.0])
            m[0] += float(o.get("sale_order_value_incl_vat") or 0)
            m[1] += float(o.get("commission_excl_vat") or 0)
            items[names[pid]] = items.get(names[pid], 0) + 1
        out = f"<h3>Sprzedaż z linków partnerskich</h3><p>Tiqets, od {WEEK} do {TODAY}: zamówień {len(rows)}."
        out += "".join(f" Wartość {a:.2f} {html.escape(c)}, prowizja {b:.2f} {html.escape(c)}." for c, (a, b) in money.items()) + "</p>"
        if items:
            out += "<ul>" + "".join(f"<li>{html.escape(n)}: {c}</li>" for n, c in sorted(items.items(), key=lambda t: -t[1])) + "</ul>"
        return out + "<p>Bez zwrotów. Platinumlist, Viator i GetYourGuide trzeba sprawdzić w ich panelach.</p>"
    except Exception as e:
        print("Tiqets: nie udało się odczytać sprzedaży", type(e).__name__)
        return "<h3>Sprzedaż z linków partnerskich</h3><p>Tiqets: nie udało się odczytać danych w tym tygodniu.</p>"


def main():
    data = {}
    for name, n in (("diag_gaps", 6000), ("diag_source_found", 5000), ("diag_stats", 5000), ("diag_search0", 2500),
                    ("sanity", 3000), ("diag_costs", 2500), ("diag_retention", 2000), ("diag_balance", 2500), ("diag_today", 800)):
        data[name] = run(f"python3 bot/{name}.py", n)
    data["manual_7d"] = week_counts()
    data["audit"] = audit_counts()
    data["github_runs_7d"] = gh_runs()
    data["coverage_tail"] = "\n".join(lines("audit/coverage.txt")[-40:])
    data["weekly_stats_prev"] = "\n".join(lines("audit/weekly_stats.txt")[-4:])
    data["alarms_7d"] = [f for f in glob.glob("notes/alarm-*.html") if (re.search(r"(\d{4}-\d{2}-\d{2})", f) or [0, "0"])[1] >= WEEK]
    system = ("Piszesz tygodniowy raport o aplikacji OutToday (wydarzenia, oferty i miejsca w ZEA) dla właściciela, Bartosza. "
              "Po polsku, prostym językiem, krótko, do czytania na telefonie. Opierasz się WYŁĄCZNIE na danych poniżej – nic nie zgaduj; "
              "czego w danych nie ma, tego nie podawaj. Format: czysty HTML (h3, ul, li, p; bez stylów), do ~40 linii, sekcje: "
              "1) Tydzień w liczbach (odrzucone/poprawione, kontrola treści: poprawione/fałszywe/niepewne/otwarte, godziny uzupełnione, oferty porównane ze źródłem, przebiegi GitHub i ile nieudanych, koszt API jeśli jest w danych), "
              "2) Linki (liczba LK w nocnym raporcie), 3) Zdjęcia (karty z ikonką), "
              "4) Czego brakuje (emiraty i dni bez wydarzeń z GD/GZ, puste kategorie, pokrycie list wzorcowych w porównaniu z poprzednim tygodniem, źródła z diag_source_found: ile daje nowe, ile tylko duplikaty (to w porządku – to samo wydarzenie przyszło z innego źródła), ile ma błąd/blokadę; wymień do 8 z błędem 404/403/pustą stroną, które NIE są zablokowane robots.txt (te czytamy przez Instagram)), "
              "5) Jak ludzie używają apki (z diag_retention: nowe instalacje, powroty D1/D7/D30 i aktywni dziennie – to najważniejsze liczby, podaj je na początku sekcji; otwarcia dziennie, najczęstsze zakładki, miasta, kategorie, udostępnienia, mapy, filtry, wyszukiwania bez wyników) i 1–2 praktyczne wnioski, "
              "5b) Równowaga oferty (z diag_balance: udział emiratów, kategorii, darmowe/płatne i największego źródła; wskaż, co jest wyraźnie niedoreprezentowane, np. małe emiraty, darmowe, community), "
              "6) Najwyżej 3 rzeczy do decyzji właściciela (tylko jeśli dane naprawdę na nie wskazują). "
              "Po raporcie dodaj dokładnie dwie sekcje oddzielone liniami: "
              "'=====STATS=====' i jedna linia 'RRRR-MM-DD | opens N | items N | top tab | top city | top category' (z danych diag_stats; brakujące wartości = '?'), "
              "oraz '=====GAPS=====' i do 3 linii 'RRRR-MM-DD | <emirat> | <czego brakuje>' (najważniejsze luki z GD/GC/GZ).")
    client = anthropic.Anthropic()
    msg = client.messages.create(model=MODEL, max_tokens=16000, system=system,
                                 messages=[{"role": "user", "content": f"Dziś {TODAY}. Dane:\n" + json.dumps(data, ensure_ascii=False)[:60000]}])
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
    print(f"MODEL stop={msg.stop_reason} blocks={[getattr(b, 'type', '?') for b in msg.content]} chars={len(text)} in={msg.usage.input_tokens} out={msg.usage.output_tokens}")
    body, stats, gaps = text, "", ""
    if "=====GAPS=====" in body:
        body, gaps = body.split("=====GAPS=====", 1)
    if "=====STATS=====" in body:
        body, stats = body.split("=====STATS=====", 1)
    body = re.sub(r"^```(?:html)?|```$", "", body.strip(), flags=re.M).strip()
    if stats.strip():
        open("audit/weekly_stats.txt", "a", encoding="utf-8").write(stats.strip().splitlines()[0] + "\n")
    gl = [l.strip() for l in gaps.strip().splitlines() if re.match(r"\d{4}-\d{2}-\d{2} \|", l.strip())][:3]
    if gl:
        old = lines("audit/gaps.txt")
        open("audit/gaps.txt", "w", encoding="utf-8").write("\n".join((old + gl)[-30:]) + "\n")
    os.makedirs("notes", exist_ok=True)
    path = f"notes/weekly-{TODAY}.html"
    open(path, "w", encoding="utf-8").write(f"<html><body>{body}</body></html>")
    if os.environ.get("SEND", "1") != "0":
        sys.path.insert(0, os.path.dirname(__file__))
        import digest
        mail = body + tiqets_sales()  # tylko e-mail: plik w notes/ i log niżej zostają bez kwot
        digest.send(f"OutToday: raport tygodniowy {TODAY}", f"<html><body>{mail}</body></html>", re.sub(r"<[^>]+>", " ", mail))
    print(body[:3000])


if __name__ == "__main__":
    main()
