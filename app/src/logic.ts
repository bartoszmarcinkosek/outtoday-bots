import type { Ionicons } from '@expo/vector-icons';
import type { ComponentProps } from 'react';
import type { AppData, DealRow, EventRow, PlaceRow } from './api';
import { NEW_BASELINE } from './config';
import { fmtCardWhen, fmtDate, fmtDays, fmtTime, fmtWhen, isLongRunning } from './dates';
import { CategoryStyle, cat, dealStyle } from './theme';
import { ZONE_CENTER, distanceKm, isOtherZone, placeFor } from './zones';
import { topRank } from './top10';

export type IconName = ComponentProps<typeof Ionicons>['name'];
export type Kind = 'event' | 'place' | 'deal';

// Jedna wspólna postać dla wydarzeń, miejsc i promocji. Dzięki niej karty,
// wyszukiwarka, ulubione i sortowanie działają tak samo we wszystkich zakładkach.
export type Item = {
  key: string; // np. "event:1234"
  kind: Kind;
  title: string;
  rawTitle?: string; // tytuł bez nazwy miejsca (do doboru zdjęć)
  catKey: string;
  look: CategoryStyle;
  icon: IconName;
  when: string | null; // linia na karcie
  whenFull: string | null; // w szczegółach
  where: string | null;
  mapQuery: string;
  description: string | null;
  priceText: string | null;
  price: number | null; // w AED, 0 = za darmo, null = nie podano
  free: boolean;
  kid: boolean;
  pet: boolean;
  ladies: boolean;
  indoor: boolean | null; // tylko miejsca
  top: number | null; // miejsce w Top 10 miasta (tylko miejsca)
  zone: string | null;
  city: string;
  km: number | null;
  geo: [number, number] | null; // dokładne współrzędne miejsca, gdy znane
  officialUrl: string | null;
  phone: string | null;
  sourceName: string | null;
  checked: string | null; // "Nov 2026"
  verified: boolean; // potwierdzone na stronie organizatora
  checkedByUs?: boolean; // miejsce bez organizatora sprawdzone przez tester OutToday (checked_at)
  isNew: boolean;
  created: string | null; // created_at z bazy
  endsSoon: boolean;
  booking: boolean;
  event?: EventRow;
  place?: PlaceRow;
  deal?: DealRow;
};

const ICONS: Record<string, IconName> = {
  music: 'musical-notes', culture: 'color-palette', sport: 'fitness', food: 'restaurant',
  festivals: 'sparkles', festival: 'sparkles', market: 'bag-handle', nightlife: 'moon',
  classes: 'school', nature: 'leaf', community: 'people', business: 'briefcase', family: 'happy',
  beaches: 'water', parks: 'leaf', museums: 'business', attractions: 'star', active: 'bicycle',
  kids: 'happy', markets: 'bag-handle', studios: 'brush', daytrips: 'car',
  day_pass: 'sunny', ladies_night: 'wine', brunch: 'cafe', happy_hour: 'beer', night_out: 'mic',
  quiz: 'help-circle', lunch: 'briefcase', dinner: 'restaurant', breakfast: 'cafe-outline', staycation: 'bed',
};

const VENUE_STOP = new Set(['the','hotel','resort','and','spa','beach','club','by','at','al','abu','dhabi','dubai','ain','sharjah','ras','khaimah','restaurant','bar','lounge']);
/** Deals often have generic titles ("Day Pass", "Brunch") - put the venue first. */
export function withVenue(title: string, venue?: string | null): string {
  const v = (venue ?? '').split(/,(?![^()]*\))/)[0].trim();
  if (!v || v.length > 45) return title;
  const t = title.toLowerCase();
  const words = v.toLowerCase().split(/[^a-z0-9\u00c0-\u024f]+/).filter((w) => w.length >= 3 && !VENUE_STOP.has(w));
  if (!words.length || words.some((w) => t.includes(w))) return title;
  return `${v} · ${title}`;
}

// Oferta o ogólnej nazwie ("Lunch", "Daily Business Lunch", "Happy Hour") – kategoria jest już na pigułce,
// więc tytułem karty zostaje samo miejsce ("Bar du Port"). Nazwa z czymś własnym zostaje: "Rite of Siam Brunch".
const GENERIC_DEAL = new Set(['lunch', 'brunch', 'breakfast', 'dinner', 'happy', 'hour', 'hours', 'ladies', 'lady', 'night', 'nights',
  'quiz', 'day', 'pass', 'staycation', 'out', 'daily', 'weekday', 'weekdays', 'weekend', 'weekly', 'business', 'offer', 'offers', 'deal',
  'deals', 'special', 'specials', 'menu', 'set', 'buffet', 'the', 'and', 'with', 'at', 'a', 'an', 'our', 'of', 'all', 'evening', 'morning',
  'friday', 'saturday', 'sunday', 'weekends', 'adult', 'adults', 'kids', 'only', 'hotel', 'resort', 'in', 'on', 'for', 'per', 'person', 'monday', 'tuesday', 'wednesday', 'thursday', 'every', 'pool', 'beach', 'access', 'package', 'promo', 'promotion']);
export function dealTitle(title: string, venue?: string | null): { title: string; where: string | null } | null {
  // przecinek w nawiasie nie dzieli nazwy: „Cargo (Pier 7, Dubai Marina)” dawało tytuł „Cargo (Pier 7” (tester A 28.11)
  const parts = (venue ?? '').split(/,(?![^()]*\))/);
  const v = parts[0].trim();
  if (!v || v.length > 45) return null;
  const words = title.toLowerCase().split(/[^a-z0-9\u00c0-\u024f]+/).filter(Boolean);
  // słowa z nazwy miejsca też nie są "własną nazwą" oferty: "Happy hour: Easy Tiger" -> "Easy Tiger"
  const vw = new Set(v.toLowerCase().split(/[^a-z0-9\u00c0-\u024f]+/).filter(Boolean));
  if (!words.length || !words.every((w) => GENERIC_DEAL.has(w) || vw.has(w) || /^\d+$/.test(w))) return null;
  const rest = parts.slice(1).join(',').trim();
  return { title: v, where: rest || null };
}

export function iconFor(key: string | null | undefined): IconName {
  return ICONS[key ?? ''] ?? 'pricetag';
}

export function todayIso(now: Date = new Date()): string {
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${m}-${d}`;
}

function addDaysIso(days: number, now: Date = new Date()): string {
  const x = new Date(now.getFullYear(), now.getMonth(), now.getDate() + days);
  return todayIso(x);
}

export function placeLine(venue: string | null, area: string | null): string | null {
  if (!venue) return area;
  if (!area) return venue;
  if (venue.toLowerCase().includes(area.toLowerCase())) return venue;
  return `${venue} · ${area}`;
}

// Filtr „Ladies only” (zgłoszenie 26.11.2026: „Heels & Chair (Ladies Only)” nie wchodził do filtra, bo boty rzadko ustawiają ladies_only).
const LADIES_RE = /\b(ladies|women|woman|girls)[' ]*(only|night|day|evening|morning)\b|\bfor (ladies|women)\b|\bwomen'?s (only|session|class|swim)|\bladies'? beach\b|\bsisterhood\b/i;

// Pierwsza kwota w tekście ceny. "Free" daje 0, brak kwoty daje null.
export function parsePrice(text: string | null | undefined): number | null {
  if (!text) return null;
  const m = text.match(/AED\s*([\d,]+(?:\.\d+)?)/i);
  // "Free" tylko gdy darmowe dla wszystkich: "Free for ladies…", "Free before 9pm", "Free with…" + kwota AED to NIE jest darmowe.
  if (/^\s*free\b/i.test(text) && !m && !/^\s*free\s+(for|with|before|until|till|on|if|to|after|when)\b/i.test(text)) return 0;
  if (!m) return null;
  const n = Number(m[1].replace(/,/g, ''));
  return Number.isFinite(n) ? n : null;
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function monthYear(ts: string | null | undefined): string | null {
  if (!ts) return null;
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return null;
  return `${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
}

function isNew(created: string | null | undefined, now: Date): boolean {
  if (!created) return false;
  const day = created.slice(0, 10);
  return day >= NEW_BASELINE && day >= addDaysIso(-7, now);
}

function geoOf(r: { lat?: number | null; lng?: number | null }): [number, number] | null {
  return r.lat != null && r.lng != null ? [r.lat, r.lng] : null;
}

// Odległość: do dokładnego miejsca, gdy znamy współrzędne; inaczej do środka dzielnicy.
/** 4.12 (Aga): miejsca, które Google po samej nazwie myli – szukamy po pewnym punkcie obok. */
const MAP_QUERY: Record<string, string> = {
  'a4a41f29-b56f-4306-8289-df81a59de0ee': 'Umm Al Quwain National Museum, Umm Al Quwain', // UAQ Ghost Village – stare miasto przy forcie, nie plaża
};

function kmFor(zone: string | null, me: [number, number] | null, geo: [number, number] | null = null): number | null {
  if (!me) return null;
  if (geo) return distanceKm(me, geo);
  if (!zone || !ZONE_CENTER[zone]) return null;
  return distanceKm(me, ZONE_CENTER[zone]);
}

export function dealTimes(d: DealRow): string {
  const s = fmtTime(d.start_time);
  const e = fmtTime(d.end_time);
  if (s && e) return `${s} to ${e}`;
  if (s) return `from ${s}`;
  return '';
}

// Gdy w bazie nie ma informacji "w środku / na zewnątrz", zgadujemy po kategorii.
const OUT_CATS = ['beaches', 'parks', 'daytrips'];
const IN_CATS = ['museums', 'markets', 'studios'];

export function buildItems(data: AppData, me: [number, number] | null, now: Date = new Date()): Item[] {
  const soon = addDaysIso(7, now);
  const today = todayIso(now);
  const out: Item[] = [];

  for (const e0 of data.events) {
    const e = nextDay(e0, now);
    if (!e) continue;
    // 1.01.2027 (Bartosz, Waterfront Market): termin na karcie liczymy z pełnego okresu, gdy wydarzenie trwa codziennie
    const daily = isDaily(e0);
    const show = daily ? e0 : e;
    // Dzielnica: adres → pinezka → nazwa źródła (np. "WH 3" u źródła "Alserkal Avenue") → „Other areas”.
    const { city: itemCity, zone } = placeFor(e.city, geoOf(e), [e.venue, e.area], [e.source_name]);
    const price = e.is_free ? 0 : e.price_min_aed ?? parsePrice(e.price_text);
    const end = e.end_date ?? e.start_date;
    // już minione (dane z pamięci podręcznej z poprzednich dni) – nie w wyszukiwarce, Zapisanych ani w „Share plan”
    if (end < today || eventOverToday(e, now)) continue;
    out.push({
      key: `event:${e.id}`, kind: 'event', title: e.title, catKey: e.category === 'markets' ? 'market' : e.category, look: cat(e.category === 'markets' ? 'market' : e.category),  // 4.12 Bartosz: „Markets” i „Markets & Malls” dublowały się w filtrach wydarzeń
      icon: iconFor(e.category), when: fmtCardWhen(show, now), whenFull: fmtWhen(show) + runsUntil(e0, e),
      where: placeLine(e.venue, e.area), mapQuery: `${e.venue ?? e.area ?? e.title}, ${e.city}`,
      description: e.description, priceText: e.price_text, price, free: e.is_free || price === 0,
      kid: e.kid_friendly === true, pet: e.pet_friendly === true, ladies: e.ladies_only === true || LADIES_RE.test(`${e.title} ${e.description ?? ''}`),
      indoor: null, top: null, zone, city: itemCity, km: kmFor(zone, me, geoOf(e)), geo: geoOf(e),
      officialUrl: e.official_url ?? null, phone: e.phone ?? null, sourceName: e.source_name,
      checked: monthYear(e.verified_at ?? e.updated_at ?? e.created_at), verified: !!e.verified_at, isNew: isNew(e.created_at, now), created: e.created_at ?? null,
      endsSoon: isLongRunning(show) && end >= today && end <= soon, booking: e.registration_required, event: e,
    });
  }

  for (const p of data.places) {
    const { city: itemCity, zone } = placeFor(p.city, geoOf(p), [p.name, p.area]);
    const price = p.is_free ? 0 : parsePrice(p.price_text);
    out.push({
      key: `place:${p.id}`, kind: 'place', title: p.name, catKey: p.category, look: cat(p.category),
      icon: iconFor(p.category), when: p.hours_text, whenFull: p.hours_text, where: p.area,
      mapQuery: MAP_QUERY[p.id] ?? `${p.name}, ${p.city}`, description: p.description, priceText: p.price_text, price,
      free: p.is_free || price === 0, kid: p.kid_friendly === true, pet: p.pet_friendly === true,
      ladies: p.ladies_only === true || LADIES_RE.test(p.name), indoor: p.is_indoor ?? (OUT_CATS.includes(p.category ?? '') ? false : IN_CATS.includes(p.category ?? '') ? true : null), top: topRank(itemCity, p.name), zone, city: itemCity,
      km: kmFor(zone, me, geoOf(p)), geo: geoOf(p), officialUrl: p.official_url ?? null, phone: p.phone ?? null,
      sourceName: p.source_name, checked: monthYear(p.verified_at ?? p.checked_at ?? p.updated_at ?? p.created_at), verified: !!p.verified_at,
      checkedByUs: !p.verified_at && !!p.checked_at,
      isNew: isNew(p.created_at, now), created: p.created_at ?? null, endsSoon: false, booking: false, place: p,
    });
  }

  for (const d of data.deals) {
    const { city: itemCity, zone } = placeFor(d.city, geoOf(d), [d.venue, d.area]);
    const price = parsePrice(d.price_text);
    const times = dealTimes(d);
    const daysTxt = d.deal_type === 'staycation' && !(d.days_of_week ?? []).length
      ? (d.valid_until ? `Book by ${fmtDate(d.valid_until)}` : 'Hotel stay offer') : fmtDays(d.days_of_week);
    const when = `${daysTxt}${times ? ` · ${times}` : ''}`;
    const dt = dealTitle(d.title, d.venue);
    out.push({
      key: `deal:${d.id}`, kind: 'deal', title: dt?.title ?? withVenue(d.title, d.venue), rawTitle: d.title, catKey: d.deal_type ?? '', look: dealStyle(d.deal_type),
      icon: iconFor(d.deal_type), when, whenFull: when, where: dt ? placeLine(dt.where, d.area) : placeLine(d.venue, d.area),
      mapQuery: `${d.venue ?? d.title}, ${d.city}`, description: d.details, priceText: d.price_text, price,
      free: price === 0, kid: d.kid_friendly === true, pet: d.pet_friendly === true,
      ladies: d.ladies_only === true || d.deal_type === 'ladies_night' || LADIES_RE.test(d.title), indoor: null, top: null, zone,
      city: itemCity, km: kmFor(zone, me, geoOf(d)), geo: geoOf(d), officialUrl: d.official_url ?? null,
      phone: d.phone ?? null, sourceName: d.source_name, checked: monthYear(d.verified_at ?? d.updated_at ?? d.created_at), verified: !!d.verified_at,
      isNew: isNew(d.created_at, now), created: d.created_at ?? null,
      endsSoon: !!d.valid_until && d.valid_until >= today && d.valid_until <= soon, booking: false, deal: d,
    });
  }
  // Kilka ofert jednego miejsca o ogólnych nazwach dawało identyczne karty („Al Maya Island & Resort” ×3, zgłoszenie 28.11):
  // wtedy na karcie zostaje też nazwa oferty – „Al Maya Island & Resort · Saturday Day Pass”.
  const seen = new Map<string, number>();
  for (const i of out) if (i.kind === 'deal') seen.set(i.title, (seen.get(i.title) ?? 0) + 1);
  for (const i of out) {
    if (i.kind !== 'deal' || (seen.get(i.title) ?? 0) < 2 || !i.deal || i.title === i.deal.title) continue;
    i.title = `${i.title} · ${i.deal.title}`;
  }
  return out;
}

export function dealOnDay(d: DealRow, dow: number): boolean {
  return (d.days_of_week ?? []).includes(dow);
}

// Promocja trwa w tej chwili: dziś jest jej dzień i mieścimy się w godzinach.
// Zasada (24.11.2026): „On now” tylko gdy znamy godzinę końca. Day pass bez niej liczymy do 18:00; inne oferty bez końca – bez „On now”.
function dealEnd(d: DealRow): string | null {
  if (d.end_time) return d.end_time.slice(0, 5);
  return d.deal_type === 'day_pass' && d.start_time ? '18:00' : null;
}
export function dealOnNow(d: DealRow, now: Date = new Date()): boolean {
  if (!d.start_time) return false;
  const end = dealEnd(d);
  if (!end) return false;
  const hm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const start = d.start_time.slice(0, 5);
  // wczorajsza oferta po północy (czwartkowy ladies night 22:00–02:00 w piątek o 00:30) – test funkcji 30.11.2026
  if (end <= start && hm < end && dealOnDay(d, (now.getDay() + 6) % 7)) return true;
  if (!dealOnDay(d, now.getDay())) return false;
  return end > start ? start <= hm && hm <= end : hm >= start; // koniec po północy (22:00–02:00): trwa od startu do końca dnia
}
export function dealEndedToday(d: DealRow, now: Date = new Date()): boolean {
  const end = dealEnd(d);
  if (!dealOnDay(d, now.getDay()) || !end) return false;
  const hm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const start = d.start_time ? d.start_time.slice(0, 5) : '00:00';
  return end > start && hm > end; // end <= start = po północy (np. 22:00–02:00), wtedy nie uznajemy za zakończoną
}
// Czy na dziś to już koniec: jednodniowy event po godzinie końca (albo 3 h po starcie, gdy końca nie ma),
// a także wielodniowy (wystawa, festiwal) po dzisiejszej godzinie zamknięcia.
// 16.12.2026 (Bartosz: prawdziwa naprawa zamiast przesuwania daty): wydarzenie cotygodniowe (days_of_week, 0 = niedziela)
// pokazujemy jako jednodniowe w najbliższym pasującym dniu – nie codziennie między datą startu i końca.
export function weeklyNext(e: EventRow, now: Date = new Date()): EventRow | null {
  const days = e.days_of_week ?? [];
  if (!days.length) return e;
  const today = todayIso(now);
  const last = e.end_date ?? e.start_date;
  let d = e.start_date > today ? e.start_date : today;
  for (let k = 0; k < 8; k++) {
    if (d > last) return null;
    if (days.includes(new Date(`${d}T12:00:00Z`).getUTCDay())) {
      const one = { ...e, start_date: d, end_date: d };
      if (!(d === today && eventOverToday(one, now))) return one;
    }
    const x = new Date(`${d}T12:00:00Z`);
    x.setUTCDate(x.getUTCDate() + 1);
    d = x.toISOString().slice(0, 10);
  }
  return null;
}

/** Wielodniowe i codzienne: brak dni tygodnia albo wszystkie 7 (1.01.2027 – 7 dni pokazywało tylko dzisiejszą datę). */
export function isDaily(e: EventRow): boolean {
  return new Set(e.days_of_week ?? []).size % 7 === 0;
}
/** Najbliższy termin: codzienne zachowuje datę końca, a po dzisiejszym zamknięciu zaczyna się od jutra (nie znika z apki do północy). */
export function nextDay(e: EventRow, now: Date = new Date()): EventRow | null {
  if (!isDaily(e)) {
    const one = weeklyNext(e, now);
    return one && new Set(e.days_of_week ?? []).size >= 3 ? { ...one, series_end: e.end_date } : one;
  }
  const last = e.end_date ?? e.start_date;
  if (last > todayIso(now) && eventOverToday(e, now)) return { ...e, start_date: addDaysIso(1, now) };
  return e;
}
/** 3–6 dni w tygodniu (wystawa zamknięta w poniedziałki): obok najbliższego dnia także koniec okresu. */
function runsUntil(e0: EventRow, e: EventRow): string {
  const n = new Set(e0.days_of_week ?? []).size;
  return n >= 3 && n <= 6 && e0.end_date && e0.end_date > e.start_date ? ` · runs until ${fmtDate(e0.end_date)}` : '';
}

export function eventOverToday(e: EventRow, now: Date = new Date()): boolean {
  const today = todayIso(now);
  const end = e.end_date ?? e.start_date;
  if (e.start_date > today || end < today) return false;
  const mins = now.getHours() * 60 + now.getMinutes();
  const toMin = (t: string) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));
  if (e.end_time) {
    const et = toMin(e.end_time);
    const st = e.start_time ? toMin(e.start_time) : 0;
    return et > st && mins > et; // koniec po północy (np. 22:00–02:00) – nie chowamy
  }
  if (e.start_time && end === e.start_date) return mins > toMin(e.start_time) + 180;
  return false;
}
/** 4.12 Bartosz: wydarzenie trwa teraz – dziś w jego datach, znana godzina startu już minęła i jeszcze się nie skończyło. */
export function eventOnNow(e: EventRow, now: Date = new Date()): boolean {
  const today = todayIso(now);
  const end = e.end_date ?? e.start_date;
  if (e.start_date > today || end < today || !e.start_time) return false;
  const hm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const st = e.start_time.slice(0, 5);
  if (e.end_time && e.end_time.slice(0, 5) <= st) return hm >= st || hm < e.end_time.slice(0, 5); // po północy
  return hm >= st && !eventOverToday(e, now);
}
/** Pozycja, która dziś już się skończyła (do chowania w widokach „Today”). */
export function endedToday(i: Item, now: Date = new Date()): boolean {
  if (i.deal) return dealEndedToday(i.deal, now);
  if (i.event) return eventOverToday(i.event, now);
  return false;
}

export function placeOpen(p: PlaceRow | undefined, now: Date = new Date()): { open: boolean; until?: string } | null {
  const h = p?.hours;
  if (!h || !Object.keys(h).length) return null;
  const hm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const d = now.getDay();
  for (const [a, b] of h[String(d)] ?? []) {
    if (b > a ? hm >= a && hm < b : hm >= a) return { open: true, until: b === '24:00' && a === '00:00' ? undefined : b === '24:00' ? 'midnight' : b };
  }
  // zmiana zaczęta wczoraj i trwająca po północy, np. 18:00–02:00
  for (const [a, b] of h[String((d + 6) % 7)] ?? []) {
    if (b <= a && b !== '24:00' && hm < b) return { open: true, until: b };
  }
  return { open: false };
}

// Etykiety stanu: co trwa teraz, co się kończy, co jest nowe.
export function badgesFor(item: Item, now: Date = new Date()): string[] {
  const out: string[] = [];
  if (item.deal) {
    if (dealOnNow(item.deal, now)) out.push('On now');
    else if (dealOnDay(item.deal, now.getDay()) && !dealEndedToday(item.deal, now)) out.push('On today');
  }
  if (item.place) {
    const o = placeOpen(item.place, now);
    if (o?.open) out.push(o.until ? `Open till ${o.until}` : 'Open 24h');
  }
  if (item.endsSoon) out.push('Ends soon');
  if (item.isNew) out.push('New');
  return out;
}

// 2.12 (Bartosz): sortowanie widoczne nad listą – osobny zestaw dla każdej zakładki
export type SortKey = 'default' | 'soon' | 'near' | 'price' | 'popular' | 'open' | 'ending';
export const SORT_LABEL: Record<SortKey, string> = { default: 'For you', soon: 'Soonest', near: 'Nearest', price: 'Cheapest', popular: 'Popular', open: 'Open now', ending: 'Ending soon' };
// popularność: ile razy wpis dodano do ulubionych / otwarto (data/popular.json, liczone co noc)
let POP: Record<string, number> = {};
export function setPopularity(p: Record<string, number>) { POP = p || {}; }

const big = Number.MAX_SAFE_INTEGER;
const byKm = (a: Item, b: Item) => (a.km ?? big) - (b.km ?? big);
const byPrice = (a: Item, b: Item) => (a.price ?? big) - (b.price ?? big);

// 10.12.2026 (Bartosz, MSAI-631): przy remisie nie alfabet (A–Z wiecznie faworyzuje te same nazwy), tylko pora dnia
// (rano sport i natura, w dzień rodzina i kultura, wieczorem muzyka i wyjścia) i codziennie inna kolejność (stała przez cały dzień).
const DAYPART: Record<string, string[]> = {
  morning: ['sport', 'active', 'nature', 'parks', 'beaches', 'classes', 'breakfast', 'day_pass', 'kids', 'family'],
  day: ['kids', 'family', 'culture', 'museums', 'attractions', 'market', 'markets', 'food', 'lunch', 'brunch', 'classes', 'day_pass'],
  evening: ['music', 'nightlife', 'festivals', 'festival', 'food', 'dinner', 'night_out', 'happy_hour', 'quiz', 'community'],
};
export function daypartFit(catKey: string, now: Date): number {
  const h = now.getHours();
  const part = h >= 5 && h < 11 ? 'morning' : h >= 11 && h < 17 ? 'day' : 'evening';
  return DAYPART[part].includes(catKey) ? 1 : 0;
}
export function dailyRot(key: string, today: string): number {
  let h = 2166136261;
  const s = `${today}|${key}`;
  for (let k = 0; k < s.length; k++) { h ^= s.charCodeAt(k); h = Math.imul(h, 16777619); }
  // dobre wymieszanie bitów (murmur3 fmix32) – inaczej zmiana daty prawie nie zmienia kolejności
  h ^= h >>> 16; h = Math.imul(h, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

export function sortItems(items: Item[], sort: SortKey, now: Date = new Date()): Item[] {
  const today = todayIso(now);
  const dow = now.getDay();
  const tie = (a: Item, b: Item) => daypartFit(b.catKey, now) - daypartFit(a.catKey, now) || dailyRot(a.key, today) - dailyRot(b.key, today);
  const eff = (i: Item) => (i.event && i.event.start_date > today ? i.event.start_date : today);
  const base = (a: Item, b: Item): number => {
    if (a.kind === 'event' && b.kind === 'event') {
      return eff(a).localeCompare(eff(b)) || byKm(a, b) || tie(a, b);
    }
    if (a.kind === 'deal' && b.kind === 'deal') {
      const ta = Number(dealOnDay(b.deal!, dow)) - Number(dealOnDay(a.deal!, dow));
      return ta || byKm(a, b) || tie(a, b);
    }
    return byKm(a, b) || tie(a, b);
  };
  const copy = [...items];
  if (sort === 'near') return copy.sort((a, b) => byKm(a, b) || base(a, b));
  if (sort === 'price') return copy.sort((a, b) => (a.free ? 0 : 1) - (b.free ? 0 : 1) || byPrice(a, b) || base(a, b));
  if (sort === 'popular') return copy.sort((a, b) => (POP[b.key] ?? 0) - (POP[a.key] ?? 0) || (a.top ?? 99) - (b.top ?? 99) || base(a, b));
  if (sort === 'soon') {
    // najbliższe najpierw: dzień rozpoczęcia, potem godzina (bez godziny na końcu dnia)
    const t = (i: Item) => i.event?.start_time?.slice(0, 5) ?? '99:99';
    return copy.sort((a, b) => eff(a).localeCompare(eff(b)) || t(a).localeCompare(t(b)) || tie(a, b));
  }
  if (sort === 'ending') {
    const end = (i: Item) => i.deal?.valid_until ?? i.event?.end_date ?? '9999';
    return copy.sort((a, b) => end(a).localeCompare(end(b)) || base(a, b));
  }
  copy.sort(base);
  return mixEvents(copy, today);
}

// "Recommended" dla eventów: w obrębie tego samego dnia najpierw wydarzenia krótkie
// (koncert, spektakl), potem długie (wystawy trwające ponad tydzień), a kategorie
// na przemian, żeby jedna galeria z 30 wystawami nie zasłaniała reszty.
function mixEvents(sorted: Item[], today: string): Item[] {
  const out: Item[] = [];
  const eff = (i: Item) => (i.event && i.event.start_date > today ? i.event.start_date : today);
  const long = (i: Item) => {
    const e = i.event;
    if (!e || !e.end_date) return false;
    return (Date.parse(e.end_date) - Date.parse(e.start_date)) / 86400000 > 7;
  };
  let k = 0;
  while (k < sorted.length) {
    const it = sorted[k];
    if (it.kind !== 'event') { out.push(it); k++; continue; }
    const day = eff(it);
    let j = k;
    while (j < sorted.length && sorted[j].kind === 'event' && eff(sorted[j]) === day) j++;
    const group = sorted.slice(k, j);
    for (const part of [group.filter((i) => !long(i)), group.filter(long)]) {
      const byCat = new Map<string, Item[]>();
      for (const i of part) {
        const c = i.event?.category ?? '';
        if (!byCat.has(c)) byCat.set(c, []);
        byCat.get(c)!.push(i);
      }
      const queues = [...byCat.values()];
      while (queues.some((q) => q.length)) for (const q of queues) if (q.length) out.push(q.shift()!);
    }
    k = j;
  }
  return out;
}

// Słowa, po których wyszukiwarka przenosi od razu do gotowej zakładki z filtrem.
export type Shortcut = { tab: 'events' | 'places' | 'deals'; key: string; label: string };
const SHORTCUTS: [string[], Shortcut][] = [
  [['brunch'], { tab: 'deals', key: 'brunch', label: 'Brunch deals' }],
  [['day pass', 'daypass', 'pool pass', 'daycation'], { tab: 'deals', key: 'day_pass', label: 'Day passes' }],
  [['staycation', 'hotel stay', 'weekend stay'], { tab: 'deals', key: 'staycation', label: 'Staycations' }],
  [['happy hour'], { tab: 'deals', key: 'happy_hour', label: 'Happy hours' }],
  [['ladies night', "ladies' night", 'ladies'], { tab: 'deals', key: 'ladies_night', label: "Ladies' nights" }],
  [['quiz'], { tab: 'deals', key: 'quiz', label: 'Quiz nights' }],
  [['business lunch', 'lunch'], { tab: 'deals', key: 'lunch', label: 'Business lunches' }],
  [['karaoke', 'night out'], { tab: 'deals', key: 'night_out', label: 'Nights out' }],
  [['dinner'], { tab: 'deals', key: 'dinner', label: 'Dinner deals' }],
  [['beach', 'beaches', 'pool'], { tab: 'places', key: 'beaches', label: 'Beaches & Pools' }],
  [['park', 'parks'], { tab: 'places', key: 'parks', label: 'Parks & Nature' }],
  [['museum', 'museums', 'gallery'], { tab: 'places', key: 'museums', label: 'Museums & Culture' }],
  [['kids', 'play area', 'playground'], { tab: 'places', key: 'kids', label: 'Family & Kids' }],
  [['mall', 'malls', 'souk', 'souks', 'market'], { tab: 'places', key: 'markets', label: 'Markets & Malls' }],
  [['day trip', 'day trips'], { tab: 'places', key: 'daytrips', label: 'Day Trips' }],
  [['farm', 'farms', 'oasis', 'oases', 'desert'], { tab: 'places', key: 'daytrips', label: 'Day Trips (farms, oases, desert)' }],
  [['pottery', 'studio', 'classes'], { tab: 'places', key: 'studios', label: 'Classes & Studios' }],
  [['padel', 'cycling', 'running', 'kayak'], { tab: 'places', key: 'active', label: 'Sport & Active' }],
  [['concert', 'concerts', 'music', 'show', 'shows'], { tab: 'events', key: 'music', label: 'Music & Shows' }],
  [['festival', 'festivals'], { tab: 'events', key: 'festivals', label: 'Festivals' }],
  [['exhibition', 'art', 'culture'], { tab: 'events', key: 'culture', label: 'Culture & Art' }],
  [['sport', 'sports', 'fitness', 'race', 'run'], { tab: 'events', key: 'sport', label: 'Sport & Fitness' }],
  [['workshop', 'workshops'], { tab: 'events', key: 'classes', label: 'Classes & Workshops' }],
];

export function shortcutsFor(query: string): Shortcut[] {
  const q = query.trim().toLowerCase();
  if (q.length < 3) return [];
  return SHORTCUTS.filter(([words]) => words.some((w) => w === q || w.startsWith(q))).map(([, s]) => s);
}

// Odległość edycyjna z limitem (literówki): przerywa, gdy różnica przekracza max.
function editDist(a: string, b: string, max: number): number {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev2: number[] = [];
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    let best = i;
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      // zamienione sąsiednie litery ("nigth" → "night") liczą się jako jeden błąd
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
      if (cur[j] < best) best = cur[j];
    }
    if (best > max) return max + 1;
    prev2 = prev;
    prev = cur;
  }
  return prev[b.length];
}

// Słowo z literówką pasuje do słowa z tekstu (albo do jego początku: "brunh" ≈ "brunch", "louvr" ≈ "louvre").
function fuzzyWord(w: string, tokens: string[]): boolean {
  if (w.length < 4) return false;
  const max = w.length >= 7 ? 2 : 1;
  return tokens.some((t) => t.length >= w.length - max &&
    (editDist(w, t, max) <= max || (t.length > w.length && editDist(w, t.slice(0, w.length), max) <= max)));
}

export function searchItems(items: Item[], query: string): Item[] {
  const q = query.trim().toLowerCase();
  if (q.length < 2) return [];
  // Każde słowo musi pasować gdzieś w pozycji ("food festival" znajdzie festiwal jedzenia),
  // a końcówki liczby mnogiej nie przeszkadzają ("festivals" = "festival").
  const words = q.split(/\s+/).filter((w) => w.length >= 2).map((w) => (w.length > 4 ? w.replace(/(es|s)$/, '') : w));
  const hayOf = (i: Item) => [i.title, i.where, i.description, i.look.label, i.city, i.priceText].map((t) => (t ?? '').toLowerCase()).join(' | ');
  const exact = items.filter((i) => { const hay = hayOf(i); return words.every((w) => hay.includes(w)); });
  if (exact.length >= 3) return exact;
  // Mało wyników: dokładamy pozycje z literówką (tylko tytuł, miejsce i kategoria, żeby było szybko).
  const extra = items.filter((i) => {
    if (exact.includes(i)) return false;
    const hay = hayOf(i);
    const tokens = [i.title, i.where, i.look.label].join(' ').toLowerCase().split(/[^a-z0-9\u00c0-\u024f]+/).filter((t) => t.length >= 3);
    return words.every((w) => hay.includes(w) || fuzzyWord(w, tokens));
  });
  return [...exact, ...extra];
}

/** "Before or after": 2–3 oferty (happy hour, kolacja, wieczór) w tej samej dzielnicy w dniu eventu. */
const NEARBY_TYPES = new Set(['happy_hour', 'dinner', 'night_out', 'ladies_night']);
export function nearbyDeals(ev: Item, all: Item[], max = 3): Item[] {
  if (ev.kind !== 'event' || !ev.event) return [];
  const today = todayIso();
  const day = ev.event.start_date > today ? ev.event.start_date : today;
  const [y, m, d] = day.split('-').map(Number);
  const dow = new Date(y, m - 1, d).getDay();
  const near = (x: Item) => {
    if (ev.geo && x.geo) return distanceKm(ev.geo, x.geo) <= 3;
    return !!ev.zone && !isOtherZone(ev.zone) && x.zone === ev.zone;
  };
  return all
    .filter((x) => x.kind === 'deal' && x.city === ev.city && NEARBY_TYPES.has(x.catKey) && !!x.deal && dealOnDay(x.deal, dow) && near(x))
    .sort((a, b) => (ev.geo && a.geo && b.geo ? distanceKm(ev.geo, a.geo) - distanceKm(ev.geo, b.geo) : 0))
    .slice(0, max);
}
