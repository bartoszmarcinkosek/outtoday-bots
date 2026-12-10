// Baner nowości (src/actions.ts newSince + newBanner), 10.12.2026. Bez sieci, stałe daty.
import { buildItems } from '../../src/logic';
import { newBanner, newSince } from '../../src/actions';
import { at, data, deal, done, eq, ev, ok, place } from './_h';

const now = at(2026, 12, 10, 18);
const prev = at(2026, 12, 8, 12).getTime();
const created = '2026-12-09T10:00:00Z';
const events = [
  ...Array.from({ length: 5 }, (_, k) => ev({ id: `m${k}`, title: `Gig ${k}`, category: 'music', start_date: '2026-12-12', created_at: created } as any)),
  ...Array.from({ length: 3 }, (_, k) => ev({ id: `f${k}`, title: `Free fair ${k}`, category: 'family', start_date: '2026-12-13', is_free: true, created_at: created } as any)),
  ev({ id: 'far', title: 'Far away', category: 'music', start_date: '2027-01-20', created_at: created } as any),
  ev({ id: 'old', title: 'Old listing', category: 'music', start_date: '2026-12-12', created_at: '2026-12-01T10:00:00Z' } as any),
];
const places = [place({ id: 'p1', name: 'New Park', category: 'parks', created_at: created } as any)];
const deals = [deal({ id: 'd1', title: 'Brunch', deal_type: 'brunch', created_at: created } as any)];
const items = buildItems(data(events, places, deals), null, now);
const list = newSince(items, prev, now);
ok('no banner without previous visit', newSince(items, null, now).length === 0);
ok('event beyond 14 days not counted', !list.some((i) => i.key === 'event:far'));
ok('old listing not counted', !list.some((i) => i.key === 'event:old'));
ok('places are not "new to plan"', !list.some((i) => i.kind === 'place'));
ok('deal counted', list.some((i) => i.key === 'deal:d1'));
const txt = newBanner(list, { family: 3 }, prev, now);
ok('says what is new', /New this week: 3 in Family & Kids/.test(txt), txt);
ok('one category outside habits', /5 in Music & Shows/.test(txt), txt);
ok('free count', /· 3 free/.test(txt), txt);
eq('empty list -> no text', newBanner([], {}, prev, now), '');
const many = Array.from({ length: 25 }, (_, k) => ev({ id: `x${k}`, title: `X ${k}`, category: 'music', start_date: '2026-12-12', created_at: created } as any));
ok('over 20 -> 20+', /20\+ in Music/.test(newBanner(newSince(buildItems(data(many), null, now), prev, now), {}, prev, now)));
ok('old visit -> since your last visit', /^New since your last visit/.test(newBanner(list, {}, at(2026, 11, 20).getTime(), now)));
done('banner');
