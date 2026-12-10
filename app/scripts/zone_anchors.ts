// Punkty dzielnic do rozpoznawania dzielnicy z pinezki (9.12.2026, Bartosz: filtr dzielnic gubił karty).
// Uruchomienie (z katalogu app/): npx tsx scripts/zone_anchors.ts events.json deals.json places.json
// Wejście: zrzuty tabel z kolumnami venue/name, area, city, lat, lng. Wynik: src/zone_anchors.gen.ts
// Zasada: punkt powstaje tylko z kart, które mają i pewną dzielnicę z adresu, i pinezkę – co najmniej 2 karty
// z tym samym słowem dzielnicy, leżące blisko siebie. Promień punktu: 1,5 km (kratki: 1 km). Szerokie punkty (WIDE) są wpisane ręcznie.
// eslint-disable-next-line @typescript-eslint/no-var-requires
declare const require: (m: string) => any;
declare const process: { argv: string[] };
const fs = require('fs');
import { ZONES, ZONE_CITY, distanceKm, placeMatch } from '../src/zones';

// Rozległe dzielnice, w których mało jest kart z adresem: [rejon, szer., dług., promień km, opis]
const WIDE: [string, number, number, number, string][] = [
  ['dxb_palm', 25.118, 55.132, 3.3, 'Palm Jumeirah'],
  ['dxb_marina', 25.078, 55.14, 2.6, 'Dubai Marina, JBR, JLT'],
  ['dxb_marina', 25.1, 55.165, 2.6, 'Media City, Internet City, Al Sufouh'],
  ['dxb_quoz', 25.14, 55.225, 3.5, 'Al Quoz'],
  ['dxb_quoz', 25.105, 55.2, 2.6, 'Al Barsha'],
  ['dxb_downtown', 25.19, 55.272, 2.6, 'Downtown, Business Bay, DIFC'],
  ['dxb_oldtown', 25.27, 55.312, 3, 'Deira'],
  ['dxb_oldtown', 25.245, 55.3, 2.6, 'Bur Dubai, Karama, Oud Metha'],
  ['dxb_jumeirah', 25.215, 55.252, 2.6, 'Jumeirah 1, La Mer, City Walk'],
  ['dxb_jumeirah', 25.185, 55.225, 2.6, 'Jumeirah 2-3, Al Safa'],
  ['dxb_jumeirah', 25.145, 55.195, 2.6, 'Umm Suqeim, Madinat Jumeirah'],
  ['dxb_creek', 25.222, 55.352, 2.6, 'Festival City'],
  ['dxb_creek', 25.2, 55.345, 2.6, 'Creek Harbour, Ras Al Khor'],
  ['shj_center', 25.33, 55.38, 2.6, 'Al Majaz, Al Qasba, Al Khan'],
  ['yas', 24.495, 54.607, 3.6, 'Yas Island'],
  ['saadiyat', 24.54, 54.43, 4, 'Saadiyat Island'],
  ['dxb_hills', 25.045, 55.222, 4.5, 'Sports City, Motor City, JVC, Production City'],
  ['dxb_hills', 25.105, 55.245, 3, 'Dubai Hills'],
  ['dxb_hills', 25.158, 55.302, 3, 'Meydan'],
  ['dxb_hills', 25.062, 55.292, 4, 'Arabian Ranches, Global Village'],
  ['dxb_south', 25.0, 55.13, 7, 'Jebel Ali, Dubai Investments Park, Discovery Gardens'],
  ['dxb_south', 24.93, 55.17, 8, 'Expo City, Dubai South'],
  ['dxb_east', 25.22, 55.44, 5, 'Mirdif, Mushrif'],
  ['dxb_east', 25.12, 55.39, 4.5, 'Silicon Oasis, Academic City'],
  ['dxb_east', 25.275, 55.385, 4, 'Al Qusais, Al Nahda, Muhaisnah'],
  ['dxb_east', 25.165, 55.41, 3.5, 'International City, Al Warqa'],
  ['dxb_east', 25.24, 55.49, 5, 'Al Khawaneej'],
  ['dxb_oldtown', 25.3, 55.345, 2.5, 'Al Mamzar'],
  ['mainland', 24.42, 54.58, 6, 'Khalifa City, Al Raha, Masdar'],
  ['mainland', 24.35, 54.5, 5, 'Mussafah'],
  ['mainland', 24.33, 54.7, 9, 'Baniyas, Al Shamkha, Al Wathba'],
  ['mainland', 24.55, 54.68, 5, 'Al Bahia, Al Shahama'],
  ['shj_aljada', 25.3, 55.49, 4, 'Aljada, University City, Muwaileh'],
];

export type Row = { venue?: string | null; name?: string | null; area?: string | null; city: string; lat: number | null; lng: number | null };
export type Anchor = [string, number, number, number, string];
const med = (v: number[]) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];

/** Punkty z danych: (1) środek kart z tym samym słowem dzielnicy, (2) kratki ok. 0,9 km, w których leżą co najmniej 2 karty jednej dzielnicy i prawie żadnej innej. */
export function buildAnchors(rows: Row[]): Anchor[] {
  const groups: Record<string, [number, number][]> = {};
  const cells: Record<string, Record<string, [number, number, string][]>> = {};
  for (const r of rows) {
    if (r.lat == null || r.lng == null) continue;
    const m = placeMatch(r.city, [r.venue ?? r.name, r.area]);
    if (!m.zone || !m.kw || m.city === 'Al Ain') continue;
    if (ZONES.filter((z) => z.city === ZONE_CITY[m.zone!]).length < 2) continue; // emiraty z jednym rejonem nie potrzebują punktów
    (groups[`${m.zone}|${m.kw}`] ??= []).push([r.lat, r.lng]);
    const cell = `${m.city}|${Math.floor(r.lat / 0.008)}|${Math.floor(r.lng / 0.009)}`;
    ((cells[cell] ??= {})[m.zone] ??= []).push([r.lat, r.lng, (r.venue ?? r.name ?? '').toLowerCase().slice(0, 18)]);
  }
  const out: Anchor[] = [];
  for (const [k, pts] of Object.entries(groups).sort()) {
    const [zone, kw] = k.split('|');
    const c: [number, number] = [med(pts.map((p) => p[0])), med(pts.map((p) => p[1]))];
    const ds = pts.map((p) => distanceKm(p, c)).sort((a, b) => a - b);
    const r80 = ds[Math.min(ds.length - 1, Math.floor(ds.length * 0.8))];
    if (pts.length >= 2 && r80 <= 2.5) out.push([zone, +c[0].toFixed(4), +c[1].toFixed(4), 1.5, `${kw.trim()} (${pts.length})`]);
  }
  for (const [, byZone] of Object.entries(cells).sort()) {
    const ranked = Object.entries(byZone).sort((a, b) => b[1].length - a[1].length);
    const [zone, pts] = ranked[0];
    const total = ranked.reduce((n, x) => n + x[1].length, 0);
    const venues = new Set(pts.map((p) => p[2])).size;
    if (pts.length < 2 || pts.length / total < 0.8) continue;
    const c: [number, number] = [med(pts.map((p) => p[0])), med(pts.map((p) => p[1]))];
    if (out.some((a) => a[0] === zone && distanceKm([a[1], a[2]], c) < 0.4)) continue; // już jest punkt tuż obok
    out.push([zone, +c[0].toFixed(4), +c[1].toFixed(4), 1, `kratka (${pts.length} kart, ${venues} miejsc)`]);
  }
  return [...out, ...WIDE];
}

if (process.argv[1] && process.argv[1].endsWith('zone_anchors.ts')) {
  const rows: Row[] = process.argv.slice(2).flatMap((f: string) => JSON.parse(fs.readFileSync(f, 'utf8')) as Row[]);
  const all = buildAnchors(rows);
  const body = all.map(([z, la, ln, r, note]) => `  ['${z}', ${la}, ${ln}, ${r}], // ${note}`).join('\n');
  fs.writeFileSync('src/zone_anchors.gen.ts', `// PLIK GENEROWANY: scripts/zone_anchors.ts (nie poprawiać ręcznie).\n// [rejon, szerokość, długość, promień w km] – znane punkty dzielnic; dzielnica karty bez adresu = najbliższy punkt w promieniu.\n// Punkty o promieniu do 2,5 km pochodzą z danych; większe są wpisane ręcznie dla rozległych dzielnic.\nexport const ZONE_ANCHORS: [string, number, number, number][] = [\n${body}\n];\n`);
  console.log(`punkty: ${all.length - WIDE.length} z danych + ${WIDE.length} szerokich`);
}
