"""Łagodna automatyczna poprawka prawdziwych zdjęć miejsc (lm_*): kontrast, kolor, jasność, ostrość.
Decyzja Bartosza 4.12.2026. Bez zmiany treści (żadnej podmiany nieba ani dodawania elementów).
Pliki już poprawione zapisuje w photos/enhanced.txt (nie poprawia drugi raz). Podpisy CC dostają '(edited)'."""
import json, os, sys
from PIL import Image, ImageEnhance, ImageOps, ImageFilter
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = os.path.join(ROOT, "app/assets/photos")
done_p = os.path.join(ROOT, "photos/enhanced.txt")
done = set(open(done_p).read().split()) if os.path.exists(done_p) else set()
def enh(im):
    im = ImageOps.autocontrast(im, cutoff=0.5, preserve_tone=True)
    im = ImageEnhance.Color(im).enhance(1.12)
    im = ImageEnhance.Contrast(im).enhance(1.05)
    im = ImageEnhance.Brightness(im).enhance(1.03)
    return im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=40, threshold=3))
names = [f[:-4] for f in os.listdir(os.path.join(P, "full")) if f.startswith("lm_") and f.endswith(".jpg") and f[:-4] not in done]
for n in names:
    for d in (os.path.join(P, "full"), P):
        f = os.path.join(d, n + ".jpg")
        if os.path.exists(f):
            enh(Image.open(f).convert("RGB")).save(f, quality=86, optimize=True)
    done.add(n)
open(done_p, "w").write("\n".join(sorted(done)) + "\n")
cp = os.path.join(ROOT, "photos/credits.json")
c = json.load(open(cp))
for k, v in c.items():
    if k in done and isinstance(v, str) and "CC" in v and "edited" not in v:
        c[k] = v + " (edited)"
json.dump(c, open(cp, "w"), ensure_ascii=False, indent=1)
print("poprawione:", len(names))
