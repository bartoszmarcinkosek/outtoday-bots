"""Wysyła zdjęcia konkretnych miejsc na Cloudflare R2 (zgoda Bartosza 30.11.2026: zdjęcia miejsc na serwer, kategorie w apce).

Działa tylko, gdy jest photos/r2.json ({"base": "<publiczny adres bucketu>", "bucket": "<nazwa>", "prefixes": ["lm_p_"]})
i sekrety R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY. Nazwy plików liczy tak samo jak app/scripts/gen-photos.py
(nazwa.<md5 8 znaków>.jpg), więc adres w apce zawsze wskazuje na wysłany plik. Wysyła tylko pliki, których jeszcze nie ma.
Linie wyniku: R2|up|klucz, R2|SUMMARY|... ; brak konfiguracji = R2|SKIP i kod 0 (OTA idzie dalej jak dotąd).
"""
import hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH = os.path.join(ROOT, "app", "assets", "photos")


def main() -> int:
    try:
        return _main()
    except Exception as e:  # serwer zdjęć nie może blokować aktualizacji apki – wtedy wszystko zostaje w paczce
        print(f"R2|ERROR|{type(e).__name__}: {str(e)[:200]}")
        return 0


def _main() -> int:
    cfg_p = os.path.join(ROOT, "photos", "r2.json")
    keys = [os.environ.get(k, "").strip() for k in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")]
    if not os.path.exists(cfg_p) or not all(keys):
        print("R2|SKIP|brak photos/r2.json albo sekretów R2")
        return 0
    cfg = json.load(open(cfg_p))
    # Account ID bywa wklejony z całym adresem (https://<id>.r2.cloudflarestorage.com/...) – zostaw sam identyfikator (32 znaki hex)
    import re
    m = re.search(r"[0-9a-f]{32}", keys[0].lower())
    keys[0] = m.group(0) if m else keys[0].replace("https://", "").split(".")[0].strip("/ ")
    import boto3  # instalowane w kroku workflow
    s3 = boto3.client("s3", endpoint_url=f"https://{keys[0]}.r2.cloudflarestorage.com",
                      aws_access_key_id=keys[1], aws_secret_access_key=keys[2], region_name="auto")
    bucket = cfg["bucket"]
    have = set()
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        have.update(o["Key"] for o in page.get("Contents", []))
    up = 0
    for f in sorted(os.listdir(PH)):
        if not f.endswith(".jpg"):
            continue
        if cfg.get("mode") != "unused" and not any(f.startswith(p) for p in cfg.get("prefixes", [])):
            continue  # tryb "unused" (1.12.2026): na serwer idą wszystkie zdjęcia, apka bierze stamtąd te spoza paczki
        full = os.path.join(PH, "full", f) if os.path.exists(os.path.join(PH, "full", f)) else os.path.join(PH, f)
        name = f[:-4] + "." + hashlib.md5(open(full, "rb").read()).hexdigest()[:8] + ".jpg"
        todo = [("full/" + name, full)]
        if full != os.path.join(PH, f):
            todo.append(("card/" + name, os.path.join(PH, f)))
        for key, path in todo:
            if key in have:
                continue
            s3.upload_file(path, bucket, key, ExtraArgs={"ContentType": "image/jpeg", "CacheControl": "public, max-age=31536000, immutable"})
            have.add(key)
            print(f"R2|up|{key}")
            up += 1
    open(os.path.join(ROOT, "app", ".r2_present.txt"), "w").write("\n".join(sorted(have)))
    print(f"R2|SUMMARY|wysłane {up}|na serwerze teraz {len(have)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
