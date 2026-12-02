import { Ionicons } from '@expo/vector-icons';
import React, { useEffect, useState } from 'react';
import { Image, Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { IconName, Item, badgesFor } from './logic';
import { colors } from './theme';
import { photoSource } from './photos';

export function Chip(props: { label: string; active: boolean; onPress: () => void; color?: string; icon?: IconName }) {
  const tint = props.color ?? colors.primary;
  return (
    <Pressable
      onPress={props.onPress}
      style={[styles.chip, props.active && { backgroundColor: tint, borderColor: tint }]}
    >
      {props.icon && (
        <Ionicons name={props.icon} size={16} color={props.active ? colors.bg : colors.muted} style={{ marginRight: 5 }} />
      )}
      <Text style={[styles.chipText, props.active && { color: colors.bg, fontWeight: '700' }]}>{props.label}</Text>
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
  const meta = [item.where, item.km != null ? `~${Math.max(1, Math.round(item.km))} km` : null].filter(Boolean).join(' · ');
  return (
    <Pressable onPress={props.onPress} style={[styles.card, { backgroundColor: c.card }]}>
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
      <Pressable onPress={props.onFav} hitSlop={12} style={styles.heart}>
        <Ionicons name={props.fav ? 'heart' : 'heart-outline'} size={26} color={props.fav ? '#FF8FA3' : c.sub} />
      </Pressable>
    </Pressable>
  );
}

// 2.12 (Bartosz): ekran Today – karuzele z dużymi zdjęciami. Zdjęcie na całą kartę, napisy na przyciemnionym dole.
export const BIG_W = 236;
export function BigCard(props: { item: Item; photo?: number | null; fav: boolean; onFav: () => void; onPress: () => void; why?: string }) {
  const { item } = props;
  const c = item.look;
  const badges = badgesFor(item).slice(0, 1);
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [props.photo]);
  const meta = [item.when, item.where].filter(Boolean).join(' · ');
  return (
    <Pressable onPress={props.onPress} style={[styles.big, { backgroundColor: c.card }]} accessibilityLabel={item.title}>
      {props.photo && !failed ? (
        <Image source={photoSource(props.photo, false)} onError={() => setFailed(true)} style={StyleSheet.absoluteFill} resizeMode="cover" />
      ) : (
        <View style={[StyleSheet.absoluteFill, { alignItems: 'center', justifyContent: 'center' }]}>
          <Ionicons name={item.icon} size={56} color={c.accent} />
        </View>
      )}
      {/* miękkie przyciemnienie od dołu (bez dodatkowej biblioteki): kilka pasów o rosnącej nieprzezroczystości */}
      <View style={styles.bigShade} pointerEvents="none">
        <View style={{ flex: 1, backgroundColor: 'rgba(8,12,28,0.10)' }} />
        <View style={{ flex: 1, backgroundColor: 'rgba(8,12,28,0.35)' }} />
        <View style={{ flex: 3, backgroundColor: 'rgba(8,12,28,0.78)' }} />
      </View>
      <View style={styles.bigText}>
        <View style={[styles.pillRow, { paddingRight: 0 }]}>
          {item.top != null && <Pill text={`TOP 10 · #${item.top}`} color="#FFD166" solid />}
          <Pill text={c.label} color={c.accent} solid />
          {item.free && <Pill text="FREE" color={colors.free} solid />}
          {badges.map((b) => <Pill key={b} text={b} color="#FFFFFF" solid />)}
        </View>
        <Text style={styles.bigTitle} numberOfLines={2}>{item.title}</Text>
        {!!meta && <Text style={styles.bigSub} numberOfLines={2}>{meta}</Text>}
        {!!item.priceText && !item.free && <Text style={styles.bigPrice} numberOfLines={1}>{item.priceText}</Text>}
        {!!props.why && <Text style={[styles.bigSub, { color: c.accent, fontStyle: 'italic' }]} numberOfLines={1}>{props.why}</Text>}
      </View>
      <Pressable onPress={props.onFav} hitSlop={12} style={styles.bigHeart} accessibilityLabel={props.fav ? 'Remove from favourites' : 'Add to favourites'}>
        <Ionicons name={props.fav ? 'heart' : 'heart-outline'} size={22} color={props.fav ? '#FF8FA3' : '#FFFFFF'} />
      </Pressable>
    </Pressable>
  );
}

// Wysuwany od dołu panel na filtry, wybór miasta, kalendarz i szczegóły.
export function Sheet(props: { visible: boolean; onClose: () => void; title?: string; children: React.ReactNode; footer?: React.ReactNode }) {
  return (
    <Modal visible={props.visible} transparent animationType="slide" onRequestClose={props.onClose}>
      <View style={styles.backdrop}>
        <Pressable style={{ flex: 1 }} onPress={props.onClose} />
        <View style={styles.sheet}>
          <View style={styles.sheetHead}>
            <Text style={styles.sheetTitle}>{props.title ?? ''}</Text>
            <Pressable onPress={props.onClose} hitSlop={12}>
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
    flexDirection: 'row', alignItems: 'center', paddingHorizontal: 13, paddingVertical: 8, borderRadius: 18,
    backgroundColor: colors.chip, borderWidth: 1, borderColor: colors.border, marginRight: 8, marginBottom: 8,
  },
  chipText: { color: colors.text, fontSize: 14 },
  pill: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 9, marginRight: 6, marginBottom: 4 },
  pillText: { fontSize: 11, fontWeight: '700' },
  pillRow: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 4, paddingRight: 26 },
  card: { flexDirection: 'row', borderRadius: 16, padding: 14, marginBottom: 12 },
  iconBox: { width: 42, minHeight: 42, alignSelf: 'stretch', borderRadius: 12, alignItems: 'center', justifyContent: 'center', marginRight: 12 },
  // zdjęcie kategorii: 63x94 (2:3); ujemny lewy margines + mniejszy prawy, żeby tekst został na tym samym miejscu (14-6+63+8 = 79)
  photoBox: { width: 63, height: 94, alignSelf: 'center', borderRadius: 12, marginLeft: -6, marginRight: 8, overflow: 'hidden', backgroundColor: 'rgba(0,0,0,0.22)' },
  cardTitle: { fontSize: 17, fontWeight: '700', marginBottom: 3 },
  cardSub: { fontSize: 13, marginTop: 1 },
  cardPrice: { fontSize: 13, fontWeight: '600', marginTop: 5 },
  heart: { position: 'absolute', top: 12, right: 12 },
  big: { width: BIG_W, height: 330, borderRadius: 18, overflow: 'hidden', marginRight: 12 },
  bigShade: { position: 'absolute', left: 0, right: 0, bottom: 0, height: '62%' },
  bigText: { position: 'absolute', left: 12, right: 12, bottom: 12 },
  bigTitle: { color: '#FFFFFF', fontSize: 18, fontWeight: '800', marginTop: 2 },
  bigSub: { color: 'rgba(255,255,255,0.85)', fontSize: 13, marginTop: 3 },
  bigPrice: { color: '#FFFFFF', fontSize: 13, fontWeight: '700', marginTop: 4 },
  bigHeart: { position: 'absolute', top: 10, right: 10, width: 38, height: 38, borderRadius: 19, backgroundColor: 'rgba(8,12,28,0.55)', alignItems: 'center', justifyContent: 'center' },
  backdrop: { flex: 1, backgroundColor: 'rgba(0,0,0,0.55)' },
  sheet: {
    backgroundColor: colors.surface, borderTopLeftRadius: 22, borderTopRightRadius: 22,
    paddingHorizontal: 18, paddingTop: 14, paddingBottom: 26, maxHeight: '88%',
  },
  sheetHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 },
  sheetTitle: { color: colors.text, fontSize: 19, fontWeight: '700', flex: 1, paddingRight: 12 },
  empty: { color: colors.muted, textAlign: 'center', marginTop: 36, fontSize: 15, paddingHorizontal: 24 },
});
