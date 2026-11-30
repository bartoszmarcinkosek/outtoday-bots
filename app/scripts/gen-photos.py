"""Generuje src/photos.gen.ts z plików assets/photos/<klucz>-<n>.jpg."""
import os, re, collections
root = os.path.join(os.path.dirname(__file__), '..')
files = sorted(f for f in os.listdir(os.path.join(root, 'assets/photos')) if f.endswith('.jpg'))
# 30.11: limit 1000 plików znów przekroczony (1018) – zdjęcia wyłączone (DISABLED w photos.ts) nie trafiają do aplikacji.
# Pliki zostają w repo; po usunięciu nazwy z DISABLED wrócą przy następnym generowaniu.
_ts = open(os.path.join(root, 'src/photos.ts'), encoding='utf-8').read()
_m = re.search(r"const DISABLED = new Set\(\[(.*?)\]\)", _ts, re.S)
_disabled = set(re.findall(r"'([^']+)'", _m.group(1))) if _m else set()
files = [f for f in files if f[:-4] not in _disabled]
# 30.11: konkretne miejsce (lm_*) z choć jednym prawdziwym zdjęciem (podpis w photos/credits.json) i tak nie pokazuje
# zdjęć z AI (photos.ts) – te pliki też nie trafiają do aplikacji (zwolnione miejsce w limicie 1000 plików).
import json as _j0
_cr0 = _j0.load(open(os.path.join(root, '..', 'photos', 'credits.json')))
_byk = collections.defaultdict(list)
for f in files: _byk[re.sub(r'-\d+\.jpg$', '', f)].append(f)
_hidden = {f for k, fs in _byk.items() if k.startswith('lm_') and any(x[:-4] in _cr0 for x in fs) for f in fs if f[:-4] not in _cr0}
files = [f for f in files if f not in _hidden]
# Limit EAS Update: 1000 plików na aktualizację (28.11.2026 przekroczony: 1002). Dlatego aplikacja dostaje tylko
# jedną wersję zdjęcia – większą (full/, 400x600) – także na kartę. Małe pliki zostają w repo, ale nie trafiają do aplikacji.
def src(f):
    return f'full/{f}' if os.path.exists(os.path.join(root, 'assets/photos/full', f)) else f
g = collections.OrderedDict()
for f in files:
    k = re.sub(r'-\d+\.jpg$', '', f); g.setdefault(k, []).append(f)
out = ['// Plik generowany przez scripts/gen-photos.py – nie edytuj ręcznie.', 'export const PHOTO_FILES: Record<string, number[]> = {']
for k, fs in g.items():
    out.append(f"  '{k}': [" + ', '.join(f"require('../assets/photos/{src(f)}')" for f in fs) + '],')
out.append('};')
# Duże wersje (cały kafelek) pokazywane po kliknięciu: małe zdjęcie -> duże
out.append('export const PHOTO_FULL = new Map<number, number>([')
out.append(']);')
# Nazwa pliku dla każdego zdjęcia (reguły w photos.ts: zdjęcie o konkretnej treści tylko dla pasujących kart)
out.append('export const PHOTO_NAMES = new Map<number, string>([')
for f in files:
    out.append(f"  [require('../assets/photos/{src(f)}'), '{f[:-4]}'],")
out.append(']);')
# Podpisy autorów prawdziwych zdjęć (Wikimedia Commons wymaga podpisu przy CC BY / CC BY-SA)
import json as _json
_cp = os.path.join(root, '..', 'photos', 'credits.json')
_cred = _json.load(open(_cp)) if os.path.exists(_cp) else {}
out.append('export const PHOTO_CREDIT = new Map<number, string>([')
for f in files:
    if f[:-4] in _cred:
        out.append(f"  [require('../assets/photos/{src(f)}'), {_json.dumps(_cred[f[:-4]], ensure_ascii=False)}],")
out.append(']);')
# Miasto zdjęć konkretnych miejsc (photos/photo_city.json): apka nie pokaże takiego zdjęcia przy karcie z innego miasta.
_pc = os.path.join(root, '..', 'photos', 'photo_city.json')
_city = _json.load(open(_pc)) if os.path.exists(_pc) else {}
out.append('export const PHOTO_CITY: Record<string, string> = ' + _json.dumps(_city, ensure_ascii=False, sort_keys=True) + ';')
_nocity = sorted(k for k in g if k.startswith('lm_') and k not in _city and k not in ('lm_camel_race',))
if _nocity:
    print('UWAGA – brak miasta w photos/photo_city.json dla:', ', '.join(_nocity))
open(os.path.join(root, 'src/photos.gen.ts'), 'w').write('\n'.join(out) + '\n')
print(len(files), 'zdjęć,', len(g), 'kluczy')
