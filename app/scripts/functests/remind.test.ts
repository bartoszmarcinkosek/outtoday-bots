// „Remind me”: dzień z „Pick a date” w wydarzeniu wielodniowym, przed/po zakresie, Weekend/Tomorrow,
// z godziną i bez, telefon w innej strefie (godzina UAE przeliczona). Zgłoszenie testerki 27.11.2026.
import { pickedDateFor, reminderWindow } from '../../src/actions';
import { at, done, eq, ev } from './_h';

const now = at(2026, 11, 30, 10); // pn
const fest = ev({ start_date: '2026-11-25', end_date: '2026-12-10', start_time: '16:00:00', end_time: '23:00:00' });
const iso = (d: Date) => d.toISOString();

// godziny wydarzeń to czas UAE (UTC+4) – ta sama chwila w każdej strefie telefonu
eq('picked date inside multi-day -> that day 16:00 UAE', iso(reminderWindow(fest, '2026-12-05', now).start), '2026-12-05T12:00:00.000Z');
eq('picked date inside -> end 23:00 UAE', iso(reminderWindow(fest, '2026-12-05', now).end), '2026-12-05T19:00:00.000Z');
eq('no picked date, ongoing -> today', iso(reminderWindow(fest, null, now).start), '2026-11-30T12:00:00.000Z');
eq('picked date after range -> not after end (today)', iso(reminderWindow(fest, '2026-12-20', now).start), '2026-11-30T12:00:00.000Z');
const future = ev({ start_date: '2026-12-08', end_date: '2026-12-12', start_time: '19:30:00' });
eq('picked before range -> first day', iso(reminderWindow(future, '2026-12-03', now).start), '2026-12-08T15:30:00.000Z');
eq('picked inside future range', iso(reminderWindow(future, '2026-12-11', now).start), '2026-12-11T15:30:00.000Z');
eq('no end time -> 2 h', (reminderWindow(future, null, now).end.getTime() - reminderWindow(future, null, now).start.getTime()) / 3600000, 2);

// Weekend / Tomorrow: dzień przekazywany z listy
eq('Weekend chip on Mon -> Fri', pickedDateFor('events', 'weekend', now), '2026-12-04');
eq('Weekend on Sat -> Sat', pickedDateFor('events', 'weekend', at(2026, 12, 5)), '2026-12-05');
eq('Tomorrow -> tomorrow', pickedDateFor('events', 'tomorrow', now), '2026-12-01');
eq('Pick a date', pickedDateFor('events', '2026-12-07', now), '2026-12-07');
eq('Today chip -> none', pickedDateFor('events', 'today', now), null);
eq('All upcoming -> none', pickedDateFor('events', 'all', now), null);
eq('Weekend -> reminder on Fri for running festival', iso(reminderWindow(fest, pickedDateFor('events', 'weekend', now), now).start), '2026-12-04T12:00:00.000Z');
// karta otwarta z ekranu Today po wcześniejszym wyborze daty w Events nie może brać tamtej daty
eq('card opened on Today tab ignores date picked earlier in Events', pickedDateFor('today', '2026-12-05', now), null);
eq('card opened on Today tab ignores Weekend chosen earlier', pickedDateFor('today', 'weekend', now), null);

// bez godziny: cały dzień w kalendarzu telefonu, właściwy dzień lokalnie
const allDay = ev({ start_date: '2026-12-02', end_date: '2026-12-04' });
const w = reminderWindow(allDay, '2026-12-03', now);
eq('no start time -> all-day', w.allDay, true);
eq('no start time -> local date = picked', [w.start.getFullYear(), w.start.getMonth() + 1, w.start.getDate()], [2026, 12, 3]);
// impreza po północy: 22:00–02:00 kończy się następnego dnia
const party = ev({ start_date: '2026-12-04', start_time: '22:00:00', end_time: '02:00:00' });
eq('overnight event start', iso(reminderWindow(party, null, now).start), '2026-12-04T18:00:00.000Z');
eq('overnight event ends 02:00 next day', iso(reminderWindow(party, null, now).end), '2026-12-04T22:00:00.000Z');
// telefon w Polsce: godzina w kalendarzu lokalnie = 19:00 UAE − 3 h
const gig = ev({ start_date: '2026-12-05', start_time: '19:00:00' });
const s = reminderWindow(gig, null, now).start;
if (process.env.TZ === 'Europe/Warsaw') eq('Warsaw phone sees 16:00', [s.getHours(), s.getMinutes()], [16, 0]);
if (process.env.TZ === 'Asia/Dubai') eq('Dubai phone sees 19:00', [s.getHours(), s.getMinutes()], [19, 0]);
done('remind');
