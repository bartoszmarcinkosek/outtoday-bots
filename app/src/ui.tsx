import { Ionicons } from '@expo/vector-icons';
import React, { useEffect, useRef, useState } from 'react';
import { Image, Modal, PanResponder, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { IconName, Item, badgesFor } from './logic';
import { colors, fonts } from './theme';
import { photoSource } from './photos';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

// 4.12 (Bartosz): cena w filtrach jako suwak. value = null oznacza „Any price” (suwak na końcu).
export function PriceSlider(props: { value: number | null; onChange: (v: number | null) => void; max?: number; step?: number }) {
  const MAX = props.max ?? 500, STEP = props.step ?? 25;
  const [w, setW] = useState(1);
  const [v, setV] = useState<number>(props.value ?? MAX);
  const start = useRef(0);
  const wRef = useRef(1); wRef.current = w;
  useEffect(() => { setV(props.value ?? MAX); }, [props.value]);
  const toVal = (x: number) => Math.max(STEP, Math.min(MAX, Math.round((x / wRef.current) * MAX / STEP) * STEP));
  const pr = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: () => true,
    onPanResponderTerminationRequest: () => false,
    onPanResponderGrant: (e) => { start.current = e.nativeEvent.locationX; setV(toVal(start.current)); },
    onPanResponderMove: (_e, g) => setV(toVal(start.current + g.dx)),
    onPanResponderRelease: (_e, g) => { const nv = toVal(start.current + g.dx); setV(nv); props.onChange(nv >= MAX ? null : nv); },
  })).current;
  const pct = (v / MAX) * 100;
  return (
    <View style={{ marginTop: 4, marginBottom: 12 }}>
      <Text style={{ color: colors.text, fontSize: 16, fontWeight: '700', marginBottom: 12 }}>{v >= MAX ? 'Any price' : `Up to AED ${v}`}</Text>
      <View onLayout={(e) => setW(e.nativeEvent.layout.width)} {...pr.panHandlers} style={{ height: 36, justifyContent: 'center' }}>
        <View pointerEvents="none" style={{ height: 6, borderRadius: 3, backgroundColor: colors.border }}>
          <View style={{ width: `${pct}%`, height: 6, borderRadius: 3, backgroundColor: colors.primary }} />
        </View>
        <View pointerEvents="none" style={{ position: 'absolute', left: Math.min(Math.max((pct / 100) * w - 14, 0), Math.max(w - 28, 0)), width: 28, height: 28, borderRadius: 14, backgroundColor: colors.primary, borderWidth: 3, borderColor: colors.bg }} />
      </View>
      <View pointerEvents="none" style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <Text style={{ color: colors.muted, fontSize: 12 }}>AED {STEP}</Text>
        <Text style={{ color: colors.muted, fontSize: 12 }}>Any</Text>
      </View>
    </View>
  );
}

export function Chip(props: { label: string; active: boolean; onPress: () => void; color?: string; icon?: IconName; small?: boolean }) {
  const tint = props.color ?? colors.primary;
  const sm = props.small;
  return (
    <Pressable
      onPress={props.onPress}
      accessibilityRole="button"
      accessibilityState={{ selected: props.active }}
      style={[styles.chip, sm && { paddingHorizontal: 11, paddingVertical: 6, borderRadius: 16 }, props.active && { backgroundColor: tint, borderColor: tint }]}
    >
      {props.icon && (
        // 4.12 (Bartosz, wzór Platinumlist): ikonka pełna, kolorowa i większa
        <Ionicons name={String(props.icon).replace(/-outline$/, '') as IconName} size={sm ? 15 : 21} color={props.active ? colors.bg : tint} style={{ marginRight: sm ? 5 : 7 }} />
      )}
      <Text style={[styles.chipText, sm && { fontSize: 13 }, props.active && { color: colors.bg, fontWeight: '700' }]}>{props.label}</Text>
    </Pressable>
  );
}

export function Pill(props: { text: string; color: string; solid?: boolean }) {
  return (
    <View style={[styles.pill, props.solid ? { backgroundColor: props.color } : { borderColor: props.color, borderWidth: 1 }]}>
      <Text style={[styles.pillText, { color: props.solid ? colors.bg : props.color }]}>{props.text}</Text>
    </View>
  );
}

export { badgesFor } from './logic';

export function ItemCard(props: { item: Item; photo?: number | null; fav: boolean; onFav: () => void; onPress: () => void; why?: string }) {
  const { item } = props;
  const c = item.look;
  const badges = badgesFor(item);
  // zdjęcie z internetu (Unsplash) bez sieci → ikonka zamiast pustego pola
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [props.photo]);
  const meta = [item.where, item.km != null && item.km <= 400 ? `~${Math.max(1, Math.round(item.km))} km` : null  /* 3.12: z Polski ~4173 km nic nie mówi */].filter(Boolean).join(' · ');
  return (
    <Pressable onPress={props.onPress} accessibilityRole="button" accessibilityHint="Opens details" style={[styles.card, { backgroundColor: c.card }]}>
      {props.photo && !failed ? (
        <View style={styles.photoBox}>
          <Image source={photoSource(props.photo, false)} onError={() => setFailed(true)} style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%' }} resizeMode="cover" />
        </View>
      ) : (
        <View style={[styles.iconBox, { backgroundColor: 'rgba(0,0,0,0.22)' }]}>
          <Ionicons name={item.icon} size={28} color={c.accent} />
        </View>
      )}
      <View style={{ flex: 1 }}>
        <View style={styles.pillRow}>
          {item.top != null && <Pill text={`TOP 10 · #${item.top}`} color="#FFD166" solid />}
          <Pill text={c.label} color={c.accent} />
          {item.free && <Pill text="FREE" color={colors.free} solid />}
          {badges.map((b) => (
            <Pill key={b} text={b} color={c.title} solid />
          ))}
        </View>
        <Text style={[styles.cardTitle, { color: c.title }]} numberOfLines={2}>
          {item.title}
        </Text>
        {!!item.when && (
          <Text style={[styles.cardSub, { color: c.sub }]} numberOfLines={2}>
            {item.when}
          </Text>
        )}
        {!!meta && (
          <Text style={[styles.cardSub, { color: c.sub }]} numberOfLines={1}>
            {meta}
          </Text>
        )}
        {!!item.priceText && !item.free && (
          <Text style={[styles.cardPrice, { color: c.title }]} numberOfLines={1}>
            {item.priceText}
          </Text>
        )}
        {!!props.why && (
          <Text style={[styles.cardSub, { color: c.accent, fontStyle: 'italic', marginTop: 3 }]} numberOfLines={1}>
            {props.why}
          </Text>
        )}
      </View>
      <Pressable onPress={props.onFav} hitSlop={12} style={styles.heart} accessibilityRole="button" accessibilityLabel={props.fav ? 'Remove from favourites' : 'Save to favourites'} accessibilityState={{ selected: !!props.fav }}>
        <Ionicons name={props.fav ? 'heart' : 'heart-outline'} size={26} color={props.fav ? '#FF8FA3' : c.sub} />
      </Pressable>
    </Pressable>
  );
}

// 2.12 (Bartosz, wzór: Platinumlist): ekran główny – duże karty (zdjęcie u góry, tekst pod spodem),
// kolumny po 3 wiersze z miniaturą i kafelki kategorii. Wszystko przewijane w bok.
export const BIG_W = 280;
export const ROW_W = 330;
export const TILE_W = 128;
function useImgFail(photo?: number | null) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [photo]);
  return [failed, () => setFailed(true)] as const;
}
function Photo(props: { item: Item; photo?: number | null; style: any; icon: number }) {
  const [failed, fail] = useImgFail(props.photo);
  const c = props.item.look;
  return (
    <View style={[props.style, { backgroundColor: c.card, overflow: 'hidden' }]}>
      {props.photo && !failed
        ? <Image source={photoSource(props.photo, true)} onError={fail} style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%' }} resizeMode="cover" />
        : <View style={[StyleSheet.absoluteFill, { alignItems: 'center', justifyContent: 'center' }]}><Ionicons name={props.item.icon} size={props.icon} color={c.accent} /></View>}
    </View>
  );
}
function accentLine(item: Item, why?: string): { text: string; color: string } | null {
  if (why) return { text: why, color: item.look.accent };
  if (item.free) return { text: 'Free', color: colors.free };
  const b = badgesFor(item)[0];
  return b ? { text: b, color: '#C6F37A' } : null;
}
export function BigCard(props: { item: Item; photo?: number | null; fav: boolean; onFav: () => void; onPress: () => void; why?: string }) {
  const { item } = props;
  const tag = item.top != null ? `TOP 10 · #${item.top}` : item.look.label;
  const acc = accentLine(item, props.why);
  return (
    // 5.12 Bartosz: karta w kolorze kategorii, biały tekst, równa wysokość, zaokrąglona (jak na stronie)
    <Pressable onPress={props.onPress} style={[styles.big, { backgroundColor: item.look.card }]} accessibilityLabel={item.title}>
      <View>
        <Photo item={item} photo={props.photo} style={styles.bigImg} icon={64} />
        <View style={[styles.bigTag, { backgroundColor: item.top != null ? '#FFD166' : item.look.accent }]}>
          <Text style={styles.bigTagText} numberOfLines={1}>{tag}</Text>
        </View>
        <Pressable onPress={props.onFav} hitSlop={12} style={styles.bigHeart} accessibilityLabel={props.fav ? 'Remove from favourites' : 'Add to favourites'}>
          <Ionicons name={props.fav ? 'heart' : 'heart-outline'} size={24} color={props.fav ? '#FF8FA3' : '#FFFFFF'} />
        </Pressable>
      </View>
      <Text style={styles.bigTitle} numberOfLines={2}>{item.title}</Text>
      {!!item.priceText && !item.free && <Text style={styles.bigPrice} numberOfLines={1}>{item.priceText}</Text>}
      {!!item.when && <Text style={styles.bigSub} numberOfLines={1}>{item.when}</Text>}
      {!!acc && <Text style={styles.bigAcc} numberOfLines={1}>{acc.text}</Text>}
    </Pressable>
  );
}
export function RowCard(props: { item: Item; photo?: number | null; fav: boolean; onFav: () => void; onPress: () => void; why?: string }) {
  const { item } = props;
  const acc = accentLine(item, props.why);
  return (
    <Pressable onPress={props.onPress} style={[styles.row, { backgroundColor: item.look.card }]} accessibilityLabel={item.title}>
      <Photo item={item} photo={props.photo} style={styles.rowImg} icon={34} />
      <View style={{ flex: 1, paddingRight: 30 }}>
        <Text style={styles.rowTitle} numberOfLines={2}>{item.title}</Text>
        {!!item.priceText && !item.free && <Text style={styles.rowPrice} numberOfLines={1}>{item.priceText}</Text>}
        {!!item.when && <Text style={styles.rowSub} numberOfLines={1}>{item.when}</Text>}
        {!!acc && <Text style={styles.rowAcc} numberOfLines={1}>{acc.text}</Text>}
      </View>
      <Pressable onPress={props.onFav} hitSlop={12} style={{ position: 'absolute', top: 8, right: 8 }} accessibilityLabel={props.fav ? 'Remove from favourites' : 'Add to favourites'}>
        <Ionicons name={props.fav ? 'heart' : 'heart-outline'} size={22} color={props.fav ? '#FF8FA3' : '#FFFFFF'} />
      </Pressable>
    </Pressable>
  );
}
export function CatTile(props: { label: string; photo?: number | null; accent: string; card?: string; icon: any; count?: number; onPress: () => void }) {
  const [failed, fail] = useImgFail(props.photo);
  return (
    <Pressable onPress={props.onPress} style={[styles.tile, props.card ? { backgroundColor: props.card } : null]} accessibilityLabel={props.label}>
      <View style={styles.tileImg}>
        {props.photo && !failed
          ? <Image source={photoSource(props.photo, true)} onError={fail} style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%' }} resizeMode="cover" />
          : <View style={[StyleSheet.absoluteFill, { alignItems: 'center', justifyContent: 'center' }]}><Ionicons name={props.icon} size={34} color={props.accent} /></View>}
      </View>
      <Text style={styles.tileLabel} numberOfLines={2}>{props.label}</Text>
    </Pressable>
  );
}

// Wysuwany od dołu panel na filtry, wybór miasta, kalendarz i szczegóły.
const SHEET_PAD = 26;
export function Sheet(props: { visible: boolean; onClose: () => void; title?: string; children: React.ReactNode; footer?: React.ReactNode }) {
  // 5.12 (Android): dolny pasek systemu zasłaniał przycisk „Done” – odsuwamy treść o wysokość paska
  const bottom = useSafeAreaInsets().bottom;
  return (
    <Modal visible={props.visible} transparent animationType="slide" onRequestClose={props.onClose} navigationBarTranslucent statusBarTranslucent>
      <View style={styles.backdrop}>
        <Pressable style={{ flex: 1 }} onPress={props.onClose} accessible={false} importantForAccessibility="no" />
        <View style={[styles.sheet, { paddingBottom: Math.max(SHEET_PAD, bottom + 12) }]}>
          <View style={styles.sheetHead}>
            <Text style={styles.sheetTitle}>{props.title ?? ''}</Text>
            <Pressable onPress={props.onClose} hitSlop={12} accessibilityRole="button" accessibilityLabel="Close">
              <Ionicons name="close" size={24} color={colors.muted} />
            </Pressable>
          </View>
          <ScrollView contentContainerStyle={{ paddingBottom: 16 }} keyboardShouldPersistTaps="handled">
            {props.children}
          </ScrollView>
          {props.footer}
        </View>
      </View>
    </Modal>
  );
}

export function Empty(props: { text: string }) {
  return <Text style={styles.empty}>{props.text}</Text>;
}

const styles = StyleSheet.create({
  chip: {
    flexDirection: 'row', alignItems: 'center', paddingHorizontal: 15, paddingVertical: 10, borderRadius: 22,
    backgroundColor: colors.chip, borderWidth: 1, borderColor: colors.border, marginRight: 8, marginBottom: 8,
  },
  chipText: { color: colors.text, fontSize: 15, fontWeight: '600' },
  pill: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 9, marginRight: 6, marginBottom: 4 },
  pillText: { fontSize: 11, fontWeight: '700' },
  pillRow: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 4, paddingRight: 26 },
  card: { flexDirection: 'row', borderRadius: 16, padding: 14, marginBottom: 12 },
  iconBox: { width: 42, minHeight: 42, alignSelf: 'stretch', borderRadius: 12, alignItems: 'center', justifyContent: 'center', marginRight: 12 },
  // zdjęcie kategorii: 63x94 (2:3); ujemny lewy margines + mniejszy prawy, żeby tekst został na tym samym miejscu (14-6+63+8 = 79)
  photoBox: { width: 63, height: 94, alignSelf: 'center', borderRadius: 12, marginLeft: -6, marginRight: 8, overflow: 'hidden', backgroundColor: 'rgba(0,0,0,0.22)' },
  cardTitle: { fontSize: 18, fontFamily: fonts.head, marginBottom: 3 },
  cardSub: { fontSize: 13, marginTop: 1 },
  cardPrice: { fontSize: 13, fontWeight: '600', marginTop: 5 },
  heart: { position: 'absolute', top: 12, right: 12 },
  // 2.12 (Bartosz): zdjęcie w proporcji 4:5 (prawie całe, środek kadru) zamiast kwadratu, który obcinał górę i dół
  big: { width: BIG_W, height: Math.round(BIG_W * 0.66) + 128, marginRight: 14, borderRadius: 18, overflow: 'hidden' },
  bigImg: { width: BIG_W, height: Math.round(BIG_W * 0.66), borderTopLeftRadius: 18, borderTopRightRadius: 18 },
  bigTag: { position: 'absolute', top: 10, left: 10, paddingHorizontal: 9, paddingVertical: 4, borderRadius: 8, maxWidth: BIG_W - 70 },
  bigTagText: { color: '#0B1020', fontSize: 12, fontWeight: '800' },
  bigHeart: { position: 'absolute', top: 10, right: 10, width: 40, height: 40, borderRadius: 20, backgroundColor: 'rgba(8,12,28,0.45)', alignItems: 'center', justifyContent: 'center' },
  bigTitle: { color: '#FFFFFF', fontSize: 19, fontFamily: fonts.head, marginTop: 10, marginHorizontal: 12 },
  bigPrice: { color: 'rgba(255,255,255,0.85)', fontSize: 14, marginTop: 3, marginHorizontal: 12 },
  bigSub: { color: 'rgba(255,255,255,0.78)', fontSize: 14, marginTop: 2, marginHorizontal: 12 },
  bigAcc: { color: '#FFFFFF', fontSize: 14, fontWeight: '700', marginTop: 3, marginHorizontal: 12 },
  row: { width: ROW_W, height: 112, flexDirection: 'row', alignItems: 'center', marginBottom: 12, padding: 8, borderRadius: 16 },
  rowImg: { width: 96, height: 96, borderRadius: 12, marginRight: 12 },
  rowTitle: { color: '#FFFFFF', fontSize: 17, fontFamily: fonts.head },
  rowPrice: { color: 'rgba(255,255,255,0.85)', fontSize: 14, marginTop: 2 },
  rowSub: { color: 'rgba(255,255,255,0.78)', fontSize: 13, marginTop: 2 },
  rowAcc: { color: '#FFFFFF', fontSize: 13, fontWeight: '700', marginTop: 2 },
  tile: { width: TILE_W, marginRight: 12, backgroundColor: colors.chip, borderRadius: 16, padding: 8, alignItems: 'center' },
  tileImg: { width: TILE_W - 16, height: TILE_W - 16, borderRadius: 12, overflow: 'hidden', backgroundColor: 'rgba(0,0,0,0.22)' },
  tileLabel: { color: '#FFFFFF', fontSize: 14, fontWeight: '700', textAlign: 'center', marginTop: 8 },
  tileCount: { color: colors.muted, fontSize: 12, marginTop: 2 },
  backdrop: { flex: 1, backgroundColor: 'rgba(0,0,0,0.55)' },
  sheet: {
    backgroundColor: colors.surface, borderTopLeftRadius: 22, borderTopRightRadius: 22,
    paddingHorizontal: 18, paddingTop: 14, paddingBottom: 26, maxHeight: '88%',
  },
  sheetHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  sheetTitle: { color: colors.text, fontSize: 20, fontFamily: fonts.head, flex: 1, paddingRight: 12 },
  empty: { color: colors.muted, textAlign: 'center', marginTop: 36, fontSize: 15, paddingHorizontal: 24 },
});
