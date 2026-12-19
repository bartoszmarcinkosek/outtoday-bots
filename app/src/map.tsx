import React, { useMemo, useState } from 'react';
import { FlatList, Platform, StyleSheet, Text, View } from 'react-native';
import MapView, { Marker } from 'react-native-maps';
import { Item } from './logic';
import { colors } from './theme';
import { CITY_CENTER, ZONES, ZONE_CENTER } from './zones';

// Android (Google Maps): ciemna mapa bez obcych punktów (restauracje, sklepy, przystanki) – tylko pinezki OutToday.
const ANDROID_STYLE = [
  { elementType: 'geometry', stylers: [{ color: '#1d2c4d' }] },
  { elementType: 'labels.text.fill', stylers: [{ color: '#8ec3b9' }] },
  { elementType: 'labels.text.stroke', stylers: [{ color: '#1a3646' }] },
  { featureType: 'poi', stylers: [{ visibility: 'off' }] },
  { featureType: 'transit', stylers: [{ visibility: 'off' }] },
  { featureType: 'road', elementType: 'labels.icon', stylers: [{ visibility: 'off' }] },
  { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#304a7d' }] },
  { featureType: 'road', elementType: 'labels.text.fill', stylers: [{ color: '#98a5be' }] },
  { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#0e1626' }] },
  { featureType: 'landscape.natural', elementType: 'geometry', stylers: [{ color: '#023e58' }] },
];

// Mapa: dokładna pinezka dla każdego miejsca ze współrzędnymi; reszta zbiorczo jako pinezka dzielnicy.
export function ZoneMap(props: { items: Item[]; city: string; card: (i: Item) => React.ReactNode }) {
  const [picked, setPicked] = useState<string | null>(null);
  const [pickedItem, setPickedItem] = useState<string | null>(null);
  const exact = useMemo(() => props.items.filter((i) => i.geo).slice(0, 400), [props.items]);

  const counts = useMemo(() => {
    const out: Record<string, number> = {};
    for (const i of props.items) if (i.zone && !i.geo) out[i.zone] = (out[i.zone] ?? 0) + 1;
    return out;
  }, [props.items]);

  const zones = ZONES.filter((z) => counts[z.key] && ZONE_CENTER[z.key]);
  const noZone = props.items.filter((i) => !i.geo).length;
  const [lat, lng, zoom] = CITY_CENTER[props.city] ?? CITY_CENTER['Abu Dhabi'];
  const region = { latitude: lat, longitude: lng, latitudeDelta: zoom, longitudeDelta: zoom };
  const list = pickedItem ? props.items.filter((i) => i.key === pickedItem)
    : picked ? props.items.filter((i) => i.zone === picked && !i.geo) : [];
  const pickedLabel = ZONES.find((z) => z.key === picked)?.label;

  return (
    <View style={{ flex: 1 }}>
      <MapView key={props.city} style={picked || pickedItem ? styles.map : styles.mapFull} initialRegion={region} showsUserLocation userInterfaceStyle="dark"
        showsPointsOfInterests={false} showsBuildings={false} toolbarEnabled={false} customMapStyle={ANDROID_STYLE}
        onPress={() => { setPicked(null); setPickedItem(null); }}>
        {exact.map((i) => {
          const press = (e: any) => { e.stopPropagation(); setPicked(null); setPickedItem(i.key); };
          const at = { latitude: i.geo![0], longitude: i.geo![1] };
          // Android: zwykła pinezka w kolorze apki (własny widok z tracksViewChanges=false bywa tam niewidoczny)
          return Platform.OS === 'android'
            ? <Marker key={i.key} coordinate={at} pinColor={pickedItem === i.key ? 'white' : colors.primary} onPress={press} />
            : (
              <Marker key={i.key} coordinate={at} tracksViewChanges={false} onPress={press}>
                <View style={[styles.dot, pickedItem === i.key && styles.dotOn]} />
              </Marker>
            );
        })}
        {/* Bez dokładnej lokalizacji – bez pinezki (decyzja 23.11: lepiej brak niż pinezka na środku miasta) */}
      </MapView>
      {picked || pickedItem ? (
        <FlatList
          data={list}
          keyExtractor={(i) => i.key}
          renderItem={({ item }) => <>{props.card(item)}</>}
          contentContainerStyle={styles.list}
          ListHeaderComponent={pickedItem ? undefined : <Text style={styles.head}>{pickedLabel} · {list.length}</Text>}
        />
      ) : (
        // 19.12 (Bartosz): bez wybranej pinezki mapa zajmuje cały ekran; podpowiedź małą linijką nad paskiem zakładek
        <View style={styles.hintBox}>
          <Text style={styles.hint}>{`Tap a pin to see what's there.${noZone ? ` ${noZone} without an exact location are only in the list.` : ''}`}</Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  dot: { width: 14, height: 14, borderRadius: 7, backgroundColor: colors.primary, borderWidth: 2, borderColor: colors.bg },
  dotOn: { width: 20, height: 20, borderRadius: 10, backgroundColor: colors.text },
  map: { height: '48%', width: '100%' },
  mapFull: { flex: 1, width: '100%' },
  hintBox: { paddingHorizontal: 16, paddingTop: 8, paddingBottom: Platform.OS === 'android' ? 112 : 96 },
  hint: { color: colors.muted, fontSize: 13, textAlign: 'center' },
  pin: {
    backgroundColor: colors.surface, borderColor: colors.outline, borderWidth: 2, borderRadius: 14,
    paddingHorizontal: 8, paddingVertical: 4, alignItems: 'center', maxWidth: 130,
  },
  pinOn: { backgroundColor: colors.primary },
  pinCount: { color: colors.text, fontSize: 15, fontWeight: '800' },
  pinLabel: { color: colors.muted, fontSize: 10 },
  list: { paddingHorizontal: 16, paddingTop: 10, paddingBottom: Platform.OS === 'android' ? 150 : 130 },
  head: { color: colors.text, fontSize: 18, fontWeight: '800', marginBottom: 10 },
});
