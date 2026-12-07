"""Tylko odczyt: harmonogram Emirati Film Month (PDF bez warstwy tekstu) – strony jako JPEG w base64 w logu. Linie: PS|status|bajty|strony  PB|nr|kawałek"""
import subprocess, sys, base64
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pymupdf"], check=False)
import requests, fitz
u = "https://culturalfoundation.ae/-/media/cf/cf-documents/emirati-film-month---film-schedule.pdf?rev=180e20d6c6f34a4996c678099a71a29f"
r = requests.get(u, timeout=90, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"})
doc = fitz.open(stream=r.content, filetype="pdf")
print(f"PS|{r.status_code}|{len(r.content)}|{doc.page_count}")
for i, pg in enumerate(doc):
    z = 1600 / max(pg.rect.width, pg.rect.height)
    b = base64.b64encode(pg.get_pixmap(matrix=fitz.Matrix(z, z)).tobytes("jpg", jpg_quality=70)).decode()
    for k in range(0, len(b), 4000):
        print(f"PB|{i+1}|{b[k:k+4000]}")
