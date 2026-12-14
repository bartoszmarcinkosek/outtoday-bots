// „Tell a friend” (13.12.2026, Bartosz: „ok”): mała ikona w nagłówku + jednorazowa propozycja po zapisaniu 3. karty.
// Bez śledzenia: nie wiemy, komu ktoś wysłał link. Liczymy tylko anonimowo, że udostępnienie zostało otwarte.
export const APP_STORE_URL = 'https://apps.apple.com/app/id6837590273';
export const PLAY_URL = 'https://play.google.com/store/apps/details?id=ae.outtoday.app';
export const INVITE_KEY = 'outtoday.invite.v1';
export const INVITE_AFTER_FAVS = 3;
// 14.12: linki do sklepów działają dopiero po wydaniu (19.12) – do tego czasu ikona i propozycja ukryte.
export const INVITE_FROM = Date.UTC(2026, 11, 19, 12, 0); // 19.12 16:00 Dubaj
export function inviteOpen(now: number = Date.now()): boolean { return now >= INVITE_FROM; }

export function inviteContent(os: string): { message: string; url?: string } {
  const lead = 'OutToday – everything on today in the UAE: events, deals and places. Free, no account, no ads.';
  if (os === 'ios') return { message: `${lead}\n\niPhone: ${APP_STORE_URL}\nAndroid: ${PLAY_URL}` };
  return { message: `${lead}\n\nAndroid: ${PLAY_URL}\niPhone: ${APP_STORE_URL}` };
}

// Propozycja pokazuje się raz w życiu apki: przy dojściu do INVITE_AFTER_FAVS zapisanych kart, gdy jeszcze jej nie było.
export function shouldOfferInvite(favsBefore: number, favsAfter: number, alreadyOffered: boolean): boolean {
  return !alreadyOffered && favsBefore < INVITE_AFTER_FAVS && favsAfter >= INVITE_AFTER_FAVS;
}
