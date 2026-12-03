// Powiadomienia lokalne (1.12.2026, Bartosz: „zróbmy wszystko”): bez serwera i bez tokenów.
//  • przypomnienie godzinę przed zapisanym wydarzeniem,
//  • w czwartek o 17:00 – „Twój weekend w <mieście>” z 3 prawdziwymi propozycjami (na 3 najbliższe weekendy).
// Moduł natywny jest tylko w wersji apki od 1.0.1 – w starszych instalacjach wszystko tu po cichu nic nie robi
// (ta sama aktualizacja OTA trafia do obu wersji).
import { Platform } from 'react-native';
import { requireOptionalNativeModule } from 'expo-modules-core';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Item } from './logic';

type N = typeof import('expo-notifications');
let mod: N | null | undefined;
function N(): N | null {
  if (mod !== undefined) return mod;
  try {
    mod = requireOptionalNativeModule('ExpoNotificationScheduler') ? (require('expo-notifications') as N) : null;
  } catch {
    mod = null;
  }
  return mod;
}
export const notifyAvailable = () => !!N();

const ASKED_KEY = 'outtoday.notify.asked.v1';
const CHANNEL = 'reminders';
let ready = false;

async function setup(n: N) {
  if (ready) return;
  ready = true;
  n.setNotificationHandler({
    handleNotification: async () => ({ shouldShowBanner: true, shouldShowList: true, shouldPlaySound: false, shouldSetBadge: false }),
  });
  if (Platform.OS === 'android') {
    await n.setNotificationChannelAsync(CHANNEL, { name: 'Reminders & weekend picks', importance: n.AndroidImportance.DEFAULT });
  }
}

export async function notifyGranted(): Promise<boolean> {
  const n = N();
  if (!n) return false;
  try {
    await setup(n);
    const p = await n.getPermissionsAsync();
    return p.granted || p.ios?.status === n.IosAuthorizationStatus.PROVISIONAL;
  } catch { return false; }
}

/** Czy już pytaliśmy (żeby nie pytać przy każdym serduszku). */
export async function notifyAsked(): Promise<boolean> {
  return (await AsyncStorage.getItem(ASKED_KEY)) === '1';
}

/** Systemowe pytanie o zgodę. Wołać tylko po tym, jak użytkownik sam powiedział „tak” w apce. */
export async function notifyAsk(): Promise<boolean> {
  const n = N();
  if (!n) return false;
  AsyncStorage.setItem(ASKED_KEY, '1').catch(() => undefined);
  try {
    await setup(n);
    const p = await n.requestPermissionsAsync();
    return p.granted || p.ios?.status === n.IosAuthorizationStatus.PROVISIONAL;
  } catch { return false; }
}

function startOf(it: Item): Date | null {
  const e = it.event;
  if (!e?.start_date || !e.start_time) return null;
  const [y, m, d] = e.start_date.split('-').map(Number);
  const [hh, mm] = e.start_time.split(':').map(Number);
  return new Date(y, m - 1, d, hh, mm);
}

/** Przypomnienia o zapisanych wydarzeniach: ustawia brakujące, kasuje te od usuniętych serduszek. */
export async function syncReminders(saved: Item[]) {
  const n = N();
  if (!n || !(await notifyGranted())) return;
  try {
    const have = new Set((await n.getAllScheduledNotificationsAsync()).map((r) => r.identifier).filter((i) => i.startsWith('fav:')));
    const want = new Map<string, Item>();
    const now = Date.now();
    for (const it of saved) {
      const s = startOf(it);
      if (s && s.getTime() - 60 * 60e3 > now + 60e3 && s.getTime() - now < 60 * 24 * 3600e3) want.set('fav:' + it.key, it);
    }
    for (const id of have) if (!want.has(id)) await n.cancelScheduledNotificationAsync(id);
    for (const [id, it] of want) {
      if (have.has(id)) continue;
      const s = startOf(it)!;
      const where = it.event?.venue ? ` · ${it.event.venue}` : '';
      await n.scheduleNotificationAsync({
        identifier: id,
        content: { title: `In 1 hour: ${it.title}`, body: `Starts at ${it.event!.start_time!.slice(0, 5)}${where}`, data: { key: it.key } },
        trigger: { type: n.SchedulableTriggerInputTypes.DATE, date: new Date(s.getTime() - 60 * 60e3), channelId: CHANNEL },
      });
    }
  } catch { /* powiadomienia nigdy nie psują apki */ }
}

const WEEKEND_DIGEST = false;

/** Czwartek 17:00: propozycje na 3 najbliższe weekendy (treść liczona przy każdym otwarciu apki). */
export async function syncWeekend(city: string, picksFor: (fri: Date) => Item[]) {
  const n = N();
  if (!n || !(await notifyGranted())) return;
  try {
    for (const r of await n.getAllScheduledNotificationsAsync()) if (r.identifier.startsWith('weekend:')) await n.cancelScheduledNotificationAsync(r.identifier);
    // 3.12.2026 (Bartosz): czwartkowe podsumowanie wyłączone – tylko kasujemy już zaplanowane.
    if (!WEEKEND_DIGEST) return;
    const now = new Date();
    for (let w = 0; w < 3; w++) {
      const thu = new Date(now.getFullYear(), now.getMonth(), now.getDate() + ((4 - now.getDay() + 7) % 7) + 7 * w, 17, 0);
      if (thu.getTime() <= now.getTime()) continue;
      const fri = new Date(thu.getFullYear(), thu.getMonth(), thu.getDate() + 1);
      const picks = picksFor(fri);
      if (picks.length < 2) continue;
      const names = picks.slice(0, 2).map((i) => i.title.replace(/\s*\(.*?\)\s*/g, ' ').trim());
      const more = picks.length > 2 ? ` and ${picks.length - 2} more` : '';
      await n.scheduleNotificationAsync({
        identifier: `weekend:${w}`,
        content: { title: `Your weekend in ${city}`, body: `${names.join(', ')}${more}`, data: { screen: 'weekend' } },
        trigger: { type: n.SchedulableTriggerInputTypes.DATE, date: thu, channelId: CHANNEL },
      });
    }
  } catch { /* j.w. */ }
}

/** Stuknięcie w powiadomienie: { key } albo { screen: 'weekend' }. */
export function onNotificationTap(cb: (data: Record<string, unknown>) => void): () => void {
  const n = N();
  if (!n) return () => undefined;
  n.getLastNotificationResponseAsync().then((r) => {
    if (r) { cb((r.notification.request.content.data ?? {}) as Record<string, unknown>); n.clearLastNotificationResponseAsync?.(); }
  }).catch(() => undefined);
  const sub = n.addNotificationResponseReceivedListener((r) => cb((r.notification.request.content.data ?? {}) as Record<string, unknown>));
  return () => sub.remove();
}
