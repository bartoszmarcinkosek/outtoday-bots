// „For you” – hybrydowy, kontekstowy system rekomendacji (projekt MSAI-631 przeniesiony do apki, 29.11.2026).
// Zasady właściciela: żadnych pytań przy starcie – apka uczy się TYLKO z zachowania (serduszka, otwierane karty, dodania do kalendarza,
// opcjonalnie wybrane wcześniej zainteresowania). Profil zostaje w telefonie (AsyncStorage), nic nie jest wysyłane.
//
// Jak to działa (jak w raporcie):
//  1. Profil pozycji: kategoria i cechy (powtórzone, żeby ważyły więcej niż przypadkowe słowa) + tytuł + opis + okolica → wektor TF-IDF.
//  2. Profil użytkownika: suma wektorów pozycji, które polubił / otwierał (zasada Rocchio), z wagą sygnału.
//  3. Wynik = 55% dopasowanie treści + 20% pora (dziś / zaraz) + 10% „kończy się” + 10% blisko + 5% za darmo.
//  4. Filtry twarde: tylko to, co jeszcze trwa; bez pozycji już zapisanych serduszkiem.
//  5. Różnorodność: po dwóch pozycjach z jednej kategorii kolejne tracą część wyniku (MMR w wersji zachłannej).
//  6. Wyjaśnienie „dlaczego” przy każdej karcie.
import { Item } from './logic';

export type Profile = {
  terms: Record<string, number>; // waga słów i cech
  cats: Record<string, number>; // waga kategorii
  n: number; // suma wag sygnałów (0 = zimny start)
  liked: { key: string; title: string; cat: string }[]; // ostatnio zapisane serduszkiem (do wyjaśnień)
};

export const EMPTY_PROFILE: Profile = { terms: {}, cats: {}, n: 0, liked: [] };
export const SIGNAL = { open: 1, plan: 2, fav: 3 } as const;
/** Od tylu punktów sygnału pokazujemy sekcję „For you” (np. 1 serduszko albo 3 otwarte karty). */
export const MIN_SIGNAL = 3;

const STOP = new Set(('the and for with from your you our are this that will have has all any can not but its their they them into out one two ' +
  'day days night week more most very also just each every over under about than then when where what which who how per via off new get ' +
  'dubai abu dhabi sharjah ajman fujairah ras khaimah umm quwain ain uae emirates aed free entry event events place places deal deals ' +
  'see official page book now open daily till until from between').split(' '));

function words(s: string | null | undefined): string[] {
  return (s ?? '').toLowerCase().replace(/[^a-z0-9À-ɏ ]+/g, ' ').split(/\s+/).filter((w) => w.length >= 3 && !STOP.has(w) && !/^\d+$/.test(w));
}

/** Profil treści jednej pozycji: cechy (z prefiksem) liczą się potrójnie, tytuł podwójnie, opis raz. */
export function itemTerms(i: Item): Record<string, number> {
  const t: Record<string, number> = {};
  const add = (k: string, w: number) => { t[k] = (t[k] ?? 0) + w; };
  add(`cat:${i.catKey}`, 3);
  add(`kind:${i.kind}`, 1);
  if (i.free) add('is:free', 1.5);
  if (i.kid) add('is:kid', 2);
  if (i.pet) add('is:pet', 2);
  if (i.ladies) add('is:ladies', 2);
  if (i.indoor === true) add('is:indoor', 1);
  if (i.indoor === false) add('is:outdoor', 1);
  if (i.zone && !i.zone.endsWith('_other')) add(`zone:${i.zone}`, 1.5); // „Other areas” to nie jest jedno miejsce
  for (const w of words(i.rawTitle ?? i.title)) add(w, 2);
  for (const w of words(i.description).slice(0, 60)) add(w, 1);
  for (const w of words(i.event?.venue ?? i.deal?.venue ?? '')) add(w, 1);
  return t;
}

/** Uczenie: dodaje (albo odejmuje, gdy weight < 0) pozycję do profilu. Zwraca nowy profil (stary bez zmian). */
export function learn(p: Profile, i: Item, weight: number): Profile {
  const terms = { ...p.terms };
  for (const [k, v] of Object.entries(itemTerms(i))) {
    const nv = (terms[k] ?? 0) + v * weight;
    if (nv > 0.01) terms[k] = nv; else delete terms[k];
  }
  // profil nie rośnie bez końca: zostaje 400 najmocniejszych słów
  const keys = Object.keys(terms);
  if (keys.length > 400) for (const k of keys.sort((a, b) => terms[b] - terms[a]).slice(400)) delete terms[k];
  const cats = { ...p.cats };
  const cv = (cats[i.catKey] ?? 0) + weight;
  if (cv > 0.01) cats[i.catKey] = cv; else delete cats[i.catKey];
  let liked = p.liked;
  if (weight >= SIGNAL.fav) liked = [{ key: i.key, title: i.rawTitle ?? i.title, cat: i.catKey }, ...liked.filter((l) => l.key !== i.key)].slice(0, 8);
  if (weight <= -SIGNAL.fav) liked = liked.filter((l) => l.key !== i.key);
  return { terms, cats, n: Math.max(0, p.n + weight), liked };
}

export type Rec = { item: Item; score: number; why: string };

type Ctx = {
  now?: Date;
  favs?: string[]; // klucze zapisane serduszkiem – nie polecamy ich ponownie
  interests?: string[]; // kategorie wybrane w „Personalise” (opcjonalne)
  catLabel?: (key: string, item: Item) => string; // nazwa kategorii do wyjaśnienia
  max?: number;
};

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

/** Pora: 1 = dzieje się dziś i jeszcze trwa / zaraz się zaczyna; maleje z każdym dniem (0 po tygodniu). */
function timeFit(i: Item, now: Date): number {
  const today = iso(now);
  if (i.deal) return 0.8; // kandydaci-oferty są już odfiltrowani do „dziś”
  const e = i.event;
  if (!e) return 0.3;
  const start = e.start_date;
  const end = e.end_date ?? e.start_date;
  if (start <= today && end >= today) {
    if (start === today && e.start_time) {
      const h = Number(e.start_time.slice(0, 2)) + Number(e.start_time.slice(3, 5)) / 60;
      const nowH = now.getHours() + now.getMinutes() / 60;
      return h >= nowH ? 1 : 0.6; // jeszcze przed nami / już trwa
    }
    return start === today ? 0.9 : 0.7; // dziś bez godziny / długa wystawa
  }
  const days = Math.round((new Date(`${start}T12:00:00`).getTime() - new Date(`${today}T12:00:00`).getTime()) / 86400000);
  return days > 0 && days <= 7 ? Math.max(0, 0.6 - 0.08 * (days - 1)) : 0;
}

/**
 * Lista „For you”. `candidates` – pozycje z wybranego miasta/okolic, które można polecić (apka podaje wydarzenia z 7 dni i dzisiejsze oferty).
 * `corpus` – wszystkie pozycje miasta (do policzenia, które słowa są rzadkie – IDF).
 */
export function recommend(profile: Profile, candidates: Item[], corpus: Item[], ctx: Ctx = {}): Rec[] {
  const now = ctx.now ?? new Date();
  const favs = new Set(ctx.favs ?? []);
  const interests = new Set(ctx.interests ?? []);
  const max = ctx.max ?? 8;
  const cold = profile.n < MIN_SIGNAL && interests.size === 0;
  const pool = candidates.filter((i) => !favs.has(i.key));
  if (pool.length === 0) return [];

  // IDF z całego miasta
  const df: Record<string, number> = {};
  const docs = corpus.length ? corpus : pool;
  for (const d of docs) for (const k of Object.keys(itemTerms(d))) df[k] = (df[k] ?? 0) + 1;
  const idf = (k: string) => Math.log(1 + docs.length / (1 + (df[k] ?? 0)));

  // wektor użytkownika (TF-IDF) i jego długość
  const u: Record<string, number> = {};
  let un = 0;
  for (const [k, v] of Object.entries(profile.terms)) { const w = v * idf(k); u[k] = w; un += w * w; }
  un = Math.sqrt(un);
  const catTotal = Object.values(profile.cats).reduce((a, b) => a + b, 0);

  const scored = pool.map((item) => {
    const t = itemTerms(item);
    let dot = 0, dn = 0;
    for (const [k, v] of Object.entries(t)) { const w = v * idf(k); dn += w * w; if (u[k]) dot += w * u[k]; }
    const cos = un > 0 && dn > 0 ? dot / (un * Math.sqrt(dn)) : 0;
    // jawne dopasowanie kategorii (rzadkie słowa nie mogą zdominować TF-IDF – wniosek z raportu)
    const catShare = catTotal > 0 ? (profile.cats[item.catKey] ?? 0) / catTotal : 0;
    const catFit = Math.max(Math.min(1, catShare * 2), interests.has(item.catKey) ? 1 : 0);
    return { item, cos, catFit };
  });
  // skala podobieństwa liczona tylko po kandydatach (polubiona pozycja nie spłaszcza reszty – wniosek z raportu)
  const maxCos = Math.max(...scored.map((s) => s.cos), 1e-9);

  const ranked = scored.map(({ item, cos, catFit }) => {
    const content = cold ? 0 : 0.5 * (cos / maxCos) + 0.5 * catFit;
    const time = timeFit(item, now);
    const near = item.km == null ? 0.4 : item.km <= 5 ? 1 : item.km <= 15 ? 0.7 : item.km <= 40 ? 0.35 : 0.1;
    const score = 0.55 * content + 0.2 * time + 0.1 * (item.endsSoon ? 1 : 0) + 0.1 * near + 0.05 * (item.free ? 1 : 0);
    return { item, score, content, cos: cos / maxCos, catFit, time };
  }).filter((r) => r.time > 0 && (cold || r.content > 0.08))
    .sort((a, b) => b.score - a.score || a.item.key.localeCompare(b.item.key));

  // różnorodność: po dwóch z jednej kategorii kolejne tracą 30% wyniku za każdą następną
  const out: Rec[] = [];
  const perCat: Record<string, number> = {};
  const rest = ranked.slice(0, 60);
  while (out.length < max && rest.length) {
    let best = 0, bestScore = -1;
    rest.forEach((r, k) => {
      const over = Math.max(0, (perCat[r.item.catKey] ?? 0) - 1);
      // prawie to samo co już wybrana pozycja (np. trzy „30x30 Fitness Village”): mocna kara, żeby lista nie była jednym tematem
      const tw = new Set(words(r.item.rawTitle ?? r.item.title));
      const twin = out.some((o) => words(o.item.rawTitle ?? o.item.title).filter((w) => tw.has(w)).length >= 2);
      const s = r.score * Math.pow(0.7, over) * (twin ? 0.4 : 1);
      if (s > bestScore) { bestScore = s; best = k; }
    });
    const r = rest.splice(best, 1)[0];
    perCat[r.item.catKey] = (perCat[r.item.catKey] ?? 0) + 1;
    out.push({ item: r.item, score: bestScore, why: explain(profile, r, interests, ctx, cold) });
  }
  // 10.12.2026 (Bartosz, praca MSAI-631 „Bias in AI/HCI Interfaces”): „For you” bez bańki – 1–2 karty z kategorii, których
  // użytkownik jeszcze nie oglądał ani nie wybrał (najbliższe w czasie / najbliżej), z jawnym powodem „Something different”.
  const explore = cold ? 0 : Math.min(2, Math.floor(max / 3));
  if (explore > 0) {
    const seen = new Set(out.map((o) => o.item.key));
    const fresh = scored
      .filter((s) => !seen.has(s.item.key) && s.catFit === 0 && !(profile.cats[s.item.catKey] > 0) && timeFit(s.item, now) > 0)
      .map((s) => {
        const near = s.item.km == null ? 0.4 : s.item.km <= 5 ? 1 : s.item.km <= 15 ? 0.7 : s.item.km <= 40 ? 0.35 : 0.1;
        return { s, v: 0.6 * timeFit(s.item, now) + 0.25 * near + 0.15 * (s.item.free ? 1 : 0) };
      })
      .sort((a, b) => b.v - a.v || a.s.item.key.localeCompare(b.s.item.key));
    const cats = new Set<string>();
    const picks: Rec[] = [];
    for (const f of fresh) {
      if (picks.length >= explore) break;
      if (cats.has(f.s.item.catKey)) continue;
      cats.add(f.s.item.catKey);
      const label = ctx.catLabel ? ctx.catLabel(f.s.item.catKey, f.s.item) : f.s.item.catKey;
      picks.push({ item: f.s.item, score: f.v, why: `Something different: ${label}` });
    }
    if (picks.length) {
      // zastępują ostatnie pozycje, żeby lista nie urosła; stoją na miejscach 3 i 6 (nie na końcu, gdzie nikt nie przewija)
      const keep = out.slice(0, Math.max(0, max - picks.length));
      [2, 5].slice(0, picks.length).forEach((pos, k) => keep.splice(Math.min(pos, keep.length), 0, picks[k]));
      return keep;
    }
  }
  return out;
}

function explain(p: Profile, r: { item: Item; cos: number; catFit: number }, interests: Set<string>, ctx: Ctx, cold: boolean): string {
  const i = r.item;
  const parts: string[] = [];
  if (!cold) {
    // najbliższa polubiona pozycja: ta sama kategoria i wspólne słowo w tytule
    const mine = new Set(words(i.rawTitle ?? i.title));
    const sim = p.liked.find((l) => l.key !== i.key && l.cat === i.catKey && words(l.title).some((w) => mine.has(w)))
      ?? (r.cos > 0.6 ? p.liked.find((l) => l.key !== i.key && l.cat === i.catKey) : undefined);
    const label = ctx.catLabel ? ctx.catLabel(i.catKey, i) : i.catKey;
    if (sim) parts.push(`Similar to ${sim.title.length > 34 ? `${sim.title.slice(0, 32)}…` : sim.title}`);
    else if (interests.has(i.catKey)) parts.push(`Your pick: ${label}`);
    else if (r.catFit >= 0.3) parts.push(`Because you viewed ${label}`);
    else parts.push('Based on what you viewed');
  } else parts.push('Popular pick');
  if (i.endsSoon) parts.push('ends soon');
  if (i.free) parts.push('free');
  if (i.km != null && i.km <= 5) parts.push('near you');
  return parts.slice(0, 3).join(' · ');
}
