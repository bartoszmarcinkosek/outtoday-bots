"""Generuje src/photos.gen.ts z plików assets/photos/<klucz>-<n>.jpg."""
import os, re, collections
root = os.path.join(os.path.dirname(__file__), '..')
files = sorted(f for f in os.listdir(os.path.join(root, 'assets/photos')) if f.endswith('.jpg'))
# 30.11: limit 1000 plików znów przekroczony (1018) – zdjęcia wyłączone (DISABLED w photos.ts) nie trafiają do aplikacji.
# Pliki zostają w repo; po usunięciu nazwy z DISABLED wrócą przy następnym generowaniu.
_ts = open(os.path.join(root, 'src/photos.ts'), encoding='utf-8').read()
_m = re.search(r"const DISABLED = new Set\(\[(.*?)\]\)", _ts, re.S)
# 16.12: komentarze wycinane przed czytaniem nazw – apostrof w komentarzu („Ladies' Night”) psuł pary cudzysłowów i wyłączone zdjęcia wracały do paczki
_disabled = set(re.findall(r"'([^'\n]+)'", re.sub(r'//[^\n]*', '', _m.group(1)))) if _m else set()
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
# 30.11: zdjęcia na serwerze (Cloudflare R2). Gdy jest photos/r2.json ({"base": "https://...", "prefixes": ["lm_p_"]}),
# pliki o tych przedrostkach NIE trafiają do paczki apki (limit 1000 plików OTA) – apka ładuje je z serwera.
# Nazwa na serwerze zawiera skrót treści pliku (md5, 8 znaków), więc podmienione zdjęcie ma nowy adres (bez starej kopii w pamięci telefonu).
# Wysyła je bot/r2_sync.py (ta sama zasada nazw) – publish-update.yml uruchamia go przed każdą aktualizacją OTA.
import hashlib as _hl, json as _j1
_r2p = os.path.join(root, '..', 'photos', 'r2.json')
_r2 = _j1.load(open(_r2p)) if os.path.exists(_r2p) else None
def r2_name(f):
    full = os.path.join(root, 'assets/photos', src(f))
    return f[:-4] + '.' + _hl.md5(open(full, 'rb').read()).hexdigest()[:8] + '.jpg'
# 1.12.2026 (Bartosz): tryb "unused" – na serwerze leżą zdjęcia, których żadna karta dziś nie pokazuje (audit/photo_map.json);
# w paczce zostają tylko używane. Zdjęcie idzie z serwera TYLKO gdy jest już tam wysłane (lista app/.r2_present.txt z bot/r2_sync.py,
# tworzona w publish-update.yml) – bez tej listy (np. lokalnie) wszystko zostaje w paczce, więc nic się nie zepsuje.
_present = set(open(os.path.join(root, '.r2_present.txt')).read().split()) if os.path.exists(os.path.join(root, '.r2_present.txt')) else set()
_used = set()
if _r2 and _r2.get('mode') == 'unused':
    _pm = os.path.join(root, '..', 'audit', 'photo_map.json')
    _used = set(v for v in (_j1.load(open(_pm)).values() if os.path.exists(_pm) else []) if v and v != '-')
def on_r2(f):
    if not _r2:
        return False
    if _r2.get('mode') == 'unused':
        return f[:-4] not in _used and ('full/' + r2_name(f)) in _present
    return any(f.startswith(x) for x in _r2.get('prefixes', []))
_rid = {}
for _f in files:
    if on_r2(_f):
        _rid[_f] = 800001 + len(_rid)
def tok(f):
    return str(_rid[f]) if f in _rid else f"require('../assets/photos/{src(f)}')"
g = collections.OrderedDict()
for f in files:
    k = re.sub(r'-\d+\.jpg$', '', f); g.setdefault(k, []).append(f)
out = ['// Plik generowany przez scripts/gen-photos.py – nie edytuj ręcznie.', 'export const PHOTO_FILES: Record<string, number[]> = {']
for k, fs in g.items():
    out.append(f"  '{k}': [" + ', '.join(tok(f) for f in fs) + '],')
out.append('};')
# Duże wersje (cały kafelek) pokazywane po kliknięciu: małe zdjęcie -> duże
out.append('export const PHOTO_FULL = new Map<number, number>([')
out.append(']);')
# Nazwa pliku dla każdego zdjęcia (reguły w photos.ts: zdjęcie o konkretnej treści tylko dla pasujących kart)
out.append('export const PHOTO_NAMES = new Map<number, string>([')
for f in files:
    out.append(f"  [{tok(f)}, '{f[:-4]}'],")
out.append(']);')
# Podpisy autorów prawdziwych zdjęć (Wikimedia Commons wymaga podpisu przy CC BY / CC BY-SA)
import json as _json
_cp = os.path.join(root, '..', 'photos', 'credits.json')
_cred = _json.load(open(_cp)) if os.path.exists(_cp) else {}
out.append('export const PHOTO_CREDIT = new Map<number, string>([')
for f in files:
    if f[:-4] in _cred:
        out.append(f"  [{tok(f)}, {_json.dumps(_cred[f[:-4]], ensure_ascii=False)}],")
out.append(']);')
# Miasto zdjęć konkretnych miejsc (photos/photo_city.json): apka nie pokaże takiego zdjęcia przy karcie z innego miasta.
_pc = os.path.join(root, '..', 'photos', 'photo_city.json')
_city = _json.load(open(_pc)) if os.path.exists(_pc) else {}
out.append('export const PHOTO_CITY: Record<string, string> = ' + _json.dumps(_city, ensure_ascii=False, sort_keys=True) + ';')
_nocity = sorted(k for k in g if k.startswith('lm_') and k not in _city and k not in ('lm_camel_race',))
if _nocity:
    print('UWAGA – brak miasta w photos/photo_city.json dla:', ', '.join(_nocity))
# Adresy i proporcje zdjęć z serwera (karta: mała wersja 240x360, jeśli jest; szczegóły: pełna 400x600)
from PIL import Image as _Im
out.append('export const PHOTO_URL = new Map<number, { card: string; full: string }>([')
_ratio = []
for f, i in _rid.items():
    small = os.path.join(root, 'assets/photos', f)
    card = ('card/' if os.path.exists(os.path.join(root, 'assets/photos/full', f)) and os.path.exists(small) else 'full/') + r2_name(f)
    out.append(f"  [{i}, {{ card: '{_r2['base']}/{card}', full: '{_r2['base']}/full/{r2_name(f)}' }}],")
    w, h = _Im.open(os.path.join(root, 'assets/photos', src(f))).size
    _ratio.append(f"  [{i}, {round(w / h, 3)}],")
out.append(']);')
out.append('export const PHOTO_RATIO = new Map<number, number>([')
out.extend(_ratio)
out.append(']);')
open(os.path.join(root, 'src/photos.gen.ts'), 'w').write('\n'.join(out) + '\n')
print(len(files), 'zdjęć,', len(g), 'kluczy,', len(_rid), 'z serwera, w paczce:', len(files) - len(_rid))
