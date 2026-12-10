// Wyszukiwarka (słowa ang./pol., literówki, nazwy miejsc), Ulubione, zmiana miasta, filtry Kids/Free/Ladies/Indoor,
// etykiety „On now / On today / Open till” koło północy i w piątki, sortowanie po odległości z lokalizacją i bez.
import { badgesFor, buildItems, dealOnNow, placeOpen, searchItems, shortcutsFor, sortItems } from '../../src/logic';
import { placeOf } from '../../src/zones';
import { at, data, deal, done, eq, ev, ok, place } from './_h';

const now = at(2026, 11, 30, 10);
const events = [
  ev({ id: 'jazz', title: 'Jazz Festival 2026', category: 'festivals', start_date: '2026-12-04', venue: 'Etihad Park, Yas Island', is_free: false, price_text: 'AED 200' }),
  ev({ id: 'kids', title: 'Kids Science Workshop', category: 'classes', start_date: '2026-12-02', venue: 'Louvre Abu Dhabi', kid_friendly: true, price_text: 'Free entry', is_free: false }),
  ev({ id: 'ladies', title: 'Heels & Chair (Ladies Only)', category: 'classes', start_date: '2026-12-02', venue: 'Studio 5, Al Reem Island' }),
  ev({ id: 'pl', title: 'Polski wieczór – pierogi w Łódź Café', category: 'food', start_date: '2026-12-03', venue: 'Łódź Café' }),
  ev({ id: 'dxb', title: 'Dubai Jazz Night', category: 'music', start_date: '2026-12-03', city: 'Dubai', venue: 'Dubai Opera' }),
  ev({ id: 'freeladies', title: 'Club Night', category: 'nightlife', start_date: '2026-12-03', price_text: 'Free for ladies, AED 100 men' }),
];
const places = [
  place({ id: 'beach', name: 'Corniche Beach', category: 'beaches', lat: 24.47, lng: 54.34, hours: { 5: [['08:00', '24:00']] } }),
  place({ id: 'museum', name: 'Natural History Museum Abu Dhabi', category: 'museums', is_indoor: true, lat: 24.53, lng: 54.43, hours: { 4: [['18:00', '02:00']] } }),
  place({ id: 'mall', name: 'Yas Mall', category: 'markets', area: 'Yas Island', hours: { 0: [['00:00', '24:00']], 1: [['00:00', '24:00']] } }),
];
const deals = [
  deal({ id: 'thu', title: 'Ladies Night', deal_type: 'ladies_night', venue: 'Cargo (Pier 7, Yas Bay)', days_of_week: [4], start_time: '22:00:00', end_time: '02:00:00' }),
  deal({ id: 'fribrunch', title: 'Friday Brunch', deal_type: 'brunch', venue: 'Rite of Siam', days_of_week: [5], start_time: '12:30:00', end_time: '16:00:00' }),
  deal({ id: 'late', title: 'Happy Hour', venue: 'Easy Tiger', days_of_week: [1], start_time: '18:00:00', end_time: '00:00:00' }),
  deal({ id: 'noend', title: 'Day Pass', deal_type: 'day_pass', venue: 'Al Maya Island', days_of_week: [5], start_time: '09:00:00' }),
];
const items = buildItems(data(events, places, deals), null, now);
const T = (q: string) => searchItems(items, q).map((i) => i.key);

// wyszukiwarka
ok('English word', T('jazz').includes('event:jazz'));
ok('plural (festivals)', T('festivals').includes('event:jazz'));
ok('two words in any order', T('festival jazz').includes('event:jazz'));
ok('typo brunh -> Friday Brunch', T('brunh').includes('deal:fribrunch'), T('brunh'));
ok('typo musuem -> museum', T('musuem').includes('place:museum'), T('musuem'));
ok('venue name finds event', T('louvre').includes('event:kids'));
ok('venue name with typo (louvr)', T('louvr').includes('event:kids'));
ok('Polish word with letters (łódź)', T('łódź').includes('event:pl'));
ok('Polish word (pierogi)', T('pierogi').includes('event:pl'));
eq('Polish word with no match -> empty, no crash', T('plaża'), []);
eq('1 letter -> nothing', T('j'), []);
ok('upper case / spaces', T('  JAZZ ').includes('event:jazz'));
ok('search finds other city too (shown as Elsewhere)', T('jazz').includes('event:dxb'));
eq('shortcut brunch -> deals', shortcutsFor('brunch')[0]?.key, 'brunch');
eq('shortcut short word ignored', shortcutsFor('br'), []);

// filtry
const I = (k: string) => items.find((i) => i.key === k)!;
ok('Kids filter', I('event:kids').kid && !I('event:jazz').kid);
ok('Free: "Free entry" text', I('event:kids').free);
ok('Free: "Free for ladies, AED 100" is NOT free', !I('event:freeladies').free);
ok('Ladies: title "(Ladies Only)"', I('event:ladies').ladies);
ok('Ladies: ladies_night deal', I('deal:thu').ladies);
ok('Ladies: jazz not ladies', !I('event:jazz').ladies);
eq('Indoor: museum from DB', I('place:museum').indoor, true);
eq('Outdoor: beach by category', I('place:beach').indoor, false);
eq('Indoor: mall by category', I('place:mall').indoor, true);

// ulubione: klucz karty jest stały między odświeżeniami danych
const again = buildItems(data(events, places, deals), null, at(2026, 11, 30, 18));
const favs = ['event:jazz', 'deal:thu', 'place:beach'];
eq('Saved survives data refresh', again.filter((i) => favs.includes(i.key)).length, 3);
const savedEv = sortItems(again.filter((i) => ['event:jazz', 'event:kids', 'event:pl'].includes(i.key)), 'default', now).map((i) => i.key);
eq('Saved events in date order', savedEv, ['event:kids', 'event:pl', 'event:jazz']);

// zmiana miasta
eq('city of Louvre event', I('event:kids').city, 'Abu Dhabi');
eq('Dubai event in Dubai', I('event:dxb').city, 'Dubai');
const local = (city: string, zones: string[] = []) => items.filter((i) => i.city === city && (zones.length === 0 || (!!i.zone && zones.includes(i.zone))));
ok('switch to Dubai shows Dubai only', local('Dubai').every((i) => i.city === 'Dubai') && local('Dubai').some((i) => i.key === 'event:dxb'));
eq('zone Yas Island', placeOf('Abu Dhabi', 'Yas Mall', 'Yas Island').zone, 'yas');
ok('Yas zone filter keeps Yas Mall', local('Abu Dhabi', ['yas']).some((i) => i.key === 'place:mall'));

// etykiety koło północy i w piątki (30.11 pn, 3.12 czw, 4.12 pt)
eq('Happy hour 18–00 on Mon 23:30 -> On now', badgesFor(I('deal:late'), at(2026, 11, 30, 23, 30)), ['On now']);
eq('Happy hour on Mon 17:00 -> On today', badgesFor(I('deal:late'), at(2026, 11, 30, 17)), ['On today']);
eq('Thu ladies night 22–02 on Thu 23:00 -> On now', badgesFor(I('deal:thu'), at(2026, 12, 3, 23)), ['On now']);
eq('Thu ladies night still on at Fri 00:30', dealOnNow(deals[0], at(2026, 12, 4, 0, 30)), true);
eq('Thu ladies night not on at Fri 03:00', dealOnNow(deals[0], at(2026, 12, 4, 3)), false);
eq('Friday brunch on Fri 13:00 -> On now', badgesFor(I('deal:fribrunch'), at(2026, 12, 4, 13)), ['On now']);
eq('Friday brunch on Fri 17:00 -> no badge (ended)', badgesFor(I('deal:fribrunch'), at(2026, 12, 4, 17)), []);
eq('Friday brunch on Thu -> no badge', badgesFor(I('deal:fribrunch'), at(2026, 12, 3, 13)), []);
eq('Day pass without end on Fri 11:00 -> On now (till 18)', badgesFor(I('deal:noend'), at(2026, 12, 4, 11)), ['On now']);
eq('Beach Fri 23:50 -> Open till midnight', badgesFor(I('place:beach'), at(2026, 12, 4, 23, 50)), ['Open till midnight']);
eq('Beach Sat 00:10 -> closed', placeOpen(places[0], at(2026, 12, 5, 0, 10)), { open: false });
eq('Museum Thu 18–02 open at Fri 01:00', placeOpen(places[1], at(2026, 12, 4, 1)), { open: true, until: '02:00' });
eq('Museum closed Fri 02:00', placeOpen(places[1], at(2026, 12, 4, 2)), { open: false });
eq('Mall 24h on Mon', badgesFor(I('place:mall'), at(2026, 11, 30, 3)), ['Open 24h']);

// odległość
const me: [number, number] = [24.47, 54.34]; // przy Corniche
const withLoc = buildItems(data(events, places, deals), me, now).filter((i) => i.kind === 'place');
eq('Nearest with location: beach first', sortItems(withLoc, 'near', now)[0].key, 'place:beach');
ok('km shown with location', withLoc.every((i) => i.km != null));
const noLoc = buildItems(data(events, places, deals), null, now).filter((i) => i.kind === 'place');
ok('no location: no km and sort still works', noLoc.every((i) => i.km == null) && sortItems(noLoc, 'near', now).length === 3);
// 10.12.2026: remis bez alfabetu – pora dnia i codzienna rotacja (stała przez dzień)
{
  const { dailyRot, daypartFit } = require('../../src/logic');
  const keys = Array.from({ length: 30 }, (_, k) => `event:x${k}`);
  const d1 = keys.map((k) => dailyRot(k, '2026-12-10'));
  const d1b = keys.map((k) => dailyRot(k, '2026-12-10'));
  const d2 = keys.map((k) => dailyRot(k, '2026-12-11'));
  ok('rotation stable within a day', d1.every((v, k) => v === d1b[k]));
  ok('rotation changes next day', d1.some((v, k) => Math.sign(v - d1[(k + 1) % 30]) !== Math.sign(d2[k] - d2[(k + 1) % 30])));
  ok('rotation in [0,1)', d1.every((v) => v >= 0 && v < 1));
  eq('evening favours music', daypartFit('music', at(2026, 12, 10, 20)), 1);
  eq('morning favours sport', daypartFit('sport', at(2026, 12, 10, 8)), 1);
  eq('morning does not favour nightlife', daypartFit('nightlife', at(2026, 12, 10, 8)), 0);
}
done('search_filters');
