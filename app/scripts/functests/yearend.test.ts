// Przełom roku (Sylwester): filtry dni, Weekend, Pick a date, Remind me i „dzień tygodnia” przez 31.12 -> 1.01.
import { pickedDateFor, reminderWindow } from '../../src/actions';
import { inRange, rangeFor, upcomingDays, todayDow } from '../../src/dates';
import { dealOnDay, eventOverToday, todayIso } from '../../src/logic';
import { at, deal, done, eq, ev, ok } from './_h';

const wed = at(2026, 12, 30, 10); // sroda
eq('today iso', todayIso(wed), '2026-12-30');
eq('weekend from Wed 30.12 -> Fri 1.01..Sun 3.01', rangeFor('weekend', wed), ['2027-01-01', '2027-01-03']);
eq('weekend Thu 31.12 -> 1.01..3.01', rangeFor('weekend', at(2026, 12, 31, 23, 30)), ['2027-01-01', '2027-01-03']);
eq('weekend Fri 1.01 -> 1.01..3.01', rangeFor('weekend', at(2027, 1, 1, 0, 5)), ['2027-01-01', '2027-01-03']);
eq('tomorrow on 31.12', rangeFor('tomorrow', at(2026, 12, 31)), ['2027-01-01', '2027-01-01']);

const nye = ev({ start_date: '2026-12-31', end_date: '2027-01-01', start_time: '21:00:00', end_time: '03:00:00' });
ok('NYE multi-day in Today on 31.12', inRange(nye, rangeFor('today', at(2026, 12, 31))));
ok('NYE in Today on 1.01', inRange(nye, rangeFor('today', at(2027, 1, 1))));
ok('NYE not in Today on 2.01', !inRange(nye, rangeFor('today', at(2027, 1, 2))));
ok('NYE in Weekend from 30.12', inRange(nye, rangeFor('weekend', wed)));
const old = ev({ start_date: '2026-12-20', end_date: '2026-12-31' });
ok('event ended 31.12 is gone on 1.01', !inRange(old, rangeFor('today', at(2027, 1, 1))));
ok('event without end date on its day', inRange(ev({ start_date: '2027-01-01' }), rangeFor('2027-01-01')));

// Remind me przez granicę roku
const w = reminderWindow(nye, '2027-01-01', at(2026, 12, 30));
eq('remind picked 1.01 start (21:00 UAE)', w.start.toISOString(), '2027-01-01T17:00:00.000Z');
eq('remind picked 1.01 end after midnight (03:00 UAE next day)', w.end.toISOString(), '2027-01-01T23:00:00.000Z');
eq('remind default from 30.12 -> 31.12', reminderWindow(nye, null, wed).start.toISOString(), '2026-12-31T17:00:00.000Z');
eq('remind picked after range (2.01) -> not after range', reminderWindow(nye, '2027-01-02', at(2026, 12, 30)).start.toISOString(), '2026-12-31T17:00:00.000Z');
eq('picked weekend on Thu 31.12', pickedDateFor('events', 'weekend', at(2026, 12, 31)), '2027-01-01');

// upcomingDays przez nowy rok: klucze rosną i są poprawnymi datami
const ud = upcomingDays(7, at(2026, 12, 29));
eq('upcomingDays keys (od pojutrza)', ud.map(d => d.key), ['2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03', '2027-01-04', '2027-01-05', '2027-01-06']);
eq('dow 31.12.2026 = Thu', todayDow(at(2026, 12, 31)), 4);
eq('dow 1.01.2027 = Fri', todayDow(at(2027, 1, 1)), 5);

// oferty dnia tygodnia: czwartek (4) vs piątek (5)
const thu = deal({ days_of_week: [4] });
ok('thursday deal on Thu', dealOnDay(thu, 4)); ok('thursday deal not on Fri', !dealOnDay(thu, 5));
// wydarzenie po północy 1.01 nie jest „zakończone dziś” o 00:30
ok('NYE not over at 00:30 on 1.01', !eventOverToday(nye, at(2027, 1, 1, 0, 30)));
done('yearend');
