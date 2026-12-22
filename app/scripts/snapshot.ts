// 13.12.2026: tworzy plik z danymi dla apki (gałąź „data” → CDN jsDelivr). Czyta bazę tym samym kluczem publicznym co apka,
// więc w pliku jest dokładnie to, co apka i tak widzi (tylko zatwierdzone karty). Uruchomienie: npx tsx scripts/snapshot.ts out.json
import { fetchFromDb } from '../src/api';

declare const require: (m: string) => any;
declare const process: { argv: string[]; exit: (c: number) => never };

(async () => {
  const fs = require('fs');
  const out = process.argv[2] ?? 'snapshot.json';
  // 22.12.2026: chwilowe przeciążenie bazy („statement timeout”, kilka botów naraz) – ponów po 20/40/60 s zamiast kończyć błędem i mailem
  let raw: Awaited<ReturnType<typeof fetchFromDb>> | null = null;
  for (let i = 1; !raw; i++) {
    try { raw = await fetchFromDb(); } catch (e) {
      if (i >= 4) throw e;
      console.log(`SNAP|próba ${i} nieudana: ${String(e).slice(0, 160)}`);
      await new Promise((r) => setTimeout(r, i * 20000));
    }
  }
  if (raw.events.length < 100 || raw.places.length < 100) { console.error('SNAP|za mało danych – plik NIE zapisany'); process.exit(1); }
  const body = JSON.stringify({ v: 1, generatedAt: new Date().toISOString(), ...raw });
  fs.writeFileSync(out, body);
  console.log(`SNAP|events ${raw.events.length} | places ${raw.places.length} | deals ${raw.deals.length} | ${(body.length / 1e6).toFixed(2)} MB`);
})();
