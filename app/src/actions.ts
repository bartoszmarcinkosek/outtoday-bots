// Czysta logika przycisków (Remind me, Share, mapy, plan, link do wpisu, „nowe od ostatniej wizyty”).
// Bez importów z React Native – dzięki temu testy funkcji (scripts/functests) wywołują ją bezpośrednio.
import type { EventRow } from './api';
import { rangeFor } from './dates';
import type { Item } from './logic';
import { todayIso } from './logic';

/** Dzień z „Pick a date” / Weekend, który ma trafić do przypomnienia. Tylko w zakładce Events –
 *  karta otwarta z ekranu Today (albo z linku) nie bierze daty wybranej wcześniej w Events. */
export function pickedDateFor(tab: string, day: string, now: Date = new Date()): string | null {
  if (tab !== 'events' || day === 'today' || day === 'any' || day === 'all') return null;
  return rangeFor(day, now)[0];
}

/** Godziny wpisu do kalendarza. Godziny wydarzeń są czasem UAE (UTC+4): telefon w innej strefie dostaje właściwą chwilę. */
export function reminderWindow(e: EventRow, picked?: string | null, now: Date = new Date()): { start: Date; end: Date; allDay: boolean } {
  const today = todayIso(now);
  let day = e.start_date >= today ? e.start_date : today;
  if (picked && picked > day && picked <= (e.end_date ?? e.start_date)) day = picked;
  const [y, m, d] = day.split('-').map(Number);
  const at = (t: string | null, fallbackHour: number) => {
    const [h, min] = (t ?? `${fallbackHour}:00`).split(':').map(Number);
    return t ? new Date(Date.UTC(y, m - 1, d, h - 4, min)) : new Date(y, m - 1, d, h, min);
  };
  const start = at(e.start_time, 9);
  let end = e.end_time ? at(e.end_time, 10) : new Date(start.getTime() + 2 * 3600 * 1000);
  // koniec po północy (22:00–02:00): następnego dnia, a nie godzina po starcie
  if (e.start_time && e.end_time && end <= start) end = new Date(end.getTime() + 24 * 3600 * 1000);
  return { start, end: end > start ? end : new Date(start.getTime() + 3600 * 1000), allDay: !e.start_time };
}

export function shareLink(item: Item): string {
  return `https://outtodayapp.github.io/e/${item.key.replace(':', '-')}.html`;
}

/** Tekst udostępniania: iPhone – link osobno (podgląd w WhatsApp), Android – link w tekście. */
export function shareContent(item: Item, os: string): { message: string; url?: string } {
  const link = shareLink(item);
  if (os === 'ios') return { message: [item.title, item.whenFull, item.where, item.priceText].filter(Boolean).join('\n'), url: link };
  return { message: [item.title, item.whenFull, item.where, item.priceText, '', `More on OutToday: ${link}`].filter(Boolean).join('\n') };
}

export function mapLinks(item: Item): { google: string; waze: string } {
  const q = encodeURIComponent(item.mapQuery);
  return {
    google: `https://www.google.com/maps/dir/?api=1&destination=${item.geo ? `${item.geo[0]},${item.geo[1]}` : q}`,
    waze: item.geo ? `https://waze.com/ul?ll=${item.geo[0]},${item.geo[1]}&navigate=yes` : `https://waze.com/ul?q=${q}&navigate=yes`,
  };
}

/** „Share plan”: posortowane zapisane eventy (max 12) jednym tekstem. */
export function planText(sorted: Item[]): string {
  const lines = sorted.slice(0, 12).map((i) => `• ${i.title}\n  ${[i.when, i.where].filter(Boolean).join(' · ')}\n  ${shareLink(i)}`);
  return `Our plan 🗓\n\n${lines.join('\n\n')}\n\nFound on OutToday: https://outtodayapp.github.io`;
}

/** outtoday://item?id=event:<uuid> -> "event:<uuid>" */
export function deepLinkId(url?: string | null): string {
  return url ? decodeURIComponent((url.match(/[?&]id=([^&]+)/) ?? [])[1] ?? '') : '';
}

/** Wpisy dodane po ostatniej wizycie (baner „N new listings since your last visit”). */
export function newSince(items: Item[], prevVisit: number | null): Item[] {
  return prevVisit ? items.filter((i) => i.created && Date.parse(i.created) > prevVisit) : [];
}
