"""Czy obecne klucze Tiqets i Viator (sandbox) mają odczyt sprzedaży. Logi są publiczne: tylko kody HTTP, nazwy pól i to, czy lista jest pusta – bez kwot i danych zamówień."""
import os, re, requests
def show(name, r, keys):
    t = r.text or ""
    for k in keys:
        if k: t = t.replace(k, "***")
    try: j = r.json()
    except Exception: j = None
    print(f"SA|{name}|HTTP {r.status_code}|pola", sorted(j) if isinstance(j, dict) else type(j).__name__)
    if not r.ok: print("SA|błąd|", re.sub(r"\s+", " ", t)[:250]); return
    if isinstance(j, dict):
        for k, v in j.items():
            if isinstance(v, list): print(f"SA|{name}|{k}|", "pusta lista" if not v else "są wpisy, pola: " + str(sorted(v[0]) if isinstance(v[0], dict) else ""))
T = (os.environ.get("TIQETS_API_TOKEN") or "").strip(); V = (os.environ.get("VIATOR_SANDBOX_KEY") or "").strip()
print("SA|klucze|tiqets", bool(T), "|viator sandbox", bool(V))
if T:
    H = {"Authorization": "Token " + T, "User-Agent": "OutToday", "Accept": "application/json"}
    for p in ("orders", "orders?page_size=1", "reports/orders", "refunds"):
        try: show("tiqets " + p, requests.get("https://api.tiqets.com/v2/" + p, headers=H, timeout=60), [T])
        except Exception as e: print("SA|tiqets", p, type(e).__name__)
if V:
    H = {"exp-api-key": V, "Accept": "application/json;version=2.0", "Accept-Language": "en-US"}
    for host in ("api.sandbox.viator.com", "api.viator.com"):
        try: show("viator " + host, requests.get(f"https://{host}/partner/bookings/modified-since", headers=H, params={"count": 1}, timeout=60), [V])
        except Exception as e: print("SA|viator", host, type(e).__name__)
