// Wspólne narzędzia testów funkcji (cotygodniowy test, zatwierdzony 27.11.2026). Bez sieci, stałe daty.
import type { AppData, DealRow, EventRow, PlaceRow } from '../../src/api';

let n = 0;
let failed = 0;
export function eq(name: string, got: unknown, want: unknown) {
  n++;
  const g = JSON.stringify(got), w = JSON.stringify(want);
  if (g !== w) { failed++; console.log(`  FAIL [${process.env.TZ}] ${name}\n     got:  ${g}\n     want: ${w}`); }
}
export function ok(name: string, cond: boolean, info?: unknown) { eq(name + (info !== undefined && !cond ? ` (${JSON.stringify(info)})` : ''), cond, true); }
export function done(file: string) {
  console.log(`${file} [${process.env.TZ}]: ${n - failed}/${n} ok`);
  if (failed) process.exitCode = 1;
}
/** Czas lokalny telefonu (w strefie z TZ). */
export const at = (y: number, mo: number, d: number, h = 10, mi = 0) => new Date(y, mo - 1, d, h, mi);

let id = 0;
export function ev(p: Partial<EventRow>): EventRow {
  return { id: `e${++id}`, title: 'Test Event', description: null, category: 'music', start_date: '2026-12-01', end_date: null,
    start_time: null, end_time: null, venue: 'Test Venue', area: null, city: 'Abu Dhabi', price_text: null, is_free: false,
    registration_required: false, url: null, source_name: null, source_url: null, verified_at: null, ...p };
}
export function deal(p: Partial<DealRow>): DealRow {
  return { id: `d${++id}`, deal_type: 'happy_hour', title: 'Happy Hour', details: null, venue: 'Test Bar', area: null, city: 'Abu Dhabi',
    days_of_week: [0, 1, 2, 3, 4, 5, 6], start_time: null, end_time: null, price_text: null, valid_until: null, url: null, source_name: null, ...p };
}
export function place(p: Partial<PlaceRow>): PlaceRow {
  return { id: `p${++id}`, name: 'Test Place', description: null, category: 'parks', area: null, city: 'Abu Dhabi', hours_text: null,
    price_text: null, is_free: false, url: null, source_name: null, ...p };
}
export const data = (events: EventRow[] = [], places: PlaceRow[] = [], deals: DealRow[] = []): AppData => ({ events, places, deals, fetchedAt: '' });
