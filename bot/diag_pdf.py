"""Tylko odczyt: pobiera PDF (PDF_URL) i wypisuje fragmenty tekstu wokół słów z PDF_KW."""
import os, re, subprocess, sys, io
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pypdf"], check=False)
import requests
from pypdf import PdfReader
u = os.environ.get("PDF_URL") or "https://www.anantara.com/uploads/minor/anantara/documents/anantara-the-palm-dubai-resort/dining/festive-2026/anantara_the_palm_dubai_resort_festive_brochure_2026_digital.pdf"
kw = os.environ.get("PDF_KW") or "Santa"
r = requests.get(u, timeout=90, headers={"User-Agent": "Mozilla/5.0 (OutToday bot; contact outtodayapp.uae@gmail.com)"})
print(f"PS|{r.status_code}|{len(r.content)}")
txt = re.sub(r"\s+", " ", " ".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(r.content)).pages))
for m in re.finditer(kw, txt, re.I):
    print("PT|" + txt[max(0, m.start() - 300): m.start() + 400])
