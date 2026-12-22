// Pierwsze uruchomienie (Bartosz 1.12.2026: „ma być spektakularne”, prototyp: claude.ai/artifact/RnyBFfaYPYMqjtLX9hNicT).
// Kroki: logo → powitanie z wyborem miasta i licznikiem → zainteresowania → „Tonight for you” (karty do przesuwania) → „You're all set”.
// Lokalizacja tylko na żądanie (chip „Near me”), nie przy starcie.
import React, { useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator, Animated, Dimensions, Easing, Image, ImageBackground, PanResponder, Pressable, ScrollView, StyleSheet, Text, View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { Item, todayIso } from './logic';
import { photoFor, photoSource } from './photos';
import { PHOTO_FILES } from './photos.gen';
import { colors, fonts } from './theme';
import { fmtTime } from './dates';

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
  tonight: (city: string, interests: string[]) => Item[];
  askLocation: () => Promise<string | null>;   // zwraca najbliższe miasto albo null
  onDone: (r: { city: string; interests: string[]; saved: string[] }) => void;
};

export function Onboarding(p: Props) {
  const [step, setStep] = useState<'intro' | 'welcome' | 'interests' | 'tonight' | 'done'>('intro');
  const [city, setCity] = useState(CITY_ORDER.includes(p.initialCity) ? p.initialCity : 'Dubai');
  const [ints, setInts] = useState<string[]>([]);
  const [saved, setSaved] = useState<string[]>([]);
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
  const finish = (sv: string[]) => { if (ended.current) return; ended.current = true; p.onDone({ city, interests: ints, saved: sv }); };

  const [cards, setCards] = useState<Item[]>([]);

  return (
    <View style={{ flex: 1, backgroundColor: colors.bg }}>
      <Animated.View style={{ flex: 1, opacity: fade }}>
        {step === 'intro' && <Intro waiting={minIntro && !p.ready} />}
        {step === 'welcome' && (
          <Welcome city={city} setCity={setCity} stats={p.stats} askLocation={p.askLocation} onNext={() => go('interests')} />
        )}
        {step === 'interests' && (
          <Interests sel={ints} setSel={setInts} onNext={() => {
            const cs = p.tonight(city, ints).slice(0, 5);
            setCards(cs);
            go(cs.length ? 'tonight' : 'done');
          }} />
        )}
        {step === 'tonight' && (
          <Tonight city={city} cards={cards} onEnd={(sv) => { setSaved(sv); go('done'); }} />
        )}
        {step === 'done' && <Done saved={saved} cards={cards} onEnd={() => finish(saved)} />}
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
        <Text style={st.btnTxt}>{p.sel.length ? `Show my picks (${p.sel.length})` : 'Show my picks'}</Text>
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

// ——— 4. „Tonight for you”: karty do przesuwania ———
function Tonight(p: { city: string; cards: Item[]; onEnd: (saved: string[]) => void }) {
  const [i, setI] = useState(0);
  const saved = useRef<string[]>([]);
  const pos = useRef(new Animated.ValueXY()).current;
  const W = Dimensions.get('window').width;
  const next = (dir: number) => {
    const it = p.cards[i];
    if (dir > 0 && it) saved.current.push(it.key);
    Animated.timing(pos, { toValue: { x: dir * W * 1.4, y: -30 }, duration: 280, useNativeDriver: true }).start(() => {
      pos.setValue({ x: 0, y: 0 });
      if (i + 1 >= p.cards.length) p.onEnd(saved.current); else setI(i + 1);
    });
  };
  const nextRef = useRef(next); nextRef.current = next;
  const pan = useRef(PanResponder.create({
    onMoveShouldSetPanResponder: (_, g) => Math.abs(g.dx) > 6,
    onPanResponderMove: (_, g) => pos.setValue({ x: g.dx, y: g.dy * 0.3 }),
    onPanResponderRelease: (_, g) => {
      if (Math.abs(g.dx) > 100 || Math.abs(g.vx) > 0.8) nextRef.current(Math.sign(g.dx));
      else Animated.spring(pos, { toValue: { x: 0, y: 0 }, friction: 6, useNativeDriver: true }).start();
    },
  })).current;
  const rot = pos.x.interpolate({ inputRange: [-300, 0, 300], outputRange: ['-18deg', '0deg', '18deg'] });
  const yes = pos.x.interpolate({ inputRange: [0, 100], outputRange: [0, 1], extrapolate: 'clamp' });
  const no = pos.x.interpolate({ inputRange: [-100, 0], outputRange: [1, 0], extrapolate: 'clamp' });
  const nextScale = pos.x.interpolate({ inputRange: [-200, 0, 200], outputRange: [1, 0.94, 1], extrapolate: 'clamp' });
  // po wieczornych wydarzeniach App podaje jutrzejsze – wtedy „Tomorrow for you”
  const tmrw = !!p.cards[0]?.event && p.cards[0].event.start_date > todayIso();
  const d = new Date(); if (tmrw) d.setDate(d.getDate() + 1);
  const day = d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
  const card = (it: Item, top: boolean) => {
    const ph = photoFor(it);
    const when = [fmtTime(it.event?.start_time ?? null) ?? 'Today', it.event?.venue].filter(Boolean).join(' · ');
    return (
      <ImageBackground source={(ph ? photoSource(ph, true) : undefined) as any} style={st.card} imageStyle={{ borderRadius: 24 }} resizeMode="cover">
        <View style={[st.tileShade, { borderRadius: 24 }]} />
        {top && <Animated.Text style={[st.stamp, { left: 18, color: colors.free, borderColor: colors.free, opacity: yes, transform: [{ rotate: '-12deg' }] }]}>SAVE</Animated.Text>}
        {top && <Animated.Text style={[st.stamp, { right: 18, color: '#FF8FA3', borderColor: '#FF8FA3', opacity: no, transform: [{ rotate: '12deg' }] }]}>NOPE</Animated.Text>}
        <View style={{ position: 'absolute', left: 18, right: 18, bottom: 18 }}>
          {it.free && <Text style={st.free}>FREE</Text>}
          <Text style={st.cardT} numberOfLines={3}>{it.title}</Text>
          {!!when && <Text style={st.cardD} numberOfLines={2}>{when}</Text>}
        </View>
      </ImageBackground>
    );
  };
  const it = p.cards[i];
  const after = p.cards[i + 1];
  return (
    <SafeAreaView style={{ flex: 1, paddingHorizontal: 20 }} edges={['top', 'bottom']}>
      <Pop><Text style={[st.muted, { marginTop: 10 }]}>{day} · {p.city}</Text></Pop>
      <View style={{ flexDirection: 'row', alignItems: 'baseline', justifyContent: 'space-between' }}>
        <Pop delay={60}><Text style={st.h2}>{tmrw ? 'Tomorrow for you' : 'Tonight for you'}</Text></Pop>
        <Text style={st.muted}>{Math.min(i + 1, p.cards.length)} / {p.cards.length}</Text>
      </View>
      <View style={{ flex: 1, marginVertical: 14 }}>
        {after && <Animated.View style={[StyleSheet.absoluteFill, { transform: [{ scale: nextScale }] }]}>{card(after, false)}</Animated.View>}
        {it && (
          <Animated.View {...pan.panHandlers} key={it.key}
            style={[StyleSheet.absoluteFill, { transform: [{ translateX: pos.x }, { translateY: pos.y }, { rotate: rot }] }]}>
            {card(it, true)}
          </Animated.View>
        )}
      </View>
      <View style={{ flexDirection: 'row', justifyContent: 'center', alignItems: 'center', gap: 20, marginBottom: 10 }}>
        <Pressable onPress={() => next(-1)} style={st.rb} accessibilityLabel="Skip"><Ionicons name="close" size={26} color={colors.text} /></Pressable>
        <Pressable onPress={() => next(1)} style={[st.rb, st.rbSave]} accessibilityLabel="Save"><Ionicons name="heart" size={28} color={colors.bg} /></Pressable>
        <Pressable onPress={() => p.onEnd(saved.current)} style={st.rb} accessibilityLabel="Done"><Ionicons name="arrow-forward" size={24} color={colors.text} /></Pressable>
      </View>
    </SafeAreaView>
  );
}

// ——— 5. „You're all set” + konfetti ———
const CONF = ['#8FB4FF', '#7CF0C0', '#FFD27A', '#FF8FA3', '#EAF1FF'];
function Done(p: { saved: string[]; cards: Item[]; onEnd: () => void }) {
  const chk = useRef(new Animated.Value(0)).current;
  const parts = useRef(Array.from({ length: 36 }, (_, k) => ({
    v: new Animated.Value(0), a: Math.random() * Math.PI * 2, r: 110 + Math.random() * 200, rot: Math.random() * 720, c: CONF[k % 5],
  }))).current;
  useEffect(() => {
    Animated.spring(chk, { toValue: 1, friction: 4, tension: 80, useNativeDriver: true }).start();
    Animated.parallel(parts.map((q) => Animated.timing(q.v, { toValue: 1, duration: 1300 + Math.random() * 600, delay: 150, easing: Easing.out(Easing.cubic), useNativeDriver: true }))).start();
    const t = setTimeout(p.onEnd, 2600);
    return () => clearTimeout(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const n = p.saved.length;
  const thumbs = p.cards.filter((c) => p.saved.includes(c.key)).slice(0, 4);
  return (
    <Pressable style={[st.center, { flex: 1 }]} onPress={p.onEnd}>
      {parts.map((q, k) => (
        <Animated.View key={k} style={{ position: 'absolute', top: '42%', left: '50%', width: 8, height: 14, borderRadius: 2, backgroundColor: q.c,
          opacity: q.v.interpolate({ inputRange: [0, 0.8, 1], outputRange: [1, 1, 0] }),
          transform: [
            { translateX: q.v.interpolate({ inputRange: [0, 1], outputRange: [0, Math.cos(q.a) * q.r] }) },
            { translateY: q.v.interpolate({ inputRange: [0, 1], outputRange: [0, Math.sin(q.a) * q.r + 140] }) },
            { rotate: q.v.interpolate({ inputRange: [0, 1], outputRange: ['0deg', `${q.rot}deg`] }) },
          ] }} />
      ))}
      <Animated.View style={[st.bigCheck, { transform: [{ scale: chk }] }]}><Ionicons name="checkmark" size={52} color="#06281b" /></Animated.View>
      <Pop delay={400}><Text style={[st.h2, { textAlign: 'center', marginTop: 20 }]}>You're all set</Text></Pop>
      <Pop delay={500}>
        <Text style={[st.muted, { textAlign: 'center', paddingHorizontal: 30 }]}>
          {n ? `${n} saved. Find them under the heart.` : 'Your feed is tuned. Here is today.'}
        </Text>
      </Pop>
      <Pop delay={600} style={{ flexDirection: 'row', marginTop: 14 }}>
        {thumbs.map((c) => { const ph = photoFor(c); return ph ? <Image key={c.key} source={photoSource(ph, false) as any} style={st.thumb} /> : null; })}
      </Pop>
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
  card: { flex: 1, borderRadius: 24, overflow: 'hidden', backgroundColor: colors.surface },
  cardT: { color: colors.text, fontSize: 24, fontWeight: '800', lineHeight: 28, marginTop: 8 },
  cardD: { color: '#c8d6ef', fontSize: 14, marginTop: 6 },
  free: { alignSelf: 'flex-start', backgroundColor: colors.free, color: '#06281b', fontWeight: '800', fontSize: 12, paddingHorizontal: 10, paddingVertical: 3, borderRadius: 999, overflow: 'hidden' },
  stamp: { position: 'absolute', top: 22, borderWidth: 3, borderRadius: 10, paddingHorizontal: 10, paddingVertical: 4, fontSize: 22, fontWeight: '800' },
  rb: { width: 60, height: 60, borderRadius: 30, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' },
  rbSave: { width: 72, height: 72, borderRadius: 36, backgroundColor: colors.primary },
  bigCheck: { width: 96, height: 96, borderRadius: 48, backgroundColor: colors.free, alignItems: 'center', justifyContent: 'center' },
  thumb: { width: 54, height: 54, borderRadius: 14, marginHorizontal: -5, borderWidth: 2, borderColor: colors.bg },
});
