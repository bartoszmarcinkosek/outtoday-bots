"""OutToday – strażnik harmonogramu (11.12.2026, Bartosz: „to się nie może zdarzać, napraw na zawsze”).

Harmonogram GitHuba (cron) bywa spóźniony o godziny albo pomija przebieg. Ten skrypt co noc sprawdza KAŻDY bot,
który ma działać sam, i:
  - jeśli nie ruszył w swoim oknie – uruchamia go od razu (workflow_dispatch z właściwymi ustawieniami) → WD|START,
  - jeśli ostatni przebieg skończył się błędem – zgłasza → WD|FAIL,
  - boty płatne bez stałej zgody i zakazane (hotels, gpt-images, verify, hours-find) – nigdy nie uruchamia.
Uruchamiają go: quality-daily (Cloudflare, ~02:30 Dubaj) i zapasowo cron GitHuba (watchdog.yml). Bez AI, koszt zero.
Linie WD| trafiają do audit/quality_report.txt i do porannego przeglądu.
"""
from __future__ import annotations

import datetime as dt
import os
import sys

import requests

REPO = os.environ.get("GITHUB_REPOSITORY", "bartoszmarcinkosek/outtoday-bots")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
H = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}
DRY = os.environ.get("WD_DRY") == "1"

DUBAI = dt.timezone(dt.timedelta(hours=4))
now = dt.datetime.now(dt.timezone.utc)
dow = now.astimezone(DUBAI).weekday()  # 0 = poniedziałek … 6 = niedziela
dom = now.astimezone(DUBAI).day

# (plik, co ile godzin najpóźniej, dni tygodnia w Dubaju (0=pn…6=nd) albo None = codziennie, dzień miesiąca, ustawienia uruchomienia)
DAY = 26          # codzienny bot: alarm, jeśli ostatni start był ponad 26 h temu
WEEK = 7 * 24 + 8
MONTH = 32 * 24
PLAN = [
    ("events-bot.yml", DAY, None, None, {"dry_run": "false"}),
    ("instagram.yml", DAY, None, None, {"dry_run": "false", "limit": "500"}),
    ("content-ai-check.yml", DAY, None, None, {"recheck": "200"}),
    ("nightly-check.yml", DAY, None, None, {}),
    ("geocode.yml", DAY, None, None, {}),
    ("newsletters.yml", DAY, None, None, {"dry_run": "false"}),
    ("photo-ai-check.yml", DAY, None, None, {}),
    ("fill-desc.yml", DAY, None, None, {"nightly": "true"}),
    ("price-finder.yml", DAY, None, None, {"nightly": "true"}),
    ("ig-time.yml", DAY, None, None, {"dry_run": "false"}),
    ("inbox-digest.yml", DAY, None, None, {}),
    ("app-errors.yml", DAY, None, None, {}),
    ("backup.yml", WEEK, {5, 6}, None, {}),
    ("board-tours.yml", WEEK, {3, 4}, None, {}),
    ("pin-verify.yml", WEEK, {2, 3}, None, {}),
    ("source-repair.yml", WEEK, {5, 6}, None, {}),
    ("deal-check.yml", WEEK, {5, 6}, None, {}),
    ("weekly-report.yml", WEEK, {6, 0}, None, {}),
    ("event-hints.yml", WEEK, {6, 0}, None, {"dry_run": "false"}),
    ("hours-google.yml", WEEK, {6, 0}, None, {}),
    ("hours.yml", WEEK, {6, 0}, None, {"dry_run": "false"}),
    ("geo-pages.yml", WEEK, {6, 0}, None, {}),
    ("coverage.yml", 4 * 24, None, None, {}),          # nd i śr
    ("cleanup-past.yml", MONTH, None, {1, 2}, {}),
    ("hints.yml", MONTH, None, {1, 2}, {"dry_run": "false"}),
]
NEVER = {"hotels.yml", "verify.yml", "hours-find.yml", "gpt-images.yml", "time-finder.yml", "place-links.yml"}


def runs(wf: str) -> list[dict]:
    r = requests.get(f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/runs", headers=H, params={"per_page": 15}, timeout=30)
    # 12.12.2026: ręczne próby (dry_run, tytuł z „(próba)”) nie liczą się jako przebieg – 11.12 dwie próby Instagrama
    # ukryły to, że nocny przebieg nie wystartował.
    return [x for x in (r.json().get("workflow_runs", []) if r.ok else []) if "próba" not in (x.get("display_title") or "")]


def start(wf: str, inputs: dict) -> bool:
    if DRY:
        return True
    r = requests.post(f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/dispatches", headers=H,
                      json={"ref": "main", "inputs": inputs}, timeout=30)
    if r.status_code == 422 and inputs:  # wejście nieznane temu workflowowi – spróbuj bez ustawień
        r = requests.post(f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/dispatches", headers=H,
                          json={"ref": "main"}, timeout=30)
    return r.status_code == 204


started = failed = ok = 0
for wf, max_h, days, mdays, inputs in PLAN:
    assert wf not in NEVER
    rs = runs(wf)
    last = rs[0] if rs else None
    age = (now - dt.datetime.fromisoformat(last["created_at"].replace("Z", "+00:00"))).total_seconds() / 3600 if last else 1e9
    busy = bool(last and last["status"] in ("queued", "in_progress", "waiting", "pending"))
    if last and last["status"] == "completed" and last["conclusion"] not in ("success", "skipped", "cancelled"):
        failed += 1
        print(f"WD|FAIL|{wf}|{last['conclusion']}|{last['created_at'][:16]}|{last['html_url']}")
    late = last is not None  # bot, który jeszcze nigdy nie działał, startujemy tylko w jego dniu
    due = age > max_h and (days is None or dow in days or (late and age > max_h + 48)) and (mdays is None or dom in mdays or (late and age > max_h + 72))
    if due and not busy:
        okk = start(wf, inputs)
        started += 1
        print(f"WD|START|{wf}|ostatni start {age:.0f} h temu|{'uruchomiony' if okk else 'NIE UDAŁO SIĘ URUCHOMIĆ'}")
    else:
        ok += 1
print(f"WD|SUMMARY|w porządku {ok}|uruchomione teraz {started}|z błędem {failed}")
sys.exit(0)
