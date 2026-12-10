// Udostępnianie, plan na weekend, link do wpisu (deep link), mapy (Google Maps / Waze), „nowe od ostatniej wizyty”.
import { deepLinkId, mapLinks, newSince, planText, shareContent, shareLink } from '../../src/actions';
import { buildItems, sortItems } from '../../src/logic';
import { at, data, deal, done, eq, ev, ok, place } from './_h';

const now = at(2026, 11, 30, 10);
const e1 = ev({ id: 'abc-123', title: 'Jazz Night', start_date: '2026-12-04', start_time: '20:00:00', venue: 'Jazz Club, Yas Bay', area: 'Yas Island', price_text: 'AED 150' });
const e2 = ev({ id: 'x2', title: 'Food Fest', start_date: '2026-12-03', end_date: '2026-12-06', venue: null, area: null, created_at: '2026-11-30T08:00:00+00:00' });
const p1 = place({ id: 'p-9', name: 'Umm Al Emarat Park', lat: 24.455, lng: 54.39, created_at: '2026-11-29T05:00:00+00:00' });
const d1 = deal({ id: 'd-7', title: 'Brunch', deal_type: 'brunch', venue: 'Café Ławka & Co', created_at: '2026-11-30T09:30:00.123456+00:00' });
const items = buildItems(data([e1, e2], [p1], [d1]), null, now);
const I = (k: string) => items.find((i) => i.key === k)!;

eq('share link', shareLink(I('event:abc-123')), 'https://outtodayapp.github.io/e/event-abc-123.html');
const andr = shareContent(I('event:abc-123'), 'android');
ok('android share has title, when, place, price, link', /Jazz Night\n.*20:00\nJazz Club, Yas Bay · Yas Island\nAED 150\n+More on OutToday: https:\/\/outtodayapp.github.io\/e\/event-abc-123.html$/.test(andr.message), andr.message);
const ios = shareContent(I('event:abc-123'), 'ios');
eq('ios share: link separately', ios.url, 'https://outtodayapp.github.io/e/event-abc-123.html');
ok('ios share text has no link', !ios.message.includes('http'));
ok('share without venue/price has no empty lines', !shareContent(I('event:x2'), 'android').message.includes('\n\n\n'));

// deep link (strona wpisu -> outtoday://item?id=...)
eq('deep link plain', deepLinkId('outtoday://item?id=event:abc-123'), 'event:abc-123');
eq('deep link encoded', deepLinkId('outtoday://item?id=event%3Aabc-123&utm=wa'), 'event:abc-123');
eq('deep link none', deepLinkId('outtoday://'), '');
eq('deep link null', deepLinkId(null), '');
const roundtrip = shareLink(I('deal:d-7')).match(/\/e\/(\w+)-(.+)\.html$/)!;
ok('share link page -> id opens the same card', !!items.find((i) => i.key === deepLinkId(`outtoday://item?id=${roundtrip[1]}:${roundtrip[2]}`)));

// plan na weekend
const plan = planText(sortItems([I('event:abc-123'), I('event:x2')], 'default', now));
ok('plan lists earliest first', plan.indexOf('Food Fest') < plan.indexOf('Jazz Night'), plan);
ok('plan has links', plan.includes('/e/event-x2.html') && plan.endsWith('Found on OutToday: https://outtodayapp.github.io'));
const many = Array.from({ length: 15 }, (_, k) => ({ ...I('event:abc-123'), key: `event:${k}`, title: `E${k}` }));
eq('plan max 12 events', (planText(many).match(/^• /gm) ?? []).length, 12);

// mapy
const m1 = mapLinks(I('place:p-9'));
eq('google with pin', m1.google, 'https://www.google.com/maps/dir/?api=1&destination=24.455,54.39');
eq('waze with pin', m1.waze, 'https://waze.com/ul?ll=24.455,54.39&navigate=yes');
const m2 = mapLinks(I('event:abc-123'));
eq('google without pin uses venue + city', m2.google, `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent('Jazz Club, Yas Bay, Abu Dhabi')}`);
ok('waze without pin uses query', m2.waze.startsWith('https://waze.com/ul?q=Jazz%20Club') && m2.waze.endsWith('&navigate=yes'));
ok('map query with & and Polish letters is encoded', !mapLinks(I('deal:d-7')).google.includes('&Co') && mapLinks(I('deal:d-7')).google.includes('%C5%81'));
eq('event without venue/area -> title + city', I('event:x2').mapQuery, 'Food Fest, Abu Dhabi');

// „N new listings since your last visit”
const prev = Date.parse('2026-11-30T00:00:00Z');
eq('new since last visit: count', newSince(items, prev, now).map((i) => i.key).sort(), ['deal:d-7', 'event:x2']);
eq('first launch (no visit saved) -> no banner', newSince(items, null).length, 0);
// zamknięcie listy = nowa data wizyty -> baner znika
eq('after closing the list -> 0', newSince(items, Date.parse('2026-11-30T10:00:00Z'), now).length, 0);
// restart: start apki zapisuje teraz, ale baner liczy od poprzedniej zapisanej wizyty
let stored: number | null = prev; // zapis w telefonie
const startApp = (t: number) => { const pv = stored; stored = t; return newSince(items, pv, now).length; };
eq('restart 1 shows items since previous visit', startApp(Date.parse('2026-11-30T12:00:00Z')), 2);
eq('restart 2 later -> nothing new', startApp(Date.parse('2026-11-30T13:00:00Z')), 0);
done('share');
