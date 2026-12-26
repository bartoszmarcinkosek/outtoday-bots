"""Test sekcji sprzedaży z raportu tygodniowego. Log publiczny: tylko długość i czy odczyt się udał, bez liczb i kwot."""
import weekly_report as W
h = W.tiqets_sales()
print("SA|sekcja|", "BŁĄD" if "nie udało" in h or "brak klucza" in h else "OK", "|zawiera okres", W.WEEK in h)
r = __import__("requests").get("https://api.tiqets.com/v2/products/1111392", timeout=60, headers={"Authorization": "Token " + __import__("os").environ["TIQETS_API_TOKEN"].strip()}, params={"lang": "en"})
print("SA|nazwa oferty|", r.status_code, (r.json().get("product") or {}).get("title"))
