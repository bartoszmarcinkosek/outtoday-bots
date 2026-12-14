import { ZONE_ANCHORS } from './zone_anchors.gen';

// Rejony miasta. Rejon rozpoznajemy po słowach w nazwie miejsca i w polu "area".
// Kolejność ma znaczenie: pierwsze dopasowanie wygrywa.
export type Zone = { city: string; key: string; label: string; match: string[] };

// Rejony każdego miasta. Rejon rozpoznajemy po słowach w nazwie miejsca i w polu "area",
// ale tylko wśród rejonów miasta danej pozycji (np. "Corniche" jest i w Abu Dhabi, i w Ajmanie).
// Kolejność ma znaczenie: pierwsze dopasowanie wygrywa. „Jumeirah” jest w Dubaju na końcu, bo to słowo
// występuje też w nazwach z innych dzielnic (Jumeirah Village, Jumeirah Golf Estates, hotele przy JBR).
export const ZONES: Zone[] = [
  { city: 'Al Ain', key: 'alain', label: 'Al Ain', match: ['al ain', 'jebel haf', 'mubazzarah', 'qattara', 'al jimi', 'hazza bin zayed'] },
  { city: 'Abu Dhabi', key: 'dhafra', label: 'Al Dhafra', match: ['dhafra', 'liwa', 'mirfa', 'marfa', 'dalma island', 'madinat zayed city', 'sir bani yas', 'desert islands'] },
  { city: 'Abu Dhabi', key: 'saadiyat', label: 'Saadiyat Island', match: ['saadiyat', 'louvre', 'mamsha', 'guggenheim', 'nyu abu dhabi', 'zayed national museum', 'natural history museum'] },
  { city: 'Abu Dhabi', key: 'yas', label: 'Yas Island', match: [' yas ', ' yas,', ' yas.', '(yas ', 'etihad arena', 'etihad park', 'etihad live', 'ferrari world', 'warner bros', 'the wb', 'seaworld'] },
  { city: 'Abu Dhabi', key: 'hudayriyat', label: 'Hudayriyat', match: ['hudayriyat', 'hudayriat', 'bab al nojoum'] },
  { city: 'Abu Dhabi', key: 'maryah', label: 'Al Maryah Island', match: ['maryah', 'galleria', 'rosewood', 'four seasons'] },
  { city: 'Abu Dhabi', key: 'reem', label: 'Reem Island', match: ['reem'] },
  { city: 'Abu Dhabi', key: 'mina', label: 'Mina Zayed', match: ['mina', 'miza', 'zayed port', '421'] },
  { city: 'Abu Dhabi', key: 'maqta', label: 'Khor Al Maqta', match: ['wahat al karama', 'park rotana', 'maqta', 'qaryat al beri', 'atlon', 'bab al bahr', 'rabdan', 'al qana', 'grand canal', 'grand mosque', 'erth'] },
  { city: 'Abu Dhabi', key: 'bateen', label: 'Al Bateen', match: ['bateen', 'al gurm'] },
  { city: 'Abu Dhabi', key: 'corniche', label: 'Corniche', match: ['grand hyatt', 'sheraton abu dhabi', 'corniche', 'etihad towers', 'emirates palace', 'ras al akhdar', 'marina mall', 'al marina', 'nation towers', 'khubairah'] },
  { city: 'Abu Dhabi', key: 'downtown', label: 'Downtown', match: ['le meridien', 'cristal hotel', 'dusit thani', 'mohammed bin zayed stadium', 'al hosn', 'cultural foundation', 'al danah', 'markaziya', 'zahiyah', 'khalidiya', 'khalidiyah', 'trade cent', 'wtc', 'hamdan', 'al manhal', 'al wahda', 'mushrif', 'umm al emarat', 'al nahyan', 'rawdah', 'al zahiyah'] },
  { city: 'Abu Dhabi', key: 'adnec', label: 'ADNEC & Capital', match: ['adnec', 'capital gate', 'capital centre', 'zayed sports city'] },
  { city: 'Abu Dhabi', key: 'mainland', label: 'Mainland & Suburbs', match: ['zayed cricket stadium', 'al ghazal', 'mussafah', 'musaffah', 'masdar', 'khalifa city', 'al raha', 'al forsan', 'wathba', 'jubail', 'baniyas', 'al bahia', 'mangrove', 'khalifa park', 'al falah', 'ghantoot'] },
  // Dubai
  { city: 'Dubai', key: 'dxb_palm', label: 'Palm Jumeirah', match: ['palm jumeirah', 'atlantis', 'the pointe', 'nakheel mall', 'the palm', 'th8 palm', 'zabeel saray'] },
  { city: 'Dubai', key: 'dxb_marina', label: 'Dubai Marina & JBR', match: ['dubai marina', 'marina walk', 'jbr', 'bluewaters', 'ain dubai', 'skydive dubai', 'dubai harbour', 'al sufouh', 'media city', 'media one', 'dubai college', 'bla bla', 'jumeirah beach residence', 'jumeirah lake', 'sheraton jumeirah beach', 'amwaj rotana', 'sofitel dubai jumeirah beach', 'jumeirah park', 'jumeirah islands', 'bar du port', 'drift beach', 'mina seyahi', 'emirates golf club', 'rixos premium', 'jlt'] },
  { city: 'Dubai', key: 'dxb_downtown', label: 'Downtown & Business Bay', match: ['downtown', 'burj khalifa', 'dubai mall', 'dubai opera', 'souk al bahar', 'business bay', 'difc', 'dubai water canal', 'museum of the future', 'world trade centre', 'time out market', 'emirates towers', '25hours', 'sls dubai', 'paramount hotel', 'mama shelter', 'fairmont dubai', 'dubai waterfront', 'design district', 'sole dxb'] },
  { city: 'Dubai', key: 'dxb_oldtown', label: 'Deira & Bur Dubai', match: ['deira', 'bur dubai', 'al fahidi', 'al seef', 'gold souk', 'spice souk', 'karama', 'dubai frame', 'zabeel', 'creek park', 'oud metha', 'oud mehta', 'ihs', 'garhoud', 'irish village', 'le meridien dubai hotel', 'theatre by qe2', 'queen elizabeth 2', 'mina rashid', 'port rashid', 'mamzar', 'mamzer', 'shindagha', 'wafi', 'qe2', 'raffles dubai', 'creek golf', 'al bandar rotana', 'reef mall'] },
  { city: 'Dubai', key: 'dxb_creek', label: 'Creek Harbour & Festival City', match: ['creek harbour', 'festival city', 'ras al khor', 'jaddaf', 'jameel arts', 'culture village', 'festival bay'] },
  { city: 'Dubai', key: 'dxb_quoz', label: 'Al Quoz & Al Barsha', match: ['al quoz', 'alserkal', 'al barsha', 'mall of the emirates', 'ski dubai', 'courtyard playhouse', 'the junction', 'dubai heights academy'] },
  { city: 'Dubai', key: 'dxb_hills', label: 'Dubai Hills & Al Khail', match: ['dubai hills', 'meydan', 'al khail', 'motor city', 'sports city', 'global village', 'arabian ranches', 'al habtoor polo', 'damac hills', 'dubai international stadium', 'dubai international cricket', 'dubai autodrome', 'jumeirah village', 'jumeirah golf estates', 'production city', 'studio city', 'nad al sheba', 'town square', 'sustainable city', 'al barari'] },
  { city: 'Dubai', key: 'dxb_south', label: 'Expo City & Dubai South', match: ['expo city', 'al wasl plaza', 'jubilee park', 'terra, ', 'surreal', 'dubai south', 'jebel ali', 'dubai parks', 'legoland', 'motiongate', 'jafza', 'riverland', 'investments park', 'investment park', 'discovery gardens', 'festival plaza', 'ibn battuta'] },
  { city: 'Dubai', key: 'dxb_east', label: 'Mirdif & Silicon Oasis', match: ['silicon oasis', 'mirdif', 'mirdiff', 'al warqa', 'international city', 'academic city', 'dragon mart', 'al rashidiya', 'al khawaneej', 'muhaisnah', 'al qusais', 'al nahda', 'safari park', 'mushrif park', 'crocodile park', 'rashid stadium', 'nadd al hamar', 'nad al hamar', 'nad al hammar', 'warsan'] },
  { city: 'Dubai', key: 'dxb_jumeirah', label: 'Jumeirah & City Walk', match: ['jumeirah', 'la mer', 'kite beach', 'city walk', 'burj al arab', 'madinat jumeirah', 'umm suqeim', 'al wasl road', 'coca-cola arena', 'sunset beach', 'jumeira ', 'jumeira,', 'theatre of digital art', ' toda ', ' toda,', '(toda)', 'j1 beach', 'african queen', 'nikki beach', 'bvlgari', 'dubai marine beach', 'al safa', 'police academy', 'bâoli', 'baoli'] },
  { city: 'Dubai', key: 'dxb_hatta', label: 'Hatta', match: ['hatta'] },
  // Sharjah
  { city: 'Sharjah', key: 'shj_center', label: 'Al Majaz & Al Qasba', match: ['majaz', 'qasba', 'khalid lagoon', 'al noor island', 'buhaira', 'al khan'] },
  { city: 'Sharjah', key: 'shj_heritage', label: 'Heart of Sharjah', match: ['heart of sharjah', 'heritage area', 'arts area', 'mureijah', 'bait obaid', 'sharjah art foundation', 'al shuwaihean', 'museum of islamic civilization', 'souq al arsah'] },
  { city: 'Sharjah', key: 'shj_aljada', label: 'Aljada & University City', match: ['aljada', 'university city', 'al rahmaniya'] },
  { city: 'Sharjah', key: 'shj_mleiha', label: 'Mleiha & Central Region', match: ['mleiha', 'dhaid', 'central region', 'al madam', 'almadam', 'batayeh', 'bataeh', 'buhais', 'fili fort', ' fili ', ' fili,', 'badayer', 'maliha'] },
  { city: 'Sharjah', key: 'shj_east', label: 'Khor Fakkan & Kalba', match: ['khor fakkan', 'khorfakkan', 'kalba', 'dibba al hisn', 'shees'] },
  // 9.12 (Bartosz): „Other areas” – pozycje, których nie da się przypisać do dzielnicy ani po adresie, ani po pinezce.
  // Dzięki temu żadna karta nie znika, gdy ktoś filtruje po dzielnicach. Puste 'match': nic nie trafia tu po słowach.
  { city: 'Abu Dhabi', key: 'auh_other', label: 'Other areas', match: [] },
  { city: 'Dubai', key: 'dxb_other', label: 'Other areas', match: [] },
  { city: 'Sharjah', key: 'shj_other', label: 'Other areas', match: [] },
  // Pozostałe emiraty na razie jako jeden rejon każdy
  { city: 'Ajman', key: 'ajm', label: 'Ajman', match: ['ajman'] },
  { city: 'Umm Al Quwain', key: 'uaq', label: 'Umm Al Quwain', match: ['umm al quwain', 'umm al qaiwain'] },
  { city: 'Ras Al Khaimah', key: 'rak', label: 'Ras Al Khaimah', match: ['ras al khaimah', 'jebel jais', 'al marjan', 'al hamra', 'rak'] },
  { city: 'Fujairah', key: 'fuj', label: 'Fujairah', match: ['fujairah', 'dibba', 'al aqah', 'snoopy island', 'masafi'] },
];

export const ZONE_CITY: Record<string, string> = Object.fromEntries(ZONES.map((z) => [z.key, z.city]));

export const CITIES = ['Abu Dhabi', 'Al Ain', 'Dubai', 'Sharjah', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah', 'Fujairah'];

export const CITY_CENTER: Record<string, [number, number, number]> = {
  // szerokość, długość, zoom mapy (stopnie)
  'Abu Dhabi': [24.46, 54.47, 0.42],
  'Al Ain': [24.2075, 55.7447, 0.35],
  Dubai: [25.15, 55.25, 0.5],
  Sharjah: [25.33, 55.45, 0.4],
  Ajman: [25.405, 55.5136, 0.15],
  'Umm Al Quwain': [25.5647, 55.5552, 0.2],
  'Ras Al Khaimah': [25.8, 55.98, 0.4],
  Fujairah: [25.13, 56.33, 0.4],
};

function normalizeCity(raw: string | null | undefined): string {
  const c = (raw ?? '').toLowerCase();
  if (c.includes('al ain')) return 'Al Ain';
  if (c.includes('dubai')) return 'Dubai';
  if (c.includes('sharjah')) return 'Sharjah';
  if (c.includes('ajman')) return 'Ajman';
  if (c.includes('umm al')) return 'Umm Al Quwain';
  if (c.includes('ras al khaimah') || c === 'rak') return 'Ras Al Khaimah';
  if (c.includes('fujairah')) return 'Fujairah';
  return 'Abu Dhabi';
}

// Miasto i rejon pozycji. Al Ain leży w emiracie Abu Dhabi, więc pozycje zapisane jako
// "Abu Dhabi", ale z adresem w Al Ain, trafiają do Al Ain.
/** Dopasowanie po słowach; zwraca też słowo, które zadziałało (potrzebne narzędziom kontroli). */
export function placeMatch(cityRaw: string | null | undefined, parts: (string | null | undefined)[], noAlAin = false): { city: string; zone: string | null; kw: string } {
  const city = normalizeCity(cityRaw);
  const text = ` ${parts.filter(Boolean).join(' , ').toLowerCase()} `;
  const pool = ZONES.filter((z) => z.city === city || (!noAlAin && city === 'Abu Dhabi' && z.city === 'Al Ain'));
  pool.sort((a, b) => Number(b.city === 'Al Ain') - Number(a.city === 'Al Ain'));
  for (const z of pool) {
    const kw = z.match.find((m) => text.includes(m));
    if (kw) return { city: z.city, zone: z.key, kw };
  }
  // Emiraty z jednym rejonem: każda pozycja z tego miasta należy do niego.
  const single = ZONES.filter((z) => z.city === city);
  return { city, zone: single.length === 1 ? single[0].key : null, kw: '' };
}

export function placeOf(cityRaw: string | null | undefined, ...parts: (string | null | undefined)[]): { city: string; zone: string | null } {
  const m = placeMatch(cityRaw, parts);
  return { city: m.city, zone: m.zone };
}

export const OTHER_ZONE: Record<string, string> = { 'Abu Dhabi': 'auh_other', Dubai: 'dxb_other', Sharjah: 'shj_other' };
/** „Other areas” to nie jest jedno miejsce – nie wolno po nim liczyć „w pobliżu”. */
export const isOtherZone = (zone: string | null | undefined) => !!zone && zone.endsWith('_other');

/** Dzielnica z pinezki: najbliższy znany punkt dzielnicy w tym mieście, ale tylko gdy jest blisko (promień punktu). */
export function zoneFromPin(city: string, geo: [number, number]): string | null {
  // dalekie części emiratów rozpoznajemy po długości geograficznej
  if (city === 'Dubai' && geo[1] > 55.9) return 'dxb_hatta';
  if (city === 'Sharjah' && geo[1] > 56.15) return 'shj_east';
  if (city === 'Sharjah' && geo[1] > 55.68) return 'shj_mleiha';
  if (city === 'Abu Dhabi' && geo[1] < 54.0) return 'dhafra';
  // 1) punkty z danych (promień do 2,5 km): wygrywa najbliższy
  let best: string | null = null;
  let score = Infinity;
  for (const [zone, lat, lng, r] of ZONE_ANCHORS) {
    if (r > 2.5 || ZONE_CITY[zone] !== city) continue;
    const d = distanceKm(geo, [lat, lng]);
    if (d <= r && d < score) { best = zone; score = d; }
  }
  if (best) return best;
  // 2) szerokie punkty rozległych dzielnic: wygrywa ten, w którym pinezka leży najgłębiej
  for (const [zone, lat, lng, r] of ZONE_ANCHORS) {
    if (r <= 2.5 || ZONE_CITY[zone] !== city) continue;
    const d = distanceKm(geo, [lat, lng]);
    if (d <= r && d / r < score) { best = zone; score = d / r; }
  }
  return best;
}

/**
 * Miasto i rejon karty (9.12, Bartosz: filtr dzielnic gubił karty).
 * Kolejność: 1) słowa w miejscu i adresie, 2) pinezka, 3) słowa zapasowe (nazwa źródła), 4) „Other areas”.
 * Pinezka rozstrzyga też Abu Zabi / Al Ain (np. „Al Ain Palace Hotel” stoi w Abu Zabi).
 */
export function placeFor(cityRaw: string | null | undefined, geo: [number, number] | null, parts: (string | null | undefined)[], spare: (string | null | undefined)[] = []): { city: string; zone: string | null } {
  let m = placeMatch(cityRaw, parts);
  if (geo && (m.city === 'Al Ain' || m.city === 'Abu Dhabi')) {
    const pinAlAin = geo[1] > 55.25 && geo[0] < 24.75; // region Al Ain; pinezka w Dubaju (błędna) niczego nie zmienia
    if (m.city === 'Al Ain' && !pinAlAin && normalizeCity(cityRaw) === 'Abu Dhabi') m = placeMatch(cityRaw, parts, true);
    else if (m.city === 'Abu Dhabi' && pinAlAin) m = { city: 'Al Ain', zone: 'alain', kw: '' };
  }
  let zone = m.zone;
  if (!zone && geo) zone = zoneFromPin(m.city, geo);
  if (!zone && spare.length) {
    const s = placeMatch(cityRaw, spare, true);
    if (s.city === m.city) zone = s.zone;
  }
  return { city: m.city, zone: zone ?? OTHER_ZONE[m.city] ?? null };
}

export const ZONE_CENTER: Record<string, [number, number]> = {
  alain: [24.2075, 55.7447],
  dhafra: [23.6539, 53.7042],
  saadiyat: [24.5393, 54.4325],
  yas: [24.4887, 54.6072],
  hudayriyat: [24.4216, 54.3492],
  maryah: [24.5022, 54.3897],
  reem: [24.4955, 54.4055],
  mina: [24.5215, 54.3775],
  maqta: [24.4105, 54.4905],
  corniche: [24.4705, 54.3345],
  bateen: [24.4515, 54.3515],
  downtown: [24.4815, 54.3705],
  adnec: [24.4185, 54.4385],
  mainland: [24.4005, 54.6005],
  dxb_palm: [25.1124, 55.139],
  dxb_marina: [25.08, 55.14],
  dxb_downtown: [25.195, 55.274],
  dxb_oldtown: [25.263, 55.302],
  dxb_creek: [25.205, 55.345],
  dxb_quoz: [25.13, 55.22],
  dxb_jumeirah: [25.2, 55.245],
  dxb_hills: [25.08, 55.26],
  dxb_south: [24.96, 55.12],
  dxb_east: [25.17, 55.42],
  dxb_hatta: [24.8, 56.12],
  shj_center: [25.325, 55.385],
  shj_heritage: [25.36, 55.385],
  shj_aljada: [25.31, 55.48],
  shj_mleiha: [25.127, 55.878],
  shj_east: [25.339, 56.356],
  ajm: [25.405, 55.5136],
  uaq: [25.5647, 55.5552],
  rak: [25.8, 55.98],
  fuj: [25.13, 56.33],
};



export function distanceKm(a: [number, number], b: [number, number]): number {
  const rad = (x: number) => (x * Math.PI) / 180;
  const dLat = rad(b[0] - a[0]);
  const dLon = rad(b[1] - a[1]);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a[0])) * Math.cos(rad(b[0])) * Math.sin(dLon / 2) ** 2;
  return 6371 * 2 * Math.asin(Math.sqrt(h));
}

// 2.12 (Bartosz): kilka emiratów naraz + „Include nearby” w promieniu.
// Małe emiraty mają mało pozycji, więc promień jest u nich od razu włączony.
export const SMALL_CITIES = ['Al Ain', 'Ajman', 'Umm Al Quwain', 'Ras Al Khaimah', 'Fujairah'];
export const RADII = [15, 30, 50];
// Ajman: 15 km wystarczy (30 km to już pół Dubaju); Szardża, Dubaj, Abu Zabi: wyłączone, i tak mają dużo
export const DEFAULT_RADIUS = (city: string) => (city === 'Ajman' ? 15 : SMALL_CITIES.includes(city) ? 30 : 0);
// sąsiedzi: dla pozycji bez współrzędnych (liczą się, gdy promień jest włączony)
export const NEIGHBOURS: Record<string, string[]> = {
  'Dubai': ['Sharjah'], 'Sharjah': ['Dubai', 'Ajman'], 'Ajman': ['Sharjah', 'Umm Al Quwain'],
  'Umm Al Quwain': ['Ajman', 'Ras Al Khaimah'], 'Ras Al Khaimah': ['Umm Al Quwain'], 'Fujairah': [],
  'Abu Dhabi': [], 'Al Ain': [],
};

/** 10.12.2026 (Bartosz 8.12 „ok”): gdy w małym emiracie jest mało pozycji, pod listą propozycja sąsiednich (20–30 min jazdy).
 *  Nie zmienia miasta bez stuknięcia. Klucz `city|zone` = konkretna dzielnica innego miasta (Khor Fakkan dla Fujairah). */
export const QUIET_NEXT: Record<string, { city: string; zone?: string; label: string }[]> = {
  'Umm Al Quwain': [{ city: 'Ajman', label: 'Ajman' }, { city: 'Ras Al Khaimah', label: 'RAK' }, { city: 'Sharjah', label: 'Sharjah' }],
  'Fujairah': [{ city: 'Sharjah', zone: 'shj_east', label: 'Khor Fakkan' }, { city: 'Ras Al Khaimah', label: 'RAK' }],
  'Al Ain': [{ city: 'Abu Dhabi', label: 'Abu Dhabi' }],
  'Ajman': [{ city: 'Sharjah', label: 'Sharjah' }, { city: 'Umm Al Quwain', label: 'Umm Al Quwain' }],
};
export const QUIET_MIN = 5;
