// Pierwsze uruchomienie (Bartosz 1.12.2026: „ma być spektakularne”, prototyp: claude.ai/artifact/RnyBFfaYPYMqjtLX9hNicT).
// Kroki: logo → powitanie z wyborem miasta i licznikiem → zainteresowania → apka.
// 29.12.2026 (Bartosz): „Tylko wybór miasta i zainteresowań. Bez kart” – karty „Tonight for you” i ekran „You're all set” usunięte, nie przywracać.
// Lokalizacja tylko na żądanie (chip „Near me”), nie przy starcie.
import React, { useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator, Animated, Easing, Image, ImageBackground, Pressable, ScrollView, StyleSheet, Text, View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { photoSource } from './photos';
import { PHOTO_FILES } from './photos.gen';
import { colors, fonts } from './theme';

export type CityStats = { events: number; deals: number; places: number };

const CITY_ORDER = ['Dubai', 'Abu Dhabi', 'Sharjah', 'Ras Al Khaimah', 'Ajman', 'Al Ain', 'Umm Al Quwain', 'Fujairah'];
// zdjęcie tła dla miasta (prawdziwe miejsca z tego miasta)
const CITY_PHOTO: Record<string, string> = {
  Dubai: 'lm_burj_khalifa', 'Abu Dhabi': 'lm_louvre', Sharjah: 'lm_p_heart_of_sharjah', 'Ras Al Khaimah': 'lm_jebel_jais',
  Ajman: 'lm_p_ajman_museum', 'Al Ain': 'lm_p_al_ain_oasis', 'Umm Al Quwain': 'lm_p_uaq_mangrove', Fujairah: 'lm_p_fujairah_fort',
};
const TILES: [string, string, string, string][] = [
  ['music', 'Music & shows', 'Concerts, comedy, theatre', 'concert'],
  ['food', 'Food & markets', 'Dinners, brunches, markets', 'food'],
  ['nature', 'Outdoors & beaches', 'Beaches, hikes, desert', 'beaches'],
  ['family', 'Family & kids', 'Play, workshops, shows', 'family'],
  ['culture', 'Culture & art', 'Museums, galleries, talks', 'culture'],
  ['nightlife', 'Nightlife', 'DJs, rooftops, ladies nights', 'nightlife'],
  ['sport', 'Sport', 'Runs, matches, races', 'sport'],
  ['festivals', 'Festivals', 'Celebrations, fireworks', 'droneshow'],
];
// 1.12.2026: najpierw zdjęcie z paczki apki (działa od razu, bez sieci), dopiero potem z serwera
const img = (key: string) => {
  const fs = (PHOTO_FILES as Record<string, number[]>)[key] ?? [];
  const local = fs.find((f) => typeof photoSource(f, false) === 'number');
  const f = local ?? fs[0];
  return f ? photoSource(f, true) : undefined;
};

type Props = {
  ready: boolean;                       // dane wczytane (i sprawdzona aktualizacja)
  initialCity: string;
  stats: (city: string) => CityStats;
  askLocation: () => Promise<string | null>;   // zwraca najbliższe miasto albo null
  onDone: (r: { city: string; interests: string[] }) => void;
};

export function Onboarding(p: Props) {
  const [step, setStep] = useState<'intro' | 'welcome' | 'interests'>('intro');
  const [city, setCity] = useState(CITY_ORDER.includes(p.initialCity) ? p.initialCity : 'Dubai');
  const [ints, setInts] = useState<string[]>([]);
  const [minIntro, setMinIntro] = useState(false);
  const fade = useRef(new Animated.Value(1)).current;

  useEffect(() => { const t = setTimeout(() => setMinIntro(true), 2600); return () => clearTimeout(t); }, []);
  useEffect(() => { if (step === 'intro' && minIntro && p.ready) go('welcome'); }, [minIntro, p.ready]); // eslint-disable-line react-hooks/exhaustive-deps

  const go = (s: typeof step) => {
    Animated.timing(fade, { toValue: 0, duration: 220, useNativeDriver: true }).start(() => {
      setStep(s);
      Animated.timing(fade, { toValue: 1, duration: 380, easing: Easing.out(Easing.cubic), useNativeDriver: true }).start();
    });
  };
  const ended = useRef(false);
  const finish = () => { if (ended.current) return; ended.current = true; p.onDone({ city, interests: ints }); };

  return (
    <View style={{ flex: 1, backgroundColor: colors.bg }}>
      <Animated.View style={{ flex: 1, opacity: fade }}>
        {step === 'intro' && <Intro waiting={minIntro && !p.ready} />}
        {step === 'welcome' && (
          <Welcome city={city} setCity={setCity} stats={p.stats} askLocation={p.askLocation} onNext={() => go('interests')} />
        )}
        {step === 'interests' && (
          <Interests sel={ints} setSel={setInts} onNext={finish} />
        )}
      </Animated.View>
    </View>
  );
}

// ——— 1. logo: wschód słońca + litery ———
function Intro({ waiting }: { waiting: boolean }) {
  const sun = useRef(new Animated.Value(0)).current;
  const ring = useRef(new Animated.Value(0)).current;
  const letters = useRef('OutToday'.split('').map(() => new Animated.Value(0))).current;
  const tag = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    Animated.sequence([
      Animated.timing(sun, { toValue: 1, duration: 900, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
      Animated.parallel([
        Animated.timing(ring, { toValue: 1, duration: 1400, easing: Easing.out(Easing.quad), useNativeDriver: true }),
        Animated.stagger(60, letters.map((v) => Animated.spring(v, { toValue: 1, friction: 6, tension: 90, useNativeDriver: true }))),
      ]),
      Animated.timing(tag, { toValue: 1, duration: 500, useNativeDriver: true }),
    ]).start();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <View style={[st.center, { flex: 1 }]}>
      <Animated.View style={[st.ring, { opacity: ring.interpolate({ inputRange: [0, 1], outputRange: [0.8, 0] }), transform: [{ scale: ring.interpolate({ inputRange: [0, 1], outputRange: [0.3, 5] }) }] }]} />
      <Animated.Image source={require('../assets/splash-icon.png')} style={{ width: 150, height: 150, opacity: sun,
        transform: [{ translateY: sun.interpolate({ inputRange: [0, 1], outputRange: [40, 0] }) }, { scale: sun.interpolate({ inputRange: [0, 1], outputRange: [0.85, 1] }) }] }} />
      <View style={{ flexDirection: 'row', direction: 'ltr', marginTop: 4 }}>
        {'OutToday'.split('').map((c, i) => (
          <Animated.Text key={i} style={[st.logo, i >= 3 && { color: colors.primary }, { opacity: letters[i],
            transform: [{ translateY: letters[i].interpolate({ inputRange: [0, 1], outputRange: [24, 0] }) }] }]}>{c}</Animated.Text>
        ))}
      </View>
      <Animated.Text style={[st.muted, { marginTop: 12, opacity: tag }]}>Everything on in the UAE. Today.</Animated.Text>
      {waiting && <ActivityIndicator color={colors.primary} style={{ marginTop: 24 }} />}
    </View>
  );
}

// licznik od 0 do n
function useCount(n: number, ms: number) {
  const v = useRef(new Animated.Value(0)).current;
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const id = v.addListener(({ value }) => setShown(Math.round(value)));
    Animated.timing(v, { toValue: n, duration: ms, easing: Easing.out(Easing.cubic), useNativeDriver: false }).start();
    return () => v.removeListener(id);
  }, [n]); // eslint-disable-line react-hooks/exhaustive-deps
  return shown;
}

function Pop({ delay = 0, children, style }: { delay?: number; children: React.ReactNode; style?: any }) {
  const a = useRef(new Animated.Value(0)).current;
  useEffect(() => { Animated.spring(a, { toValue: 1, delay, friction: 7, tension: 70, useNativeDriver: true }).start(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Animated.View style={[style, { opacity: a, transform: [{ translateY: a.interpolate({ inputRange: [0, 1], outputRange: [16, 0] }) }] }]}>{children}</Animated.View>
  );
}

// ——— 2. powitanie: wybór miasta + licznik ———
function Welcome(p: { city: string; setCity: (c: string) => void; stats: (c: string) => CityStats; askLocation: () => Promise<string | null>; onNext: () => void }) {
  const s = p.stats(p.city);
  const small = s.events + s.deals < 30;  // mały emirat: liczymy same wydarzenia, miejsca osobno
  const total = useCount(small ? s.events : s.events + s.deals + s.places, 1400);
  const zoom = useRef(new Animated.Value(1.2)).current;
  const [locBusy, setLocBusy] = useState(false);
  const [here, setHere] = useState<string | null>(null);
  useEffect(() => {
    zoom.setValue(1.2);
    Animated.timing(zoom, { toValue: 1.02, duration: 8000, easing: Easing.out(Easing.quad), useNativeDriver: true }).start();
  }, [p.city]); // eslint-disable-line react-hooks/exhaustive-deps
  const near = async () => {
    setLocBusy(true);
    const c = await p.askLocation();
    setLocBusy(false);
    if (c) { setHere(c); p.setCity(c); }
  };
  const chips: [number, string][] = small
    ? [[s.places, 'places']]
    : [[s.events, 'events'], [s.deals, 'deals'], [s.places, 'places']];
  return (
    <View style={{ flex: 1 }}>
      <Animated.View style={[StyleSheet.absoluteFill, { transform: [{ scale: zoom }] }]}>
        <ImageBackground key={p.city} source={img(CITY_PHOTO[p.city]) as any} style={{ flex: 1 }} resizeMode="cover" />
      </Animated.View>
      <View style={[StyleSheet.absoluteFill, st.shade]} />
      <SafeAreaView style={{ flex: 1 }} edges={['top', 'bottom']}>
        <Pop style={st.brand}>
          <Image source={require('../assets/splash-icon.png')} style={{ width: 34, height: 34 }} />
          <Text style={st.brandTxt}>Out<Text style={{ color: colors.primary }}>Today</Text></Text>
        </Pop>
        <View style={{ flex: 1 }} />
        <Pop delay={150}>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 20, gap: 6 }} style={{ marginBottom: 14 }}>
            <Pressable onPress={near} style={[st.cty, { flexDirection: 'row', alignItems: 'center' }]} accessibilityLabel="Near me">
              {locBusy ? <ActivityIndicator size="small" color={colors.text} /> : <Ionicons name="navigate" size={13} color={colors.free} />}
              <Text style={[st.ctyTxt, { marginLeft: 5 }]}>Near me</Text>
            </Pressable>
            {CITY_ORDER.map((c) => {
              const on = c === p.city;
              return (
                <Pressable key={c} onPress={() => p.setCity(c)} style={[st.cty, on && st.ctyOn]}>
                  <Text style={[st.ctyTxt, on && { color: colors.bg }]}>{here === c ? '● ' : ''}{c}</Text>
                </Pressable>
              );
            })}
          </ScrollView>
        </Pop>
        <View style={{ paddingHorizontal: 20, paddingBottom: 12 }}>
          <Text style={st.muted}>{here === p.city ? "You're here · " : ''}Today in {p.city}</Text>
          <Text style={st.big}>{total}</Text>
          <Text style={st.bigLbl}>{small ? (s.events === 1 ? 'event today' : 'events today') : 'things to do'}</Text>
          <View style={{ flexDirection: 'row', gap: 8, marginTop: 14, marginBottom: 18 }}>
            {chips.filter(([n]) => n > 0).map(([n, t], i) => (
              <Pop key={p.city + t} delay={500 + i * 140} style={st.chip}>
                <Text style={st.chipTxt}><Text style={{ color: colors.primary, fontWeight: '700' }}>{n}</Text> {t}</Text>
              </Pop>
            ))}
          </View>
          <Pulse><Pressable onPress={p.onNext} style={st.btn}><Text style={st.btnTxt}>Show me</Text></Pressable></Pulse>
        </View>
      </SafeAreaView>
    </View>
  );
}

function Pulse({ children }: { children: React.ReactNode }) {
  const a = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    Animated.loop(Animated.sequence([
      Animated.timing(a, { toValue: 1, duration: 900, useNativeDriver: true }),
      Animated.timing(a, { toValue: 0, duration: 900, useNativeDriver: true }),
    ])).start();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return <Animated.View style={{ transform: [{ scale: a.interpolate({ inputRange: [0, 1], outputRange: [1, 1.03] }) }] }}>{children}</Animated.View>;
}

// ——— 3. zainteresowania ———
function Interests(p: { sel: string[]; setSel: (s: string[]) => void; onNext: () => void }) {
  const toggle = (k: string) => p.setSel(p.sel.includes(k) ? p.sel.filter((x) => x !== k) : [...p.sel, k]);
  return (
    <SafeAreaView style={{ flex: 1, paddingHorizontal: 20 }} edges={['top', 'bottom']}>
      <Pressable onPress={p.onNext} style={{ alignSelf: 'flex-end', paddingVertical: 8 }} hitSlop={10}><Text style={st.muted}>Skip</Text></Pressable>
      <Pop><Text style={st.h2}>What are you in the mood for?</Text></Pop>
      <Pop delay={80}><Text style={[st.muted, { marginBottom: 14 }]}>Pick as many as you like. We'll put them first.</Text></Pop>
      <ScrollView contentContainerStyle={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', paddingBottom: 10 }}>
        {TILES.map(([k, t, d, photo], i) => (
          <Pop key={k} delay={120 + i * 60} style={{ width: '48.5%', marginBottom: 10 }}>
            <Tile on={p.sel.includes(k)} title={t} desc={d} photo={photo} onPress={() => toggle(k)} />
          </Pop>
        ))}
      </ScrollView>
      <Pressable onPress={p.onNext} style={[st.btn, { marginBottom: 8 }]}>
        <Text style={st.btnTxt}>{p.sel.length ? `Done (${p.sel.length})` : 'Done'}</Text>
      </Pressable>
    </SafeAreaView>
  );
}

function Tile(p: { on: boolean; title: string; desc: string; photo: string; onPress: () => void }) {
  const a = useRef(new Animated.Value(p.on ? 1 : 0)).current;
  useEffect(() => { Animated.spring(a, { toValue: p.on ? 1 : 0, friction: 5, tension: 120, useNativeDriver: true }).start(); }, [p.on]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Pressable onPress={p.onPress} accessibilityLabel={p.title} accessibilityState={{ selected: p.on }}>
      <Animated.View style={[st.tile, p.on && { borderColor: colors.outline }, { transform: [{ scale: a.interpolate({ inputRange: [0, 1], outputRange: [1, 0.95] }) }] }]}>
        <ImageBackground source={img(p.photo) as any} style={{ flex: 1 }} resizeMode="cover">
          <View style={st.tileShade} />
          <View style={{ position: 'absolute', left: 10, bottom: 8, right: 30 }}>
            <Text style={st.tileT}>{p.title}</Text>
            <Text style={st.tileD} numberOfLines={1}>{p.desc}</Text>
          </View>
          <Animated.View style={[st.check, { backgroundColor: p.on ? colors.outline : 'transparent', transform: [{ scale: a.interpolate({ inputRange: [0, 0.6, 1], outputRange: [1, 1.25, 1] }) }] }]}>
            {p.on && <Ionicons name="checkmark" size={15} color={colors.bg} />}
          </Animated.View>
        </ImageBackground>
      </Animated.View>
    </Pressable>
  );
}

const st = StyleSheet.create({
  center: { alignItems: 'center', justifyContent: 'center' },
  ring: { position: 'absolute', width: 120, height: 120, borderRadius: 60, borderWidth: 2, borderColor: colors.outline },
  logo: { fontSize: 42, fontWeight: '800', color: colors.text, letterSpacing: -1 },
  muted: { color: colors.muted, fontSize: 14 },
  shade: { backgroundColor: 'rgba(13,27,51,0.35)', borderBottomWidth: 0 },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 20, paddingTop: 8 },
  brandTxt: { color: colors.text, fontSize: 21, fontFamily: fonts.head, textShadowColor: 'rgba(0,0,0,0.5)', textShadowRadius: 8 },
  cty: { paddingVertical: 8, paddingHorizontal: 13, borderRadius: 999, backgroundColor: 'rgba(19,37,68,0.82)', borderWidth: 1, borderColor: '#2b4470' },
  ctyOn: { backgroundColor: colors.primary, borderColor: colors.primary },
  ctyTxt: { color: colors.text, fontWeight: '600', fontSize: 13 },
  big: { color: colors.text, fontSize: 92, fontWeight: '800', letterSpacing: -3, lineHeight: 96, textShadowColor: 'rgba(143,180,255,0.45)', textShadowRadius: 30 },
  bigLbl: { color: colors.text, fontSize: 22, fontWeight: '600' },
  chip: { backgroundColor: 'rgba(19,37,68,0.88)', borderWidth: 1, borderColor: '#2b4470', borderRadius: 999, paddingVertical: 6, paddingHorizontal: 12 },
  chipTxt: { color: colors.text, fontSize: 13 },
  btn: { backgroundColor: colors.primary, borderRadius: 16, paddingVertical: 16, alignItems: 'center' },
  btnTxt: { color: '#0B1730', fontWeight: '700', fontSize: 16 },
  h2: { color: colors.text, fontSize: 28, fontWeight: '800', lineHeight: 32, marginBottom: 6 },
  tile: { height: 118, borderRadius: 18, overflow: 'hidden', borderWidth: 2, borderColor: 'transparent' },
  tileShade: { ...(StyleSheet.absoluteFill as object), backgroundColor: 'rgba(13,27,51,0.42)' },
  tileT: { color: colors.text, fontWeight: '700', fontSize: 14 },
  tileD: { color: '#c8d6ef', fontSize: 11 },
  check: { position: 'absolute', top: 8, right: 8, width: 26, height: 26, borderRadius: 13, borderWidth: 2, borderColor: colors.outline, alignItems: 'center', justifyContent: 'center' },
});
