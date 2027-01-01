// @ts-nocheck
// 1.01.2027: terminy wydarzeń codziennych i w wybrane dni (npx tsx --require ./scripts/jpg-hook.cjs scripts/test_daily.ts)
import { nextDay, buildItems } from '../src/logic';
import { inRange } from '../src/dates';
import fs from 'fs';
const snap = JSON.parse(fs.readFileSync(process.argv[2] ?? '/tmp/snap.json', 'utf8'));
const data: any = { events: snap.events, deals: snap.deals, places: snap.places };
for (const t of ['2027-01-01T16:31:00', '2027-01-01T21:30:00']) {
  const now = new Date(t);
  const its = buildItems(data, null, now).filter((i) => i.kind === 'event');
  console.log('==', t, its.length);
  for (const re of [/Seafood Festival/, /Shooq/, /DREAM Dinner/, /Drone Show at Dubai Parks/, /HUSHH/, /Winter Wonderland at RAK/]) {
    const i = its.find((x) => re.test(x.title)); if (!i) { console.log('BRAK', re); continue; }
    console.log(i.title.slice(0, 40), '|', i.when, '|', i.whenFull, '| 5.01:', inRange(i.event!, ['2027-01-05', '2027-01-05']), '| pn 4.01:', inRange(i.event!, ['2027-01-04', '2027-01-04']), '| dziś:', inRange(i.event!, ['2027-01-01', '2027-01-01']));
  }
}
