"""KONTROLA ZDJĘĆ KONKRETNYCH MIEJSC (29.11.2026, po błędzie Coffee Museum ze zdjęciem wieży wiatrowej z okolicy Al Fahidi).
Użycie: python3 bot/photo_name_check.py <log photo-audit (linie PA|…)>
Wypisuje miejsca (muzea, atrakcje, parki, targi, wycieczki), których zdjęcie lm_* jest zdjęciem INNEGO miejsca albo całej okolicy –
nazwa klucza zdjęcia nie występuje w NAZWIE miejsca. Każdą linię obejrzeć: albo alias jest poprawny (dopisać do ALIAS),
albo regułę w photos.ts zmienić tak, żeby miejsce miało własne zdjęcie albo ikonkę."""
import re
import sys

STRICT = {"museums", "attractions", "parks", "markets", "daytrips"}
ALIAS = {"nhm_ad": "natural history", "grand_mosque": "zayed grand", "downtown": "downtown|burj|dubai mall", "creek": "creek|abra",
         "marina": "marina|jbr", "al_fahidi": "fahidi|bastakiya", "corniche_ad": "corniche"}
for line in open(sys.argv[1]):
    p = line.rstrip("\n").split("|")
    if p[0] != "PA" or p[1] != "place" or p[4] not in STRICT or not p[5].startswith("lm_"):
        continue
    key = re.sub(r"-\d+$", "", p[5]).replace("lm_p_", "").replace("lm_v_", "").replace("lm_", "")
    name = p[6].lower().replace("'", "")
    if key in ALIAS and re.search(ALIAS[key], name):
        continue
    if not any(w in name for w in key.split("_") if len(w) > 2):
        print(f"SPRAWDZIĆ|{p[3]}|{p[5]}|{p[6]}")
