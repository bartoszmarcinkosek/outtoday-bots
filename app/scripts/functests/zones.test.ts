// Dzielnice (9.12.2026, Bartosz: filtr dzielnic gubił karty). Każda karta musi mieć dzielnicę:
// z adresu, z pinezki albo „Other areas”. Pilnuje też błędów, które już raz były (słowo „toda” w „OutToday”).
import { buildItems } from '../../src/logic';
import { ZONES, isOtherZone, placeFor, placeOf, zoneFromPin } from '../../src/zones';
import { ZONE_ANCHORS } from '../../src/zone_anchors.gen';
import { at, data, deal, done, eq, ev, ok, place } from './_h';

// 1) słowa w adresie
eq('ToDA w Madinat', placeOf('Dubai', 'Theatre of Digital Art (ToDA)', 'Souk Madinat Jumeirah').zone, 'dxb_jumeirah');
eq('hotel przy JBR to Marina, nie Jumeirah', placeOf('Dubai', 'Sheraton Jumeirah Beach Resort').zone, 'dxb_marina');
eq('JLT to Marina', placeOf('Dubai', 'PizzaExpress Live Jumeirah Lakes Towers').zone, 'dxb_marina');
eq('Jumeirah Golf Estates to nie Jumeirah', placeOf('Dubai', 'Jumeirah Golf Estates - Ballroom').zone, 'dxb_hills');
eq('Jumeirah Emirates Towers stoi przy DIFC', placeOf('Dubai', 'Winter District, Jumeirah Emirates Towers').zone, 'dxb_downtown');
eq('Anantara The Palm', placeOf('Dubai', 'The Beach House, Anantara The Palm Dubai Resort').zone, 'dxb_palm');
eq('„by the Beach” to nie The Beach przy JBR', placeOf('Dubai', 'Logs & Embers Smokehouse by the Beach').zone, null);
eq('The Beach JBR', placeOf('Dubai', 'The Beach JBR').zone, 'dxb_marina');
eq('Palm Jumeirah', placeOf('Dubai', 'Kyma Beach', 'Palm Jumeirah').zone, 'dxb_palm');
eq('zwykłe Jumeirah', placeOf('Dubai', 'Kite Beach', 'Jumeirah 3').zone, 'dxb_jumeirah');
eq('Sheikh Zayed Road to nie dzielnica', placeOf('Dubai', 'Some Tower', 'Sheikh Zayed Road').zone, null);
eq('Al Dhaid w Regionie Centralnym', placeOf('Sharjah', 'Al Dhaid Fort', 'Al Dhaid').zone, 'shj_mleiha');
eq('Al Gurm to nie Corniche', placeOf('Abu Dhabi', 'Al Gurm Corniche Park', 'Al Gurm').zone, 'bateen');
eq('Baniyas to nie Yas', placeOf('Abu Dhabi', 'Baniyas Stadium').zone, 'mainland');
eq('Yas w nawiasie', placeOf('Abu Dhabi', 'Etihad Park (Yas Island)').zone, 'yas');
eq('Yas na początku', placeOf('Abu Dhabi', 'Yas Mall').zone, 'yas');
eq('Sir Bani Yas to nie Yas', placeOf('Abu Dhabi', 'Desert Islands Resort, Sir Bani Yas Island').zone, 'dhafra');

// 2) błąd z 9.12: „toda” łapało „OutToday” w nazwie źródła i cały Dubaj trafiał do Jumeirah
eq('OutToday w nazwie źródła nie daje Jumeirah', placeFor('Dubai', null, ['Some Venue', null], ['OutToday (organiser page)']).zone, 'dxb_other');
eq('źródło Alserkal nadal działa', placeFor('Dubai', null, ['WH 3', null], ['Alserkal Avenue']).zone, 'dxb_quoz');

// 3) pinezka, gdy adres nic nie mówi
eq('pinezka w Marinie', placeFor('Dubai', [25.0805, 55.1403], ['Unknown Bar', null]).zone, 'dxb_marina');
eq('pinezka w Downtown', placeFor('Dubai', [25.1972, 55.2744], ['Unknown Bar', null]).zone, 'dxb_downtown');
eq('pinezka na Palmie', placeFor('Dubai', [25.1124, 55.139], ['Unknown Bar', null]).zone, 'dxb_palm');
eq('pinezka na Yas', placeFor('Abu Dhabi', [24.4672, 54.6031], ['Unknown Bar', null]).zone, 'yas');
eq('pinezka w Hatcie', placeFor('Dubai', [24.8, 56.12], ['Unknown Camp', null]).zone, 'dxb_hatta');
eq('pinezka w Khor Fakkan', placeFor('Sharjah', [25.34, 56.35], ['Unknown Beach', null]).zone, 'shj_east');
eq('pinezka w Mleiha', placeFor('Sharjah', [25.13, 55.88], ['Unknown Camp', null]).zone, 'shj_mleiha');
eq('pinezka na pustyni: Other areas', placeFor('Dubai', [24.83, 55.37], ['Unknown Camp', null]).zone, 'dxb_other');
eq('adres wygrywa z pinezką', placeFor('Dubai', [25.0805, 55.1403], ['Dubai Opera', 'Downtown Dubai']).zone, 'dxb_downtown');
eq('zoneFromPin poza miastem', zoneFromPin('Dubai', [24.83, 55.37]), null);

// 4) bez adresu i bez pinezki: „Other areas”, nigdy pusto
eq('Dubaj bez niczego', placeFor('Dubai', null, ['Various locations', null]).zone, 'dxb_other');
eq('Abu Zabi bez niczego', placeFor('Abu Dhabi', null, ['Various locations', null]).zone, 'auh_other');
eq('Szardża bez niczego', placeFor('Sharjah', null, [null, null]).zone, 'shj_other');
eq('emirat z jednym rejonem', placeFor('Ajman', null, ['Anything', null]).zone, 'ajm');
ok('isOtherZone', isOtherZone('dxb_other') && !isOtherZone('dxb_marina') && !isOtherZone(null));

// 5) Abu Zabi / Al Ain rozstrzyga pinezka
const palace = placeFor('Abu Dhabi', [24.4897, 54.3601], ['Easy Tiger Bar, Al Ain Palace Hotel', null]);
ok('Al Ain Palace Hotel stoi w Abu Zabi', palace.city === 'Abu Dhabi' && palace.zone !== 'alain', palace);
eq('karta Abu Zabi z pinezką w Al Ain', placeFor('Abu Dhabi', [24.2075, 55.7447], ['Some Park', null]), { city: 'Al Ain', zone: 'alain' });
eq('Al Ain z adresu bez pinezki', placeFor('Abu Dhabi', null, ['Al Ain Zoo', 'Al Ain']), { city: 'Al Ain', zone: 'alain' });
eq('pinezka w Dubaju nie robi z karty Al Ain', placeFor('Abu Dhabi', [25.2, 55.3], ['Some Park', null]).city, 'Abu Dhabi');

// 6) w apce: każda karta ma dzielnicę i da się ją znaleźć filtrem dzielnic
const items = buildItems(data(
  [ev({ id: 'a', venue: 'Unknown Hall', city: 'Dubai', start_date: '2026-12-20' }), ev({ id: 'b', venue: 'Unknown Hall', city: 'Dubai', start_date: '2026-12-20', lat: 25.0805, lng: 55.1403 } as any),
    ev({ id: 'c', venue: null, city: 'Sharjah', start_date: '2026-12-20' }), ev({ id: 'd', venue: 'Louvre Abu Dhabi', start_date: '2026-12-20' })],
  [place({ id: 'p', name: 'Unknown Garden', city: 'Abu Dhabi' }), place({ id: 'q', name: 'Fujairah Fort', city: 'Fujairah' })],
  [deal({ id: 'x', venue: 'Unknown Pub', city: 'Dubai' }), deal({ id: 'y', venue: 'Unknown Pub', city: 'Dubai', lat: 25.1972, lng: 55.2744 } as any)],
), null, at(2026, 12, 9, 10));
eq('liczba kart', items.length, 8);
ok('żadna karta bez dzielnicy', items.every((i) => !!i.zone), items.filter((i) => !i.zone).map((i) => i.key));
const zoneOf = (k: string) => items.find((i) => i.key === k)?.zone;
eq('wydarzenie bez adresu i pinezki', zoneOf('event:a'), 'dxb_other');
eq('wydarzenie z pinezką', zoneOf('event:b'), 'dxb_marina');
eq('oferta z pinezką', zoneOf('deal:y'), 'dxb_downtown');
eq('miejsce bez niczego', zoneOf('place:p'), 'auh_other');
// ten sam warunek co filtr dzielnic w App.tsx
const inZones = (zones: string[]) => items.filter((i) => i.city === 'Dubai' && (zones.length === 0 || (!!i.zone && zones.includes(i.zone))));
const all = inZones([]).length;
const perZone = [...new Set(inZones([]).map((i) => i.zone!))].reduce((n, z) => n + inZones([z]).length, 0);
eq('suma po dzielnicach = wszystkie karty miasta', perZone, all);

// 7) spójność tabel
const keys = new Set(ZONES.map((z) => z.key));
ok('punkty tylko dla istniejących dzielnic', ZONE_ANCHORS.every((a) => keys.has(a[0])), ZONE_ANCHORS.filter((a) => !keys.has(a[0])).map((a) => a[0]));
ok('punkty leżą w ZEA', ZONE_ANCHORS.every((a) => a[1] > 22.5 && a[1] < 26.3 && a[2] > 51.3 && a[2] < 56.6 && a[3] > 0 && a[3] <= 10));
ok('punktów jest dość', ZONE_ANCHORS.length >= 100, ZONE_ANCHORS.length);
ok('unikalne klucze dzielnic', keys.size === ZONES.length);
done('zones');
