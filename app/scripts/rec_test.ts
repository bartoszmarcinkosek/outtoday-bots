// Test systemu rekomendacji na prawdziwych danych (tylko odczyt): 5 person jak w raporcie MSAI-631.
// Użycie: npx tsx --require ./scripts/jpg-hook.cjs scripts/rec_test.ts   (wymaga sieci – w Actions: diag/photo-audit)
import { buildItems } from '../src/logic';
import { EMPTY_PROFILE, SIGNAL, learn, recommend } from '../src/recommend';
import { SUPABASE_KEY, SUPABASE_URL } from '../src/config';

async function all(table: string): Promise<any[]> {
  const out: any[] = [];
  for (let from = 0; ; from += 1000) {
    const res = await fetch(`${SUPABASE_URL}/rest/v1/${table}?select=*&status=eq.approved&order=id`, { headers: { apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}`, Range: `${from}-${from + 999}` } });
    const page = await res.json(); out.push(...page);
    if (page.length < 1000) return out;
  }
}
(async () => {
  const now = new Date();
  const today = new Date(now.getTime() + 4 * 3600000).toISOString().slice(0, 10);
  const wk = new Date(now.getTime() + 4 * 3600000 + 6 * 86400000).toISOString().slice(0, 10);
  const data: any = process.env.SAMPLE ? JSON.parse(process.env.SAMPLE) : { events: (await all('events')).filter((e) => (e.end_date ?? e.start_date) >= today), places: await all('places'), deals: await all('deals') };
  const items = buildItems(data, null);
  const personas: [string, string, RegExp][] = [
    ['runner', 'Dubai', /run\b|marathon|10k|5k/i], ['parent', 'Abu Dhabi', /kids|children|family|camp/i], ['night-out', 'Dubai', /\bdj\b|ladies night|club|party/i],
    ['culture', 'Abu Dhabi', /exhibition|museum|gallery|art\b/i], ['foodie', 'Dubai', /brunch|dinner|tasting/i],
  ];
  for (const [name, city, re] of personas) {
    const local = items.filter((i) => i.city === city);
    const cand = local.filter((i) => (i.event && i.event.start_date <= wk && (i.event.end_date ?? i.event.start_date) >= today) || i.deal);
    const liked = local.filter((i) => re.test(i.title)).slice(0, 2);
    let p = EMPTY_PROFILE;
    for (const l of liked) p = learn(p, l, SIGNAL.fav);
    const recs = recommend(p, cand, local, { favs: liked.map((l) => l.key), max: 6 });
    console.log(`RT|${name}|${city}|liked: ${liked.map((l) => l.title.slice(0, 30)).join(' + ')}`);
    for (const r of recs) console.log(`RT|  ${r.score.toFixed(2)}|${r.item.catKey}|${r.item.title.slice(0, 45)}|${r.why}`);
  }
  const cold = recommend(EMPTY_PROFILE, items.filter((i) => i.city === 'Dubai' && i.event), items, { max: 3 });
  console.log(`RT|cold start (hidden in app when no signals)|${cold.map((r) => r.item.title.slice(0, 25)).join(' ; ')}`);
})();
