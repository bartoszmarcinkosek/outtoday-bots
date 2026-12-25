// 24.12.2026 (Bartosz: „Włącz linki partnerskie teraz”): linki Platinumlist otwieramy z kodem partnerskim.
// Zamiana dopiero przy kliknięciu – w bazie zostają zwykłe adresy (duplikaty, kontrola linków i API ich używają).
// Ta sama reguła na stronie: aff() w bot/site_pages.py. Wyłączenie: AFF_REF = ''.
const AFF_REF = 'mzjhmgi';
const PL = /^https?:\/\/(?:(?!queue\.)[a-z0-9-]+\.)?platinumlist\.net\/(?!aff(?:[/?]|$))/i;

// 24.12.2026 (Bartosz: konta zatwierdzone, wzory linków z paneli): Viator i GetYourGuide – parametry dopisywane do adresu wycieczki.
// Wyłączenie: usunąć wpis z PARAMS.
const PARAMS: [RegExp, string][] = [
  [/^https?:\/\/(?:www\.)?viator\.com\//i, 'pid=P00340158&mcid=42383&medium=link&medium_version=selector&campaign=outtoday-app'],
  [/^https?:\/\/(?:www\.)?getyourguide\.com\//i, 'partner_id=BTTHXDR&utm_medium=online_publisher&cmp=outtoday-app'],
  // 25.12.2026: Tiqets – sitebrand z panelu (Tools → API), ten sam w linkach z ich API
  [/^https?:\/\/(?:www\.)?tiqets\.com\//i, 'partner=outtoday_advertising_services-192557'],
];

export function affiliateUrl(url: string): string {
  for (const [re, q] of PARAMS) {
    if (!re.test(url)) continue;
    if (/[?&](?:pid|partner_id|partner)=/i.test(url)) return url;
    const [base, hash] = url.split('#');
    return base + (base.includes('?') ? '&' : '?') + q + (hash ? '#' + hash : '');
  }
  if (!AFF_REF || !PL.test(url)) return url;
  // wzór z maila Platinumlist: adres bez kodowania; kodujemy tylko, gdy ma własne parametry
  return `https://platinumlist.net/aff/?ref=${AFF_REF}&link=${/[?&#]/.test(url) ? encodeURIComponent(url) : url}`;
}
