"""Tylko odczyt: pełny tekst PDF z harmonogramem Emirati Film Month (Cultural Foundation). Linie: PS|status|bajty  PT|tekst"""
import re, subprocess, sys, io
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pypdf"], check=False)
import requests
from pypdf import PdfReader
u = "https://culturalfoundation.ae/-/media/cf/cf-documents/emirati-film-month---film-schedule.pdf?rev=180e20d6c6f34a4996c678099a71a29f"
r = requests.get(u, timeout=90, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"})
print(f"PS|{r.status_code}|{len(r.content)}")
for i, pg in enumerate(PdfReader(io.BytesIO(r.content)).pages):
    for line in (pg.extract_text() or "").splitlines():
        if line.strip():
            print(f"PT|{i+1}|{line.strip()}")
