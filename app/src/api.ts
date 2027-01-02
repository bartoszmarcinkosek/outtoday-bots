import AsyncStorage from '@react-native-async-storage/async-storage';
import { applyGate } from './gate';
import { SUPABASE_KEY, SUPABASE_URL } from './config';

export type EventRow = {
  id: string;
  title: string;
  description: string | null;
  category: string;
  start_date: string;
  end_date: string | null;
  start_time: string | null;
  end_time: string | null;
  venue: string | null;
  area: string | null;
  city: string;
  price_text: string | null;
  is_free: boolean;
  kid_friendly?: boolean;
  price_min_aed?: number | null;
  series_end?: string | null; // 1.01.2027: tylko w apce (logic.ts nextDay) – koniec okresu, gdy karta pokazuje najbliższy z 3–6 dni w tygodniu
  days_of_week?: number[] | null; // 16.12.2026: wydarzenie cotygodniowe – tylko te dni tygodnia (0 = niedziela); puste = codziennie od startu do końca
  pet_friendly?: boolean;
  ladies_only?: boolean;
  official_url?: string | null;
  lat?: number | null;
  lng?: number | null;
  phone?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  registration_required: boolean;
  url: string | null;
  source_name: string | null;
  source_url: string | null;
  verified_at: string | null;
};

export type PlaceRow = {
  id: string;
  verified_at?: string | null;
  checked_at?: string | null; // „Checked by OutToday” – miejsca bez organizatora (1.12.2026)
  name: string;
  description: string | null;
  category: string;
  area: string | null;
  city: string;
  hours_text: string | null;
  hours?: Record<string, string[][]> | null; // 0 = niedziela, [["10:00","22:00"]]
  price_text: string | null;
  is_free: boolean;
  kid_friendly?: boolean;
  is_indoor?: boolean;
  pet_friendly?: boolean;
  ladies_only?: boolean;
  official_url?: string | null;
  lat?: number | null;
  lng?: number | null;
  phone?: string | null;
  created_at?: string | null;
  updated_at?: string | null;

  url: string | null;
  source_name: string | null;
};

export type DealRow = {
  id: string;
  verified_at?: string | null;
  deal_type: string | null;
  title: string;
  details: string | null;
  venue: string | null;
  area: string | null;
  city: string;
  days_of_week: number[] | null;
  start_time: string | null;
  end_time: string | null;
  price_text: string | null;
  valid_until: string | null;
  kid_friendly?: boolean;
  pet_friendly?: boolean;
  ladies_only?: boolean;
  official_url?: string | null;
  lat?: number | null;
  lng?: number | null;
  phone?: string | null;
  created_at?: string | null;
  updated_at?: string | null;

  url: string | null;
  source_name: string | null;
};

export type AppData = { events: EventRow[]; places: PlaceRow[]; deals: DealRow[]; fetchedAt: string; notice?: string | null }; // notice: ramka na górze apki (app/notice.json → snapshot)

const CACHE_KEY = 'outtoday.data.v1';

// Tylko potrzebne kolumny (bez "evidence" itp.), stronami po 1000 – Supabase oddaje najwyżej 1000 wierszy naraz.
async function getTable<T>(table: string, order: string, select: string, extra = ''): Promise<T[]> {
  const out: T[] = [];
  for (let from = 0; from < 20000; from += 1000) {
    const url = `${SUPABASE_URL}/rest/v1/${table}?select=${select}&order=${order}${extra}`;
    const headers = { apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}`, Range: `${from}-${from + 999}` };
    let res = await fetch(url, { headers });
    // Chwilowy błąd serwera/bramki (502/503/504) – jedna ponowna próba po krótkiej przerwie.
    for (let retry = 0; retry < 2 && [502, 503, 504].includes(res.status); retry++) {
      await new Promise((r) => setTimeout(r, 1500 * (retry + 1)));
      res = await fetch(url, { headers });
    }
    if (!res.ok) {
      throw new Error(`${table}: ${res.status} ${await res.text()}`);
    }
    const page = (await res.json()) as T[];
    out.push(...page);
    if (page.length < 1000) break;
  }
  return out;
}

const EVENT_COLS = 'id,title,description,category,start_date,end_date,start_time,end_time,venue,area,city,price_text,is_free,kid_friendly,price_min_aed,pet_friendly,ladies_only,official_url,lat,lng,phone,created_at,updated_at,registration_required,url,source_name,source_url,verified_at,days_of_week';
const PLACE_COLS = 'id,name,description,category,area,city,hours_text,hours,price_text,is_free,kid_friendly,is_indoor,pet_friendly,ladies_only,official_url,lat,lng,phone,created_at,updated_at,url,source_name,verified_at,checked_at';
const DEAL_COLS = 'id,deal_type,title,details,venue,area,city,days_of_week,start_time,end_time,price_text,valid_until,kid_friendly,pet_friendly,ladies_only,official_url,lat,lng,phone,created_at,updated_at,url,source_name,verified_at';

// Zapis w kawałkach po ~500 KB: na Androidzie jedna wartość powyżej ~2 MB nie da się odczytać,
// a cała baza jest już większa. Dzięki temu apka startuje od razu z ostatnimi danymi.
const CHUNK = 500_000;

async function saveCache(data: AppData): Promise<void> {
  const raw = JSON.stringify(data);
  const parts: [string, string][] = [];
  for (let i = 0; i * CHUNK < raw.length; i++) parts.push([`${CACHE_KEY}:${i}`, raw.slice(i * CHUNK, (i + 1) * CHUNK)]);
  await AsyncStorage.multiSet([...parts, [`${CACHE_KEY}:n`, String(parts.length)]]);
  AsyncStorage.removeItem(CACHE_KEY).catch(() => undefined); // stary zapis w jednym kawałku
}

export async function loadCached(): Promise<AppData | null> {
  try {
    const n = Number(await AsyncStorage.getItem(`${CACHE_KEY}:n`));
    if (n > 0) {
      const got = await AsyncStorage.multiGet(Array.from({ length: n }, (_, i) => `${CACHE_KEY}:${i}`));
      if (got.every(([, v]) => v != null)) return JSON.parse(got.map(([, v]) => v).join('')) as AppData;
    }
    const raw = await AsyncStorage.getItem(CACHE_KEY);
    return raw ? (JSON.parse(raw) as AppData) : null;
  } catch {
    return null;
  }
}

function todayUae(): string {
  return new Date(Date.now() + 4 * 3600000).toISOString().slice(0, 10); // data w ZEA (UTC+4)
}

// 13.12.2026: dane z gotowego pliku (gałąź „data” repozytorium) – bez kosztu transferu bazy.
// 18.12.2026: najpierw GitHub raw (pamięć podręczna 5 min, zawsze najnowszy plik), dopiero potem jsDelivr – jsDelivr
// po wymuszonym odświeżeniu potrafił godzinami podawać starsze paczki (różne serwery różne wersje).
// Gdy oba źródła zawiodą albo plik jest starszy niż 36 godz., apka czyta bazę jak dotąd (Supabase).
export const SNAPSHOT_URLS = [
  'https://raw.githubusercontent.com/bartoszmarcinkosek/outtoday-bots/data/snapshot.json',
  'https://cdn.jsdelivr.net/gh/bartoszmarcinkosek/outtoday-bots@data/snapshot.json',
];
export const SNAPSHOT_URL = SNAPSHOT_URLS[1];
type Raw = { events: EventRow[]; places: PlaceRow[]; deals: DealRow[]; notice?: string | null };

async function fetchSnapshotFrom(url: string): Promise<Raw | null> {
  try {
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 10000);
    const res = await fetch(url, { signal: ctl.signal });
    clearTimeout(t);
    if (!res.ok) return null;
    const j = await res.json() as { v?: number; generatedAt?: string } & Partial<Raw>;
    const age = Date.now() - Date.parse(j.generatedAt ?? '');
    if (j.v !== 1 || !(age >= -3600_000 && age < 36 * 3600_000)) return null;
    if (!Array.isArray(j.events) || !Array.isArray(j.places) || !Array.isArray(j.deals)) return null;
    if (j.events.length < 100 || j.places.length < 100) return null; // pusty/uszkodzony plik – lepiej baza
    const today = todayUae();
    const events = j.events.filter((e) => (e.end_date ?? e.start_date) >= today); // jak filtr w zapytaniu do bazy
    return { events, places: j.places, deals: j.deals, notice: typeof j.notice === 'string' && j.notice.trim() ? j.notice.trim() : null };
  } catch {
    return null;
  }
}

async function fetchSnapshot(): Promise<Raw | null> {
  for (const url of SNAPSHOT_URLS) {
    const r = await fetchSnapshotFrom(url);
    if (r) return r;
  }
  return null;
}

// Surowe dane z bazy (bez bramki) – używa ich też skrypt tworzący plik (scripts/snapshot.ts).
export async function fetchFromDb(): Promise<Raw> {
  const [events, places, deals] = await Promise.all([
    // tylko eventy, które jeszcze trwają albo dopiero będą (minione nie są potrzebne)
    getTable<EventRow>('events', 'start_date.asc,start_time.asc.nullslast,id.asc', EVENT_COLS,
      `&or=(end_date.gte.${todayUae()},and(end_date.is.null,start_date.gte.${todayUae()}))`),
    getTable<PlaceRow>('places', 'name.asc,id.asc', PLACE_COLS),
    getTable<DealRow>('deals', 'title.asc,id.asc', DEAL_COLS),
  ]);
  return { events, places, deals };
}

export async function fetchAll(): Promise<AppData> {
  const { events, places, deals, notice } = (await fetchSnapshot()) ?? (await fetchFromDb());
  // Bramka kompletności (src/gate.ts): świeże karty z brakami czekają, aż nocne boty je uzupełnią.
  const data: AppData = applyGate({ events, places, deals, fetchedAt: new Date().toISOString(), notice: notice ?? null });
  try {
    await saveCache(data);
  } catch {
    // Brak pamięci podręcznej nie blokuje działania apki.
  }
  return data;
}

// Zgłoszenie eventu od użytkownika (tabela suggestions: apka może tylko dodawać).
export type Suggestion = { title: string; event_date?: string; venue?: string; city?: string; link?: string; note?: string; contact?: string };

export async function sendSuggestion(s: Suggestion): Promise<void> {
  const body = Object.fromEntries(Object.entries(s).map(([k, v]) => [k, (v ?? '').trim() || null]));
  const res = await fetch(`${SUPABASE_URL}/rest/v1/suggestions`, {
    method: 'POST',
    headers: {
      apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}`,
      'Content-Type': 'application/json', Prefer: 'return=minimal',
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status}`);
}
