// Fajerwerki „Happy New Year” (Bartosz 1.01.2027: „Pierwsze uruchomienie apki w nowym roku powinno mieć coś specjalnego”).
// Raz na telefon w każdym roku, przy pierwszym otwarciu między 1 a 7 stycznia. Stuknięcie zamyka; samo znika po ok. 7 s.
import React, { useEffect, useRef, useState } from 'react';
import { AccessibilityInfo, Animated, Dimensions, Easing, Pressable, StyleSheet, Text, View } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { colors, fonts } from './theme';

const KEY = 'outtoday.newyear.seen';
/** Rok do pokazania (1–7 stycznia) albo null. */
export const newYearFor = (d: Date): number | null => (d.getMonth() === 0 && d.getDate() <= 7 ? d.getFullYear() : null);

const HUES = ['#FFD27A', '#8FB4FF', '#FF8FA3', '#7CF0C0', '#D9B8FF', '#FFF3D6'];
type Burst = { x: number; y: number; r: number; c: string; c2: string; seed: number };
// miejsca wybuchów (ułamek ekranu), promień i start w ms; środek zostaje wolny na napis
const PLAN: [number, number, number, number][] = [
  [0.5, 0.2, 170, 0], [0.2, 0.28, 120, 550], [0.82, 0.25, 130, 800], [0.3, 0.8, 140, 1150], [0.68, 0.13, 120, 1500], [0.78, 0.74, 150, 1800],
  [0.25, 0.14, 140, 2150], [0.55, 0.87, 120, 2500], [0.5, 0.22, 190, 2850], [0.12, 0.72, 120, 3150], [0.88, 0.16, 120, 3400],
  [0.18, 0.26, 130, 3650], [0.6, 0.78, 170, 3850], [0.78, 0.28, 140, 4050], [0.35, 0.12, 150, 4200],
];
const rnd = (n: number) => { const v = Math.sin(n * 127.1) * 43758.5453; return v - Math.floor(v); };

// Lekko dla telefonu: iskry stoją nieruchomo w warstwie, a animowana jest tylko cała warstwa (skala, krycie, opadanie).
function Firework({ b, H, onEnd }: { b: Burst; H: number; onEnd: () => void }) {
  const up = useRef(new Animated.Value(0)).current;
  const out = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    const a = Animated.sequence([
      Animated.timing(up, { toValue: 1, duration: 600, easing: Easing.out(Easing.quad), useNativeDriver: true }),
      Animated.timing(out, { toValue: 1, duration: 2000, easing: Easing.linear, useNativeDriver: true }),
    ]);
    a.start(({ finished }) => { if (finished) onEnd(); });
    return () => a.stop();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const parts = useRef({
    rays: Array.from({ length: 30 }, (_, k) => ({ a: (k + rnd(b.seed + k) * 0.8) * 12, r: b.r * (0.72 + 0.28 * rnd(b.seed + k + 50)) })),
    dots: Array.from({ length: 26 }, (_, k) => ({ a: rnd(b.seed + k + 90) * 360, r: b.r * (0.2 + 0.6 * rnd(b.seed + k + 130)) })),
  }).current;
  const drop = out.interpolate({ inputRange: [0, 0.3, 1], outputRange: [0, 4, 46] });
  const grow = out.interpolate({ inputRange: [0, 0.08, 0.2, 0.4, 0.7, 1], outputRange: [0.02, 0.42, 0.72, 0.91, 0.99, 1.02] });
  return (
    <View style={{ position: 'absolute', left: b.x, top: b.y }} pointerEvents="none">
      <Animated.View style={[st.rocket, { opacity: up.interpolate({ inputRange: [0, 0.05, 0.9, 1], outputRange: [0, 0.9, 0.7, 0] }),
        transform: [{ translateY: up.interpolate({ inputRange: [0, 1], outputRange: [H - b.y, 0] }) }] }]} />
      <Animated.View style={[st.point, { opacity: out.interpolate({ inputRange: [0, 0.005, 0.5, 1], outputRange: [0, 1, 0.95, 0] }), transform: [{ translateY: drop }, { scale: grow }] }]}>
        {parts.rays.map((q, k) => (
          <View key={k} style={[st.point, { transform: [{ rotate: `${q.a}deg` }] }]}>
            <View style={{ position: 'absolute', left: q.r * 0.5, top: -0.75, width: q.r * 0.3, height: 1.5, borderRadius: 1, backgroundColor: b.c, opacity: 0.28 }} />
            <View style={{ position: 'absolute', left: q.r * 0.78, top: -1.25, width: q.r * 0.2, height: 2.5, borderRadius: 2, backgroundColor: b.c, opacity: 0.75 }} />
            <View style={{ position: 'absolute', left: q.r - 3, top: -2.5, width: 5, height: 5, borderRadius: 3, backgroundColor: '#FFFFFF' }} />
          </View>
        ))}
      </Animated.View>
      {/* drugi kolor: drobne iskry, gasną później i migoczą */}
      <Animated.View style={[st.point, { opacity: out.interpolate({ inputRange: [0, 0.01, 0.45, 0.53, 0.6, 0.68, 0.76, 1], outputRange: [0, 1, 1, 0.45, 1, 0.4, 0.9, 0] }), transform: [{ translateY: drop }, { scale: grow }] }]}>
        {parts.dots.map((q, k) => (
          <View key={k} style={{ position: 'absolute', left: Math.cos(q.a) * q.r - 2, top: Math.sin(q.a) * q.r - 2, width: 4, height: 4, borderRadius: 2, backgroundColor: b.c2 }} />
        ))}
      </Animated.View>
    </View>
  );
}

// każdy wybuch powstaje w swojej chwili i znika po zgaśnięciu – naraz na ekranie jest ich tylko kilka
function Sky({ W, H }: { W: number; H: number }) {
  const [live, setLive] = useState<number[]>([]);
  useEffect(() => {
    const ts = PLAN.map((p, i) => setTimeout(() => setLive((l) => [...l, i]), 150 + p[3]));
    return () => ts.forEach(clearTimeout);
  }, []);
  return <>{live.map((i) => {
    const [x, y, r] = PLAN[i];
    return <Firework key={i} H={H} onEnd={() => setLive((l) => l.filter((k) => k !== i))}
      b={{ x: x * W, y: y * H, r: r * Math.min(1.5, W / 390), c: HUES[i % HUES.length], c2: HUES[(i + 2) % HUES.length], seed: i * 200 + 7 }} />;
  })}</>;
}

export function NewYearShow({ year, onClose }: { year: number; onClose: () => void }) {
  const { width: W, height: H } = Dimensions.get('window');
  const bg = useRef(new Animated.Value(0)).current;
  const txt = useRef(new Animated.Value(0)).current;
  const closing = useRef(false);
  const [calm, setCalm] = useState<boolean | null>(null); // „Ogranicz ruch” w telefonie: sam napis, bez fajerwerków
  const close = () => {
    if (closing.current) return;
    closing.current = true;
    Animated.timing(bg, { toValue: 0, duration: 450, useNativeDriver: true }).start(onClose);
  };
  useEffect(() => {
    AccessibilityInfo.isReduceMotionEnabled().then(setCalm).catch(() => setCalm(false));
    Animated.timing(bg, { toValue: 1, duration: 350, useNativeDriver: true }).start();
    Animated.spring(txt, { toValue: 1, delay: 700, friction: 6, tension: 50, useNativeDriver: true }).start();
    const t = setTimeout(close, 7000);
    return () => clearTimeout(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Animated.View style={[StyleSheet.absoluteFill, st.wrap, { opacity: bg }]}>
      <Pressable style={st.fill} onPress={close} accessibilityRole="button" accessibilityLabel={`Happy New Year ${year}. Tap to continue`}>
        {calm === false && <Sky W={W} H={H} />}
        <Animated.View style={{ alignItems: 'center', opacity: txt, transform: [{ scale: txt.interpolate({ inputRange: [0, 1], outputRange: [0.7, 1] }) }] }}>
          <Text style={st.happy} maxFontSizeMultiplier={1.2}>Happy New Year</Text>
          <Text style={st.year} maxFontSizeMultiplier={1.1}>{year}</Text>
          <Text style={st.sub} maxFontSizeMultiplier={1.3}>Let's go out more this year.</Text>
        </Animated.View>
      </Pressable>
    </Animated.View>
  );
}

/** Pokazuje fajerwerki, jeśli to pierwsze otwarcie w nowym roku na tym telefonie. */
export function NewYearOnce() {
  const [year, setYear] = useState<number | null>(null);
  useEffect(() => {
    const y = newYearFor(new Date());
    if (y) AsyncStorage.getItem(KEY).then((v) => { if (v !== String(y)) setYear(y); }).catch(() => undefined);
  }, []);
  if (!year) return null;
  return <NewYearShow year={year} onClose={() => { AsyncStorage.setItem(KEY, String(year)).catch(() => undefined); setYear(null); }} />;
}

const st = StyleSheet.create({
  wrap: { backgroundColor: 'rgba(9,18,38,0.96)', zIndex: 100, elevation: 100 },
  fill: { flex: 1, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  rocket: { position: 'absolute', left: -1.5, top: 0, width: 3, height: 22, borderRadius: 2, backgroundColor: '#FFE9B8' },
  point: { position: 'absolute', left: 0, top: 0, width: 0, height: 0 },
  happy: { color: colors.text, fontSize: 36, fontFamily: fonts.head, textAlign: 'center' },
  year: { color: '#FFD27A', fontSize: 84, lineHeight: 96, fontFamily: fonts.head, textAlign: 'center' },
  sub: { color: colors.muted, fontSize: 16, marginTop: 4, textAlign: 'center' },
});
