// Bramka kompletności (Bartosz 11.12.2026: „nie uczymy się na błędach?” → „tak”).
// Świeża karta (dodana w ostatnich 30 godzinach), której brakuje pinezki, opisu albo ceny, czeka w ukryciu,
// aż nocne boty ją uzupełnią (geocode 01:23, fill-desc 02:41, price-finder 03:13). Po 30 godzinach pokazuje się
// i tak, żeby żadna karta nie zginęła. Wydarzenia, które zaczynają się dziś albo jutro, nigdy nie czekają.
import type { AppData, DealRow, EventRow, PlaceRow } from './api';

export const HOLD_HOURS = 30;

const noPin = (r: { lat?: number | null; lng?: number | null }) => r.lat == null || r.lng == null;
const short = (t: string | null | undefined, min: number) => (t || '').trim().length < min;

function fresh(created: string | null | undefined, now: Date): boolean {
  if (!created) return false;
  const t = Date.parse(created);
  return !Number.isNaN(t) && now.getTime() - t < HOLD_HOURS * 3600000;
}

function uaeDate(now: Date, plusDays = 0): string {
  return new Date(now.getTime() + 4 * 3600000 + plusDays * 86400000).toISOString().slice(0, 10);
}

export function eventHeld(e: EventRow, now: Date): boolean {
  if (!fresh(e.created_at, now)) return false;
  if (e.start_date <= uaeDate(now, 1)) return false; // dziś/jutro – pokazujemy od razu
  const noPrice = !e.is_free && !(e.price_text || '').trim();
  return noPin(e) || short(e.description, 60) || noPrice;
}

export function dealHeld(d: DealRow, now: Date): boolean {
  return fresh(d.created_at, now) && (noPin(d) || short(d.details, 30));
}

export function placeHeld(p: PlaceRow, now: Date): boolean {
  // 24.12: wycieczka z odbiorem z hotelu nie ma stałego miejsca – brak pinezki jej nie ukrywa
  return fresh(p.created_at, now) && ((noPin(p) && p.category !== 'daytrips') || short(p.description, 60));
}

export function applyGate(data: AppData, now: Date = new Date()): AppData {
  return {
    ...data,
    events: data.events.filter((e) => !eventHeld(e, now)),
    deals: data.deals.filter((d) => !dealHeld(d, now)),
    places: data.places.filter((p) => !placeHeld(p, now)),
  };
}
