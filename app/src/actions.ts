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

/** Wpisy dodane po ostatniej wizycie. 10.12.2026: tylko wydarzenia z najbliższych 14 dni i oferty (miejsca nie są „nowością” do zaplanowania). */
export function newSince(items: Item[], prevVisit: number | null, now: Date = new Date()): Item[] {
  if (!prevVisit) return [];
  const today = todayIso(now);
  const until = todayIso(new Date(now.getTime() + 14 * 86400000));
  return items.filter((i) => i.created && Date.parse(i.created) > prevVisit
    && ((i.kind === 'event' && !!i.event && i.event.start_date <= until && (i.event.end_date ?? i.event.start_date) >= today) || i.kind === 'deal'));
}

/** 10.12.2026 (Bartosz „tak”): baner mówi CO nowego, np. „New this week: 5 in Music & Shows, 3 in Food · 4 free”.
 *  Najpierw kategorie, które użytkownik ogląda najczęściej (profil „For you”), plus jedna spoza jego nawyków. Liczby powyżej 20 -> „20+”. */
export function newBanner(list: Item[], habits: Record<string, number>, prevVisit: number | null, now: Date = new Date()): string {
  if (!list.length) return '';
  const n = (x: number) => (x > 20 ? '20+' : String(x));
  const groups: Record<string, { label: string; cat: string; c: number }> = {};
  for (const i of list) {
    const label = i.look?.label ?? i.catKey;
    (groups[label] ??= { label, cat: i.catKey, c: 0 }).c += 1;
  }
  const all = Object.values(groups).sort((a, b) => b.c - a.c || a.label.localeCompare(b.label));
  const mine = all.filter((g) => (habits[g.cat] ?? 0) > 0).sort((a, b) => (habits[b.cat] ?? 0) - (habits[a.cat] ?? 0) || b.c - a.c);
  const other = all.filter((g) => !((habits[g.cat] ?? 0) > 0));
  const pick = mine.length ? [...mine.slice(0, 2), ...other.slice(0, 1)] : all.slice(0, 2);
  const free = list.filter((i) => i.free).length;
  const week = prevVisit != null && now.getTime() - prevVisit <= 7 * 86400000;
  const parts = pick.map((g) => `${n(g.c)} in ${g.label}`).join(', ');
  return `${week ? 'New this week' : 'New since your last visit'}: ${parts}${free ? ` · ${n(free)} free` : ''}`;
}
