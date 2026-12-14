import * as Updates from 'expo-updates';
import { useFonts } from 'expo-font';
import { Ionicons } from '@expo/vector-icons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { noteItemOpened } from './src/review';
import * as Location from 'expo-location';
import { StatusBar } from 'expo-status-bar';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator, Alert, Dimensions, Animated, AppState, Easing, FlatList, Image, LayoutAnimation, Linking, Modal, Platform, Pressable, RefreshControl, ScrollView, Share, StyleSheet, Text, TextInput, View,
} from 'react-native';
import { SafeAreaProvider, SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { AppData, fetchAll, loadCached } from './src/api';
import { reportError } from './src/errors';
import { cityTilePhoto, dealTilePhoto, photoFor, photoForUnique, photoSource, tilePhoto } from './src/photos';
import { EMPTY_PROFILE, MIN_SIGNAL, Profile, Rec, SIGNAL, learn, recommend } from './src/recommend';
import { count } from './src/stats';
import { DOW_CHIPS, fmtDate, fmtPick, inRange, rangeFor } from './src/dates';
import {
  Item, SORT_LABEL, Shortcut, SortKey, buildItems, setPopularity, dealEndedToday, dealOnDay, dealOnNow, searchItems, shortcutsFor, sortItems, todayIso,
  placeOpen, nearbyDeals,
  endedToday,
  eventOnNow, dailyRot,
} from './src/logic';
import { ZoneMap } from './src/map';
import { CityStats, Onboarding } from './src/onboarding';
import { notifyAsk, notifyAsked, notifyAvailable, onNotificationTap, syncReminders, syncWeekend } from './src/notify';
import { deepLinkId, newBanner, newSince, pickedDateFor, planText } from './src/actions';
import { SuggestSheet } from './src/suggest';
import { INVITE_KEY, inviteContent, inviteOpen, shouldOfferInvite } from './src/invite';
import { AboutSheet } from './src/about';
import { BigButton, CalendarSheet, DetailSheet, LocationSheet } from './src/sheets';
import { cat, colors, dealStyle, fonts } from './src/theme';
import { iconFor, type IconName } from './src/logic';
import { BIG_W, BigCard, CatTile, Chip, Empty, ItemCard, PriceSlider, ROW_W, RowCard, Sheet, TILE_W } from './src/ui';
import { hasTop10 } from './src/top10';
import * as SplashScreen from 'expo-splash-screen';

// 4.12 Bartosz: przy uruchomieniu logo na chwilkę (jak Platinumlist), potem płynne zniknięcie
const BOOT = Date.now();
SplashScreen.preventAutoHideAsync().catch(() => {});
try { SplashScreen.setOptions({ duration: 350, fade: true }); } catch {}
import { CITY_CENTER, DEFAULT_RADIUS, NEIGHBOURS, QUIET_MIN, QUIET_NEXT, ZONES, ZONE_CENTER, distanceKm } from './src/zones';

type Tab = 'today' | 'events' | 'places' | 'deals';
type ListTab = Exclude<Tab, 'today'>;
type InOut = 'all' | 'in' | 'out';

const TAB_IDLE = '#B8C2D9'; // 8.12 wariant B: nieaktywne ikonki i podpisy paska
const TABS: { key: Tab; label: string; icon: React.ComponentProps<typeof Ionicons>['name'] }[] = [
  { key: 'today', label: 'Discover', icon: 'compass-outline' },
  { key: 'events', label: 'Events', icon: 'calendar-outline' },
  { key: 'places', label: 'Places', icon: 'location-outline' },
  { key: 'deals', label: 'Deals', icon: 'pricetag-outline' },
];
// 4.12 (Bartosz): ikonki we wszystkich filtrach
const DAY_ICON: Record<string, IconName> = { today: 'today-outline', weekend: 'sunny-outline', week: 'calendar-outline', all: 'infinite-outline', month: 'calendar-number-outline' };
const DAY_CHIPS = [
  { key: 'today', label: 'Today' },
  { key: 'weekend', label: 'Weekend' },
  { key: 'all', label: 'All upcoming' },
];
// 2.12 (Bartosz): sortowanie per zakładka; w Deals „For you” nazywa się „On now” (trwające teraz najpierw)
const SORTS: Record<'events' | 'places' | 'deals', SortKey[]> = {
  events: ['default', 'soon', 'near', 'price', 'popular'],
  places: ['default', 'open', 'near', 'popular', 'price'],
  deals: ['default', 'near', 'price', 'ending'],
};
const sortLabel = (t: string, k: SortKey) => (t === 'deals' && k === 'default' ? 'On now' : SORT_LABEL[k]);
const SORT_ICON: Partial<Record<SortKey, React.ComponentProps<typeof Ionicons>['name']>> = {
  default: 'sparkles-outline', soon: 'time-outline', near: 'navigate-outline', price: 'cash-outline', popular: 'flame-outline', open: 'storefront-outline', ending: 'hourglass-outline',
};
const PREFS_KEY = 'outtoday.prefs.v1';
const FAVS_KEY = 'outtoday.favs.v1';
// 1.12.2026: kopia zapisanych kart – gdy wpis zniknie z bazy (minął, duplikat scalony, oferta wygasła), zostaje w ulubionych
const FAV_SNAP_KEY = 'outtoday.favsnap.v1';
const normTitle = (t: string) => t.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
// 10.12.2026: pasek offline – kiedy zapisano dane (dziś: godzina, wcześniej: dzień i godzina)
function savedAt(iso: string): string {
  const d = new Date(iso);
  const hm = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  return d.toDateString() === new Date().toDateString() ? hm : `${d.getDate()} ${['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.getMonth()]}, ${hm}`;
}
const THIN_MIN = 5; // 10.12.2026: cienkie kategorie bez kafelka
const PROFILE_KEY = 'outtoday.profile.v1'; // profil „For you” – tylko w telefonie
const VISIT_KEY = 'outtoday.lastVisit.v1';
// 5.12: chowanie górnych pasków z animacją wysokości (LayoutAnimation na Androidzie nie animowało – paski znikały skokiem)
function Collapse(props: { show: boolean; children: React.ReactNode }) {
  const [h, setH] = useState(0);
  const [a] = useState(() => new Animated.Value(props.show ? 1 : 0));
  useEffect(() => {
    Animated.timing(a, { toValue: props.show ? 1 : 0, duration: 220, easing: Easing.inOut(Easing.ease), useNativeDriver: false }).start();
  }, [props.show, a]);
  return (
    <Animated.View style={{ overflow: 'hidden', opacity: a, height: h ? a.interpolate({ inputRange: [0, 1], outputRange: [0, h] }) : props.show ? undefined : 0 }}>
      <View onLayout={(e) => { const v = e.nativeEvent.layout.height; if (v && Math.abs(v - h) > 0.5) setH(v); }}>{props.children}</View>
    </Animated.View>
  );
}

// 5.12 Bartosz: kafelek Family obejmuje też wszystko oznaczone jako dobre dla dzieci (Family + Kids połączone)
const inCats = (i: Item, list: string[]) =>
  (i.catKey != null && list.includes(i.catKey)) || (!!i.kid && (list.includes('family') || list.includes('kids')));

// Mapa: iPhone – Apple Maps; Android – Google Maps (klucz w EAS env, jest we wszystkich buildach Androida od 18.11; włączone 5.12.2026).
const MAP_OK = Platform.OS === 'ios' || Platform.OS === 'android';
// Listopad–marzec: sezon na wyjścia, więc "Outdoor" idzie pierwsze. Latem pierwsze jest "Indoor (AC)".
const OUTDOOR_SEASON = [10, 11, 0, 1, 2].includes(new Date().getMonth());
const INTERESTS_KEY = 'outtoday.interests.v1';
// Kategorie eventów do wyboru przy pierwszym uruchomieniu (ekran Dziś pokazuje je wyżej).
const QUICK_INTERESTS: [string, string, string][] = [
  ['music', '🎵', 'Music'], ['food', '🍽', 'Food'], ['family', '👨‍👩‍👧', 'Family'],
  ['nature', '🏖', 'Outdoors'], ['culture', '🎭', 'Culture'], ['sport', '⚽', 'Sport'],
];
const INTEREST_KEYS = ['music', 'culture', 'sport', 'food', 'family', 'nightlife', 'festivals', 'classes', 'nature', 'community', 'market'];
const USAGE_KEY = 'outtoday.filterUse.v1';
const KIND_OF: Record<ListTab, Item['kind']> = { events: 'event', places: 'place', deals: 'deal' };

// Pierwsze uruchomienie po instalacji ze sklepu działa na wersji wbudowanej w paczkę (starej, bez nowych zdjęć).
// Wtedy od razu pobieramy najnowszą aktualizację i przeładowujemy, zamiast czekać do następnego otwarcia.
// Zwraca true, gdy sprawdzanie się skończyło (pierwsze uruchomienie czeka na to na ekranie z logo, maks. 7 s).
function useFreshOnFirstLaunch(): boolean {
  const skip = __DEV__ || !Updates.isEnabled || !Updates.isEmbeddedLaunch;
  const [done, setDone] = useState(skip);
  useEffect(() => {
    if (skip) return;
    const t = setTimeout(() => setDone(true), 7000);
    (async () => {
      try {
        const r = await Updates.checkForUpdateAsync();
        if (r.isAvailable) {
          await Updates.fetchUpdateAsync();
          await Updates.reloadAsync();
        }
      } catch { /* brak sieci – zostaje wersja wbudowana */ }
      setDone(true);
    })();
    return () => clearTimeout(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return done;
}

// 5.12 (pytanie Agi): nowa wersja bez zamykania apki dwa razy. Przy starcie i przy powrocie do apki (po >10 min)
// sprawdzamy aktualizację w tle; jeśli zdąży się pobrać w ciągu ~6 s od otwarcia – przeładowanie od razu (widać logo),
// a jeśli później – przy następnym powrocie do apki, żeby nie przerywać przeglądania.
function useAutoUpdate() {
  useEffect(() => {
    if (__DEV__ || !Updates.isEnabled) return;
    let opened = Date.now();
    let lastCheck = 0;
    let pending = false;
    let busy = false;
    const check = async () => {
      if (busy) return;
      busy = true;
      lastCheck = Date.now();
      try {
        const r = await Updates.checkForUpdateAsync();
        if (r.isAvailable) {
          await Updates.fetchUpdateAsync();
          if (Date.now() - opened < 6000) { await Updates.reloadAsync(); return; }
          pending = true;
        }
      } catch { /* brak sieci – spróbujemy później */ }
      busy = false;
    };
    check();
    const sub = AppState.addEventListener('change', (st) => {
      if (st !== 'active') return;
      if (pending) { Updates.reloadAsync().catch(() => {}); return; }
      if (Date.now() - lastCheck > 10 * 60 * 1000) { opened = Date.now(); check(); }
    });
    return () => sub.remove();
  }, []);
}

export default function App() {
  useEffect(() => {
    const t = setTimeout(() => { SplashScreen.hideAsync().catch(() => {}); }, Math.max(0, 900 - (Date.now() - BOOT)));
    return () => clearTimeout(t);
  }, []);
  const fresh = useFreshOnFirstLaunch();
  useAutoUpdate();
  const [fontsOk, fontErr] = useFonts({
    'Gelasio-SemiBold': require('./assets/fonts/Gelasio-SemiBold.ttf'),
    'Gelasio-Regular': require('./assets/fonts/Gelasio-Regular.ttf'),
  });
  if (!fontsOk && !fontErr) return null;
  return (
    <SafeAreaProvider>
      <Main fresh={fresh} />
    </SafeAreaProvider>
  );
}

const ONBOARD_KEY = 'outtoday.onboarded.v1';
// 3.12.2026 (Bartosz): testerzy z Androidem mają raz zobaczyć ekran powitalny, nawet jeśli już używali apki.
const ONBOARD_ANDROID_KEY = 'outtoday.onboarded.android2';

function Main({ fresh }: { fresh: boolean }) {
  const [onboard, setOnboard] = useState<boolean | null>(null); // null = jeszcze nie wiadomo
  const [data, setData] = useState<AppData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [me, setMe] = useState<[number, number] | null>(null);

  const [tab, setTab] = useState<Tab>('today');
  const [city, setCity] = useState('Abu Dhabi');
  const [extra, setExtra] = useState<string[]>([]); // 2.12: dodatkowe emiraty (kilka naraz)
  const [radius, setRadius] = useState(0); // 2.12: „Include nearby” w km od środka emiratu, 0 = wyłączone
  const [zones, setZones] = useState<string[]>([]);
  const [favs, setFavs] = useState<string[]>([]);
  const [favSnap, setFavSnap] = useState<Record<string, Item>>({});
  const [notifyTick, setNotifyTick] = useState(0);
  const [profile, setProfile] = useState<Profile>(EMPTY_PROFILE);
  const [profileReady, setProfileReady] = useState(false);

  // Filtry
  const [day, setDay] = useState('today');
  const [dealDay, setDealDay] = useState<number | null>(null);
  const [topOnly, setTopOnly] = useState(false);
  const [openOnly, setOpenOnly] = useState(false);
  const [placesBrowse, setPlacesBrowse] = useState(false); // 7.12 Bartosz: Places zaczyna się od siatki kafelków kategorii
  const [dealsBrowse, setDealsBrowse] = useState(false); // 7.12 Bartosz: Deals tak samo jak Places
  const [eventsBrowse, setEventsBrowse] = useState(false); // 7.12 Bartosz: Events też od kafelków kategorii
  const [cats, setCats] = useState<Record<ListTab, string[]>>({ events: [], places: [], deals: [] }); // kilka kategorii naraz
  const [sorts, setSorts] = useState<Record<ListTab, SortKey>>({ events: 'default', places: 'default', deals: 'default' });
  const [free, setFree] = useState(false);
  const [kid, setKid] = useState(false);
  const [pet, setPet] = useState(false);
  const [ladies, setLadies] = useState(false);
  const [inOut, setInOut] = useState<InOut>('all');
  const [cap, setCap] = useState<number | null>(null);
  // 2.12 Bartosz: przy „Free” cena nie ma sensu – sekcja Price i sortowanie po cenie znikają, a wybrany limit się kasuje
  useEffect(() => {
    if (!free) return;
    setCap(null);
    setSorts((o) => (Object.values(o).includes('price') ? Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v === 'price' ? 'default' : v])) as typeof o : o));
  }, [free]);
  const [evening, setEvening] = useState(false);
  const [onNowEv, setOnNowEv] = useState(false);
  const [showEnded, setShowEnded] = useState(false); // widoki „Today”: pokaż też to, co dziś już się skończyło
  const [lastChance, setLastChance] = useState(false); // tylko eventy, które wkrótce się kończą
  const [interests, setInterests] = useState<string[] | null>(null); // null = jeszcze nie wybrano
  const [showInterests, setShowInterests] = useState(false);
  const [strip, setStrip] = useState(false); // wiersz „What do you like?” na Today (tylko gdy jeszcze nic nie wybrano)

  // Okna
  const [selected, setSelected] = useState<Item | null>(null);
  const [selPhoto, setSelPhoto] = useState<number | null>(null);
  const [showWhere, setShowWhere] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const [showCal, setShowCal] = useState(false);
  const [showSearch, setShowSearch] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [prevVisit, setPrevVisit] = useState<number | null>(null);
  const insetsBottom = useSafeAreaInsets().bottom;
  const [showFavs, setShowFavs] = useState(false);
  const [showSuggest, setShowSuggest] = useState(false);
  const [showAbout, setShowAbout] = useState(false);
  const [query, setQuery] = useState('');
  const [view, setView] = useState<'list' | 'map'>('list');
  // 4.12 Bartosz: przy przewijaniu listy chowamy belki (dni/top, sortowanie, filtry) – zostaje miasto i kategorie
  // 4.12: każda zakładka pamięta swoje przewinięcie i belki – przełączanie bez animacji, ostatnio widoczny ekran;
  // belki wracają tylko na samej górze albo po ponownym stuknięciu w aktywną zakładkę na dole
  const [barsBy, setBarsBy] = useState<Record<string, boolean>>({});
  const bars = barsBy[tab] ?? true;
  const setBars = (v: boolean) => setBarsBy((b) => (b[tab] === v ? b : { ...b, [tab]: v }));
  const offsets = useRef<Record<string, number>>({});
  const restoreTo = useRef<number | null>(null);
  const lastY = useRef(0);
  const listRef = useRef<FlatList<Item>>(null);
  const listH = useRef({ content: 0, view: 0 });
  useEffect(() => { const y = offsets.current[tab] ?? 0; lastY.current = y; restoreTo.current = y > 0 ? y : null; const t = setTimeout(() => { restoreTo.current = null; }, 800); return () => clearTimeout(t); }, [tab]);
  const onListScroll = (e: { nativeEvent: { contentOffset: { y: number } } }) => {
    const y = e.nativeEvent.contentOffset.y; const dy = y - lastY.current; lastY.current = y;
    if (restoreTo.current == null) offsets.current[tab] = y;
    if (y < 20) { if (!bars) setBars(true); return; }
    // krótka lista: nie chowamy belek, bo ekran by przeskakiwał (4.12)
    if (listH.current.content - listH.current.view < 250) return;
    if (dy > 12 && bars) setBars(false);
  };
  // Ile razy użyto każdego filtra. Najczęstsze trafiają na górę panelu filtrów.
  const [usage, setUsage] = useState<Record<string, number>>({});
  const [usageSnap, setUsageSnap] = useState<Record<string, number>>({});

  const load = useCallback(async () => {
    // 2.12: popularność do sortowania „Popular” (liczona co noc z ulubionych i otwarć; bez danych osobowych)
    fetch('https://raw.githubusercontent.com/bartoszmarcinkosek/outtoday-bots/main/data/popular.json')
      .then((r) => (r.ok ? r.json() : {})).then((p) => setPopularity(p)).catch(() => undefined);
    try {
      setData(await fetchAll());
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      if (!/network|fetch|timeout|timed out|offline|internet connection|abort|: 50[234]\b/i.test(String(e))) reportError('load', e); // brak sieci i chwilowe 502/503/504 serwera to nie błąd apki
    }
  }, []);

  // 1.12.2026: powroty bez identyfikatora – raz dziennie „day:N” (N = dni od instalacji). day:0 = nowe instalacje.
  useEffect(() => {
    (async () => {
      try {
        const today = todayIso();
        let inst = await AsyncStorage.getItem('outtoday.installed.v1');
        if (!inst) { inst = today; await AsyncStorage.setItem('outtoday.installed.v1', inst); }
        const last = await AsyncStorage.getItem('outtoday.openday.v1');
        if (last !== today) {
          const n = Math.round((Date.parse(today) - Date.parse(inst)) / 864e5);
          count('open', `day:${n}`);
          AsyncStorage.setItem('outtoday.openday.v1', today).catch(() => undefined);
        } else count('open');
      } catch { count('open'); }
    })();
  }, []);

  useEffect(() => {
    (async () => {
      let hasCity = false; // czy użytkownik już kiedyś wybrał miasto
      let firstRun = false;
      const cached = await loadCached();
      if (cached) setData(cached);
      try {
        const prefs = JSON.parse((await AsyncStorage.getItem(PREFS_KEY)) ?? 'null');
        if (prefs?.city) { setCity(prefs.city); hasCity = true; }
        if (Array.isArray(prefs?.zones)) setZones(prefs.zones);
        if (Array.isArray(prefs?.extra)) setExtra(prefs.extra);
        setRadius(typeof prefs?.radius === 'number' ? prefs.radius : DEFAULT_RADIUS(prefs?.city ?? 'Abu Dhabi'));
        const u = JSON.parse((await AsyncStorage.getItem(USAGE_KEY)) ?? '{}');
        if (u && typeof u === 'object') setUsage(u);
        const f = JSON.parse((await AsyncStorage.getItem(FAVS_KEY)) ?? '[]');
        if (Array.isArray(f)) setFavs(f);
        const fs = JSON.parse((await AsyncStorage.getItem(FAV_SNAP_KEY)) ?? '{}');
        if (fs && typeof fs === 'object') setFavSnap(fs);
        const pr = JSON.parse((await AsyncStorage.getItem(PROFILE_KEY)) ?? 'null');
        if (pr && typeof pr === 'object' && pr.terms && pr.cats) setProfile({ ...EMPTY_PROFILE, ...pr });
        // "Co nowego": licznik wpisów dodanych od poprzedniej wizyty.
        const ints = JSON.parse((await AsyncStorage.getItem(INTERESTS_KEY)) ?? 'null');
        if (Array.isArray(ints)) setInterests(ints); else setStrip(true);
        // pierwsze uruchomienie (nowa instalacja): nic jeszcze nie zapisano
        firstRun = !hasCity && !Array.isArray(ints) && !(await AsyncStorage.getItem(ONBOARD_KEY));
        if (Platform.OS === 'android' && !(await AsyncStorage.getItem(ONBOARD_ANDROID_KEY))) firstRun = true;
        const lv = Number(await AsyncStorage.getItem(VISIT_KEY));
        if (lv > 0) setPrevVisit(lv);
        AsyncStorage.setItem(VISIT_KEY, String(Date.now())).catch(() => undefined);
      } catch {
        // Brak zapisanych ustawień: zostają domyślne.
      }
      setOnboard(firstRun);
      setProfileReady(true);
      // 13.12.2026: limit transferu bazy (Supabase) – świeże dane z pamięci (< 2 godz.) nie są pobierane drugi raz;
      // pociągnięcie listy w dół zawsze odświeża. Nowe karty i tak przybywają głównie w nocy.
      const age = cached?.fetchedAt ? Date.now() - Date.parse(cached.fetchedAt) : Infinity;
      if (!(age >= 0 && age < 2 * 60 * 60 * 1000)) load();
      else fetch('https://raw.githubusercontent.com/bartoszmarcinkosek/outtoday-bots/main/data/popular.json')
        .then((r) => (r.ok ? r.json() : {})).then((p) => setPopularity(p)).catch(() => undefined);
      // 1.12.2026: przy pierwszym uruchomieniu nie pytamy o lokalizację od razu – tylko gdy ktoś stuknie „Near me”.
      if (!firstRun) {
        const c = await askLocation();
        if (c && !hasCity) setCity(c);
      }
    })();
  }, [load]); // eslint-disable-line react-hooks/exhaustive-deps

  // Lokalizacja służy tylko do sortowania "najbliżej mnie". Bez zgody apka działa dalej. Zwraca najbliższe miasto (do 60 km).
  const askLocation = async (): Promise<string | null> => {
    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') return null;
      const pos = (await Location.getLastKnownPositionAsync()) ??
        (await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Low }));
      if (!pos) return null;
      const here: [number, number] = [pos.coords.latitude, pos.coords.longitude];
      setMe(here);
      const nearest = Object.entries(CITY_CENTER)
        .map(([c, v]) => [c, distanceKm(here, [v[0], v[1]])] as const)
        .sort((a, b) => a[1] - b[1])[0];
      return nearest && nearest[1] < 60 ? nearest[0] : null;
    } catch {
      return null; // Brak lokalizacji: sortujemy po dacie i nazwie.
    }
  };

  const changeWhere = (c: string, z: string[], ex: string[] = extra, r?: number) => {
    // nowy główny emirat → domyślny promień dla niego (małe emiraty: 30 km)
    const rad = r ?? (c !== city ? DEFAULT_RADIUS(c) : radius);
    const exClean = ex.filter((x) => x !== c);
    setCity(c);
    setZones(exClean.length ? [] : z);
    setExtra(exClean);
    setRadius(rad);
    AsyncStorage.setItem(PREFS_KEY, JSON.stringify({ city: c, zones: exClean.length ? [] : z, extra: exClean, radius: rad })).catch(() => undefined);
  };
  const pickInterest = (k: string) => {
    const next = (interests ?? []).includes(k) ? (interests ?? []).filter((x) => x !== k) : [...(interests ?? []), k];
    setInterests(next);
    AsyncStorage.setItem(INTERESTS_KEY, JSON.stringify(next)).catch(() => undefined);
    count('interests', next.join(',') || 'none');
  };
  const closeStrip = () => {
    setStrip(false);
    if (interests === null) { setInterests([]); AsyncStorage.setItem(INTERESTS_KEY, '[]').catch(() => undefined); count('interests', 'skip'); }
  };
  const saveInterests = (keys: string[]) => {
    setInterests(keys);
    setShowInterests(false);
    AsyncStorage.setItem(INTERESTS_KEY, JSON.stringify(keys)).catch(() => undefined);
    count('interests', keys.join(',') || 'none');
  };
  // Plan na weekend: zapisane (serduszko) nadchodzące eventy jednym tekstem do wysłania znajomym.
  const sharePlan = () => {
    const up = sortItems(all.filter((i) => favs.includes(i.key) && i.kind === 'event'), 'default');
    if (!up.length) return;
    Share.share({ message: planText(up) }).catch(() => undefined);
    count('plan', String(up.length), city);
  };
  // anonimowo: co ludzie wpisują w wyszukiwarkę i ile wyników dostali ("0|..." = szukali czegoś, czego nie mamy)
  const logSearch = (q: string) => {
    const t = q.trim().toLowerCase();
    if (t.length < 2) return;
    count('search', `${searchItems(all, t).length > 0 ? 'ok' : '0'}|${t}`, city);
  };
  // „For you”: apka uczy się z zachowania (otwarcie karty, serduszko, plan) – profil zostaje w telefonie.
  const learnFrom = (it: Item | undefined, weight: number) => {
    if (!it) return;
    setProfile((prev) => {
      const next = learn(prev, it, weight);
      AsyncStorage.setItem(PROFILE_KEY, JSON.stringify(next)).catch(() => undefined);
      return next;
    });
  };
  // 13.12 „Tell a friend”: ikona w nagłówku + jednorazowa propozycja po 3. zapisanej karcie (src/invite.ts).
  const shareApp = (from: string) => {
    count('share', `app:${from}`, city);
    Share.share(inviteContent(Platform.OS)).catch(() => undefined);
  };
  const offerInvite = async () => {
    try {
      if (await AsyncStorage.getItem(INVITE_KEY)) return;
      await AsyncStorage.setItem(INVITE_KEY, new Date().toISOString());
    } catch { return; }
    setTimeout(() => Alert.alert('Enjoying OutToday?', 'Share it with a friend who likes going out.', [
      { text: 'Not now', style: 'cancel' },
      { text: 'Share', onPress: () => shareApp('prompt') },
    ]), 900);
  };
  const toggleFav = (key: string) => {
    learnFrom(all.find((i) => i.key === key), favs.includes(key) ? -SIGNAL.fav : SIGNAL.fav);
    if (inviteOpen() && shouldOfferInvite(favs.length, favs.includes(key) ? favs.length - 1 : favs.length + 1, false)) offerInvite();
    setFavs((prev) => {
      const adding = !prev.includes(key);
      const it = adding ? all.find((i) => i.key === key) : undefined;
      if (adding) count('item', `fav:${it ? `${it.kind}:${it.catKey ?? ''}` : key.split(':')[0]}`, city);
      if (adding) count('item', `favid:${key}`); // 1.12.2026: bot duplikatów zostawia wpis, który ludzie zapisali
      if (adding && it?.event?.start_time) offerReminders();
      const next = prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key];
      AsyncStorage.setItem(FAVS_KEY, JSON.stringify(next)).catch(() => undefined);
      return next;
    });
  };

  // Pytanie o powiadomienia we właściwym momencie: przy pierwszym zapisanym wydarzeniu z godziną (raz).
  const offerReminders = async () => {
    if (!notifyAvailable() || (await notifyAsked())) return;
    Alert.alert('Remind you 1 hour before?', "We'll also send your top picks for the weekend on Thursdays. Nothing else.", [
      { text: 'Not now', style: 'cancel', onPress: () => { AsyncStorage.setItem('outtoday.notify.asked.v1', '1').catch(() => undefined); } },
      { text: 'Yes, remind me', onPress: async () => { const ok = await notifyAsk(); count('interests', `notify:${ok ? 'yes' : 'denied'}`); setNotifyTick((t) => t + 1); } },
    ]);
  };

  const bump = (key: string) => {
    setUsage((prev) => {
      const next = { ...prev, [key]: (prev[key] ?? 0) + 1 };
      AsyncStorage.setItem(USAGE_KEY, JSON.stringify(next)).catch(() => undefined);
      return next;
    });
  };
  const openFilters = () => { setUsageSnap(usage); setShowFilters(true); };

  const all = useMemo(() => (data ? buildItems(data, me) : []), [data, me]);
  // Ulubione: kopia każdej zapisanej karty + przepięcie na nowy wpis, gdy stary zniknął, a jest taki sam (scalony duplikat).
  useEffect(() => {
    if (!all.length || !favs.length) return;
    const byKey = new Map(all.map((i) => [i.key, i]));
    const snap: Record<string, Item> = {};
    let moved = false;
    const next = favs.map((k) => {
      const now = byKey.get(k);
      if (now) { snap[k] = now; return k; }
      const old = favSnap[k];
      if (old) {
        const twin = all.find((i) => i.kind === old.kind && normTitle(i.title) === normTitle(old.title)
          && (i.kind !== 'event' || i.event?.start_date === old.event?.start_date) && !favs.includes(i.key));
        if (twin) { moved = true; snap[twin.key] = twin; return twin.key; }
        snap[k] = old;
      }
      return k;
    });
    setFavSnap(snap);
    AsyncStorage.setItem(FAV_SNAP_KEY, JSON.stringify(snap)).catch(() => undefined);
    if (moved) { setFavs(next); AsyncStorage.setItem(FAVS_KEY, JSON.stringify(next)).catch(() => undefined); }
  }, [all, favs.join('|')]); // eslint-disable-line react-hooks/exhaustive-deps
  // Powiadomienia: przypomnienia o zapisanych + czwartkowy weekend (liczone przy każdej zmianie danych/ulubionych/miasta)
  useEffect(() => {
    if (!all.length) return;
    const byKey = new Map(all.map((i) => [i.key, i]));
    syncReminders(favs.map((k) => byKey.get(k)).filter((i): i is Item => !!i && i.kind === 'event'));
    syncWeekend(city, (fri) => {
      const a = todayIso(fri), b = todayIso(new Date(fri.getFullYear(), fri.getMonth(), fri.getDate() + 2));
      const ev = sortItems(all.filter((i) => i.city === city && i.event && inRange(i.event, [a, b]) && !i.event.end_date && photoFor(i) !== null), 'default');
      const liked = (i: Item) => ((interests ?? []).includes(i.catKey) ? 0 : 1);
      return ev.map((it, k) => ({ it, k })).sort((x, y) => liked(x.it) - liked(y.it) || x.k - y.k).map((x) => x.it);
    });
  }, [all, favs.join('|'), city, (interests ?? []).join(','), notifyTick]); // eslint-disable-line react-hooks/exhaustive-deps

  const goneFavs = useMemo(() => {
    const have = new Set(all.map((i) => i.key));
    return favs.filter((k) => !have.has(k) && favSnap[k]).map((k) => favSnap[k]);
  }, [all, favs, favSnap]);
  const nearDeals = useMemo(() => (selected ? nearbyDeals(selected, all) : []), [selected, all]);
  // Pierwsze uruchomienie po aktualizacji: profil „For you” startuje z już zapisanych serduszek (bez pytań do użytkownika).
  useEffect(() => {
    if (!profileReady || profile.n > 0 || favs.length === 0 || all.length === 0) return;
    let p = EMPTY_PROFILE;
    for (const k of favs) { const it = all.find((i) => i.key === k); if (it) p = learn(p, it, SIGNAL.fav); }
    if (p.n > 0) { setProfile(p); AsyncStorage.setItem(PROFILE_KEY, JSON.stringify(p)).catch(() => undefined); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profileReady, all.length]);

  // Rejony dostępne w każdym mieście (tylko te, w których coś jest).
  const available = useMemo(() => {
    const out: Record<string, string[]> = {};
    for (const i of all) {
      if (!i.zone) continue;
      (out[i.city] ??= []);
      if (!out[i.city].includes(i.zone)) out[i.city].push(i.zone);
    }
    return out;
  }, [all]);

  const cityCounts = useMemo(() => {
    const out: Record<string, number> = {};
    for (const i of all) out[i.city] = (out[i.city] ?? 0) + 1;
    return out;
  }, [all]);

  // Wszystko w wybranych emiratach (i dzielnicach), plus „w okolicy” w promieniu – przed pozostałymi filtrami.
  // Pozycje z okolicy mają w opisie miasto i odległość („Sharjah · 18 km”).
  const local = useMemo(() => {
    const cities = [city, ...extra];
    const inSel = (i: Item) => cities.includes(i.city) && (extra.length > 0 || zones.length === 0 || (!!i.zone && zones.includes(i.zone)));
    const mine = all.filter(inSel);
    if (!radius) return extra.length ? mine.map((i) => (i.city === city ? i : { ...i, where: i.where && !i.where.includes(i.city) ? `${i.where}, ${i.city}` : i.city })) : mine;
    // 2.12 (Bartosz): promień liczy się od wybranych dzielnic (np. Saadiyat), a gdy ich nie ma – od środka emiratu
    const pts: [number, number][] = (zones.length && !extra.length ? zones.map((z) => ZONE_CENTER[z]).filter(Boolean) : [])
      .map((z) => [z[0], z[1]] as [number, number]);
    if (!pts.length && CITY_CENTER[city]) pts.push([CITY_CENTER[city][0], CITY_CENTER[city][1]]);
    const near = all.filter((i) => !inSel(i)).flatMap((i) => {
      if (i.geo && pts.length) {
        const d = Math.min(...pts.map((p) => distanceKm(p, i.geo!)));
        return d <= radius ? [{ ...i, where: i.city === city && i.where ? `${i.where} · ${Math.round(d)} km` : `${i.city} · ${Math.round(d)} km` }] : [];
      }
      return !zones.length && (NEIGHBOURS[city] ?? []).includes(i.city) && !i.geo ? [{ ...i, where: i.where ? `${i.where}, ${i.city}` : i.city }] : [];
    });
    const tag = (i: Item) => (i.city === city || !extra.length ? i : { ...i, where: i.where && !i.where.includes(i.city) ? `${i.where}, ${i.city}` : i.city });
    return [...mine.map(tag), ...near];
  }, [all, city, extra, zones, radius]);

  // obejrzane „nowe” znikają: zamknięcie listy = nowa data ostatniej wizyty (zgłoszenie właściciela 27.11.2026)
  const closeNew = () => {
    setShowNew(false);
    const now = Date.now();
    setPrevVisit(now);
    AsyncStorage.setItem(VISIT_KEY, String(now)).catch(() => undefined);
  };
  const newItems = useMemo(
    () => newSince(local, prevVisit),
    [local, prevVisit],
  );

  const initialLinkDone = useRef(false);
  // Link outtoday://item?id=event:<uuid> (ze strony udostępnionego wpisu) otwiera ten wpis w apce.
  useEffect(() => {
    const openUrl = (url?: string | null) => {
      const id = deepLinkId(url);
      const hit = id ? all.find((i) => i.key === id) : undefined;
      if (hit) { setSelPhoto(photoFor(hit)); setSelected(hit); }
    };
    if (all.length && !initialLinkDone.current) {
      initialLinkDone.current = true;
      Linking.getInitialURL().then(openUrl).catch(() => undefined);
    }
    const sub = Linking.addEventListener('url', (e) => openUrl(e.url));
    return () => sub.remove();
  }, [all]);

  // Stuknięcie w powiadomienie: zapisane wydarzenie albo lista weekendowa
  useEffect(() => {
    if (!all.length) return;
    return onNotificationTap((d) => {
      count('interests', `notify:tap:${typeof d.key === 'string' ? 'fav' : 'weekend'}`);
      if (typeof d.key === 'string') {
        const hit = all.find((i) => i.key === d.key) ?? favSnap[d.key];
        if (hit) { setSelPhoto(photoFor(hit)); setSelected(hit); }
      } else if (d.screen === 'weekend') jump({ tab: 'events', day: 'weekend' });
    });
  }, [all.length > 0]); // eslint-disable-line react-hooks/exhaustive-deps

  const isTodayView = (t: ListTab) => (t === 'events' && day === 'today') || (t === 'deals' && dealDay === new Date().getDay());
  const listFor = useCallback(
    (t: ListTab, wholeCity = false): Item[] => {
      const range = rangeFor(day);
      // Top 10 zawsze dla całego miasta, niezależnie od wybranego obszaru.
      const base = wholeCity || (t === 'places' && topOnly && hasTop10(city)) ? all.filter((i) => i.city === city) : local;
      const filtered = base
        .filter((i) => i.kind === KIND_OF[t])
        .filter((i) => cats[t].length === 0 || inCats(i, cats[t]))
        .filter((i) => !free || i.free)
        .filter((i) => !kid || i.kid)
        .filter((i) => !pet || i.pet)
        .filter((i) => !ladies || i.ladies)
        .filter((i) => t !== 'events' || inRange(i.event!, range))
        .filter((i) => t !== 'events' || !evening || (i.event!.start_time ?? '') >= '17:00')
        .filter((i) => t !== 'events' || !onNowEv || eventOnNow(i.event!))
        .filter((i) => t !== 'events' || !lastChance || i.endsSoon)
        .filter((i) => t !== 'places' || inOut === 'all' || i.indoor === (inOut === 'in'))
        .filter((i) => t !== 'places' || !topOnly || !hasTop10(city) || i.top != null)
        .filter((i) => t !== 'places' || !openOnly || placeOpen(i.place)?.open === true)
        .filter((i) => t !== 'deals' || dealDay === null || dealOnDay(i.deal!, dealDay))
        .filter((i) => t === 'places' || cap === null || (i.price !== null && i.price <= cap));
      if (t === 'places' && topOnly && hasTop10(city) && sorts[t] === 'default') return [...filtered].sort((a, b) => (a.top ?? 99) - (b.top ?? 99));
      let sorted0 = sortItems(filtered, sorts[t]);
      if (t === 'places' && sorts[t] === 'open') {
        const r = (i: Item) => { const o = placeOpen(i.place); return o?.open === true ? 0 : o?.open === false ? 2 : 1; };
        sorted0 = sortItems(filtered, 'default').map((it, k) => ({ it, k })).sort((a, b) => r(a.it) - r(b.it) || a.k - b.k).map((x) => x.it);
      }
      if (t === 'deals' && sorts[t] === 'default') {
        const now = new Date();
        const r = (i: Item) => (dealOnNow(i.deal!, now) ? 0 : dealEndedToday(i.deal!, now) ? 2 : 1);
        sorted0 = sorted0.map((it, k) => ({ it, k })).sort((a, b) => r(a.it) - r(b.it) || a.k - b.k).map((x) => x.it);
      }
      // 2.12: miejsca i oferty – wybrany emirat najpierw, okolica niżej (wydarzenia zostają w kolejności dat)
      const sorted = t === 'events' || sorts[t] !== 'default' || (!radius && !extra.length) ? sorted0 : [...sorted0.filter((i) => i.city === city), ...sorted0.filter((i) => i.city !== city)];
      // Widok „Today”: to, co dziś już się skończyło, znika; po „Show” wraca na sam dół listy (przygaszone).
      if (isTodayView(t)) {
        const now = new Date();
        const live = sorted.filter((i) => !endedToday(i, now));
        return showEnded ? [...live, ...sorted.filter((i) => endedToday(i, now))] : live;
      }
      return sorted;
    },
    [local, all, cats, free, kid, pet, ladies, day, inOut, dealDay, cap, sorts, topOnly, openOnly, city, evening, onNowEv, lastChance, showEnded, radius, extra],
  );

  const list = useMemo(() => (tab === 'today' ? [] : listFor(tab)), [tab, listFor]);
  // ile pozycji w tym widoku „Today” już się dziś skończyło (do linijki na dole listy)
  const endedCount = useMemo(() => {
    if (tab === 'today' || !isTodayView(tab)) return 0;
    const now = new Date();
    const range = rangeFor(day);
    return local.filter((i) => i.kind === KIND_OF[tab])
      .filter((i) => cats[tab].length === 0 || inCats(i, cats[tab]))
      .filter((i) => (!free || i.free) && (!kid || i.kid) && (!pet || i.pet) && (!ladies || i.ladies))
      .filter((i) => (tab === 'events' ? inRange(i.event!, range) : dealOnDay(i.deal!, now.getDay())))
      .filter((i) => endedToday(i, now)).length;
  }, [tab, local, cats, free, kid, pet, ladies, day, dealDay]);
  // Pusto w wybranej dzielnicy (np. Reem Island)? Pokaż to, co jest najbliżej (do 8 km), zamiast pustego ekranu.
  const nearby = useMemo(() => {
    if (tab === 'today' || list.length > 0 || zones.length === 0) return [];
    const centers = zones.map((z) => ZONE_CENTER[z]).filter(Boolean) as [number, number][];
    if (!centers.length) return [];
    const dist = (i: Item) => {
      const p = i.geo ?? (i.zone ? ZONE_CENTER[i.zone] : null);
      return p ? Math.min(...centers.map((c) => distanceKm(c, p as [number, number]))) : Infinity;
    };
    return listFor(tab, true).map((i) => ({ i, d: dist(i) })).filter((x) => x.d <= 8).sort((a, b) => a.d - b.d).map((x) => x.i).slice(0, 30);
  }, [tab, list, zones, listFor]);

  const catKeys = useMemo(() => {
    if (tab === 'today') return [];
    const present = new Set(local.filter((i) => i.kind === KIND_OF[tab]).map((i) => i.catKey));
    const lbl = (k: string) => (tab === 'deals' ? dealStyle(k) : cat(k)).label;
    // 4.12 Bartosz: najpierw kategorie wybrane na powitaniu, potem te najczęściej klikane, potem te z największą liczbą pozycji.
    // Kolejność liczona przy zmianie zakładki/danych – nie przeskakuje w trakcie klikania.
    const n: Record<string, number> = {};
    for (const i of local) if (i.kind === KIND_OF[tab]) n[i.catKey] = (n[i.catKey] ?? 0) + 1;
    const liked = (k: string) => ((interests ?? []).includes(k) ? 0 : 1);
    const used = (k: string) => usage[`${tab}:${k}`] ?? 0;
    // 10.12.2026 (Bartosz 9.12 „ok”): kategoria z mniej niż 5 kartami w mieście nie dostaje kafelka (karty zostają w „All”);
    // wybrana już kategoria zostaje, żeby można ją było odznaczyć
    const chosen = cats[tab as ListTab] ?? [];
    return [...present].filter(Boolean).filter((k) => (n[k] ?? 0) >= THIN_MIN || chosen.includes(k)).sort((a, b) =>
      liked(a) - liked(b) || used(b) - used(a) || (n[b] ?? 0) - (n[a] ?? 0) || lbl(a).localeCompare(lbl(b)));
  }, [tab, local, (interests ?? []).join(','), Object.keys(usage).length > 0, (cats[tab as ListTab] ?? []).join(',')]); // eslint-disable-line react-hooks/exhaustive-deps

  const activeCount =
    Number(free) + Number(kid) + Number(pet) + Number(ladies) + (tab === 'events' && evening ? 1 : 0) + (tab === 'events' && onNowEv ? 1 : 0) + (tab === 'events' && lastChance ? 1 : 0) +
    (tab === 'places' && inOut !== 'all' ? 1 : 0) + (tab === 'places' && topOnly ? 1 : 0) + (tab === 'places' && openOnly ? 1 : 0) +
    ((tab === 'deals' || tab === 'events') && cap !== null ? 1 : 0);

  const clearFilters = () => {
    setFree(false); setKid(false); setPet(false); setLadies(false); setEvening(false); setOnNowEv(false); setLastChance(false); setInOut('all'); setCap(null); setTopOnly(false); setOpenOnly(false);
    setCats({ events: [], places: [], deals: [] });
  };

  // Przejście z ekranu Today albo z wyszukiwarki do gotowej listy.
  const jump = (s: { tab: ListTab; key?: string | null; day?: string; dealDay?: number | null; free?: boolean; ending?: boolean }) => {
    clearFilters();
    setCats({ events: [], places: [], deals: [], [s.tab]: s.key ? [s.key] : [] } as Record<ListTab, string[]>);
    if (s.day) setDay(s.day === 'tomorrow' ? 'today' : s.day);
    if (s.dealDay !== undefined) setDealDay(s.dealDay);
    if (s.free) setFree(true);
    if (s.ending) setLastChance(true);
    setShowSearch(false);
    setQuery('');
    offsets.current[s.tab] = 0; setBarsBy((b) => ({ ...b, [s.tab]: true }));
    if (s.tab === 'places') setPlacesBrowse(true);
    if (s.tab === 'deals') setDealsBrowse(true);
    if (s.tab === 'events') setEventsBrowse(true);
    setTab(s.tab);
  };

  const whereLabel = (extra.length
    ? `${city} + ${extra.length}`
    : zones.length === 0 ? city : `${city} · ${zones.map((z) => ZONES.find((x) => x.key === z)?.label ?? z).join(', ')}`)
    + (radius ? ` · +${radius} km` : '');
  const isDate = /^\d{4}-\d{2}-\d{2}(\.\.\d{4}-\d{2}-\d{2})?$/.test(day);
  const labelFor = (t: ListTab, key: string) => (t === 'deals' ? dealStyle(key) : cat(key));
  // idx/arr przychodzą z .map() i FlatList – dzięki nim sąsiednie karty dostają różne zdjęcia
  const cardWith = (item: Item, prev?: Item, why?: string) => {
    const photo = photoFor(item, prev ? photoFor(prev) : null);
    return (
      <ItemCard key={item.key} item={item} photo={photo} fav={favs.includes(item.key)} why={why}
        onFav={() => toggleFav(item.key)} onPress={() => { setSelPhoto(photo); setSelected(item); count('item', `${why ? 'foryou:' : ''}${item.kind}:${item.catKey ?? ''}`, city); noteItemOpened(); count('item', `open:${item.key}`); learnFrom(item, SIGNAL.open); }} />
    );
  };
  const card = (item: Item, idx?: number, arr?: readonly Item[]) => cardWith(item, arr && idx ? arr[idx - 1] : undefined);
  // 2.12: duże karty do karuzel na ekranie Today (te same akcje co zwykła karta)
  // 3.12: ekran główny – bez powtórek zdjęć (zerowane przy każdym rysowaniu ekranu)
  const homePh = useRef({ used: new Map<string, number>(), taken: new Set<number>() }).current;
  const homeUsed = homePh.used; const homeTaken = homePh.taken;
  const bigWith = (item: Item, _prev?: Item, why?: string) => {
    const photo = photoForUnique(item, homeUsed, homeTaken);
    return (
      <BigCard key={item.key} item={item} photo={photo} fav={favs.includes(item.key)} why={why}
        onFav={() => toggleFav(item.key)} onPress={() => { setSelPhoto(photo); setSelected(item); count('item', `today:${why ? 'foryou:' : ''}${item.kind}:${item.catKey ?? ''}`, city); noteItemOpened(); count('item', `open:${item.key}`); learnFrom(item, SIGNAL.open); }} />
    );
  };
  const bigCard = (item: Item, idx?: number, arr?: readonly Item[]) => bigWith(item, arr && idx ? arr[idx - 1] : undefined);
  const rowCard = (item: Item, idx?: number, arr?: readonly Item[]) => {
    const photo = photoForUnique(item, homeUsed, homeTaken);
    return (
      <RowCard key={item.key} item={item} photo={photo} fav={favs.includes(item.key)}
        onFav={() => toggleFav(item.key)} onPress={() => { setSelPhoto(photo); setSelected(item); count('item', `today:${item.kind}:${item.catKey ?? ''}`, city); noteItemOpened(); count('item', `open:${item.key}`); learnFrom(item, SIGNAL.open); }} />
    );
  };
  const bigRec = (r: Rec, idx: number, arr: readonly Rec[]) => bigWith(r.item, idx ? arr[idx - 1].item : undefined, r.why);
  const recCard = (r: Rec, idx: number, arr: readonly Rec[]) => cardWith(r.item, idx ? arr[idx - 1].item : undefined, r.why);
  const refreshControl = (
    <RefreshControl refreshing={refreshing} tintColor={colors.primary}
      onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} />
  );

  if (onboard === null) return <View style={{ flex: 1, backgroundColor: colors.bg }} />;
  if (onboard) {
    const now = new Date();
    const today = todayIso(now);
    const stats = (c: string): CityStats => {
      const xs = all.filter((i) => i.city === c);
      return {
        events: xs.filter((i) => i.event && inRange(i.event, [today, today]) && !endedToday(i, now)).length,
        deals: xs.filter((i) => i.deal && dealOnDay(i.deal, now.getDay()) && !dealEndedToday(i.deal, now)).length,
        places: xs.filter((i) => i.kind === 'place').length,
      };
    };
    // karty „Tonight for you”: dzisiejsze jednodniowe wydarzenia, które jeszcze się nie zaczęły (najpierw wybrane zainteresowania)
    const tonightFor = (c: string, ints: string[]) => {
      const hm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
      let ev = rankToday(sortItems(all.filter((i) => i.city === c && i.event && i.event.start_date === today && !endedToday(i, now)
        && (!i.event.start_time || i.event.start_time.slice(0, 5) >= hm || !!i.event.end_date)), 'default'), now);
      // 1.12.2026: późnym wieczorem (mniej niż 3 karty na dziś) – jutrzejsze wydarzenia
      const withPh = ev.filter((i) => photoFor(i) !== null).length;
      if (withPh === 0 || (now.getHours() >= 20 && withPh < 3)) {
        const t = new Date(now); t.setDate(t.getDate() + 1);
        const tm = todayIso(t);
        const next = sortItems(all.filter((i) => i.city === c && i.event && i.event.start_date === tm), 'default');
        if (next.filter((i) => photoFor(i) !== null).length > withPh) ev = next;
      }
      const liked = (i: Item) => (ints.includes(i.catKey) ? 0 : 1);
      // 1.12.2026 (Bartosz): karta bez zdjęcia i bez godziny wygląda pusto – najpierw jednodniowe z godziną, bez zdjęcia wcale
      const timed = (i: Item) => (i.event!.start_time && !i.event!.end_date ? 0 : 1);
      return ev.filter((i) => photoFor(i) !== null).map((it, k) => ({ it, k }))
        .sort((a, b) => timed(a.it) - timed(b.it) || liked(a.it) - liked(b.it) || a.k - b.k).map((x) => x.it);
    };
    return (
      <>
        <StatusBar style="light" />
        <Onboarding ready={fresh && (all.length > 0 || !!error)} initialCity={city} stats={stats} tonight={tonightFor} askLocation={askLocation}
          onDone={({ city: c, interests: ints, saved }) => {
            changeWhere(c, []);
            setInterests(ints); setStrip(false);
            AsyncStorage.setItem(INTERESTS_KEY, JSON.stringify(ints)).catch(() => undefined);
            for (const k of saved) if (!favs.includes(k)) toggleFav(k);
            AsyncStorage.setItem(ONBOARD_KEY, '1').catch(() => undefined);
            AsyncStorage.setItem(ONBOARD_ANDROID_KEY, '1').catch(() => undefined);
            count('interests', `onboard:${c}|${ints.join(',') || 'none'}|${saved.length}`);
            setTab('today');
            setOnboard(false);
            if (saved.length) setTimeout(offerReminders, 2500);
          }} />
      </>
    );
  }

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <StatusBar style="light" />

      {/* 2.12 (Bartosz): ikonki w jednym rzędzie z nazwą, lokalizacja na całą szerokość pod spodem */}
      <View style={[styles.header, { flexDirection: 'column', alignItems: 'stretch' }]}>
        <View style={{ flexDirection: 'row', alignItems: 'center' }}>
          <Pressable onPress={() => setShowAbout(true)} hitSlop={6} accessibilityLabel="About OutToday" style={{ flexDirection: 'row', alignItems: 'center', flex: 1 }}>
            <Text style={styles.brand}>OutToday</Text>
            <Ionicons name="information-circle-outline" size={20} color={colors.muted} style={{ marginLeft: 6, marginTop: 4 }} />
          </Pressable>
          {inviteOpen() && (
            <Pressable onPress={() => shareApp('header')} hitSlop={10} style={styles.headBtn} accessibilityRole="button" accessibilityLabel="Tell a friend about OutToday">
              <Ionicons name="share-social-outline" size={30} color={colors.text} />
            </Pressable>
          )}
          <Pressable onPress={() => setShowSuggest(true)} hitSlop={10} style={styles.headBtn} accessibilityLabel="Suggest an event">
            <Ionicons name="add-circle-outline" size={32} color={colors.text} />
          </Pressable>
          <Pressable onPress={() => setShowSearch(true)} hitSlop={10} style={styles.headBtn} accessibilityRole="button" accessibilityLabel="Search">
            <Ionicons name="search" size={31} color={colors.text} />
          </Pressable>
        </View>
        <View style={{ flexDirection: 'row', alignItems: 'center' }}>
          <Pressable onPress={() => setShowWhere(true)} style={[styles.where, { flexShrink: 1 }]} hitSlop={8}>
            <Ionicons name="location" size={20} color={colors.primary} />
            <Text style={styles.whereText} numberOfLines={1}>{whereLabel}</Text>
            <Ionicons name="chevron-down" size={18} color={colors.primary} />
          </Pressable>
          <View style={{ flex: 1 }} />
          {/* 5.12 Bartosz: Map w linii z miastem, po prawej */}
          {MAP_OK && (tab === 'events' || tab === 'places' || tab === 'deals') && (
            <Pressable onPress={() => setView(view === 'list' ? 'map' : 'list')} style={[styles.tool, { marginRight: 0, marginLeft: 10, marginTop: 8 }, view === 'map' && styles.toolOn]}
              hitSlop={8} accessibilityRole="button" accessibilityLabel={view === 'list' ? 'Map' : 'List'}>
              <Ionicons name={view === 'list' ? 'map-outline' : 'list-outline'} size={16} color={view === 'map' ? colors.bg : colors.text} />
              <Text style={[styles.toolText, view === 'map' && { color: colors.bg, fontWeight: '700' }]}>{view === 'list' ? 'Map' : 'List'}</Text>
            </Pressable>
          )}
        </View>
      </View>

      {error && (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{data?.fetchedAt ? `Offline – showing data from ${savedAt(data.fetchedAt)}. Pull down to refresh.` : `Could not load. Pull down to try again.`}</Text>
        </View>
      )}

      {newItems.length > 0 && (
        <Pressable onPress={() => { setShowNew(true); count('new'); }} style={styles.newBanner} accessibilityLabel="New since your last visit">
          <Ionicons name="sparkles" size={16} color={colors.primary} />
          <Text style={styles.newBannerText} numberOfLines={2}>
            {newBanner(newItems, profile.cats, prevVisit)}
          </Text>
          <Ionicons name="chevron-forward" size={16} color={colors.primary} />
        </Pressable>
      )}

      {!data ? (
        <ActivityIndicator color={colors.primary} style={{ marginTop: 60 }} />
      ) : tab === 'today' ? (
        <TodayScreen local={local} card={bigCard} rowCard={rowCard} recCard={bigRec} uniquePhoto={(i: Item) => photoForUnique(i, homeUsed, homeTaken)} resetPhotos={() => { homeUsed.clear(); homeTaken.clear(); }} tilePhoto={(k: string) => tilePhoto(k, homeTaken)} profile={profile} favs={favs} jump={jump} refreshControl={refreshControl} interests={interests ?? []} onInterests={() => setShowInterests(true)}
          strip={strip} onPick={pickInterest} onCloseStrip={closeStrip} />
      ) : ((tab === 'places' && !placesBrowse) || (tab === 'deals' && !dealsBrowse) || (tab === 'events' && !eventsBrowse)) && view === 'list' ? (
        <GridHome mode={tab} local={local} city={city} catKeys={catKeys} refreshControl={refreshControl}
          open={(o) => { clearFilters(); if (o.key) setCats({ events: [], places: [], deals: [], [tab]: [o.key] } as Record<ListTab, string[]>);
            if (o.top) setTopOnly(true); if (o.open) setOpenOnly(true); if (tab === 'deals') setDealDay(o.today ? new Date().getDay() : null);
            if (tab === 'events') { setDay(o.day ?? 'all'); if (!o.day) setSorts((x) => ({ ...x, events: 'soon' })); }
            offsets.current[tab] = 0; if (tab === 'places') setPlacesBrowse(true); else if (tab === 'deals') setDealsBrowse(true); else setEventsBrowse(true);
            count('filter', `grid:${tab}:${o.key ?? (o.top ? 'top' : o.open ? 'open' : o.today ? 'today' : o.day ?? 'all')}`, city); }} />
      ) : (
        <>
          {(tab === 'places' || tab === 'deals' || tab === 'events') && (
            <Pressable onPress={() => { clearFilters(); if (tab === 'places') setPlacesBrowse(false); else if (tab === 'deals') { setDealDay(null); setDealsBrowse(false); } else { setDay('today'); setSorts((x) => ({ ...x, events: 'default' })); setEventsBrowse(false); } }} style={styles.backRow} hitSlop={8} accessibilityRole="button" accessibilityLabel="All categories">
              <Ionicons name="chevron-back" size={20} color={colors.primary} />
              <Text style={styles.backTxt}>{tab === 'places'
                ? (cats.places.length ? cats.places.map((k) => cat(k).label).join(', ') : topOnly ? `Top 10 in ${city}` : openOnly ? 'Open now' : 'All places')
                : tab === 'deals' ? (cats.deals.length ? cats.deals.map((k) => dealStyle(k).label).join(', ') : 'All deals')
                : (cats.events.length ? cats.events.map((k) => cat(k).label).join(', ') : day === 'today' ? 'Today' : day === 'weekend' ? 'This weekend' : 'All upcoming')}</Text>
            </Pressable>
          )}
          {tab === 'events' && (
            <Collapse show={bars}>
            <View style={styles.chipRow}>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRowIn}>
              {/* 25.11.2026: bez Tomorrow; Pick a date zaraz po Today */}
              {DAY_CHIPS.slice(0, 1).map((d) => (
                <Chip small key={d.key} label={d.label} icon={DAY_ICON[d.key]} active={day === d.key} onPress={() => setDay(d.key)} />
              ))}
              <Chip small label="On now" icon="radio-outline" active={onNowEv} onPress={() => { if (!onNowEv) setDay('today'); setOnNowEv(!onNowEv); count('filter', 'quick:onnow', city); }} />
              <Chip small label={isDate ? fmtPick(day) : 'Pick a date'} icon="calendar-outline" active={isDate} onPress={() => setShowCal(true)} />
              {DAY_CHIPS.slice(1).map((d) => (
                <Chip small key={d.key} label={d.label} icon={DAY_ICON[d.key]} active={day === d.key} onPress={() => setDay(d.key)} />
              ))}
              <View style={styles.chipSep} />
              <Chip small label="Evening" icon="moon-outline" active={evening} onPress={() => { setEvening(!evening); count('filter', 'quick:evening', city); }} />
              <Chip small label="Last chance" icon="hourglass-outline" active={lastChance} onPress={() => { setLastChance(!lastChance); count('filter', 'quick:last', city); }} />
            </ScrollView>
            </View>
            </Collapse>
          )}
          {tab === 'places' && (
            <Collapse show={bars}>
            <View style={styles.chipRow}>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRowIn}>
              <Chip small label="All places" icon="apps-outline" active={!topOnly && !openOnly} onPress={() => { setTopOnly(false); setOpenOnly(false); }} />
              <Chip small label="Open now" icon="time-outline" active={openOnly} onPress={() => setOpenOnly(!openOnly)} />
              {(OUTDOOR_SEASON ? (['out', 'in'] as const) : (['in', 'out'] as const)).map((v) => (
                <Chip small key={v} label={v === 'out' ? 'Outdoor' : 'Indoor (AC)'} icon={v === 'out' ? 'sunny-outline' : 'snow-outline'}
                  active={inOut === v} onPress={() => { setInOut(inOut === v ? 'all' : v); count('filter', `quick:${v}`, city); }} />
              ))}
              {hasTop10(city) && (
                <Chip small label={`Top 10 in ${city}`} icon="trophy-outline" active={topOnly} onPress={() => setTopOnly(!topOnly)} />
              )}
            </ScrollView>
            </View>
            </Collapse>
          )}
          {tab === 'deals' && (
            <Collapse show={bars}>
            <View style={styles.chipRow}>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRowIn}>
              <Chip small label="Any day" icon="infinite-outline" active={dealDay === null} onPress={() => setDealDay(null)} />
              <Chip small label="Today" icon="today-outline" active={dealDay === new Date().getDay()} onPress={() => setDealDay(new Date().getDay())} />
              {/* po „Today” kolejne 6 dni po kolei od jutra (sugestia testerki Karoliny 27.11: w piątek najpierw Sat, Sun…) */}
              {[1, 2, 3, 4, 5, 6].map((i) => DOW_CHIPS.find((d) => d.dow === (new Date().getDay() + i) % 7)!).map((d) => (
                <Chip small key={d.dow} label={d.label} icon="calendar-clear-outline" active={dealDay === d.dow} onPress={() => setDealDay(d.dow)} />
              ))}
            </ScrollView>
            </View>
            </Collapse>
          )}

          {/* 4.12 (Bartosz, wzór Platinumlist): kategorie jako kafelki z ikonką i podpisem – jedno stuknięcie */}
          <View style={styles.catRow}>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 12 }}>
              {['__all', '__free', ...catKeys].map((k) => {
                const all = k === '__all';
                const isFree = k === '__free';  // 5.12 Bartosz: kafelek Free zaraz po All (to samo co Free w Filtrach)
                const c = all ? { label: 'All', accent: colors.primary, card: colors.chip, title: '#FFFFFF' }
                  : isFree ? { label: 'Free', accent: colors.free, card: '#258650', title: '#FFFFFF' } : labelFor(tab, k);
                const on = all ? cats[tab].length === 0 && !free : isFree ? free : cats[tab].includes(k);  // 4.12 Bartosz: kilka kategorii naraz
                return (
                  <Pressable key={k} style={styles.catTile} accessibilityLabel={c.label} accessibilityRole="button" accessibilityState={{ selected: on }}
                    onPress={() => {
                      if (isFree) { setFree(!free); count('filter', `quick:free`, city); return; }
                      if (all) setFree(false);
                      if (!all && !on) bump(`${tab}:${k}`); setCats({ ...cats, [tab]: all ? [] : on ? cats[tab].filter((x) => x !== k) : [...cats[tab], k] }); count('filter', `cat:${tab}:${k}`, city);
                    }}>
                    <View style={[styles.catIcon, { backgroundColor: c.card }, on && { borderColor: '#FFFFFF', borderWidth: 2 }]}>
                      {/* 4.12 (Bartosz): kolor kafelka = kolor kart tej kategorii, biała ikonka – łatwiej odnaleźć */}
                      <Ionicons name={all ? 'apps' : isFree ? 'pricetag' : iconFor(k)} size={22} color="#FFFFFF" />
                    </View>
                    <Text numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.8} style={[styles.catLabel, on && { color: '#FFFFFF', fontWeight: '800' }]}>{c.label}</Text>
                  </Pressable>
                );
              })}
            </ScrollView>
          </View>
          {/* 4.12 Bartosz: sortowanie tylko w Filtrach – na ekranie za dużo opcji naraz */}
          {/* 5.12: przewijany w bok – na Androidzie (szersza czcionka, doszedł przycisk Map) Kids wypadał poza ekran */}
          <Collapse key={`tb-${tab}`} show={bars}><ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ flexGrow: 0, flexShrink: 0, height: 40, marginBottom: 6 }} contentContainerStyle={[styles.toolbar, { flexGrow: 1, marginBottom: 0 }]}>
            <Pressable onPress={openFilters} accessibilityRole="button" style={[styles.tool, activeCount > 0 && styles.toolOn]}>
              <Ionicons name="options-outline" size={16} color={activeCount > 0 ? colors.bg : colors.text} />
              <Text style={[styles.toolText, activeCount > 0 && { color: colors.bg, fontWeight: '700' }]}>
                Filters{activeCount > 0 ? ` (${activeCount})` : ''}
              </Text>
            </Pressable>
            {activeCount > 0 && (
              <Pressable onPress={clearFilters} style={styles.tool}>
                <Text style={styles.toolText}>Clear</Text>
              </Pressable>
            )}
            {/* 4.12 Bartosz: liczba wyników zbędna – jest na przycisku w filtrach */}
          </ScrollView></Collapse>
          {/* 7.12: „Showing: …” zastąpione nagłówkiem ze strzałką powrotu do kafelków */}

          {MAP_OK && view === 'map' ? (
            <ZoneMap items={list} city={city} card={card} />
          ) : (
            <FlatList
              data={list.length ? list : nearby}
              keyExtractor={(i) => i.key}
              renderItem={({ item, index }) => (isTodayView(tab as ListTab) && endedToday(item) ? (
                <View style={{ opacity: 0.5 }}>
                  <Text style={styles.endedTag}>Ended</Text>
                  {card(item, index, list.length ? list : nearby)}
                </View>
              ) : card(item, index, list.length ? list : nearby))}
              contentContainerStyle={styles.list}
              refreshControl={refreshControl}
              ref={listRef}
              key={`list-${tab}`}
              onScroll={onListScroll}
              onLayout={(e) => { listH.current.view = e.nativeEvent.layout.height; }}
              onContentSizeChange={(_w, h) => {
                listH.current.content = h;
                const y = restoreTo.current;
                if (y != null && h > y) { restoreTo.current = null; listRef.current?.scrollToOffset({ offset: y, animated: false }); }
              }}
              scrollEventThrottle={32}
              ListFooterComponent={(endedCount > 0 || (list.length < QUIET_MIN && !extra.length && (QUIET_NEXT[city] ?? []).length > 0)) ? (
                <View>
                  {endedCount > 0 && (
                    <Pressable onPress={() => setShowEnded((v) => !v)} hitSlop={10} style={{ paddingVertical: 14, alignItems: 'center' }}>
                      <Text style={styles.endedLine}>{endedCount} ended earlier today · <Text style={styles.seeAll}>{showEnded ? 'Hide' : 'Show'}</Text></Text>
                    </Pressable>
                  )}
                  {list.length < QUIET_MIN && !extra.length && (QUIET_NEXT[city] ?? []).length > 0 && (
                    <View style={styles.quietBox} accessibilityLabel={`Quiet week in ${city}`}>
                      <Text style={styles.quietTitle}>Quiet week in {city}</Text>
                      <Text style={styles.quietText}>See what's on nearby (20–30 min):</Text>
                      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 10 }}>
                        {(QUIET_NEXT[city] ?? []).map((n) => (
                          <Pressable key={n.label} onPress={() => { count('filter', `quiet:${city}->${n.label}`, city); changeWhere(n.city, n.zone ? [n.zone] : []); offsets.current[tab] = 0; }}
                            style={styles.quietBtn} accessibilityRole="button" accessibilityLabel={`Show ${n.label}`}>
                            <Text style={styles.quietBtnText}>{n.label}</Text>
                          </Pressable>
                        ))}
                      </View>
                    </View>
                  )}
                </View>
              ) : undefined}
              ListHeaderComponent={!list.length && nearby.length ? (
                <Text style={styles.todayDate}>Nothing in {zones.length ? zones.map((z) => ZONES.find((x) => x.key === z)?.label ?? z).join(', ') : 'this area'} for these filters. Closest to it:</Text>
              ) : undefined}
              ListEmptyComponent={<Empty text="Nothing matches these filters. Try another day, area or fewer filters." />}
            />
          )}
        </>
      )}

      {/* 3.12 (Bartosz): pasek niżej – tylko część dolnego marginesu systemowego */}
      <View style={[styles.tabWrap, { paddingBottom: Platform.OS === 'android' ? insetsBottom + 6 : Math.max(insetsBottom - 18, 4) }]}>
        <View style={styles.tabBar}>
        {/* 2.12 (Bartosz): Events · Places · [logo = strona główna, na środku] · Deals · Favourites */}
        {(['events', 'places', 'today', 'deals', 'favs'] as const).map((k) => {
          if (k === 'today') {
            const on = tab === 'today';
            return (
              <Pressable key={k} style={styles.tabBtn} onPress={() => { setTab('today'); setView('list'); count('tab', 'today', city); }} accessibilityLabel="Home">
                <View style={[styles.homeBtn, on && styles.homeBtnOn]}>
                  <Image source={require('./assets/icon.png')} style={{ width: 44, height: 44, borderRadius: 22 }} />
                </View>
              </Pressable>
            );
          }
          if (k === 'favs') {
            return (
              <Pressable key={k} style={styles.tabBtn} onPress={() => { setShowFavs(true); count('tab', 'favs', city); }} accessibilityLabel="Favourites">
                <View style={styles.tabPill}>
                  <Ionicons name={favs.length ? 'heart' : 'heart-outline'} size={22} color={favs.length ? '#FF8FA3' : TAB_IDLE} />
                </View>
                <Text style={styles.tabText}>Favourites</Text>
              </Pressable>
            );
          }
          const t = TABS.find((x) => x.key === k)!;
          return (
            <Pressable key={t.key} accessibilityRole="tab" accessibilityState={{ selected: tab === t.key }} style={[styles.tabBtn, tab === t.key && styles.tabBtnOn]} onPress={() => {
              // 4.12 Bartosz: ponowne stuknięcie w aktywną zakładkę – płynnie na górę i belki filtrów wracają
              if (t.key === 'places' && (tab !== 'places' || placesBrowse)) { clearFilters(); setPlacesBrowse(false); setView('list'); setTab('places'); count('tab', 'places', city); return; }
              if (t.key === 'events' && (tab !== 'events' || eventsBrowse)) { clearFilters(); setDay('today'); setSorts((x) => ({ ...x, events: 'default' })); setEventsBrowse(false); setView('list'); setTab('events'); count('tab', 'events', city); return; }
              if (t.key === 'deals' && (tab !== 'deals' || dealsBrowse)) { clearFilters(); setDealDay(null); setDealsBrowse(false); setView('list'); setTab('deals'); count('tab', 'deals', city); return; }
              if (tab === t.key) { offsets.current[tab] = 0; listRef.current?.scrollToOffset({ offset: 0, animated: true }); setBars(true); return; }
              setTab(t.key); setView('list'); count('tab', t.key, city); }}>
              {/* aktywna zakładka wyraźnie: pełna ikonka na kolorowym tle + kreska u góry (sugestia testerki Karoliny 27.11, słabszy wzrok) */}
              {/* 8.12 (Bartosz, wariant B): aktywna = wypełniona ikonka na jasnoniebieskiej pigułce (Material 3 / Apple HIG), nieaktywne stonowane */}
              <View style={[styles.tabPill, tab === t.key && styles.tabPillOn]}>
                <Ionicons name={(tab === t.key ? t.icon.replace(/-outline$/, '') : t.icon) as typeof t.icon} size={22} color={tab === t.key ? colors.bg : TAB_IDLE} />
              </View>
              <Text style={[styles.tabText, tab === t.key && styles.tabTextOn]}>{t.label}</Text>
            </Pressable>
          );
        })}
        </View>
      </View>

      <LocationSheet visible={showWhere} onClose={() => setShowWhere(false)} city={city} zones={zones} extra={extra} radius={radius} available={available} counts={cityCounts} onChange={changeWhere} me={me} />
      <CalendarSheet visible={showCal} onClose={() => setShowCal(false)} selected={isDate ? day : null} onPick={setDay} />

      {tab !== 'today' && (
        <Sheet visible={showFilters} onClose={() => setShowFilters(false)} title="Filters"
          footer={<BigButton label={`Show ${list.length} ${list.length === 1 ? 'result' : 'results'}`} onPress={() => setShowFilters(false)} />}>
          {/* 4.12 Bartosz: w Filtrach wszystko rozpisane (mniejsza czcionka) – po przewinięciu belki znikają, a tu wszystko jest pod ręką */}
          <Text style={styles.section}>Sort by</Text>
          <View style={styles.wrap}>
            {SORTS[tab as ListTab].filter((k) => !(free && k === 'price')).map((k) => (
              <Chip small key={k} label={sortLabel(tab as ListTab, k)} icon={SORT_ICON[k]} active={sorts[tab as ListTab] === k}
                onPress={() => { setSorts({ ...sorts, [tab]: k }); if (k === 'near' && !me) askLocation(); }} />
            ))}
          </View>
          {tab === 'events' && (
            <>
              <Text style={styles.section}>When</Text>
              <View style={styles.wrap}>
                {DAY_CHIPS.slice(0, 1).map((d) => (
                  <Chip small key={d.key} label={d.label} icon={DAY_ICON[d.key]} active={day === d.key} onPress={() => setDay(d.key)} />
                ))}
                <Chip small label={isDate ? fmtPick(day) : 'Pick a date'} icon="calendar-outline" active={isDate} onPress={() => { setShowFilters(false); setShowCal(true); }} />
                {DAY_CHIPS.slice(1).map((d) => (
                  <Chip small key={d.key} label={d.label} icon={DAY_ICON[d.key]} active={day === d.key} onPress={() => setDay(d.key)} />
                ))}
                <Chip small label="On now" icon="radio-outline" active={onNowEv} onPress={() => { if (!onNowEv) setDay('today'); setOnNowEv(!onNowEv); }} />
                <Chip small label="Evening" icon="moon-outline" active={evening} onPress={() => setEvening(!evening)} />
                <Chip small label="Last chance" icon="hourglass-outline" active={lastChance} onPress={() => setLastChance(!lastChance)} />
              </View>
            </>
          )}
          {tab === 'places' && (
            <>
              <Text style={styles.section}>Open and top picks</Text>
              <View style={styles.wrap}>
                <Chip small label="Open now" icon="time-outline" active={openOnly} onPress={() => setOpenOnly(!openOnly)} />
                {hasTop10(city) && <Chip small label={`Top 10 in ${city}`} icon="trophy-outline" active={topOnly} onPress={() => setTopOnly(!topOnly)} />}
              </View>
            </>
          )}
          {tab === 'deals' && (
            <>
              <Text style={styles.section}>Day</Text>
              <View style={styles.wrap}>
                <Chip small label="Any day" icon="infinite-outline" active={dealDay === null} onPress={() => setDealDay(null)} />
                <Chip small label="Today" icon="today-outline" active={dealDay === new Date().getDay()} onPress={() => setDealDay(new Date().getDay())} />
                {[1, 2, 3, 4, 5, 6].map((i) => DOW_CHIPS.find((d) => d.dow === (new Date().getDay() + i) % 7)!).map((d) => (
                  <Chip small key={d.dow} label={d.label} icon="calendar-clear-outline" active={dealDay === d.dow} onPress={() => setDealDay(d.dow)} />
                ))}
              </View>
            </>
          )}
          {/* 5.12 Bartosz: Free i Kids w Filtrach (pasek pod kategoriami ma tylko Filters); Map obok miasta */}
          <Text style={styles.section}>Show only</Text>
          <View style={styles.wrap}>
            {([
              { key: 'free', label: 'Free', on: free, set: setFree, color: colors.free, icon: 'pricetag-outline' },
              { key: 'kid', label: 'Kid-friendly', on: kid, set: setKid, icon: 'happy-outline' },
              { key: 'ladies', label: 'Ladies only', on: ladies, set: setLadies, icon: 'woman-outline' },
              { key: 'pet', label: 'Pet-friendly', on: pet, set: setPet, icon: 'paw-outline' },
            ] as { key: string; label: string; on: boolean; set: (v: boolean) => void; color?: string; icon: IconName }[])
              .sort((a, b) => (usageSnap[`toggle:${b.key}`] ?? 0) - (usageSnap[`toggle:${a.key}`] ?? 0) || a.label.localeCompare(b.label))
              .map((t) => (
                <Chip small key={t.key} label={t.label} icon={t.icon} active={t.on} color={t.color}
                  onPress={() => { if (!t.on) bump(`toggle:${t.key}`); if (t.key === 'free') LayoutAnimation.configureNext(LayoutAnimation.Presets.easeInEaseOut); t.set(!t.on); }} />
              ))}
          </View>

          {tab === 'places' && (
            <>
              <Text style={styles.section}>Indoor or outdoor</Text>
              <View style={styles.wrap}>
                <Chip small label="Both" icon="swap-horizontal-outline" active={inOut === 'all'} onPress={() => setInOut('all')} />
                <Chip small label="Indoor" icon="snow-outline" active={inOut === 'in'} onPress={() => setInOut('in')} />
                <Chip small label="Outdoor" icon="sunny-outline" active={inOut === 'out'} onPress={() => setInOut('out')} />
              </View>
            </>
          )}

          {(tab === 'deals' || tab === 'events') && !free && (
            <>
              <Text style={styles.section}>Price</Text>
              <PriceSlider value={cap} onChange={setCap} />
            </>
          )}

          {/* 4.12 Bartosz: kategorie są na wierzchu (kafelki) – w filtrach zbędne */}
          {activeCount > 0 && <BigButton label="Clear all filters" quiet onPress={clearFilters} />}
        </Sheet>
      )}

      <SearchScreen visible={showSearch} onClose={() => { logSearch(query); setShowSearch(false); setQuery(''); }} query={query} setQuery={setQuery}
        items={all} city={city} card={card} jump={jump}
        detail={
          <DetailSheet item={showSearch ? selected : null} fav={!!selected && favs.includes(selected.key)}
            onFav={() => selected && toggleFav(selected.key)} photo={selPhoto} onClose={() => setSelected(null)}
            nearby={nearDeals} onPick={(n) => { setSelPhoto(photoFor(n)); setSelected(n); }} />
        } />

      <AboutSheet visible={showAbout} onClose={() => setShowAbout(false)} onSuggest={() => setShowSuggest(true)} onTour={() => setOnboard(true)} />
      <SuggestSheet visible={showSuggest} onClose={() => setShowSuggest(false)} city={city} />
      <Modal visible={showFavs} animationType="slide" onRequestClose={() => setShowFavs(false)}>
        <SafeAreaProvider>
          <SafeAreaView style={styles.screen}>
            <View style={styles.header}>
              <Text style={[styles.brand, { flex: 1 }]}>Saved</Text>
              {all.some((i) => favs.includes(i.key) && i.kind === 'event') && (
                <Pressable onPress={sharePlan} hitSlop={10} style={[styles.tool, { marginRight: 14 }]} accessibilityLabel="Share your plan">
                  <Ionicons name="share-outline" size={18} color={colors.text} />
                  <Text style={styles.toolText}>Share plan</Text>
                </Pressable>
              )}
              <Pressable onPress={() => setShowFavs(false)} hitSlop={10} accessibilityRole="button" accessibilityLabel="Close">
                <Ionicons name="close" size={26} color={colors.text} />
              </Pressable>
            </View>
            <FlatList
              data={sortItems(all.filter((i) => favs.includes(i.key)), 'default')}
              keyExtractor={(i) => i.key}
              renderItem={({ item }) => card(item)}
              contentContainerStyle={styles.list}
              ListEmptyComponent={goneFavs.length ? undefined : <Empty text="Nothing saved yet. Tap the heart on any card to keep it here." />}
              ListFooterComponent={goneFavs.length ? (
                <View style={{ marginTop: 8 }}>
                  <Text style={{ color: colors.muted, fontSize: 13, marginBottom: 8 }}>Past or no longer listed</Text>
                  {goneFavs.map((it) => <View key={it.key} style={{ opacity: 0.55 }}>{card(it)}</View>)}
                </View>
              ) : undefined}
            />
            <DetailSheet item={showFavs ? selected : null} fav={!!selected && favs.includes(selected.key)}
              onFav={() => selected && toggleFav(selected.key)} photo={selPhoto} onClose={() => setSelected(null)}
            nearby={nearDeals} onPick={(n) => { setSelPhoto(photoFor(n)); setSelected(n); }} />
          </SafeAreaView>
        </SafeAreaProvider>
      </Modal>

      <InterestsSheet visible={showInterests && !!data} initial={interests ?? []} onSave={saveInterests} />

      <Modal visible={showNew} animationType="slide" onRequestClose={closeNew}>
        <SafeAreaProvider>
          <SafeAreaView style={styles.screen}>
            <View style={styles.header}>
              <Text style={[styles.brand, { flex: 1 }]}>New for you</Text>
              <Pressable onPress={closeNew} hitSlop={10} accessibilityRole="button" accessibilityLabel="Close">
                <Ionicons name="close" size={26} color={colors.text} />
              </Pressable>
            </View>
            <FlatList
              data={sortItems(newItems, 'default')}
              keyExtractor={(i) => i.key}
              renderItem={({ item }) => card(item)}
              contentContainerStyle={styles.list}
              ListEmptyComponent={<Empty text="Nothing new since your last visit." />}
            />
            <DetailSheet item={showNew ? selected : null} fav={!!selected && favs.includes(selected.key)}
              onFav={() => selected && toggleFav(selected.key)} photo={selPhoto} onClose={() => setSelected(null)}
            nearby={nearDeals} onPick={(n) => { setSelPhoto(photoFor(n)); setSelected(n); }} />
          </SafeAreaView>
        </SafeAreaProvider>
      </Modal>

      <DetailSheet item={showFavs || showSearch || showNew ? null : selected} fav={!!selected && favs.includes(selected.key)}
        onFav={() => selected && toggleFav(selected.key)} photo={selPhoto} onClose={() => setSelected(null)}
            nearby={nearDeals} onPick={(n) => { setSelPhoto(photoFor(n)); setSelected(n); }}
        pickedDate={pickedDateFor(tab, day)} />
    </SafeAreaView>
  );
}

type Jump = (s: { tab: ListTab; key?: string | null; day?: string; dealDay?: number | null; free?: boolean; ending?: boolean }) => void;

// Duże, znane miejsca i wydarzenia idą na górę ekranu Today (stała lista, bez śledzenia użytkowników).
const BIG = /etihad arena|etihad park|coca[- ]cola arena|space ?42|louvre|guggenheim|dubai opera|expo city|global village|yas marina|yas island|yas bay|ferrari world|warner bros|qasr al watan|sheikh zayed festival|liwa|al dhafra festival|mother of the nation|motn|zayed sports city|hazza bin zayed|mohammed bin zayed stadium|dubai sevens|the sevens|museum of the future|cultural foundation|manarat al saadiyat|sharjah light|al majaz|al qasba|dp world|meydan|grand prix|formula 1|f1 |marathon|festival|national day|eid al etihad/i;

const toMin = (t?: string | null) => (t ? Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5)) : null);

// Kolejność „On today”: 1) to, co dziś jeszcze trwa lub się zacznie, 2) duże wydarzenia,
// 3) start w ciągu 3 godzin, 4) reszta w dotychczasowej kolejności. Na dół to, co już się dziś skończyło.
function rankToday(items: Item[], now: Date): Item[] {
  const nowMin = now.getHours() * 60 + now.getMinutes();
  const today = todayIso(now);
  const score = (i: Item) => {
    const e = i.event!;
    const start = e.start_date === today ? toMin(e.start_time) : null;
    let end = toMin(e.end_time) ?? (start !== null && !e.end_date ? start + 180 : null);
    if (end !== null && start !== null && end < start) end += 1440; // po północy
    if (end !== null && (!e.end_date || e.end_date === today) && end <= nowMin) return 9;
    let s = 3;
    if (BIG.test(`${i.title} ${e.venue ?? ''}`)) s = 0;
    else if (start !== null && start >= nowMin - 30 && start <= nowMin + 180) s = 1;
    else if (start !== null && start > nowMin) s = 2;
    return s;
  };
  return items.map((it, k) => ({ it, k, s: score(it) })).sort((a, b) => a.s - b.s || a.k - b.k).map((x) => x.it);
}

// Ekran startowy: co dzieje się dziś w wybranym mieście.
function TodayScreen(props: {
  local: Item[]; card: (i: Item, idx?: number, arr?: readonly Item[]) => React.ReactNode; rowCard: (i: Item, idx?: number, arr?: readonly Item[]) => React.ReactNode; uniquePhoto: (i: Item) => number | null; tilePhoto: (k: string) => number | null; resetPhotos: () => void; jump: Jump; refreshControl: React.ReactElement<any>;
  interests: string[]; onInterests: () => void;
  recCard: (r: Rec, idx: number, arr: readonly Rec[]) => React.ReactNode; profile: Profile; favs: string[];
  strip: boolean; onPick: (k: string) => void; onCloseStrip: () => void;
}) {
  props.resetPhotos(); // 3.12: każde rysowanie ekranu głównego zaczyna z pustą listą użytych zdjęć
  const now = new Date();
  const today = todayIso(now);
  const range: [string, string] = [today, today];
  // Wybrane zainteresowania idą na górę (kolejność w obrębie grupy bez zmian).
  const liked = (i: Item) => (props.interests.includes(i.catKey) ? 0 : 1);
  const byInterest = (xs: Item[]) => (props.interests.length ? xs.map((it, k) => ({ it, k })).sort((a, b) => liked(a.it) - liked(b.it) || a.k - b.k).map((x) => x.it) : xs);
  const events = sortItems(props.local.filter((i) => i.event && inRange(i.event, range)), 'default');
  const single = events.filter((i) => !i.endsSoon && i.event!.start_date === today);
  // to, co dziś już się skończyło, nie pokazuje się na ekranie Today
  const ranked = byInterest(rankToday([...single, ...events.filter((i) => !single.includes(i))], now)).filter((i) => !endedToday(i, now));
  // Od 15:00: osobno "Dziś wieczorem" – jednodniowe eventy, które jeszcze się nie zaczęły.
  const hm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  const tonight = now.getHours() >= 15
    ? ranked.filter((i) => i.event!.start_date === today && !!i.event!.start_time && i.event!.start_time.slice(0, 5) >= hm)
    : [];
  const onToday = ranked.filter((i) => !tonight.includes(i));
  // "For you": najbliższe 7 dni w wybranych kategoriach (żeby wybór było widać, nawet gdy dziś nic z nich nie ma).
  const week: [string, string] = [today, todayIso(new Date(now.getTime() + 6 * 86400000))];
  // 29.11.2026: system rekomendacji (src/recommend.ts) – uczy się z serduszek i otwieranych kart; kandydaci: wydarzenia z 7 dni + dzisiejsze oferty.
  const forYou = useMemo(() => (props.profile.n < MIN_SIGNAL && props.interests.length === 0 ? [] : recommend(
    props.profile,
    props.local.filter((i) => (i.event && inRange(i.event, week) && !endedToday(i, now)) || (i.deal && dealOnDay(i.deal, now.getDay()) && !dealEndedToday(i.deal, now))),
    props.local,
    { now, favs: props.favs, interests: props.interests, max: 6, catLabel: (k, i) => (i.kind === 'deal' ? dealStyle(k) : cat(k)).label },
    // eslint-disable-next-line react-hooks/exhaustive-deps
  )), [props.local, props.profile, props.favs, props.interests, today, now.getHours()]);
  // 5.12 Bartosz („co tak mało?”): gdy darmowych wydarzeń jest mało, dopełniamy darmowymi miejscami (plaże, parki, muzea…)
  const FREE_PL = ['beaches', 'parks', 'museums', 'attractions', 'markets'];
  const freeEv = onToday.filter((i) => i.free);
  const freeToday = freeEv.length >= 15 ? freeEv : [...freeEv, ...props.local
    .filter((i) => i.kind === 'place' && i.free && FREE_PL.includes(i.catKey))
    .sort((a, b) => FREE_PL.indexOf(a.catKey) - FREE_PL.indexOf(b.catKey) || dailyRot(a.key, today) - dailyRot(b.key, today))].slice(0, 15);
  const deals = props.local.filter((i) => i.deal && dealOnDay(i.deal, now.getDay()) && !dealEndedToday(i.deal, now));
  const rank = (i: Item) => (dealOnNow(i.deal!, now) ? 0 : dealEndedToday(i.deal!, now) ? 2 : 1);
  const dealsSorted = sortItems(deals, 'default').sort((a, b) => rank(a) - rank(b));
  // "Last chance": wystawy, festiwale i promocje, które kończą się w ciągu tygodnia (najpierw te, które kończą się najszybciej).
  const endOf = (i: Item) => i.event?.end_date ?? i.deal?.valid_until ?? '9999';
  const ending = sortItems(props.local.filter((i) => (i.kind === 'event' || i.kind === 'deal') && i.endsSoon), 'default')
    .sort((a, b) => endOf(a).localeCompare(endOf(b)));
  // Od czwartku: najlepsze rzeczy na weekend (piątek–niedziela). Duże wydarzenia i krótkie eventy najpierw.
  const dow = now.getDay();
  const wk = rangeFor('weekend', now);
  const weekend = dow === 4 || dow === 5
    ? sortItems(props.local.filter((i) => i.event && inRange(i.event, wk) && !(dow === 5 && i.event.start_date === today && onToday.includes(i))), 'default')
        .map((it, k) => ({ it, k, s: (BIG.test(`${it.title} ${it.event!.venue ?? ''}`) ? 0 : 2) + (it.event!.end_date && it.event!.end_date !== it.event!.start_date ? 1 : 0) }))
        .sort((a, b) => a.s - b.s || a.k - b.k).map((x) => x.it)
    : [];

  // 2.12 (Bartosz, wzór Platinumlist): sekcje przewijane w bok – duże karty albo kolumny po 3 wiersze; „See all” otwiera pełną listę
  const CAROUSEL_MAX = 12;
  const carousel = (key: string, nodes: React.ReactNode[], step: number) => (
    <ScrollView key={key} horizontal showsHorizontalScrollIndicator={false} style={{ marginHorizontal: -16 }}
      contentContainerStyle={{ paddingHorizontal: 16 }} snapToInterval={step} decelerationRate="fast" snapToAlignment="start">
      {nodes}
    </ScrollView>
  );
  const head = (title: string, n: number, onAll?: () => void) => (
    <View style={[styles.secHead, { alignItems: 'center', marginBottom: 12 }]}>
      <Text style={[styles.secTitle, { fontSize: 26, letterSpacing: -0.5, flex: 1 }]} numberOfLines={1}>{title}</Text>
      {!!onAll && n > 1 && (
        <Pressable onPress={onAll} hitSlop={10} style={{ flexDirection: 'row', alignItems: 'center' }}>
          <Text style={styles.seeAll}>See all</Text>
          <Ionicons name="arrow-forward" size={16} color={colors.primary} style={{ marginLeft: 4 }} />
        </Pressable>
      )}
    </View>
  );
  // duże karty: najważniejsze sekcje
  const section = (title: string, items: Item[], _max: number, onAll: () => void) =>
    items.length === 0 ? null : (
      <View key={title} style={{ marginBottom: 26 }}>
        {head(title, items.length, onAll)}
        {carousel(title, items.slice(0, CAROUSEL_MAX).map((it, k, arr) => props.card(it, k, arr)), BIG_W + 14)}
      </View>
    );
  // kolumny po 3 wiersze z miniaturą (jak w Platinumlist) – mieści więcej na ekranie
  const rows = (title: string, items: Item[], onAll: () => void) => {
    if (items.length === 0) return null;
    const shown = items.slice(0, 15);
    const pages: Item[][] = [];
    for (let k = 0; k < shown.length; k += 3) pages.push(shown.slice(k, k + 3));
    return (
      <View key={title} style={{ marginBottom: 22 }}>
        {head(title, items.length, onAll)}
        {carousel(title, pages.map((pg, pi) => (
          <View key={pi} style={{ width: ROW_W, marginRight: 16 }}>
            {pg.map((it, k) => props.rowCard(it, pi * 3 + k, shown))}
          </View>
        )), ROW_W + 16)}
      </View>
    );
  };
  // kafelki kategorii: co dzieje się w najbliższym tygodniu, najliczniejsze najpierw
  const catTiles = (() => {
    const pool = props.local.filter((i) => i.event && inRange(i.event, week) && !endedToday(i, now));
    const by = new Map<string, Item[]>();
    for (const i of pool) by.set(i.catKey, [...(by.get(i.catKey) ?? []), i]);
    const keys = [...by.keys()].filter((k) => (by.get(k)?.length ?? 0) >= 2).sort((a, b) => (props.interests.includes(b) ? 1 : 0) - (props.interests.includes(a) ? 1 : 0) || by.get(b)!.length - by.get(a)!.length).slice(0, 10);
    if (keys.length < 3) return null;
    return (
      <View key="Categories" style={{ marginBottom: 26 }}>
        {head('This week by category', 0)}
        {carousel('Categories', keys.map((k) => {
          const its = by.get(k)!;
          const withPhoto = its.find((i) => photoFor(i) !== null) ?? its[0];
          return <CatTile key={k} label={cat(k).label} accent={cat(k).accent} card={cat(k).card} icon={withPhoto.icon} photo={props.tilePhoto(k) ?? props.uniquePhoto({ ...withPhoto, key: `tile:${k}` })}
            onPress={() => props.jump({ tab: 'events', key: k, day: 'all' })} />;
        }), TILE_W + 12)}
      </View>
    );
  })();

  const blocks = [
    // 3.12.2026 (Bartosz): „Today” zamiast „Tonight” – najważniejsze dzisiejsze wydarzenia (duże, zaraz się zaczynające, potem trwające).
    section('Today', ranked, 5, () => props.jump({ tab: 'events', day: 'today' })),
    forYou.length < 3 ? null : (
      <View key="For you" style={{ marginBottom: 26 }}>
        {head('For you', forYou.length)}
        {carousel('For you', forYou.map(props.recCard), BIG_W + 14)}
      </View>
    ),

    catTiles,
    section('This weekend', byInterest(weekend), 5, () => props.jump({ tab: 'events', day: 'weekend' })),
    rows('Free today', freeToday, () => props.jump({ tab: 'events', day: 'today', free: true })),
    rows('Deals today', dealsSorted, () => props.jump({ tab: 'deals', dealDay: now.getDay() })),
    rows('Last chance', ending, () => props.jump({ tab: 'events', day: 'all', ending: true })),
  ].filter(Boolean);
  // 28.11.2026: gdy dziś nie ma żadnych wydarzeń ani ofert (np. Hatta), zamiast pustego ekranu pokazujemy miejsca z tego rejonu (otwarte teraz najpierw).
  if (onToday.length === 0 && tonight.length === 0 && dealsSorted.length === 0) {
    const openRank = (i: Item) => { const o = placeOpen(i.place); return o?.open === true ? 0 : o?.open === false ? 2 : 1; };
    const places = byInterest(sortItems(props.local.filter((i) => i.kind === 'place'), 'default').sort((a, b) => openRank(a) - openRank(b)));
    // 28.11.2026 (Bartosz): wyraźna informacja, że dziś nic nie ma, i skrót do Places / nadchodzących wydarzeń
    blocks.unshift(
      <View key="nothing-today" style={[styles.strip, { marginBottom: 12 }]}>
        <Text style={[styles.secTitle, { marginBottom: 4 }]}>Nothing on today in this area</Text>
        <Text style={{ color: colors.muted, marginBottom: 10 }}>No events or deals listed for today. Check out places worth a visit or see what's coming up.</Text>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <Pressable onPress={() => props.jump({ tab: 'places' })} style={[styles.stripBtn, { flex: 1, paddingVertical: 10, backgroundColor: colors.chip, borderWidth: 1, borderColor: colors.border }]} accessibilityLabel="Browse places">
            <Text style={[styles.stripLabel, { fontWeight: '700', fontSize: 14, marginTop: 0, color: colors.primary }]}>Browse places</Text>
          </Pressable>
          <Pressable onPress={() => props.jump({ tab: 'events', day: 'all' })} style={[styles.stripBtn, { flex: 1, paddingVertical: 10, backgroundColor: colors.chip, borderWidth: 1, borderColor: colors.border }]} accessibilityLabel="Upcoming events">
            <Text style={[styles.stripLabel, { fontWeight: '700', fontSize: 14, marginTop: 0, color: colors.primary }]}>Upcoming events</Text>
          </Pressable>
        </View>
      </View>,
    );
    const sec = section('Places to visit', places, 6, () => props.jump({ tab: 'places' }));
    if (sec) blocks.push(sec);
  }

  return (
    <ScrollView contentContainerStyle={styles.list} refreshControl={props.refreshControl}>
      {props.strip && (
        <View style={styles.strip}>
          <View style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 8 }}>
            <Text style={[styles.secTitle, { flex: 1 }]}>What do you like?</Text>
            <Pressable onPress={props.onCloseStrip} hitSlop={12} accessibilityLabel="Close">
              <Ionicons name="close" size={20} color={colors.muted} />
            </Pressable>
          </View>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            {QUICK_INTERESTS.map(([k, emoji, label]) => {
              const on = props.interests.includes(k);
              return (
                <Pressable key={k} onPress={() => props.onPick(k)} style={[styles.stripBtn, on && styles.stripOn]} accessibilityLabel={label}>
                  <Text style={{ fontSize: 26 }}>{emoji}</Text>
                  <Text style={[styles.stripLabel, on && { color: colors.bg, fontWeight: '700' }]}>{label}</Text>
                </Pressable>
              );
            })}
          </View>
        </View>
      )}
      <View style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 10 }}>
        <Text style={[styles.todayDate, { flex: 1, marginBottom: 0 }]}>{fmtDate(today)}</Text>
        <Pressable onPress={props.onInterests} hitSlop={10}>
          <Text style={styles.seeAll}>{props.interests.length ? 'For you ✓' : 'Personalise'}</Text>
        </Pressable>
      </View>
      {blocks.length > 0 ? blocks : <Empty text="Nothing listed for today in this area. Check the Places tab, try a wider area or see upcoming events." />}
    </ScrollView>
  );
}

function InterestsSheet(props: { visible: boolean; initial: string[]; onSave: (keys: string[]) => void }) {
  const [sel, setSel] = useState<string[]>(props.initial);
  useEffect(() => { if (props.visible) setSel(props.initial); }, [props.visible]); // eslint-disable-line react-hooks/exhaustive-deps
  const toggle = (k: string) => setSel((p) => (p.includes(k) ? p.filter((x) => x !== k) : [...p, k]));
  return (
    <Sheet visible={props.visible} onClose={() => props.onSave(sel)} title="What do you like?">
      <Text style={styles.todayDate}>Pick a few. We will show them first on the Today screen. You can change it any time.</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap' }}>
        {INTEREST_KEYS.map((k) => (
          <Chip key={k} label={cat(k).label} icon={iconFor(k)} active={sel.includes(k)} color={cat(k).accent} onPress={() => toggle(k)} />
        ))}
      </View>
      <BigButton label={sel.length ? 'Done' : 'Skip'} icon="checkmark" onPress={() => props.onSave(sel)} />
    </Sheet>
  );
}

function SearchScreen(props: {
  visible: boolean; onClose: () => void; query: string; setQuery: (q: string) => void;
  items: Item[]; city: string; card: (i: Item) => React.ReactNode; jump: Jump; detail: React.ReactNode;
}) {
  const shortcuts: Shortcut[] = shortcutsFor(props.query);
  // Wyszukiwarka szuka w całej bazie: najpierw wybrane miasto (bez filtra dzielnic), potem reszta ZEA z nazwą miasta.
  const results = sortItems(searchItems(props.items, props.query), 'default');
  const here = results.filter((i) => i.city === props.city);
  const elsewhere = results
    .filter((i) => i.city !== props.city)
    .map((i) => ({ ...i, where: i.where && !i.where.includes(i.city) ? `${i.where}, ${i.city}` : i.city }));
  const groups: [string, Item[]][] = [
    ['Events', here.filter((i) => i.kind === 'event')],
    ['Places', here.filter((i) => i.kind === 'place')],
    ['Deals', here.filter((i) => i.kind === 'deal')],
    ['Elsewhere in the UAE', elsewhere],
  ];
  const go = (s: Shortcut) => props.jump({ tab: s.tab, key: s.key, day: s.tab === 'events' ? 'all' : undefined, dealDay: s.tab === 'deals' ? null : undefined });
  return (
    <Modal visible={props.visible} animationType="slide" onRequestClose={props.onClose}>
      <SafeAreaProvider>
        <SafeAreaView style={styles.screen}>
          <View style={styles.searchBar}>
            <Ionicons name="search" size={18} color={colors.muted} />
            <TextInput
              autoFocus value={props.query} onChangeText={props.setQuery} placeholder="Search events, places, deals"
              placeholderTextColor={colors.muted} style={styles.searchInput} returnKeyType="search" autoCorrect={false}
              onSubmitEditing={() => { if (shortcuts.length > 0) go(shortcuts[0]); }}
            />
            <Pressable onPress={props.onClose} hitSlop={10} accessibilityRole="button" accessibilityLabel="Close">
              <Text style={styles.seeAll}>Cancel</Text>
            </Pressable>
          </View>
          <ScrollView contentContainerStyle={styles.list} keyboardShouldPersistTaps="handled">
            {shortcuts.map((s) => (
              <Pressable key={`${s.tab}:${s.key}`} onPress={() => go(s)} style={styles.shortcut}>
                <Ionicons name="arrow-forward-circle" size={22} color={colors.primary} />
                <Text style={styles.shortcutText}>Go to {s.label}</Text>
              </Pressable>
            ))}
            {props.query.trim().length < 2 ? (
              <Empty text={'Try "brunch", "day pass", "beach" or a venue name.'} />
            ) : results.length === 0 && shortcuts.length === 0 ? (
              <Empty text="No matches. Check the spelling or try a shorter word." />
            ) : (
              groups.filter(([, g]) => g.length > 0).map(([name, g]) => (
                <View key={name}>
                  <Text style={[styles.secTitle, { marginVertical: 8 }]}>{name} ({g.length})</Text>
                  {g.slice(0, 20).map(props.card)}
                </View>
              ))
            )}
          </ScrollView>
          {props.detail}
        </SafeAreaView>
      </SafeAreaProvider>
    </Modal>
  );
}

// 7.12 Bartosz (wzór z projektu): Places zaczyna się od dużych kafelków kategorii ze zdjęciem.
// Zdjęcie kafelka = zdjęcie najlepszego miejsca tej kategorii w wybranym mieście (zgodne z miastem, bez AI-portretów).
const PLACE_SUB: Record<string, string> = {
  beaches: 'Relax by the sea', attractions: 'Must-see spots', parks: 'Green escapes', museums: 'Art, history, heritage',
  kids: 'Fun for all ages', active: 'Get moving', markets: 'Souks and malls', daytrips: 'Beyond the city', studios: 'Learn something new', food: 'Taste the UAE', nature: 'Into the wild',
};
const DEAL_SUB: Record<string, string> = {
  day_pass: 'Pools & beaches', brunch: 'Weekend feasts', ladies_night: 'Deals for ladies', happy_hour: 'After-work drinks',
  night_out: 'Evenings out', quiz: 'Trivia nights', breakfast: 'Start the day', lunch: 'Midday offers', dinner: 'Evening offers', staycation: 'Stay and relax',
};
const evTilePhoto = (k: string) => tilePhoto(k, new Set<number>());
const EVENT_SUB: Record<string, string> = {
  music: 'Concerts, comedy, shows', culture: 'Exhibitions', festivals: 'Festivals and fairs', food: 'Food events', sport: 'Games and races',
  nightlife: 'Parties and DJs', kids: 'Fun for all ages', family: 'Fun for all ages', classes: 'Workshops', nature: 'Outdoor fun', community: 'Meet people', markets: 'Pop-up markets', market: 'Pop-up markets',
};
function GridHome(props: { mode: 'places' | 'deals' | 'events'; local: Item[]; city: string; catKeys: string[]; refreshControl: React.ReactElement<any>;
  open: (o: { key?: string; top?: boolean; open?: boolean; today?: boolean; day?: string }) => void }) {
  const isDeals = props.mode === 'deals';
  const isEv = props.mode === 'events';
  const now = new Date();
  const places = props.local.filter((i) => i.kind === (isDeals ? 'deal' : isEv ? 'event' : 'place') && (!isEv || inRange(i.event!, rangeFor('all', now))));
  const evToday = isEv ? places.filter((i) => inRange(i.event!, rangeFor('today', now))) : [];
  const evWeekend = isEv ? places.filter((i) => inRange(i.event!, rangeFor('weekend', now))) : [];
  const used = new Map<string, number>(); const taken = new Set<number>();
  // najpierw zdjęcie z paczki apki (pokazuje się od razu, także bez internetu), potem zdalne
  const best = (xs: Item[]) => {
    const ps = [...xs].sort((a, b) => (a.top ?? 99) - (b.top ?? 99)).slice(0, 12).map((i) => photoFor(i)).filter((p): p is number => p != null && !taken.has(p));
    const pick = ps.find((p) => typeof photoSource(p, true) === 'number') ?? ps[0] ?? null;
    if (pick != null) taken.add(pick);
    return pick;
  };
  const top = isDeals || isEv ? [] : places.filter((i) => i.top != null);
  const openN = isDeals || isEv ? 0 : places.filter((i) => placeOpen(i.place)?.open === true).length;
  const today = isDeals ? places.filter((i) => dealOnDay(i.deal!, now.getDay()) && !dealEndedToday(i.deal!, now)) : [];
  const onNowN = isDeals ? places.filter((i) => dealOnNow(i.deal!, now)).length : 0;
  const style = (k: string) => (isDeals ? dealStyle(k) : cat(k));
  // „Other deal” bez kafelka – te pozycje są w „All deals”
  const tiles = props.catKeys.filter((k) => !isDeals || DEAL_SUB[k]).filter((k) => !isEv || cat(k).label !== k).map((k) => ({ k, xs: places.filter((i) => i.catKey === k) })).filter((t) => t.xs.length >= THIN_MIN);
  const W = (Dimensions.get('window').width - 12 * 2 - 10) / 2;
  const Tile = (t: { label: string; sub: string; photo: number | null; color: string; icon: IconName; wide?: boolean; onPress: () => void }) => (
    <Pressable onPress={t.onPress} accessibilityRole="button" accessibilityLabel={t.label}
      style={[styles.gTile, { width: t.wide ? W * 2 + 10 : W, height: t.wide ? 128 : W * 1.22, backgroundColor: t.color }]}>
      {t.photo != null && <Image source={photoSource(t.photo, true)} style={{ position: 'absolute', top: 0, left: 0, width: t.wide ? W * 2 + 10 : W, height: t.wide ? 128 : W * 1.22 }} resizeMode="cover" />}
      <View style={[styles.gShade, { backgroundColor: t.color }]} />
      <View style={styles.gText}>
        <View style={{ flex: 1 }}>
          <Text style={styles.gTitle} numberOfLines={1} adjustsFontSizeToFit minimumFontScale={0.75}>{t.label}</Text>
          <Text style={styles.gSub} numberOfLines={1}>{t.sub}</Text>
        </View>
        <View style={styles.gArrow}><Ionicons name="arrow-forward" size={16} color="#FFFFFF" /></View>
      </View>
    </Pressable>
  );
  return (
    <ScrollView contentContainerStyle={{ paddingHorizontal: 12, paddingBottom: Platform.OS === 'android' ? 150 : 130, paddingTop: 4 }} refreshControl={props.refreshControl}>
      <Text style={styles.gHead}>{isDeals ? `Deals in ${props.city}` : isEv ? `What's on in ${props.city}` : `Explore ${props.city}`}</Text>
      <View style={styles.gGrid}>
        {isEv && evToday.length > 0 && (
          <Tile wide label="Today" sub={`${evToday.length} ${evToday.length === 1 ? 'event' : 'events'} today`} photo={best(evToday)} color={colors.chip} icon="today" onPress={() => props.open({ day: 'today' })} />
        )}
        {isDeals && today.length > 0 && (
          <Tile wide label="Today's deals" sub={onNowN ? `${onNowN} on right now` : `${today.length} today`} photo={best(today)} color={colors.chip} icon="today" onPress={() => props.open({ today: true })} />
        )}
        {hasTop10(props.city) && top.length > 0 && (
          <Tile wide label={`Top 10 in ${props.city}`} sub="The must-see list" photo={cityTilePhoto(props.city, 'top') ?? best(top)} color={colors.chip} icon="trophy" onPress={() => props.open({ top: true })} />
        )}
        {tiles.map((t) => (
          <Tile key={t.k} label={style(t.k).label} sub={(isDeals ? DEAL_SUB : isEv ? EVENT_SUB : PLACE_SUB)[t.k] ?? `${t.xs.length} ${isDeals ? (t.xs.length === 1 ? 'deal' : 'deals') : isEv ? (t.xs.length === 1 ? 'event' : 'events') : (t.xs.length === 1 ? 'place' : 'places')}`}
            photo={(isDeals ? dealTilePhoto(t.k) : isEv ? evTilePhoto(t.k) : cityTilePhoto(props.city, t.k)) ?? best(t.xs)} color={style(t.k).card} icon={iconFor(t.k)}
            onPress={() => props.open({ key: t.k })} />
        ))}
        {openN > 0 && (
          <Pressable onPress={() => props.open({ open: true })} style={[styles.gPill, { width: W }]} accessibilityRole="button">
            <Ionicons name="time-outline" size={18} color={colors.text} /><Text style={styles.gPillTxt}>Open now · {openN}</Text>
          </Pressable>
        )}
        {isEv && evWeekend.length > 0 && (
          <Pressable onPress={() => props.open({ day: 'weekend' })} style={[styles.gPill, { width: W }]} accessibilityRole="button">
            <Ionicons name="calendar-outline" size={18} color={colors.text} /><Text style={styles.gPillTxt}>Weekend · {evWeekend.length}</Text>
          </Pressable>
        )}
        <Pressable onPress={() => props.open({})} style={[styles.gPill, { width: isDeals ? W * 2 + 10 : W }]} accessibilityRole="button">
          <Ionicons name="apps-outline" size={18} color={colors.text} /><Text style={styles.gPillTxt}>{isDeals ? 'All deals' : isEv ? 'All upcoming' : 'All places'} · {places.length}</Text>
        </Pressable>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  gHead: { color: colors.text, fontSize: 22, fontFamily: fonts.head, marginBottom: 10, marginTop: 2 },
  gGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  gTile: { borderRadius: 18, overflow: 'hidden', justifyContent: 'flex-end' },
  gShade: { position: 'absolute', left: 0, right: 0, bottom: 0, height: 74, opacity: 0.88 },
  gText: { flexDirection: 'row', alignItems: 'flex-end', paddingHorizontal: 12, paddingBottom: 11, paddingTop: 8 },
  gTitle: { color: '#FFFFFF', fontSize: 17, fontFamily: fonts.head },
  gSub: { color: 'rgba(255,255,255,0.88)', fontSize: 12.5, marginTop: 2 },
  gArrow: { width: 28, height: 28, borderRadius: 14, backgroundColor: 'rgba(17,33,65,0.75)', borderWidth: 1, borderColor: 'rgba(255,255,255,0.7)', alignItems: 'center', justifyContent: 'center', marginLeft: 6 },
  gPill: { height: 48, borderRadius: 24, backgroundColor: colors.chip, borderWidth: 1, borderColor: colors.border, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8 },
  gPillTxt: { color: colors.text, fontSize: 14, fontWeight: '700' },
  backRow: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 12, paddingTop: 2, paddingBottom: 6 },
  backTxt: { color: colors.text, fontSize: 19, fontFamily: fonts.head, marginLeft: 4 },
  screen: { flex: 1, backgroundColor: colors.bg },
  header: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 16, paddingTop: 12, paddingBottom: 12 }, // 14.12 Bartosz: górny pasek większy
  brand: { color: colors.text, fontSize: 31, fontFamily: fonts.head },
  // 2.12 (Bartosz): lokalizacja większa i bardziej widoczna – przycisk w ramce
  where: { flexDirection: 'row', alignItems: 'center', alignSelf: 'flex-start', maxWidth: '100%', marginTop: 8, paddingVertical: 8, paddingHorizontal: 12, borderRadius: 20, backgroundColor: colors.chip, borderWidth: 1.5, borderColor: colors.outline },
  whereText: { color: colors.text, fontSize: 18, fontWeight: '800', marginHorizontal: 6, flexShrink: 1 },
  headBtn: { marginLeft: 18, padding: 4 },
  errorBox: { backgroundColor: colors.errorBg, marginHorizontal: 16, marginBottom: 8, padding: 10, borderRadius: 10 },
  newBanner: {
    flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: colors.chip, borderColor: colors.border, borderWidth: 1,
    marginHorizontal: 16, marginBottom: 8, paddingVertical: 10, paddingHorizontal: 14, borderRadius: 12,
  },
  newBannerText: { flex: 1, color: colors.text, fontSize: 15, fontWeight: '600' },
  errorText: { color: colors.errorText, fontSize: 13 },
  chipRow: { height: 44, flexGrow: 0, flexShrink: 0 },
  catRow: { height: 74, flexGrow: 0, flexShrink: 0, marginBottom: 4 },
  catTile: { width: 70, alignItems: 'center', marginHorizontal: 0 },
  catIcon: { width: 44, height: 44, borderRadius: 13, alignItems: 'center', justifyContent: 'center', borderWidth: 2, borderColor: 'transparent' },
  catLabel: { color: colors.text, fontSize: 11, marginTop: 4, maxWidth: 68 },
  chipRowIn: { paddingHorizontal: 16, alignItems: 'flex-start' },
  toolbar: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 16, marginBottom: 6 },
  tool: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.chip, borderColor: colors.border, borderWidth: 1,
    borderRadius: 16, paddingHorizontal: 10, paddingVertical: 6, marginRight: 7,
  },
  toolOn: { backgroundColor: colors.primary, borderColor: colors.primary },
  toolText: { color: colors.text, fontSize: 13, marginLeft: 5 },
  count: { color: colors.muted, fontSize: 13 },
  activeCat: { color: colors.muted, fontSize: 13, paddingHorizontal: 16, marginBottom: 6 },
  list: { paddingHorizontal: 16, paddingBottom: Platform.OS === 'android' ? 150 : 130, paddingTop: 4 },
  // 3.12 (Bartosz): pływający pasek w kształcie kapsuły (jak w nowoczesnych apkach biletowych)
  tabWrap: { position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: 12 },
  tabBar: { flexDirection: 'row', alignItems: 'center', backgroundColor: 'rgba(30,40,70,0.72)', borderRadius: 34, borderWidth: 1, borderColor: 'rgba(255,255,255,0.10)', paddingHorizontal: 6, paddingVertical: 6,
    shadowColor: '#000', shadowOpacity: 0.35, shadowRadius: 16, shadowOffset: { width: 0, height: 6 }, elevation: 12 },
  tabBtn: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingVertical: 6, borderRadius: 26 },
  tabBtnOn: {},
  tabPill: { alignItems: 'center', justifyContent: 'center', height: 28, minWidth: 52, borderRadius: 14 },
  tabPillOn: { backgroundColor: colors.outline },
  tabText: { color: TAB_IDLE, fontSize: 11, marginTop: 3, fontWeight: '600' },
  tabTextOn: { color: '#FFFFFF', fontWeight: '800' },
  homeBtn: { width: 50, height: 50, borderRadius: 25, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.bg, borderWidth: 2, borderColor: 'rgba(255,255,255,0.15)' },
  homeBtnOn: { borderColor: colors.outline, borderWidth: 2.5 },
  favBadge: { position: 'absolute', top: -2, right: 2, minWidth: 18, height: 18, borderRadius: 9, paddingHorizontal: 4, backgroundColor: '#FF8FA3', alignItems: 'center', justifyContent: 'center' },
  favBadgeText: { color: colors.bg, fontSize: 11, fontWeight: '800' },
  section: { color: colors.muted, fontSize: 13, fontWeight: '700', marginTop: 10, marginBottom: 8, textTransform: 'uppercase' },
  wrap: { flexDirection: 'row', flexWrap: 'wrap' },
  hint: { color: colors.muted, fontSize: 12, marginBottom: 4 },
  todayDate: { color: colors.muted, fontSize: 14, marginBottom: 10 },
  chipSep: { width: 1, alignSelf: 'stretch', backgroundColor: colors.border, marginHorizontal: 6, marginVertical: 6 },
  secHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 8 },
  secTitle: { color: colors.text, fontSize: 21, fontFamily: fonts.head },
  seeAll: { color: colors.primary, fontSize: 14, fontWeight: '600' },
  endedLine: { color: colors.muted, fontSize: 14 },
  quietBox: { marginTop: 18, padding: 16, borderRadius: 14, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  quietTitle: { color: colors.text, fontSize: 17, fontWeight: '700' },
  quietText: { color: colors.muted, fontSize: 14, marginTop: 4 },
  quietBtn: { paddingHorizontal: 14, paddingVertical: 9, borderRadius: 999, backgroundColor: colors.primary },
  quietBtnText: { color: '#112141', fontSize: 14, fontWeight: '700' },
  endedTag: { color: colors.muted, fontSize: 12, fontWeight: '700', marginBottom: 4, marginLeft: 4, textTransform: 'uppercase' },
  strip: { backgroundColor: colors.surface, borderRadius: 16, padding: 12, marginBottom: 14 },
  stripBtn: { alignItems: 'center', paddingVertical: 8, borderRadius: 12, flex: 1, marginHorizontal: 2 },
  stripOn: { backgroundColor: colors.primary },
  stripLabel: { color: colors.text, fontSize: 11, marginTop: 4 },
  searchBar: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.surface, margin: 16, marginBottom: 6,
    borderRadius: 14, paddingHorizontal: 12, borderWidth: 1, borderColor: colors.border,
  },
  searchInput: { flex: 1, color: colors.text, fontSize: 16, paddingVertical: 12, marginHorizontal: 8 },
  shortcut: {
    flexDirection: 'row', alignItems: 'center', backgroundColor: colors.chip, borderRadius: 14, padding: 14,
    marginBottom: 10, borderWidth: 1, borderColor: colors.outline,
  },
  shortcutText: { color: colors.text, fontSize: 16, fontWeight: '700', marginLeft: 10 },
});
