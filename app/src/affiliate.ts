// 24.12.2026 (Bartosz: „Włącz linki partnerskie teraz”): linki Platinumlist otwieramy z kodem partnerskim.
// Zamiana dopiero przy kliknięciu – w bazie zostają zwykłe adresy (duplikaty, kontrola linków i API ich używają).
// Ta sama reguła na stronie: aff() w bot/site_pages.py. Wyłączenie: AFF_REF = ''.
const AFF_REF = 'mzjhmgi';
const PL = /^https?:\/\/(?:(?!queue\.)[a-z0-9-]+\.)?platinumlist\.net\/(?!aff(?:[/?]|$))/i;

export function affiliateUrl(url: string): string {
  if (!AFF_REF || !PL.test(url)) return url;
  // wzór z maila Platinumlist: adres bez kodowania; kodujemy tylko, gdy ma własne parametry
  return `https://platinumlist.net/aff/?ref=${AFF_REF}&link=${/[?&#]/.test(url) ? encodeURIComponent(url) : url}`;
}
