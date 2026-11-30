// Filtry dni: Today, Tomorrow, Weekend (każdy dzień tygodnia), Pick a date, wydarzenia wielodniowe, bez daty końca,
// zakończone wczoraj; promocje z days_of_week. Poniedziałek = 2026-11-30.
import { inRange, rangeFor, upcomingDays, fmtCardWhen } from '../../src/dates';
import { buildItems, dealOnDay, eventOverToday, endedToday } from '../../src/logic';
import { at, data, deal, done, eq, ev, ok } from './_h';

// Weekend = pt–nd; od piątku liczy od dziś, w niedzielę tylko niedziela
const wk: Record<string, [string, string]> = {
  '2026-11-30': ['2026-12-04', '2026-12-06'], // pn
  '2026-12-01': ['2026-12-04', '2026-12-06'], // wt
  '2026-12-02': ['2026-12-04', '2026-12-06'], // śr
  '2026-12-03': ['2026-12-04', '2026-12-06'], // czw
  '2026-12-04': ['2026-12-04', '2026-12-06'], // pt
  '2026-12-05': ['2026-12-05', '2026-12-06'], // sob
  '2026-12-06': ['2026-12-06', '2026-12-06'], // nd
};
for (const [d, want] of Object.entries(wk)) {
  const [y, m, dd] = d.split('-').map(Number);
  eq(`weekend on ${d} 10:00`, rangeFor('weekend', at(y, m, dd, 10)), want);
  eq(`weekend on ${d} 23:59`, rangeFor('weekend', at(y, m, dd, 23, 59)), want);
  eq(`weekend on ${d} 00:01`, rangeFor('weekend', at(y, m, dd, 0, 1)), want);
}
// koniec miesiąca / roku
eq('weekend across year end (Thu 31 Dec)', rangeFor('weekend', at(2026, 12, 31)), ['2027-01-01', '2027-01-03']);
eq('today', rangeFor('today', at(2026, 11, 30, 23, 59)), ['2026-11-30', '2026-11-30']);
eq('tomorrow at 23:59', rangeFor('tomorrow', at(2026, 11, 30, 23, 59)), ['2026-12-01', '2026-12-01']);
eq('tomorrow across month', rangeFor('tomorrow', at(2026, 12, 31)), ['2027-01-01', '2027-01-01']);
eq('pick a date', rangeFor('2026-12-10', at(2026, 11, 30)), ['2026-12-10', '2026-12-10']);
eq('all upcoming', rangeFor('all', at(2026, 11, 30)), ['2026-11-30', '9999-12-31']);
// dzień zmiany czasu w Polsce (29.03.2027) – nie może zgubić dnia
eq('tomorrow over DST change', rangeFor('tomorrow', at(2027, 3, 27, 23, 30)), ['2027-03-28', '2027-03-28']);
eq('weekend Thu before DST', rangeFor('weekend', at(2027, 3, 25, 12)), ['2027-03-26', '2027-03-28']);
eq('upcoming day chips start day after tomorrow', upcomingDays(3, at(2026, 11, 30)).map((x) => x.key), ['2026-12-02', '2026-12-03', '2026-12-04']);

// inRange: wielodniowe, bez daty końca
const multi = ev({ start_date: '2026-11-20', end_date: '2026-12-05' });
const single = ev({ start_date: '2026-12-04' });
const noEnd = ev({ start_date: '2026-12-01', end_date: null });
ok('multi-day shows on Today in the middle', inRange(multi, rangeFor('today', at(2026, 11, 30))));
ok('multi-day shows on picked date inside', inRange(multi, rangeFor('2026-12-05', at(2026, 11, 30))));
ok('multi-day hidden on picked date after end', !inRange(multi, rangeFor('2026-12-06', at(2026, 11, 30))));
ok('multi-day in weekend (overlap Fri–Sat)', inRange(multi, rangeFor('weekend', at(2026, 11, 30))));
ok('single Fri event in weekend from Thu', inRange(single, rangeFor('weekend', at(2026, 12, 3))));
ok('single Fri event NOT in weekend on Sat', !inRange(single, rangeFor('weekend', at(2026, 12, 5))));
ok('no end date = one day (on)', inRange(noEnd, rangeFor('tomorrow', at(2026, 11, 30))));
ok('no end date = one day (not next day)', !inRange(noEnd, rangeFor('2026-12-02', at(2026, 11, 30))));

// zakończone wczoraj nie mogą wrócić z pamięci podręcznej (np. apka otwarta bez internetu następnego dnia)
const ended = ev({ title: 'Ended yesterday', start_date: '2026-11-25', end_date: '2026-11-29' });
const endedSingle = ev({ title: 'Yesterday gig', start_date: '2026-11-29' });
const items = buildItems(data([ended, endedSingle, multi, single]), null, at(2026, 11, 30));
eq('events that ended yesterday are not in the item list (search / Saved / plan)', items.map((i) => i.title).filter((t) => /yesterday/i.test(t)), []);
ok('running multi-day kept', items.some((i) => i.event === multi));

// koniec dziś: jednodniowy z godziną końca znika po końcu, wielodniowy nie znika przed godziną zamknięcia
const gig = ev({ start_date: '2026-11-30', start_time: '19:00:00', end_time: '21:00:00' });
ok('gig not over at 20:00', !eventOverToday(gig, at(2026, 11, 30, 20)));
ok('gig over at 21:30', eventOverToday(gig, at(2026, 11, 30, 21, 30)));
const late = ev({ start_date: '2026-11-30', start_time: '22:00:00', end_time: '02:00:00' });
ok('overnight party not over at 23:30', !eventOverToday(late, at(2026, 11, 30, 23, 30)));
const noEndTime = ev({ start_date: '2026-11-30', start_time: '18:00:00' });
ok('no end time: over 3h after start', eventOverToday(noEndTime, at(2026, 11, 30, 21, 1)) && !eventOverToday(noEndTime, at(2026, 11, 30, 20, 59)));
const expo = ev({ start_date: '2026-11-01', end_date: '2026-12-31', start_time: '10:00:00', end_time: '22:00:00' });
ok('exhibition not over at 21:00, over at 22:30 today only', !eventOverToday(expo, at(2026, 11, 30, 21)) && eventOverToday(expo, at(2026, 11, 30, 22, 30)));
eq('ongoing exhibition card says Until', fmtCardWhen(expo, at(2026, 11, 30)).startsWith('Until'), true);

// promocje: dni tygodnia (0 = niedziela)
const fri = deal({ days_of_week: [5] });
ok('Fri-only deal on Friday', dealOnDay(fri, at(2026, 12, 4).getDay()));
ok('Fri-only deal not on Saturday', !dealOnDay(fri, at(2026, 12, 5).getDay()));
ok('deal without days never on a day', !dealOnDay(deal({ days_of_week: null }), 1));
const hh = deal({ days_of_week: [1], start_time: '17:00:00', end_time: '20:00:00' });
const hhItem = buildItems(data([], [], [hh]), null, at(2026, 11, 30))[0];
ok('happy hour ended at 20:30 (hidden from Today view)', endedToday(hhItem, at(2026, 11, 30, 20, 30)));
ok('happy hour not ended at 19:00', !endedToday(hhItem, at(2026, 11, 30, 19)));
done('days');
