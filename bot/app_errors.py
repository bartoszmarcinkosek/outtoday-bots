"""Codzienna kontrola błędów zgłaszanych przez apkę (suggestions "AppError: ...") bez udziału zadania Claude.
Brak błędów → jedna linia w audit/app_errors_log.txt i koniec. Są błędy → model (Sonnet, API) czyta stos i kod apki,
zapisuje diagnozę do audit/app_errors_open.txt – poprawkę kodu robi poranne zadanie 06:13 (opisane w jego instrukcji).
Użycie: python3 bot/app_errors.py   (ANTHROPIC_API_KEY, SUPABASE_URL, SUPABASE_SECRET_KEY)"""
import datetime as dt, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
today = dt.date.today().isoformat()
out = subprocess.run([sys.executable, "bot/diag_errors.py"], capture_output=True, text=True).stdout
er = [l for l in out.splitlines() if l.startswith("ER|")]
log = open("audit/app_errors_log.txt", "a", encoding="utf-8")
if not er:
    log.write(f"{today} | 0 | Brak błędów apki | - | -\n")
    open("audit/app_errors_open.txt", "w").write("")
    print("Brak błędów apki")
    sys.exit(0)
import anthropic
# kontekst: pliki wspomniane w stosach (do 6) + początek App.tsx
names = set(re.findall(r"([A-Za-z_]+\.tsx?)", " ".join(er)))
ctx = ""
for n in list(names)[:6]:
    for p in (f"app/src/{n}", f"app/{n}"):
        if os.path.exists(p):
            ctx += f"\n--- {p} ---\n" + open(p, encoding="utf-8").read()[:7000]
            break
msg = anthropic.Anthropic().messages.create(
    model=os.environ.get("BOT_MODEL", "claude-sonnet-5-5"), max_tokens=10000,
    system=("Analizujesz automatyczne zgłoszenia błędów apki mobilnej OutToday (React Native/Expo). Dla każdego rodzaju błędu napisz po polsku w 2–4 zdaniach: "
            "prawdopodobną przyczynę (plik, funkcja), jak często, czy to błąd danych (jeden rekord), sieci (nie błąd apki) czy kodu, i konkretną małą poprawkę, "
            "jeśli jest oczywista. Nie zmyślaj – gdy kod nie wystarcza, napisz 'niejasne'. Na końcu każdej sekcji osobna linia 'STATUS: poprawka / dane / sieć / niejasne'."),
    messages=[{"role": "user", "content": "Błędy z ostatnich 26 godzin:\n" + "\n".join(er)[:8000] + "\n\nKod:" + ctx}])
text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
open("audit/app_errors_open.txt", "w", encoding="utf-8").write(f"# {today} – błędy apki do poprawienia przez zadanie 06:13 (po poprawce wyczyść plik)\n{chr(10).join(er)}\n\n{text}\n")
log.write(f"{today} | {len(er)} rodzajów | {er[0].split('|')[2][:80]} | zob. audit/app_errors_open.txt | open\n")
print(text[:1500])
