// „For you” (src/recommend.ts) + widełki dat + oferty z days_of_week w filtrze dnia. Bez sieci, stałe daty.
import { buildItems, dealOnDay, dealEndedToday, dealOnNow, endedToday } from '../../src/logic';
import { rangeFor, inRange } from '../../src/dates';
import { pickedDateFor, reminderWindow } from '../../src/actions';
import { EMPTY_PROFILE, MIN_SIGNAL, SIGNAL, learn, recommend } from '../../src/recommend';
import { at, data, deal, done, eq, ev, ok } from './_h';

const now = at(2026, 12, 7, 12); // poniedziałek
const events = [
  ev({ id: 'run1', title: 'Marathon Run Yas Island', category: 'sports', start_date: '2026-12-08', start_time: '07:00:00', description: 'Run 10k race' }),
  ev({ id: 'run2', title: 'Night Run 10k Corniche', category: 'sports', start_date: '2026-12-09', start_time: '19:00:00', description: 'Run race' }),
  ev({ id: 'jazz', title: 'Jazz Night', category: 'music', start_date: '2026-12-08', start_time: '20:00:00' }),
  ev({ id: 'art', title: 'Art Exhibition', category: 'art', start_date: '2026-12-07', end_date: '2026-12-20' }),
  ev({ id: 'ended', title: 'Marathon Run Old', category: 'sports', start_date: '2026-12-01', end_date: '2026-12-06', description: 'Run race' }),
  ev({ id: 'early', title: 'Morning Run Club', category: 'sports', start_date: '2026-12-07', start_time: '07:00:00', end_time: '08:00:00', description: 'Run' }),
  ev({ id: 'far', title: 'Run Next Month', category: 'sports', start_date: '2026-12-28', description: 'Run race' }),
];
const items = buildItems(data(events), null, now);
const I = (id: string) => items.find((i) => i.key === `event:${id}`)!;
ok('ended event not even built', !items.some((i) => i.key === 'event:ended'));
ok('Morning Run Club (ended 08:00) built? -> endedToday true', !items.some((i) => i.key === 'event:early') || endedToday(I('early'), now));

const cand = items.filter((i) => i.event && inRange(i.event, [ '2026-12-07', '2026-12-13']) && !endedToday(i, now));
// zimny start: brak sygnału -> apka nie pokazuje sekcji (profile.n < MIN_SIGNAL i brak zainteresowań)
eq('MIN_SIGNAL = 3 (1 serduszko wystarcza)', MIN_SIGNAL, SIGNAL.fav);
// uczenie tylko z zachowania
let p = EMPTY_PROFILE;
eq('empty profile n', p.n, 0);
p = learn(p, I('run1'), SIGNAL.fav);
const recs = recommend(p, cand, items, { now, favs: [I('run1').key], max: 6 });
ok('liked item not recommended again', !recs.some((r) => r.item.key === 'event:run1'));
ok('similar run is #1', recs[0]?.item.key === 'event:run2', recs.map((r) => r.item.key));
ok('never ended', !recs.some((r) => ['event:ended', 'event:early'].includes(r.item.key)));
ok('never beyond 7 days', !recs.some((r) => r.item.key === 'event:far'));
ok('explore: at most 2 cards from unseen categories, labelled', recs.filter((r) => r.why.startsWith('Something different')).length <= 2 && recs.filter((r) => r.why.startsWith('Something different')).every((r) => r.item.catKey !== I('run1').catKey), recs.map((r) => `${r.item.key}:${r.why}`));
ok('explore: list never longer than max', recs.length <= 6, recs.length);
ok('explanation mentions similar item', /Similar to|Because you viewed|Based on/.test(recs[0]?.why ?? ''), recs[0]?.why);
// nie uczy się bez zachowania: ten sam profil pusty -> zimny start, bez „Similar to”
const cold = recommend(EMPTY_PROFILE, cand, items, { now, max: 6 });
ok('cold start: no explore cards', !cold.some((r) => r.why.startsWith('Something different')));
ok('cold start: no personal explanation', cold.every((r) => r.why.startsWith('Popular pick')), cold.map((r) => r.why));
// odlubienie
const un = learn(p, I('run1'), -SIGNAL.fav);
ok('unfav -> profile ~empty', un.n === 0 && un.liked.length === 0, un);
// determinizm
eq('deterministic', recommend(p, cand, items, { now }).map((r) => r.item.key), recommend(p, cand, items, { now }).map((r) => r.item.key));

// widełki dat
eq('range filter', rangeFor('2026-12-10..2026-12-12', now), ['2026-12-10', '2026-12-12']);
ok('multi-day event overlaps range', inRange(I('art').event!, rangeFor('2026-12-15..2026-12-16', now)));
ok('event before range excluded', !inRange(I('jazz').event!, rangeFor('2026-12-10..2026-12-12', now)));
eq('Remind me from range uses first day', pickedDateFor('events', '2026-12-10..2026-12-12', now), '2026-12-10');
eq('Remind me: art exhibition, range 15-16 -> 15th', reminderWindow(I('art').event!, pickedDateFor('events', '2026-12-15..2026-12-16', now), now).start.getDate(), 15);

// oferty z days_of_week w filtrze dnia (0 = niedziela)
const d = deal({ id: 'tue', days_of_week: [2], start_time: '18:00:00', end_time: '21:00:00' });
const dnight = deal({ id: 'sat', days_of_week: [6], start_time: '22:00:00', end_time: '02:00:00' });
for (let dow = 0; dow < 7; dow++) eq(`deal Tue only, dow ${dow}`, dealOnDay(d, dow), dow === 2);
ok('Sat 22-02 deal is on Sat', dealOnDay(dnight, 6));
ok('Sat 22-02 deal: On now at Sun 01:00', dealOnNow(dnight, at(2026, 12, 13, 1)));
ok('Sat 22-02 deal: not ended at Sat 23:00', !dealEndedToday(dnight, at(2026, 12, 12, 23)));
ok('Tue 18-21 deal: ended Tue 21:30, on now Tue 19:00', dealEndedToday(d, at(2026, 12, 8, 21, 30)) && dealOnNow(d, at(2026, 12, 8, 19)));
ok('deal without days is on no weekday (staycation, shown in Deals tab only)', !dealOnDay(deal({ days_of_week: [] }), 3));
done('recommend');
