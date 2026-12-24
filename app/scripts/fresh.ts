// 24.12.2026 (Supabase: przekroczony limit transferu 5,5 GB): Snapshot i kontrola zdjęć pobierały całą bazę (ok. 1 MB) ponad 100 razy
// dziennie, także bez żadnej zmiany. Teraz: bierzemy ostatni plik z GitHuba (darmowy) i dociągamy z bazy tylko nowe i zmienione karty.
// Co 6 godzin pełny odczyt – łapie poprawki zapisane bez updated_at (niektóre stare skrypty go nie ustawiają).
import { fetchFromDb, SNAPSHOT_URLS } from '../src/api';
import { SUPABASE_KEY, SUPABASE_URL } from '../src/config';

type Row = Record<string, any>;
export type Fresh = { events: Row[]; places: Row[]; deals: Row[]; fullAt: string };
const FULL_EVERY_H = 6; // Supabase liczy transfer PRZED kompresją: pełny odczyt = ok. 3,1 MB
const today = () => new Date(Date.now() + 4 * 3600000).toISOString().slice(0, 10);
const H = { apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}` };

async function q(path: string, headers: Record<string, string> = {}): Promise<{ rows: Row[]; total: number }> {
  for (let i = 0; ; i++) {
    const res = await fetch(`${SUPABASE_URL}/rest/v1/${path}`, { headers: { ...H, ...headers } });
    if (res.ok) return { rows: await res.json() as Row[], total: Number((res.headers.get('content-range') ?? '').split('/')[1]) };
    if (i >= 2) throw new Error(`${path.slice(0, 60)}: ${res.status} ${(await res.text()).slice(0, 200)}`);
    await new Promise((r) => setTimeout(r, 3000 * (i + 1)));
  }
}

const cmp = (a: any, b: any) => (a == null ? (b == null ? 0 : 1) : b == null ? -1 : a < b ? -1 : a > b ? 1 : 0);
const by = (...ks: string[]) => (a: Row, b: Row) => { for (const k of ks) { const c = cmp(a[k], b[k]); if (c) return c; } return 0; };

async function table(name: 'events' | 'places' | 'deals', old: Row[]): Promise<{ rows: Row[]; changed: number; gone: number }> {
  const t = today();
  const flt = name === 'events' ? `&or=(end_date.gte.${t},and(end_date.is.null,start_date.gte.${t}))` : '';
  const prev = name === 'events' ? old.filter((e) => (e.end_date ?? e.start_date) >= t) : old;
  // 120 ostatnio zmienionych kart + liczba wszystkich (kilka KB). Samo porównanie największej daty nie wystarcza:
  // jedna paczka poprawek ma tę samą godzinę, a plik mógł powstać w połowie jej zapisywania.
  const top = await q(`${name}?select=id,updated_at&order=updated_at.desc.nullslast&limit=120${flt}`, { Prefer: 'count=exact' });
  const known = new Map(prev.map((r) => [r.id, r.updated_at ?? null]));
  if (top.total === prev.length && top.rows.every((r) => known.has(r.id) && known.get(r.id) === (r.updated_at ?? null))) return { rows: prev, changed: 0, gone: 0 };
  const now = new Map<string, string | null>();
  for (let f = 0; ; f += 1000) {
    const p = await q(`${name}?select=id,updated_at&order=id${flt}`, { Range: `${f}-${f + 999}` });
    p.rows.forEach((r) => now.set(r.id, r.updated_at));
    if (p.rows.length < 1000) break;
  }
  const had = new Map(prev.map((r) => [r.id, r]));
  const need = [...now].filter(([id, u]) => !had.has(id) || (had.get(id)!.updated_at ?? null) !== (u ?? null)).map(([id]) => id);
  const cols = Object.keys(prev[0]).join(',');
  for (let i = 0; i < need.length; i += 60) {
    const p = await q(`${name}?select=${cols}&id=in.(${need.slice(i, i + 60).join(',')})`);
    p.rows.forEach((r) => had.set(r.id, r));
  }
  const rows = [...now.keys()].filter((id) => had.has(id)).map((id) => had.get(id)!);
  return { rows, changed: need.length, gone: prev.filter((r) => !now.has(r.id)).length };
}

export async function freshRaw(): Promise<Fresh> {
  try {
    if (process.env.FULL) throw new Error('wymuszony pełny odczyt');
    const res = await fetch(process.env.SNAP_SRC ?? `${SNAPSHOT_URLS[0]}?t=${Date.now()}`);
    const j: any = res.ok ? await res.json() : null;
    const age = (Date.now() - Date.parse(j?.fullAt ?? '')) / 3600000;
    if (!(age >= 0 && age < FULL_EVERY_H) || j.events.length < 100 || j.places.length < 100 || j.deals.length < 1) throw new Error(`plik bez pełnego odczytu z ostatnich ${FULL_EVERY_H} h`);
    const ev = await table('events', j.events), pl = await table('places', j.places), de = await table('deals', j.deals);
    console.error(`SNAP|przyrostowo|zmienione ${ev.changed}/${pl.changed}/${de.changed}|zdjęte ${ev.gone}/${pl.gone}/${de.gone}|pełny odczyt sprzed ${age.toFixed(1)} h`);
    return { events: ev.rows.sort(by('start_date', 'start_time', 'id')), places: pl.rows.sort(by('name', 'id')), deals: de.rows.sort(by('title', 'id')), fullAt: j.fullAt };
  } catch (e) {
    console.error(`SNAP|pełny odczyt bazy|${String(e).slice(0, 160)}`);
    return { ...(await fetchFromDb()), fullAt: new Date().toISOString() } as Fresh;
  }
}
declare const process: { env: Record<string, string | undefined> };
