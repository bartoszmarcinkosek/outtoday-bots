// Nocna kontrola dzielnic (ta sama logika co apka). Tylko odczyt. Uruchamia ją quality-daily (wynik: audit/quality_report.txt).
//   ZQ|SUM|miasto|dzielnica=liczba kart ...
//   ZQ|OTHER|tabela|id|miasto|miejsce|pin/brak pinezki      – karta w „Other areas” (dopisać słowo dzielnicy albo pinezkę)
//   ZQ|PIN_FAR|tabela|id|miasto|miejsce|dzielnica z adresu|dzielnica z pinezki|km – pinezka daleko od dzielnicy z adresu
//     (zła pinezka albo złe słowo dzielnicy – do sprawdzenia u organizatora)
// 9.12.2026 (Bartosz): filtr dzielnic gubił karty; od teraz żadna karta nie zostaje bez dzielnicy, a ta kontrola pilnuje reszty.
import { ZONES, distanceKm, isOtherZone, placeFor, placeMatch, zoneFromPin } from '../src/zones';
import { ZONE_ANCHORS } from '../src/zone_anchors.gen';

declare const process: { env: Record<string, string | undefined> };
const URL = (process.env.SUPABASE_URL ?? 'https://ibpuispeimyyqiailjfy.supabase.co').trim();
const KEY = 'sb_publishable_2SPY_zl7rAw7K5D1T2TzwQ_mxpzYrCS';
async function get(t: string, filter = '') {
  const out: any[] = [];
  for (let off = 0; off < 20000; off += 1000) {
    const r = await fetch(`${URL}/rest/v1/${t}?select=*&status=eq.approved${filter}&order=id&limit=1000&offset=${off}`, { headers: { apikey: KEY } });
    const page = (await r.json()) as any[];
    out.push(...page);
    if (page.length < 1000) break;
  }
  return out;
}
const label = (z: string | null) => ZONES.find((x) => x.key === z)?.label ?? String(z);
const clean = (s: unknown) => String(s ?? '').replace(/[|\n]/g, ' ').slice(0, 70);

(async () => {
  const today = new Date(Date.now() + 4 * 3600000).toISOString().slice(0, 10);
  const rows: { t: string; id: string; city: string; geo: [number, number] | null; parts: (string | null)[]; spare: (string | null)[]; name: string }[] = [];
  for (const e of await get('events', `&or=(end_date.gte.${today},and(end_date.is.null,start_date.gte.${today}))`)) rows.push({ t: 'events', id: e.id, city: e.city, geo: e.lat != null && e.lng != null ? [e.lat, e.lng] : null, parts: [e.venue, e.area], spare: [e.source_name], name: e.venue ?? e.title });
  for (const d of await get('deals')) rows.push({ t: 'deals', id: d.id, city: d.city, geo: d.lat != null && d.lng != null ? [d.lat, d.lng] : null, parts: [d.venue, d.area], spare: [], name: d.venue ?? d.title });
  for (const p of await get('places')) rows.push({ t: 'places', id: p.id, city: p.city, geo: p.lat != null && p.lng != null ? [p.lat, p.lng] : null, parts: [p.name, p.area], spare: [], name: p.name });
  const counts: Record<string, Record<string, number>> = {};
  let other = 0, far = 0;
  for (const r of rows) {
    const f = placeFor(r.city, r.geo, r.parts, r.spare);
    ((counts[f.city] ??= {})[f.zone ?? 'brak'] = ((counts[f.city] ??= {})[f.zone ?? 'brak'] ?? 0) + 1);
    if (isOtherZone(f.zone) || !f.zone) { other++; console.log(`ZQ|OTHER|${r.t}|${r.id}|${f.city}|${clean(r.name)}|${r.geo ? 'pin' : 'brak pinezki'}`); }
    // pinezka kontra dzielnica z adresu
    const m = placeMatch(r.city, r.parts);
    if (!r.geo || !m.zone || !m.kw || m.city !== f.city || ZONES.filter((z) => z.city === m.city).length < 2) continue;
    const byPin = zoneFromPin(m.city, r.geo);
    const pts = ZONE_ANCHORS.filter((a) => a[0] === m.zone);
    const km = pts.length ? Math.min(...pts.map((a) => Math.max(0, distanceKm(r.geo!, [a[1], a[2]]) - a[3]))) : byPin && byPin !== m.zone ? 99 : 0;
    if (km > 3 && byPin && byPin !== m.zone) { far++; console.log(`ZQ|PIN_FAR|${r.t}|${r.id}|${m.city}|${clean(r.name)}|${label(m.zone)}|${label(byPin)}|${km === 99 ? 'daleko' : km.toFixed(1)}`); }
  }
  for (const [c, z] of Object.entries(counts).sort()) console.log(`ZQ|SUM|${c}|${Object.entries(z).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${label(k)}=${v}`).join(', ')}`);
  console.log(`ZQ|DONE|kart ${rows.length}|other ${other}|pin_far ${far}`);
})();
