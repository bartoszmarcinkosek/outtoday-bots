// Bramka kompletności (src/gate.ts, 11.12.2026).
import { applyGate, dealHeld, eventHeld, placeHeld } from '../../src/gate';
import { data, deal, done, eq, ev, place } from './_h';

const now = new Date('2026-12-11T12:00:00Z'); // 16:00 w ZEA
const fresh = '2026-12-11T02:00:00Z', old = '2026-12-09T12:00:00Z';
const full = { lat: 25.2, lng: 55.3, description: 'x'.repeat(80), price_text: 'AED 50', created_at: fresh, start_date: '2026-12-20' };

eq('fresh complete event shown', eventHeld(ev(full), now), false);
eq('fresh event without pin held', eventHeld(ev({ ...full, lat: null }), now), true);
eq('fresh event short desc held', eventHeld(ev({ ...full, description: 'short' }), now), true);
eq('fresh event no price held', eventHeld(ev({ ...full, price_text: null }), now), true);
eq('free event without price shown', eventHeld(ev({ ...full, price_text: null, is_free: true }), now), false);
eq('old incomplete event shown', eventHeld(ev({ ...full, lat: null, created_at: old }), now), false);
eq('tomorrow event never held', eventHeld(ev({ ...full, lat: null, start_date: '2026-12-12' }), now), false);
eq('today event never held', eventHeld(ev({ ...full, lat: null, start_date: '2026-12-11' }), now), false);
eq('no created_at shown', eventHeld(ev({ ...full, lat: null, created_at: null }), now), false);
eq('29h old held', eventHeld(ev({ ...full, lat: null, created_at: '2026-12-10T07:00:00Z' }), now), true);
eq('31h old shown', eventHeld(ev({ ...full, lat: null, created_at: '2026-12-10T05:00:00Z' }), now), false);
eq('fresh deal no pin held', dealHeld(deal({ created_at: fresh, details: 'x'.repeat(40) }), now), true);
eq('fresh deal complete shown', dealHeld(deal({ created_at: fresh, details: 'x'.repeat(40), lat: 25, lng: 55 }), now), false);
eq('fresh place short desc held', placeHeld(place({ created_at: fresh, lat: 25, lng: 55, description: 'x' }), now), true);
const d = applyGate(data([ev(full), ev({ ...full, lat: null })], [place({})], [deal({})]), now);
eq('applyGate counts', [d.events.length, d.places.length, d.deals.length], [1, 1, 1]);
done('gate.test.ts');
