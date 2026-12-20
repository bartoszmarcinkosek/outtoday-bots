// 20.12.2026 (Bartosz: „dodajemy” – udostępnianie na Instagram, Facebook i TikTok).
// Karta wydarzenia jako obrazek 1080×1920 → relacja na Instagramie / Facebooku albo arkusz systemowy (TikTok, WhatsApp…).
// Moduły natywne ładowane leniwie: starsze wersje apki (bez tych modułów) dostają tę samą aktualizację w tle
// i wtedy pokazujemy tylko zwykłe „Send link” – bez awarii.
import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { ActivityIndicator, Alert, Image, ImageSourcePropType, Modal, NativeModules, Platform, Pressable, Share, StyleSheet, Text, TurboModuleRegistry, View } from 'react-native';
import { shareContent, shareLink } from './actions';
import { Item } from './logic';
import { colors, fonts } from './theme';

// Aplikacja Meta „OutToday Bot” – Instagram i Facebook wymagają jej identyfikatora przy udostępnianiu do relacji.
export const META_APP_ID = '1664884821942618';

type Native = { share: any; shot: any };
let native: Native | null | undefined;

/** Moduły natywne, jeśli są w tej wersji apki; inaczej null. */
export function socialNative(): Native | null {
  if (native !== undefined) return native;
  try {
    const hasShare = !!TurboModuleRegistry.get('RNShare');
    const hasShot = !!(TurboModuleRegistry.get('RNViewShot') ?? NativeModules.RNViewShot);
    if (!hasShare || !hasShot) { native = null; return native; }
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    native = { share: require('react-native-share').default, shot: require('react-native-view-shot') };
  } catch {
    native = null;
  }
  return native;
}

export type ShareTarget = 'instagram' | 'facebook' | 'more' | 'link';

export const SHARE_W = 360;
export const SHARE_H = 560; // 20.12: karta jako „okienko” (naklejka) w relacji, nie na cały ekran

/** Karta do udostępnienia (rysowana poza ekranem, zrzut 1080×1920). */
export function ShareCard({ item, source, onReady, ref }: { item: Item; source?: ImageSourcePropType | null; onReady: () => void; ref?: React.Ref<any> }) {
  const c = item.look;
  const lines = [item.whenFull, item.where, item.free ? item.priceText ?? 'Free' : item.priceText].filter(Boolean) as string[];
  return (
    <View ref={ref} collapsable={false} style={s.card}>
      <View style={s.photoBox}>
        {source ? (
          <Image source={source} resizeMode="cover" style={s.photo} onLoadEnd={onReady} />
        ) : (
          <View style={[s.photo, { backgroundColor: c.card }]} onLayout={onReady} />
        )}
      </View>
      <View style={s.body}>
        <View style={[s.pill, { borderColor: c.accent }]}><Text style={[s.pillTxt, { color: c.accent }]}>{c.label}</Text></View>
        <Text style={s.title} numberOfLines={3}>{item.title}</Text>
        {lines.slice(0, 2).map((l, i) => (
          <Text key={i} style={s.line} numberOfLines={2}>{l}</Text>
        ))}
      </View>
      <View style={s.footer}>
        <Image source={require('../assets/splash-icon.png')} style={s.logo} />
        <View style={{ flex: 1 }}>
          <Text style={s.brand}>OutToday</Text>
          <Text style={s.small}>Free app · outtodayapp.github.io</Text>
        </View>
      </View>
    </View>
  );
}

/** Zrzut karty → plik PNG. */
export async function captureCard(ref: React.RefObject<any>): Promise<string> {
  const n = socialNative();
  if (!n || !ref.current) throw new Error('no-native');
  return n.shot.captureRef(ref, { format: 'png', width: 1080, height: 1680, result: 'tmpfile' });
}

/** Udostępnij kartę w wybranym miejscu. Zwraca false, gdy użytkownik zamknął okno lub brak apki. */
export async function shareTo(target: ShareTarget, item: Item, fileUri: string | null): Promise<void> {
  const n = socialNative();
  const link = shareLink(item);
  if (target === 'link' || !n || !fileUri) {
    await Share.share(shareContent(item, Platform.OS)).catch(() => undefined);
    return;
  }
  const url = fileUri.startsWith('file://') ? fileUri : `file://${fileUri}`;
  try {
    if (target === 'instagram' || target === 'facebook') {
      await n.share.shareSingle({
        social: target === 'instagram' ? n.share.Social.INSTAGRAM_STORIES : n.share.Social.FACEBOOK_STORIES,
        appId: META_APP_ID,
        // karta jako mniejsze okienko na granatowym tle (Bartosz 20.12: „mniejsze, jako okienko”)
        stickerImage: url,
        backgroundTopColor: '#112141',
        backgroundBottomColor: '#0B1730',
        attributionURL: link,
        linkUrl: link,
        linkText: 'OutToday',
        failOnCancel: false,
      });
    } else {
      await n.share.open({
        url, type: 'image/png', failOnCancel: false,
        message: [item.title, item.whenFull, item.where, `More on OutToday: ${link}`].filter(Boolean).join('\n'),
      });
    }
  } catch (e: any) {
    const msg = String(e?.message ?? e ?? '');
    if (/cancel/i.test(msg)) return;
    const app = target === 'instagram' ? 'Instagram' : target === 'facebook' ? 'Facebook' : null;
    if (app) Alert.alert(`${app} not found`, `Install ${app} to share to your story, or use “More” to share the picture another way.`);
  }
}

/** Okienko „Share” – opcje w kolorach marek (Bartosz 20.12: „po wciśnięciu Share okienko z opcjami w kolorach”). */
export function ShareChoices(props: { visible: boolean; onPick: (t: ShareTarget) => void; onClose: () => void; busy: ShareTarget | null; canImage: boolean }) {
  const opts: [ShareTarget, any, string, string][] = props.canImage
    ? [['instagram', 'logo-instagram', 'Instagram story', '#D62976'], ['facebook', 'logo-facebook', 'Facebook story', '#1877F2'],
       ['more', 'logo-tiktok', 'TikTok & more', '#000000'], ['link', 'link-outline', 'Send link', colors.chip]]
    : [['link', 'link-outline', 'Send link', colors.chip]];
  return (
    <Modal visible={props.visible} transparent animationType="fade" onRequestClose={props.onClose}>
      <Pressable style={s.backdrop} onPress={props.busy ? undefined : props.onClose}>
        <Pressable style={s.box} onPress={() => undefined}>
          <Text style={s.boxTitle}>Share</Text>
          {opts.map(([t, icon, label, bg]) => (
            <Pressable key={t} onPress={() => props.onPick(t)} disabled={!!props.busy}
              style={({ pressed }) => [s.choice, { backgroundColor: bg }, t === 'more' && s.tiktok, pressed && { opacity: 0.7 }]}>
              <Ionicons name={icon} size={24} color="#FFFFFF" />
              <Text style={s.choiceTxt}>{label}</Text>
              {props.busy === t && <ActivityIndicator color="#FFFFFF" style={{ marginLeft: 'auto' }} />}
            </Pressable>
          ))}
          <Pressable onPress={props.onClose} disabled={!!props.busy} style={s.cancel}>
            <Text style={s.cancelTxt}>Cancel</Text>
          </Pressable>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const s = StyleSheet.create({
  card: { width: SHARE_W, height: SHARE_H, backgroundColor: colors.bg, overflow: 'hidden', borderRadius: 24 },
  photoBox: { width: SHARE_W, height: 250, backgroundColor: colors.surface },
  photo: { width: '100%', height: '100%' },
  body: { paddingHorizontal: 22, paddingTop: 16, flex: 1 },
  pill: { alignSelf: 'flex-start', borderWidth: 1, borderRadius: 12, paddingHorizontal: 9, paddingVertical: 3, marginBottom: 12 },
  pillTxt: { fontSize: 11, fontWeight: '700', letterSpacing: 0.4 },
  title: { color: colors.text, fontFamily: fonts.head, fontSize: 24, lineHeight: 29, marginBottom: 10 },
  line: { color: colors.muted, fontSize: 15, lineHeight: 21, marginBottom: 4 },
  footer: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 24, paddingBottom: 28, paddingTop: 12, borderTopWidth: 1, borderTopColor: colors.border, marginHorizontal: 0 },
  logo: { width: 44, height: 44, marginRight: 12 },
  brand: { color: colors.text, fontFamily: fonts.head, fontSize: 20 },
  small: { color: colors.muted, fontSize: 12, marginTop: 2 },
  choice: { flexDirection: 'row', alignItems: 'center', borderRadius: 14, paddingVertical: 15, paddingHorizontal: 16, marginBottom: 10 },
  choiceTxt: { color: '#FFFFFF', fontSize: 17, fontWeight: '600', marginLeft: 14, flexShrink: 1 },
  tiktok: { borderWidth: 1.5, borderColor: '#25F4EE' },
  backdrop: { flex: 1, backgroundColor: 'rgba(0,0,0,0.55)', justifyContent: 'flex-end' },
  box: { backgroundColor: colors.surface, borderTopLeftRadius: 22, borderTopRightRadius: 22, padding: 20, paddingBottom: 34 },
  boxTitle: { color: colors.text, fontFamily: fonts.head, fontSize: 22, marginBottom: 14 },
  cancel: { alignItems: 'center', paddingVertical: 12, marginTop: 2 },
  cancelTxt: { color: colors.muted, fontSize: 16 },
});
