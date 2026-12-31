import { affiliateUrl } from './affiliate';
import { Ionicons } from '@expo/vector-icons';
import * as Calendar from 'expo-calendar/legacy';
import React, { useEffect, useRef, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Image, Linking, PanResponder, Platform, Pressable, Share, StyleSheet, Text, View } from 'react-native';
import { sendSuggestion } from './api';
import { fmtDate, fmtPick } from './dates';
import { IconName, Item, todayIso } from './logic';
import { mapLinks, reminderWindow, shareContent } from './actions';
import { PHOTO_FULL, PHOTO_CREDIT, PHOTO_RATIO, PHOTO_URL } from './photos.gen';
import { REMOTE, photoSource, remoteCredit } from './photos';
import { count } from './stats';
import { colors, fonts } from './theme';
import { Pill, Sheet, badgesFor } from './ui';
import { ShareCard, ShareChoices, ShareTarget, captureCard, shareTo, socialNative } from './socialShare';
import { CITIES, ZONES, ZONE_CENTER, distanceKm } from './zones';

// ---------- Wybór miasta i dzielnic ----------

export function LocationSheet(props: {
  visible: boolean; onClose: () => void; city: string; zones: string[];
  extra: string[]; radius: number; // 2.12: dodatkowe emiraty i promień „w okolicy” (0 = wyłączone)
  available: Record<string, string[]>; // miasto -> rejony, w których coś jest
  counts: Record<string, number>; // miasto -> liczba pozycji
  onChange: (city: string, zones: string[], extra?: string[], radius?: number) => void;
  me?: [number, number] | null; // lokalizacja telefonu: najbliższe rejony na górze
}) {
  // Rejony: najbliższy pierwszy (gdy znamy lokalizację), inaczej alfabetycznie.
  const km = (key: string) => (props.me && ZONE_CENTER[key] ? distanceKm(props.me, ZONE_CENTER[key]) : null);
  const zoneList = ZONES.filter((z) => (props.available[props.city] ?? []).includes(z.key))
    .map((z) => ({ ...z, km: km(z.key) }))
    // „Other areas” zawsze na końcu listy
    .sort((a, b) => (Number(a.key.endsWith('_other')) - Number(b.key.endsWith('_other'))) || (a.km != null && b.km != null ? a.km - b.km : a.label.localeCompare(b.label)));
  const toggle = (key: string) => {
    const next = props.zones.includes(key) ? props.zones.filter((z) => z !== key) : [...props.zones, key];
    props.onChange(props.city, next);
  };
  // 2.12: kilka emiratów naraz – pierwszy wybrany jest „główny” (od niego liczy się promień)
  const sel = [props.city, ...props.extra];
  const toggleCity = (c: string) => {
    if (c === props.city) {
      if (!props.extra.length) return; // zawsze zostaje co najmniej jeden
      const [first, ...rest] = props.extra;
      props.onChange(first, [], rest);
    } else if (props.extra.includes(c)) props.onChange(props.city, props.zones, props.extra.filter((x) => x !== c), props.radius);
    else props.onChange(props.city, [], [...props.extra, c], props.radius);
  };
  return (
    <Sheet visible={props.visible} onClose={props.onClose} title="Where?"
      footer={<BigButton label="Done" onPress={props.onClose} />}>
      <Text style={styles.section}>Emirates</Text>
      <Text style={styles.hint}>Pick one or more.</Text>
      {CITIES.map((c) => (
        <Row key={c} label={props.counts[c] ? c : `${c} · coming soon`}
          icon={sel.includes(c) ? 'checkbox' : 'square-outline'}
          active={sel.includes(c)} onPress={() => toggleCity(c)} />
      ))}
      <Text style={styles.section}>Include nearby</Text>
      <Text style={styles.hint}>{props.zones.length && !props.extra.length
        ? `Also show what is around ${props.zones.map((z) => ZONES.find((x) => x.key === z)?.label ?? z).join(', ')}.`
        : `Also show what is around ${props.city}, measured from its centre.`}</Text>
      <KmSlider value={props.radius} onChange={(r) => props.onChange(props.city, props.zones, props.extra, r)} />
      {zoneList.length > 1 && props.extra.length === 0 && (
        <>
          <Text style={styles.section}>Areas in {props.city}</Text>
          <Row label={`All ${props.city}`} icon={props.zones.length === 0 ? 'checkbox' : 'square-outline'}
            active={props.zones.length === 0} onPress={() => props.onChange(props.city, [])} />
          {zoneList.map((z) => (
            <Row key={z.key} label={z.km != null ? `${z.label} · ${z.km < 10 ? z.km.toFixed(1) : Math.round(z.km)} km` : z.label} icon={props.zones.includes(z.key) ? 'checkbox' : 'square-outline'}
              active={props.zones.includes(z.key)} onPress={() => toggle(z.key)} />
          ))}
        </>
      )}
    </Sheet>
  );
}

// 2.12 (Bartosz): suwak promienia 0–50 km co 5 km (0 = wyłączone). Własny, bez natywnego modułu – działa przez aktualizację.
const KM_MAX = 50;
function KmSlider(props: { value: number; onChange: (km: number) => void }) {
  const [w, setW] = useState(0);
  const [v, setV] = useState(props.value);
  useEffect(() => setV(props.value), [props.value]);
  const wRef = useRef(0); wRef.current = w;
  const vRef = useRef(v); vRef.current = v;
  const cbRef = useRef(props.onChange); cbRef.current = props.onChange; // zawsze aktualne miasto/dzielnice
  const at = (x: number) => Math.max(0, Math.min(KM_MAX, Math.round(((x / Math.max(1, wRef.current)) * KM_MAX) / 5) * 5));
  const pan = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: () => true,
    onPanResponderTerminationRequest: () => false,
    onPanResponderGrant: (e) => setV(at(e.nativeEvent.locationX)),
    onPanResponderMove: (e) => setV(at(e.nativeEvent.locationX)),
    onPanResponderRelease: () => cbRef.current(vRef.current),
  })).current;
  const pos = w ? (v / KM_MAX) * w : 0;
  return (
    <View style={{ marginBottom: 10 }}>
      <Text style={{ color: colors.text, fontSize: 22, fontWeight: '800', marginBottom: 6 }}>{v ? `${v} km` : 'Off'}</Text>
      <View onLayout={(e) => setW(e.nativeEvent.layout.width)} {...pan.panHandlers} style={{ height: 40, justifyContent: 'center' }}>
        <View pointerEvents="none" style={{ height: 6, borderRadius: 3, backgroundColor: colors.border }} />
        <View pointerEvents="none" style={{ position: 'absolute', left: 0, width: pos, height: 6, borderRadius: 3, backgroundColor: colors.primary }} />
        <View pointerEvents="none" style={{ position: 'absolute', left: Math.max(0, pos - 14), width: 28, height: 28, borderRadius: 14, backgroundColor: colors.primary, borderWidth: 3, borderColor: colors.bg }} />
      </View>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <Text style={{ color: colors.muted, fontSize: 12 }}>Off</Text>
        <Text style={{ color: colors.muted, fontSize: 12 }}>25 km</Text>
        <Text style={{ color: colors.muted, fontSize: 12 }}>50 km</Text>
      </View>
    </View>
  );
}

function Row(props: { label: string; icon: IconName; active: boolean; onPress: () => void }) {
  return (
    <Pressable onPress={props.onPress} style={styles.row}>
      <Ionicons name={props.icon} size={22} color={props.active ? colors.primary : colors.muted} />
      <Text style={[styles.rowText, props.active && { color: colors.text, fontWeight: '600' }]}>{props.label}</Text>
    </Pressable>
  );
}

export function BigButton(props: { label: string; onPress: () => void; icon?: IconName; quiet?: boolean }) {
  return (
    <Pressable onPress={props.onPress} style={[styles.big, props.quiet && styles.bigQuiet]}>
      {props.icon && <Ionicons name={props.icon} size={18} color={props.quiet ? colors.text : colors.bg} style={{ marginRight: 8 }} />}
      <Text style={[styles.bigText, props.quiet && { color: colors.text }]}>{props.label}</Text>
    </Pressable>
  );
}

// ---------- Kalendarz ----------

const MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

export function CalendarSheet(props: { visible: boolean; onClose: () => void; selected: string | null; onPick: (iso: string) => void }) {
  const now = new Date();
  const [offset, setOffset] = useState(0);
  // 4.12 Bartosz: widełki dat – pierwsze stuknięcie = początek, drugie = koniec; „Show” po jednym = jeden dzień
  const [from, setFrom] = useState<string | null>(null);
  const [to, setTo] = useState<string | null>(null);
  useEffect(() => { if (props.visible) { setFrom(null); setTo(null); } }, [props.visible]);
  const sel0 = props.selected ? props.selected.split('..') : [];
  const lo = from ?? sel0[0] ?? null;
  const hi = from ? to : (sel0[1] ?? sel0[0] ?? null);
  const finish = (a: string, b: string | null) => { props.onPick(b && b !== a ? `${a}..${b}` : a); props.onClose(); };
  const tap = (iso: string) => {
    if (!from || to) { setFrom(iso); setTo(null); return; }
    if (iso < from) { setFrom(iso); return; }
    finish(from, iso);
  };
  const first = new Date(now.getFullYear(), now.getMonth() + offset, 1);
  const days = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
  const lead = (first.getDay() + 6) % 7; // tydzień zaczyna się w poniedziałek
  const today = todayIso(now);
  const cells: (string | null)[] = [];
  for (let i = 0; i < lead; i++) cells.push(null);
  for (let d = 1; d <= days; d++) cells.push(todayIso(new Date(first.getFullYear(), first.getMonth(), d)));
  while (cells.length % 7 !== 0) cells.push(null);
  return (
    <Sheet visible={props.visible} onClose={props.onClose} title="Pick dates"
      footer={from ? <BigButton label={`Show ${fmtPick(from)}`} onPress={() => finish(from, null)} /> : undefined}>
      <Text style={{ color: colors.muted, fontSize: 13, marginBottom: 8 }}>
        {from ? 'Now tap the last day, or show just this day.' : 'Tap one day, or a first and last day.'}
      </Text>
      <View style={styles.calHead}>
        <Pressable onPress={() => setOffset(Math.max(0, offset - 1))} hitSlop={12} disabled={offset === 0} accessibilityRole="button" accessibilityLabel="Previous month">
          <Ionicons name="chevron-back" size={24} color={offset === 0 ? colors.border : colors.text} />
        </Pressable>
        <Text style={styles.calTitle}>{MONTH_NAMES[first.getMonth()]} {first.getFullYear()}</Text>
        <Pressable onPress={() => setOffset(Math.min(11, offset + 1))} hitSlop={12} accessibilityRole="button" accessibilityLabel="Next month">
          <Ionicons name="chevron-forward" size={24} color={colors.text} />
        </Pressable>
      </View>
      {/* 1.12.2026: każdy tydzień to osobny wiersz (szerokość w % zawijała się na Androidzie po 6 dniach i dni tygodnia się przesuwały) */}
      {[['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] as (string | null)[], ...Array.from({ length: cells.length / 7 }, (_, w) => cells.slice(w * 7, w * 7 + 7))].map((row, w) => (
        <View key={w} style={styles.calRow}>
          {row.map((iso, i) => {
            if (w === 0) return <Text key={i} style={[styles.calCell, styles.calDow]} numberOfLines={1}>{iso}</Text>;
            const past = !!iso && iso < today;
            const sel = !!iso && (iso === lo || iso === hi);
            const mid = !!iso && !!lo && !!hi && iso > lo && iso < hi;
            return (
              <Pressable key={i} style={styles.calCell} disabled={!iso || past}
                onPress={() => { if (iso) tap(iso); }}>
                {!!iso && (
                  <View style={[styles.calDay, mid && { backgroundColor: 'rgba(143,179,255,0.25)' }, sel && { backgroundColor: colors.primary }, iso === today && !sel && styles.calToday]}>
                    <Text style={{ color: sel ? colors.bg : past ? colors.border : colors.text, fontWeight: sel ? '700' : '400' }}>
                      {Number(iso.slice(8))}
                    </Text>
                  </View>
                )}
              </Pressable>
            );
          })}
        </View>
      ))}
    </Sheet>
  );
}

// ---------- Szczegóły ----------

function open(url: string) {
  Linking.openURL(affiliateUrl(url)).catch(() => undefined);
}

// Przypomnienie na dzień, który użytkownik wybrał w kalendarzu „Pick a date” (zgłoszenie testerki 27.11.2026:
// przy wydarzeniach trwających kilka dni ustawiało się zawsze na dziś). Godziny wydarzeń są czasem UAE (UTC+4),
// więc telefon w innej strefie (np. w Polsce) dostaje właściwą chwilę w swoim czasie.
async function addToCalendar(item: Item, picked?: string | null) {
  const e = item.event;
  if (!e) return;
  const { start, end, allDay } = reminderWindow(e, picked);
  try {
    await Calendar.createEventInCalendarAsync({
      title: e.title, startDate: start, endDate: end,
      allDay, location: item.where ?? undefined, notes: item.priceText ?? undefined,
      // przypomnienia: dzień wcześniej i 2 godziny przed (iPhone; na Androidzie kalendarz dodaje swoje domyślne)
      alarms: [{ relativeOffset: -24 * 60 }, { relativeOffset: -120 }],
    });
  } catch {
    // Użytkownik zamknął okno kalendarza albo telefon go nie obsługuje.
  }
}

// proporcje dużego zdjęcia (kwadrat albo 2:3 dla wysokich budynków, np. Burj Khalifa)
function ratioOf(photo: number): number {
  const r = REMOTE.get(photo);
  if (r) return r.ratio < 0.8 ? 2 / 3 : r.ratio > 1.2 ? 1 : r.ratio;
  const q = PHOTO_RATIO.get(photo);  // zdjęcie z naszego serwera
  if (q) return q < 0.8 ? 2 / 3 : q > 1.2 ? 1 : q;
  const a = Image.resolveAssetSource(PHOTO_FULL.get(photo) ?? photo);
  return a && a.width && a.height ? a.width / a.height : 1;
}

const REPORT_REASONS = ['Wrong date or time', 'Wrong price', 'Cancelled or sold out', 'Wrong place', 'Photo does not fit', 'Something else'];

// Na przycisku widać, dokąd prowadzi link (prośba testera: Instagram bywa zablokowany w pracy).
const SOCIAL: [RegExp, string, string][] = [
  [/instagram\.com/i, 'Instagram', 'logo-instagram'], [/facebook\.com|fb\.me/i, 'Facebook', 'logo-facebook'],
  [/tiktok\.com/i, 'TikTok', 'logo-tiktok'], [/(twitter|x)\.com/i, 'X (Twitter)', 'logo-twitter'],
  [/youtube\.com|youtu\.be/i, 'YouTube', 'logo-youtube'], [/wa\.me|whatsapp\.com/i, 'WhatsApp', 'logo-whatsapp'],
  [/linkedin\.com/i, 'LinkedIn', 'logo-linkedin'], [/meetup\.com/i, 'Meetup', 'people-outline'],
];
function host(url: string): string {
  const h = (url.match(/^https?:\/\/([^/?#]+)/i)?.[1] ?? url).replace(/^www\./i, '').toLowerCase();
  return h.length > 26 ? h.slice(0, 25) + '…' : h;
}
const OPEN_AIR = new Set(['beaches', 'parks', 'nature']);
export function placeNoHours(catKey: string): string {
  if (OPEN_AIR.has(catKey)) return 'Open-air – no fixed hours';
  if (catKey === 'daytrips') return 'Times set when you book';
  return 'Check with the venue';
}
// 31.12.2026 (Cycle Safe Dubai): prośba o sprawdzenie strony organizatora – wyróżniona ramka zamiast końca opisu.
const REMIND = /\s*(Check the official (?:\w+ )?page before travell?ing[^.]*\.)\s*$/;
export function linkLabel(url: string, ticketing: boolean): string {
  const soc = SOCIAL.find(([re]) => re.test(url));
  if (soc) return `Open on ${soc[1]}`;
  return `${ticketing ? 'Tickets' : 'Website'} · ${host(url)}`;
}
function linkIcon(url: string): any {
  return SOCIAL.find(([re]) => re.test(url))?.[2] ?? 'open-outline';
}

const NUDGE_KEY = 'outtoday.shareNudge.count';
const NUDGE_MAX = 5;

export function DetailSheet(props: { item: Item | null; photo?: number | null; fav: boolean; onFav: () => void; onClose: () => void; nearby?: Item[]; onPick?: (i: Item) => void; pickedDate?: string | null }) {
  const [reporting, setReporting] = useState<'closed' | 'open' | 'sending' | 'sent'>('closed');
  const [reportFor, setReportFor] = useState<string | null>(null);
  // zdjęcie z Unsplash bez internetu → bez zdjęcia (nie pusty prostokąt)
  const [photoFailed, setPhotoFailed] = useState(false);
  useEffect(() => setPhotoFailed(false), [props.photo]);
  const [shareOpenKey, setShareOpenKey] = useState<string | null>(null);
  const [shareBusy, setShareBusy] = useState<ShareTarget | null>(null);
  // 21.12.2026 (Bartosz): po zapisaniu do ulubionych delikatna zachęta „Going with friends? Share it” – najwyżej 5 razy w ogóle
  const [nudgeKey, setNudgeKey] = useState<string | null>(null);
  const cardRef = useRef<any>(null);
  const readyResolve = useRef<() => void>(() => undefined);
  const cardReady = useRef<Promise<void>>(Promise.resolve());
  useEffect(() => {
    // karta gotowa do zrzutu po wczytaniu zdjęcia (najwyżej 4 s)
    cardReady.current = new Promise<void>((res) => { readyResolve.current = res; setTimeout(res, 4000); });
  }, [props.item?.key]);
  const item = props.item;
  if (!item) return null;
  if (reportFor !== item.key && reporting !== 'closed') { setReporting('closed'); }
  if (reportFor !== item.key) setReportFor(item.key);
  const c = item.look;
  const maps = mapLinks(item);
  // 20.12.2026: „Share” otwiera wybór – relacja Instagram / Facebook, TikTok i inne (obrazek karty) albo sam link.
  const canImage = !!socialNative();
  const share = () => {
    if (!canImage) {
      // starsza wersja apki bez modułów natywnych – jak dotąd: tekst + link do strony wpisu
      count('share', `${item.kind}:${item.catKey ?? ''}`);
      Share.share(shareContent(item, Platform.OS)).catch(() => undefined);
      return;
    }
    setShareOpenKey((k) => (k === item.key ? null : item.key));
  };
  const pickShare = async (t: ShareTarget) => {
    count('share', `${t}:${item.kind}:${item.catKey ?? ''}`);
    // iPhone nie pokaże okna udostępniania, dopóki nasze okienko się zamyka – czekamy na koniec animacji
    const closeFirst = async () => { setShareOpenKey(null); await new Promise((r) => setTimeout(r, 500)); };
    if (t === 'link') { await closeFirst(); await shareTo('link', item, null); return; }
    setShareBusy(t);
    try {
      await cardReady.current;
      const uri = await captureCard(cardRef);
      await closeFirst();
      await shareTo(t, item, uri);
    } catch {
      await closeFirst();
      await shareTo('link', item, null);
    } finally {
      setShareBusy(null);
    }
  };
  // Zgłoszenie problemu trafia do tabeli suggestions → poranny mail do zespołu (bez maila po stronie użytkownika).
  const report = (reason: string) => {
    setReporting('sending');
    sendSuggestion({
      title: `Report: ${item.title}`.slice(0, 150), note: `Problem: ${reason}. Item: ${item.key}`,
      link: item.officialUrl ?? undefined, city: item.city, venue: item.where ?? undefined,
    }).then(() => setReporting('sent')).catch(() => setReporting('open'));
    count('report', reason, item.city);
  };
  const isTicketing = /platinumlist|feverup|eventbrite|sevenrooms/i.test(item.officialUrl ?? '');
  // 22.12.2026 (Bartosz „Robić”): miejsce ze stroną oficjalną dostaje drugi przycisk „Tickets”, gdy bilety są na Platinumlist (pole places.url).
  // Tylko Platinumlist – pole url bywało dawniej używane do innych adresów.
  // 24.12.2026 (Bartosz „Jasne że masz to zrobić”): to samo dla wydarzeń i ofert (events.url / deals.url).
  const rowUrl = (item.place ?? item.event ?? item.deal)?.url ?? '';
  // 24.12.2026 (Bartosz „tak”): także GetYourGuide i Viator (partnerzy z prowizją).
  const ticketUrl = !isTicketing && /^https:\/\/(([a-z-]+\.)?platinumlist\.net|(www\.)?getyourguide\.com|(www\.)?viator\.com|(www\.)?tiqets\.com)\//i.test(rowUrl) ? rowUrl : null;
  const digits = (item.phone ?? '').replace(/[^\d+]/g, '');
  const facts: [string, string | null][] = [
    // 10.12.2026 (Bartosz 9.12 „ok”): miejsce bez godzin – zamiast pustego pola uczciwa informacja (bez „Open now / Closed”)
    [item.kind === 'place' ? 'Hours' : 'When', item.whenFull || (item.kind === 'place' ? placeNoHours(item.catKey) : null)],
    ['Where', item.where],
    ['Price', item.free ? item.priceText ?? 'Free' : item.priceText],
    ['Booking', item.booking ? 'Registration required' : null],
    ['Good to know', [item.kid && 'Kid-friendly', item.pet && 'Pet-friendly', item.ladies && 'Ladies only',
      item.indoor === true && 'Indoor', item.kind === 'place' && item.indoor === false && 'Outdoor'].filter(Boolean).join(' · ') || null],
  ];
  return (
    <Sheet visible onClose={props.onClose} title={item.title}>
      {!!props.photo && !photoFailed && (
        <View style={[styles.bigPhoto, { aspectRatio: ratioOf(props.photo) }, ratioOf(props.photo) < 1 && { width: '70%' }]}>
          <Image source={REMOTE.has(props.photo) || PHOTO_URL.has(props.photo) ? photoSource(props.photo, true) : PHOTO_FULL.get(props.photo) ?? props.photo} resizeMode="cover"
            onError={() => setPhotoFailed(true)}
            style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%' }} />
          {/* 28.11 (Bartosz): podpis zdjęcia mały i półprzezroczysty w rogu zdjęcia, jak w Pexels – nie pod zdjęciem.
              Unsplash i Wikimedia (CC BY/BY-SA) wymagają podpisu autora, więc zostaje, tylko dyskretny. */}
          {(() => {
            const rc = remoteCredit(props.photo);
            const cr = PHOTO_CREDIT.get(props.photo);
            const text = rc ? `${rc.author} / Unsplash` : cr ? (cr.startsWith('by ') ? `Photo ${cr}` : cr) : null;
            if (!text) return null;
            return (
              <Pressable onPress={rc ? () => Linking.openURL(rc.unsplashUrl) : undefined} hitSlop={6}
                style={{ position: 'absolute', right: 6, bottom: 6, maxWidth: '85%', backgroundColor: 'rgba(0,0,0,0.35)', borderRadius: 6, paddingHorizontal: 5, paddingVertical: 1 }}>
                <Text numberOfLines={1} style={{ color: 'rgba(255,255,255,0.8)', fontSize: 9 }}>{text}</Text>
              </Pressable>
            );
          })()}
        </View>
      )}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginBottom: 8 }}>
        <Pill text={c.label} color={c.accent} />
        {item.free && <Pill text="FREE" color={colors.free} solid />}
        {badgesFor(item).map((b) => <Pill key={b} text={b} color={c.accent} solid />)}
      </View>
      {!!item.description && <Text style={styles.desc}>{item.description.replace(REMIND, '')}</Text>}
      {!!item.description?.match(REMIND) && (
        <View style={styles.remind}>
          <Ionicons name="alert-circle-outline" size={20} color="#112141" />
          <Text style={styles.remindText}>{item.description.match(REMIND)![1]}</Text>
        </View>
      )}
      {facts.filter(([, v]) => !!v).map(([k, v]) => (
        <View key={k} style={styles.fact}>
          <Text style={styles.factKey}>{k}</Text>
          <Text style={styles.factVal}>{v}</Text>
        </View>
      ))}
      {item.event && item.event.end_date && item.endsSoon && (
        <Text style={styles.note}>Last day: {fmtDate(item.event.end_date)}</Text>
      )}
      <View style={styles.actions}>
        <Action icon={props.fav ? 'heart' : 'heart-outline'} label={props.fav ? 'Saved' : 'Save'} onPress={() => {
          const saving = !props.fav;
          props.onFav();
          if (saving) {
            AsyncStorage.getItem(NUDGE_KEY).then((v) => {
              const n = Number(v ?? '0');
              if (n < NUDGE_MAX) { setNudgeKey(item.key); AsyncStorage.setItem(NUDGE_KEY, String(n + 1)).catch(() => undefined); count('share', 'nudge_shown'); }
            }).catch(() => undefined);
          } else if (nudgeKey === item.key) setNudgeKey(null);
        }} />
        <Action icon="share-outline" label="Share" onPress={share} />
        <Action icon="map-outline" label="Google Maps" onPress={() => { count('map', `gmaps:${item.kind}`, item.city); open(maps.google); }} />
        <Action icon="navigate-outline" label="Waze" onPress={() => { count('map', `waze:${item.kind}`, item.city); open(maps.waze); }} />
        {item.kind === 'event' && <Action icon="alarm-outline" label="Remind me" onPress={() => addToCalendar(item, props.pickedDate)} />}
        {!!digits && <Action icon="call-outline" label="Call" onPress={() => { count('map', `call:${item.kind}`, item.city); open(`tel:${digits}`); }} />}
        {!!digits && <Action icon="logo-whatsapp" label="WhatsApp" onPress={() => open(`https://wa.me/${digits.replace('+', '')}`)} />}
      </View>
      {nudgeKey === item.key && props.fav && (
        <Pressable onPress={() => { setNudgeKey(null); count('share', 'nudge_tap'); share(); }} style={styles.nudge} accessibilityRole="button">
          <Ionicons name="people-outline" size={18} color={colors.text} />
          <Text style={styles.nudgeText}>Saved! Going with friends? <Text style={styles.nudgeLink}>Share it</Text></Text>
          <Pressable onPress={() => setNudgeKey(null)} hitSlop={10} accessibilityLabel="Close"><Ionicons name="close" size={16} color={colors.muted} /></Pressable>
        </Pressable>
      )}
      <ShareChoices visible={shareOpenKey === item.key} onClose={() => setShareOpenKey(null)} onPick={pickShare} busy={shareBusy} canImage={canImage} />
      {canImage && (
        <View style={{ position: 'absolute', left: -10000, top: 0 }} pointerEvents="none">
          <ShareCard ref={cardRef} item={item} onReady={() => readyResolve.current()}
            source={props.photo && !photoFailed ? (REMOTE.has(props.photo) || PHOTO_URL.has(props.photo) ? photoSource(props.photo, true) : PHOTO_FULL.get(props.photo) ?? props.photo) : null} />
        </View>
      )}
      {!!item.officialUrl && (
        <BigButton label={linkLabel(item.officialUrl!, isTicketing)} icon={linkIcon(item.officialUrl!)} onPress={() => { open(item.officialUrl!); count('item', `${isTicketing ? 'tickets' : 'official'}:${item.kind}:${item.catKey ?? ''}`, item.city); }} />
      )}
      {!!ticketUrl && (
        <BigButton quiet label={linkLabel(ticketUrl, true)} icon="ticket-outline" onPress={() => { open(ticketUrl); count('item', `tickets:${item.kind}:${item.catKey ?? ''}`, item.city); }} />
      )}
      {!!props.nearby?.length && (
        <View style={{ marginTop: 8 }}>
          <Text style={styles.section}>Before or after</Text>
          {props.nearby.map((n) => (
            <Pressable key={n.key} onPress={() => props.onPick?.(n)} style={styles.nearRow}>
              <Ionicons name={n.icon} size={20} color={n.look.accent} />
              <View style={{ flex: 1, marginLeft: 10 }}>
                <Text style={styles.nearTitle} numberOfLines={1}>{n.title}</Text>
                <Text style={styles.nearSub} numberOfLines={1}>{[n.when, n.where].filter(Boolean).join(' · ')}</Text>
              </View>
              <Ionicons name="chevron-forward" size={16} color={colors.muted} />
            </Pressable>
          ))}
        </View>
      )}
      {item.verified && (
        <Text style={styles.note}>Verified with the organiser{item.checked ? ` · ${item.checked}` : ''}</Text>
      )}
      {!item.verified && item.checkedByUs && (
        <Text style={styles.note}>Checked by OutToday{item.checked ? ` · ${item.checked}` : ''}</Text>
      )}
      {reporting === 'closed' && (
        <Pressable onPress={() => setReporting('open')} style={{ paddingVertical: 10 }}>
          <Text style={styles.report}>Something not right? Tell us</Text>
        </Pressable>
      )}
      {(reporting === 'open' || reporting === 'sending') && (
        <View style={{ marginTop: 10 }}>
          <Text style={styles.section}>What is wrong?</Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap' }}>
            {REPORT_REASONS.map((r) => (
              <Pressable key={r} disabled={reporting === 'sending'} onPress={() => report(r)} style={styles.action}>
                <Text style={styles.actionText}>{r}</Text>
              </Pressable>
            ))}
          </View>
        </View>
      )}
      {reporting === 'sent' && <Text style={styles.note}>Thanks! We will check it against the official page.</Text>}
    </Sheet>
  );
}

function Action(props: { icon: IconName; label: string; onPress: () => void }) {
  return (
    <Pressable onPress={props.onPress} style={styles.action}>
      <Ionicons name={props.icon} size={20} color={colors.primary} />
      <Text style={styles.actionText}>{props.label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  hint: { color: colors.muted, fontSize: 13, marginTop: -4, marginBottom: 8 },
  radChip: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: 18, backgroundColor: colors.chip, borderWidth: 1, borderColor: colors.border, marginRight: 8, marginBottom: 8 },
  // całe zdjęcie kategorii (kwadrat) na górze szczegółów
  bigPhoto: { width: '100%', maxWidth: 420, alignSelf: 'center', borderRadius: 14, overflow: 'hidden', marginBottom: 12, backgroundColor: 'rgba(0,0,0,0.22)' },
  section: { color: colors.muted, fontSize: 13, fontWeight: '700', marginTop: 12, marginBottom: 4, textTransform: 'uppercase' },
  soon: { color: colors.muted, fontSize: 13, marginTop: 4 },
  row: { flexDirection: 'row', alignItems: 'center', paddingVertical: 11 },
  rowText: { color: colors.muted, fontSize: 16, marginLeft: 12 },
  big: {
    flexDirection: 'row', backgroundColor: colors.primary, borderRadius: 14, paddingVertical: 14,
    alignItems: 'center', justifyContent: 'center', marginTop: 12,
  },
  bigQuiet: { backgroundColor: colors.chip, borderWidth: 1, borderColor: colors.border },
  bigText: { color: colors.bg, fontSize: 16, fontWeight: '700' },
  calHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 },
  calTitle: { color: colors.text, fontSize: 18, fontFamily: fonts.head },
  calRow: { flexDirection: 'row' },
  calCell: { flex: 1, height: 44, alignItems: 'center', justifyContent: 'center', textAlign: 'center' },
  calDow: { color: colors.muted, fontSize: 12, height: 26, textAlignVertical: 'center' },
  calDay: { width: 38, height: 38, borderRadius: 19, alignItems: 'center', justifyContent: 'center' },
  calToday: { borderWidth: 1, borderColor: colors.outline },
  desc: { color: colors.text, fontSize: 15, lineHeight: 21, marginBottom: 10 },
  fact: { flexDirection: 'row', paddingVertical: 7, borderTopWidth: 1, borderTopColor: colors.border },
  factKey: { color: colors.muted, width: 104, fontSize: 14 },
  factVal: { color: colors.text, flex: 1, fontSize: 14 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', marginTop: 12 },
  action: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.chip, borderRadius: 12, borderWidth: 1,
    borderColor: colors.border, paddingHorizontal: 12, paddingVertical: 10, marginRight: 8, marginBottom: 8,
  },
  actionText: { color: colors.text, fontSize: 14, marginLeft: 7 },
  remind: { flexDirection: 'row', alignItems: 'center', backgroundColor: '#FFD98A', borderRadius: 12, padding: 12, marginBottom: 12 },
  remindText: { flex: 1, marginLeft: 8, color: '#112141', fontSize: 15, fontWeight: '700', lineHeight: 20 },
  note: { color: colors.muted, fontSize: 12, marginTop: 12, lineHeight: 17 },
  nudge: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 10, paddingVertical: 10, paddingHorizontal: 12, borderRadius: 12, backgroundColor: colors.chip },
  nudgeText: { flex: 1, color: colors.text, fontSize: 14 },
  nudgeLink: { color: colors.primary, fontWeight: '700' },
  nearRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.muted },
  nearTitle: { color: colors.text, fontSize: 15, fontWeight: '600' },
  nearSub: { color: colors.muted, fontSize: 13, marginTop: 2 },
  report: { color: colors.muted, fontSize: 13, textDecorationLine: 'underline' },
});
