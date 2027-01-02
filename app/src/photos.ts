// Zdjęcia kategorii na kartach (wygenerowane w Canvie, nasze). Zasady:
// 0) konkretne miejsce (Burj Khalifa, Louvre, Miracle Garden...) ma pierwszeństwo,
// 1) rodzaj eventu po słowach w tytule (rower → rower, bieg → bieganie...), 2) inaczej kategoria,
// 3) zdjęcia z widokiem konkretnego miasta tylko dla tego miasta, 4) ten sam wpis = zawsze to samo zdjęcie,
// 5) sąsiednie karty dostają różne wersje, gdy jest z czego wybierać.
import { Item } from './logic';
import { PHOTO_OFF } from './photoOff';
import { PHOTO_SERIES } from './photoSeries.gen';
import { PHOTO_REVIEWED_AT } from './photoReview';
import { PHOTO_CITY, PHOTO_CREDIT, PHOTO_FILES, PHOTO_NAMES, PHOTO_URL } from './photos.gen';
import { REMOTE_PHOTOS, RemotePhoto } from './photos_remote.gen';

// Zdjęcia z Unsplash (photos/unsplash.txt): aplikacja ładuje je z Unsplash, nie z paczki (wymóg Unsplash API).
// Dostają numery od 900001, więc działają z tymi samymi zasadami co zdjęcia w paczce (nazwa = klucz-numer).
// Konkretne miejsca (lm_*): gdy jest prawdziwe zdjęcie z Unsplash, zdjęcia z AI tego miejsca nie są już pokazywane.
// Zdjęcia wyłączone bez usuwania plików (nie pasują / spoza ZEA / słabe). Na górze, bo korzysta z tego blok startowy poniżej.
const DISABLED = new Set([
  'family-4',  // 31.12: sosna, trawa i ocean – nie wygląda jak ZEA, trafiało do sal zabaw i starego miasta
  'lm_jebel_jais-31',  // 23.12: czerwona tablica z napisem i kodem QR zamiast góry
  'nye-40',  // 22.12.2026: panorama Hongkongu przy kartach z ZEA – kontrola AI odrzuciła ją 11 razy, więc zdjęcie znika na stałe
  'xmas-60',  // przegląd 16.12: ludzie w płaszczach i szalikach, europejski jarmark – nie klimat ZEA
  'lm_qasr_al_watan-1',  // przegląd 16.12: wymyślony budynek (AI) zamiast Qasr Al Watan; jest prawdziwe zdjęcie -11
  'ladies_night-91',  // tester 16.12: zasada skromnego ubioru (7.12) – odkryte ramiona i nogi
  'ladies_night-92',  // tester 16.12: mężczyzna na pierwszym planie – była na 12 kartach „Ladies' Night”
  'lm_louvre-13',  // tester A 14.12: zdalne zdjęcie „kartonowe pudło na betonowej podłodze” przy Luwrze
  // 7.12 Aga: food trucki z ludźmi w czapkach i kurtkach – nie klimat ZEA
  'food-6',
  // 7.12 Bartosz: reguła jakości – temat ledwo widać (piasek/niebo/woda), mgła, pod światło, powtórzone ujęcie
  'camel-30', 'camel-31', 'camel-4', 'desert-4', 'kitesurf-2', 'lm_downtown-31', 'lm_jebel_jais-30', 'lm_p_1484-30', 'lm_p_abra_creek-30', 'lm_p_emirates_bio_farm-30', 'lm_v_anantara_mina-30', 'lm_v_hampton_marjan-30', 'lm_v_tulum-30', 'mangrove-31', 'rally-4',
  // 7.12 Julka: do wymiany – drzwi z cieniem fotografującej zamiast uliczki; ciemna gablota zamiast przypraw
  'lm_p_hindi_lane-31', 'lm_p_spice_souk-31',
  // 7.12 Bartosz: zasada skromnego ubioru – odkryte ramiona/plecy, sukienki na ramiączkach
  'ladies_night-3', 'ladies_night-6', 'ladies_night-7', 'ladies_night-9', 'ladies_night-40', 'ladies_night-50', 'ladies_night-51', 'ladies_night-52',
  // 8.12 przegląd słabych zdjęć (Bartosz: „obejrzyj porządnie”): tramwaj zamiast galerii, ucięty kadłub łodzi, plaża zamiast wioski
  'lm_p_alserkal_avenue-3', 'lm_p_zayed_national_museum-2', 'lm_heritage_village_ad-3', 'lm_heritage_village_ad-6',
  'lm_p_al_bateen_beach-2', 'lm_p_al_qasba-2', 'lm_p_masdar_park-1', 'lm_p_abra_creek-5', 'talk-50',  // prześwietlony zachód; krzywy kadr z krzesłami; puste niebo
  // 2.12 Julka: golf-1 (góry – w Dubaju ich nie ma), science-1 (widać dziecko)
  'golf-1', 'science-1',
  'motorsport-2',  // 3.12 Bartosz: prototyp wyścigowy (LMP) to nie F1
  'lm_p_eastern_mangroves_boardwalk-3', 
  // 4.12 Bartosz: szare, same trawy/krzaki, mgła i duplikaty – nie zachęcają
  'lm_al_majaz-2', 'lm_khorfakkan_beach-3', 'lm_khorfakkan_beach-4', 'lm_p_al_bateen_beach-1', 'lm_p_al_gurm_corniche_park-1', 'lm_p_al_khan_beach-1', 'lm_p_al_marmoom_desert_conservati-1', 'lm_p_al_qudra_cycle-1', 'lm_p_al_qudra_cycle-2', 'lm_p_al_qudra_lakes-1', 'lm_p_al_qurm_kalba-1', 'lm_p_al_qurm_kalba-2', 'lm_p_al_wathba_wetland_reserve-1', 'lm_p_al_zorah_nature_reserve-1', 'lm_p_bida_bint_saud-1', 'lm_p_eastern_mangroves_boardwalk-1', 'lm_p_eastern_mangroves_boardwalk-2', 'lm_p_eastern_mangroves_boardwalk-3', 'lm_p_etihad_museum-1', 'lm_p_fili_fort-1', 'lm_p_fossil_rock-1', 'lm_p_fossil_rock-2', 'lm_p_hudayriyat-1', 'lm_p_jebel_hafit_desert_park-1', 'lm_p_jebel_hafit_desert_park-2', 'lm_p_khor_kalba_mangrove-1', 'lm_p_khor_kalba_mangrove-2', 'lm_p_khor_kalba_mangrove-3', 'lm_p_manarat-2', 'lm_p_mangrove_national_park-2', 'lm_p_mirfa-1', 'lm_p_mirfa-2', 'lm_p_quranic_park-1', 'lm_p_reem_central-1', 'lm_p_ritz_al_wadi-1', 'lm_p_ritz_al_wadi-30', 'lm_p_saqr_park-1', 'lm_p_souq_al_jubail-1', 'lm_p_tel_moreeb-1', 'lm_p_uaq_mangrove-2', 'lm_p_wadi_wurayah_national_park-2', 'lm_saadiyat-7', 'lm_suhub-4', 'lm_yas-4', 'lm_yas_marina_circuit-2', 'lm_yas_marina_circuit-4', 'dance_ladies-1', 'nightlife-80', 'ladies_night-5', 'dolphin-2', 'theatre-4', 'kids_art-1', 'souk-4', 'exhibition-2', 'snow-2', 'market-4', 'workshop-1', 'cricket-4', 'books-3', 'souk-3', 'museums-4', 'orchestra-1', 'nationalday-2', 'carshow-1', 'workshop-2', 'dolphin-1', 'sportscreen-1', 'museums-3', 'petting-1', 'chocolate-1', 'diving-1', 'sushi-1', 'crab-1', 'wreath-1', 'football-2', 'music_camp-1', 'nightlife-4', 'theatre-3', 'triathlon-1', 'murals-1', 'horse-2', 'bee_garden-1', 'carpets-1', 'daytrips-3', 'daytrips-2', 'skatepark-1', 'shelter-3', 'active-2', 'shelter-1', 'pizza_beer-1', 'xmas-31', 'xmas-33', 'xmas-30', 'xmas-32', 'xmas-35', 'happy_hour-31', 'orchestra-2', 'nightlife-80', 'books-4', 'parks-1', 'parks-2', 'parks-3', 'lm_p_hili_archaeological_park-2', 'lm_p_masfout_castle-4', 'lm_p_masfout_castle-5', 'lm_suhub-30', 'lm_p_la_perle-2', 'lm_p_la_perle-30',
  'beaches-2', 'golf-2', 'market-3', 'attractions-2', 'lm_p_seaworld_yas_island-1', 'lm_p_mina_market-1',  // 4.12 przegląd miejsc: różowa szara plaża, wózki golfowe, europejski jarmark, szara kolejka, flamingi z wężem, szyld
  'festivals-2', 'family-3', 'happy_hour-60', 'ladies_night-60', 'ladies_night-61',  // 4.12 Bartosz: logo Aperol na kieliszku
  'nationalday-1',  // 3.12 Bartosz: flaga na nocnym niebie – prawie czarna miniaturka
  // 1.12 Julka: souk-1/2 wyglądają na AI – zastąpione prawdziwymi souk-3/4 (Unsplash)
  'souk-1', 'souk-2',
  // przegląd 30.11: xmas-5 to ten sam obraz co xmas-30 (powtórka)
  'xmas-5',
  'ladies_night-8', 'night_out-2', 'sport-2', 'lm_p_kalba_gardens-1', 
  // AI 30.11: twarze graczy jako białe plamy (zniekształcony obraz)
  'boardgames-2',
 
  // zgłoszenia Julki 29.11: Mirfa – słabe zdjęcia (pomost, trzciny), Reem Central Park – ciemne wieżowce zamiast parku
  'lm_p_mirfa-1', 'lm_p_mirfa-2', 'lm_p_reem_central-1',
 
  // Jumeirah Mosque: zdalne zdjęcie z Unsplash opisane jako „biały budynek z dwiema wieżami i krzyżem” (kościół?) – zostaje zdjęcie z Wikimedia (tester A 30.11)
  'lm_p_jumeirah_mosque-1',
  // happy hour: europejskie miasteczka na wzgórzu nad morzem (wygląda jak Włochy, nie UAE) – zgłoszenie właściciela 28.11
  'happy_hour-3', 'happy_hour-4',
  // przegląd wszystkich obrazów AI 29.11 („może być AI, ale z Emiratów”): panoramy Nowego Jorku, wybrzeże Amalfi, europejskie parki,
  // azjatycka uliczka w deszczu, Mikołaj w śniegu, meksykański taniec, sprzątanie plaży w kurtkach
  // prawdziwe zdjęcia spoza ZEA albo słabe (przegląd 402 prawdziwych zdjęć 29.11): kort przy kościele w Anglii, paralotnia nad Europą, joga w Oregonie,
  // basen w tropikach, kajak w lesie, golf w Tajlandii, szyld klubu z Nowego Orleanu; krzywy kadr, ciemne nocne plaże, powtórki
  // porządna kontrola 29.11: napis „@dubaisafari” na pół zdjęcia, twarze ludzi w kolejce górskiej, ciemne nocne zdjęcie mostu
  'lm_p_dubai_safari-1', 'lm_p_motiongate_dubai-1', 'lm_p_hudayriyat-2',
  // panorama jak Manhattan za oknem; gotycka katedra; mecz koszykówki i mówca na scenie (prawdziwa osoba) przy koncertach w Coca-Cola Arena
  'breakfast-5', 'carols-1', 'lm_coca_cola_arena_in-3', 'lm_coca_cola_arena_in-4',
  // 2.12: golf-2 to teraz PRAWDZIWE zdjęcie (wózki golfowe, bez gór) – nie wyłączać, inaczej turnieje golfowe zostają bez zdjęcia
  // 2.12 Julka: ryba na wadze (Mina Zayed) – do zmiany
  'fishmarket-1',
  // 3.12 przegląd wszystkich prawdziwych zdjęć pod kątem WYGLĄDU (nie tylko miejsca): nudne/szare/ciemne kadry, zbliżenia jedzenia,
  // same dłonie, twarz dziecka, kolejki i barierki, puste sale – wyłączone
  'lm_p_safa_park-2', 'lm_p_hili_archaeological_park-2',
  'lm_louvre_in-12', 'lm_louvre_in-13',  // 3.12: szare schody w Luwrze po przycięciu – nudne, są lepsze zdjęcia Luwru
  // 3.12 przegląd zdjęć z Canvy: twarze dzieci (Mikołaj, malowanie twarzy, piknik, laboratorium, kulki, bieg dzieci, motyle), same dłonie (garncarstwo, tkanie, planszówki), plama tuszu, szara panorama Reem
  'santa-1', 'santa-3', 'facepaint-1', 'family-2', 'kids-2', 'kids-3', 'running_kids-1', 'butterfly-1',
  'classes-1', 'studios-1', 'weaving-1', 'boardgames-1', 'culture-5', 'lm_reem-2',  // zamienniki też słabe (po przycięciu: alejka / ściana z bliska)
  'attractions-4', 'dance-2', 'improv-1', 'lm_jebel_jais-5', 'lm_khorfakkan_beach-3',
  'lm_khorfakkan_beach-4', 'lm_jazeera_hamra-3', 'lm_heritage_village_ad-1', 'lm_p_ajman_fish_market-1', 'lm_p_al_khan_beach-1',
  'lm_p_al_marmoom_desert_conservati-1', 'lm_p_al_qassimi_palace-1', 'lm_p_al_qudra_cycle-2', 'lm_p_al_qurm_kalba-1', 'lm_p_al_qurm_kalba-2',
  'lm_p_al_wathba_wetland_reserve-1', 'lm_p_bida_bint_saud-1', 'lm_p_dalma-1', 'lm_p_dubai_safari-3', 'lm_p_eastern_mangroves_boardwalk-2',
  'lm_p_emirates_park_zoo-1', 'lm_p_enam-3', 'lm_p_etihad_museum-1', 'lm_p_fili_fort-1', 'lm_p_fossil_rock-2',
  'lm_p_hili_archaeological_park-1', 'lm_p_hindu_temple_dubai-1', 'lm_p_khor_kalba_mangrove-1', 'lm_p_khor_kalba_mangrove-3', 'lm_p_kalba_bird_of_prey_centre-1',
  'lm_p_love_lake-1', 'lm_p_manarat-1', 'lm_p_manarat-2', 'lm_p_masafi_market-1', 'lm_p_quranic_park-1',
  'lm_p_safa_park-1', 'lm_p_saqr_park-1', 'lm_p_solar_park-1', 'lm_p_tel_moreeb-1', 'lm_p_uaq_mangrove-2',
  'lm_p_umm_al_quwain_fort_and_museu-1', 'lm_p_world_islands-1', 'lm_rak_museum-33', 'lm_sharjah_water-2', 'lm_suhub-3',
  'lm_suhub-4', 'lm_yas-4', 'lunch-30', 'studios-2', 'talk-2',
  'padel-2', 'flying-2', 'yoga-2', 'staycation-3', 'nature-2', 'jazz-2', 'lm_p_khor_kalba_fort-3', 'lm_p_hudayriyat-1', 'lm_p_al_bateen_beach-1', 'lm_p_masfout_castle-4', 'lm_p_masfout_castle-5',
  'dinner-2', 'happy_hour-6', 'lunch-3', 'cinema-2', 'staycation-4', 'parks-4', 'festivals-4', 'food-3', 'santa-2', 'culture-3', 'community-2', 'community-4',
  'lm_etihad_arena-1', 'lm_etihad_arena-2', 'lm_dubai_opera-1', 'lm_saadiyat-4', 'lm_yas-1',
  // amfiteatr Khor Fakkan: AI dorysowało wodospad i inną bryłę (zgłoszenie Agi 27.11)
  'lm_khorfakkan_amph-1', 'lm_khorfakkan_amph-2',
  // Al Marjan Island: AI narysowało wyspy innego kształtu (zgłoszenie właściciela 27.11)
  'lm_marjan-1',
  // padel-2: korty przed europejskim kamiennym budynkiem (nie wygląda jak ZEA); al_dhaid_fort-2: plac budowy z gruzem (tester A 29.11)
  'padel-2', 'lm_p_al_dhaid_fort-2',
  // kontrola 29.11: ten sam plik z Wikimedia trafił do dwóch różnych miejsc (Al Gurm Corniche Park i Eastern Mangroves) – nie wiadomo, które to
  'lm_p_al_gurm_corniche_park-1', 'lm_p_eastern_mangroves_boardwalk-1']);
// Wymiana zdjęć (Bartosz 30.11: „wymień”): stare zdjęcie znika dopiero, gdy nowe jest już w apce – do tego czasu karty mają stare.
const REPLACED: [string, string][] = [['concert-3', 'concert-6'], ['concert-4', 'concert-7'], ['concert-5', 'concert-8'], ['xmas-3', 'xmas-6'],
  ['xmas-4', 'xmas-7'], ['lm_nyuad-2', 'lm_nyuad-3'], ['lm_coca_cola_arena_in-2', 'lm_coca_cola_arena_in-5']];
{
  const have = new Set(PHOTO_NAMES.values());
  for (const [oldN, newN] of REPLACED) if (have.has(newN)) DISABLED.add(oldN);
}
// 2.12: kopia pul sprzed filtrów (własne/prawdziwe) – ręcznie wybrane zdjęcie (PHOTO_PICK) zawsze się znajdzie
const ORIG_FILES: Record<string, number[]> = Object.fromEntries(Object.entries(PHOTO_FILES as Record<string, number[]>).map(([k, v]) => [k, [...v]]));
export const REMOTE = new Map<number, RemotePhoto>();
{
  const F = PHOTO_FILES as Record<string, number[]>;
  const fresh = new Set<string>();
  REMOTE_PHOTOS.forEach((r, i) => {
    // 30.11: wyłączone zdjęcie z serwera nie wypiera innych zdjęć tego miejsca (Jumeirah Mosque zostawała z ikonką)
    if (DISABLED.has(r.name)) return;
    const id = 900001 + i;
    const key = r.name.replace(/-\d+$/, '');
    REMOTE.set(id, r);
    PHOTO_NAMES.set(id, r.name);
    if (key.startsWith('lm_') && !fresh.has(key)) { F[key] = (F[key] ?? []).filter(isOwn); fresh.add(key); }  // własne zdjęcia zostają
    (F[key] ??= []).push(id);
  });
  // Konkretne miejsca (lm_*): gdy jest choć jedno prawdziwe zdjęcie (Wikimedia/Openverse z podpisem albo Unsplash),
  // zdjęcia z AI tego miejsca nie są pokazywane (zgłoszenie Agi 28.11: Luwr dostawał wymyśloną galerię z obrazami olejnymi).
  for (const key of Object.keys(F)) {
    if (!key.startsWith('lm_')) continue;
    const real = F[key].filter((f) => (PHOTO_CREDIT.has(f) || REMOTE.has(f)) && !DISABLED.has(PHOTO_NAMES.get(f) ?? ''));  // wyłączone zdjęcie nie chowa pozostałych
    if (real.length && real.length < F[key].length) F[key] = real;
  }
  // Własne zdjęcia (z serwera: Julka, Aga, właściciel – podpis pusty albo „by …”) mają pierwszeństwo przed Unsplash, Wikimedia i AI
  // (Bartosz 29.11). Konkretne miejsce: wystarczy jedno własne. Kategoria: od 3 własnych, żeby sąsiednie karty się nie powtarzały.
  for (const key of Object.keys(F)) {
    if (!key.startsWith('lm_')) continue;  // kategorie: niżej, po ONLY_IF (własne zdjęcia z warunkiem nie mogą chować reszty)
    const own = F[key].filter(isOwn);
    if (own.length && own.length < F[key].length) F[key] = own;
  }
}

/** Własne zdjęcie (serwer OutToday: Julka, Aga, właściciel): podpis pusty albo „by …”. */
function isOwn(f: number): boolean { const c = PHOTO_CREDIT.get(f); return c !== undefined && (c === '' || c.startsWith('by ')); }

const UTM = 'utm_source=outtoday&utm_medium=referral';
/** Źródło obrazka dla <Image>: plik z paczki albo adres Unsplash (mała wersja na kartę, duża w szczegółach). */
export function photoSource(photo: number, big: boolean): number | { uri: string } {
  const u = PHOTO_URL.get(photo);  // 30.11: zdjęcie z naszego serwera (Cloudflare R2) zamiast z paczki apki
  if (u) return { uri: big ? u.full : u.card };
  const r = REMOTE.get(photo);
  if (!r) return photo;
  const crop = r.crop === 'center' ? '' : `&crop=${r.crop}`;
  return { uri: big ? `${r.raw}&w=1080&q=80&fm=jpg&fit=max` : `${r.raw}&w=200&h=300&fit=crop${crop}&q=70&fm=jpg` };
}
/** Podpis zdjęcia z Unsplash z linkami (wymóg Unsplash): autor i strona Unsplash. */
export function remoteCredit(photo: number): { author: string; authorUrl: string; unsplashUrl: string } | null {
  const r = REMOTE.get(photo);
  return r ? { author: r.author, authorUrl: `${r.authorUrl}?${UTM}`, unsplashUrl: `https://unsplash.com/?${UTM}` } : null;
}

// Klucz 'community' miesza zdjęcia: gra planszowa / spotkanie w kawiarni oraz sprzątanie plaży (community-2, -4).
// Sprzątanie tylko dla akcji sprzątania; gry planszowe tylko zdjęcie z grą (zgłoszenie 27.11.2026: sprzątanie plaży przy grach w Luwrze).
{
  const byName = (re: RegExp) => (PHOTO_FILES.community ?? []).filter((f) => re.test(PHOTO_NAMES.get(f) ?? ''));
  const clean = new Set([...byName(/^community-(2|4)$/)]);
  (PHOTO_FILES as Record<string, number[]>).cleanup = [...clean];
  (PHOTO_FILES as Record<string, number[]>).boardgames ??= byName(/^community-1$/);
  (PHOTO_FILES as Record<string, number[]>).community = (PHOTO_FILES.community ?? []).filter((f) => !clean.has(f));
}
// Tester A 28.11: pojedyncze pliki z puli jako własne klucze (oferty z konkretnym jedzeniem dostawały zdjęcie innego dania)
{
  const pick = (key: string, re: RegExp) => Object.values(PHOTO_FILES).flat().filter((f) => re.test(PHOTO_NAMES.get(f) ?? ''));
  const F = PHOTO_FILES as Record<string, number[]>;
  F.pubfood ??= [...new Set(pick('happy_hour', /^happy_hour-7$/))];   // piwo i skrzydełka w pubie: wings, burgery, slidery
  F.seafood ??= [...new Set(pick('dinner', /^dinner-3$/))];          // owoce morza na tarasie
  F.brunch_asian ??= [...new Set(pick('brunch', /^brunch-10$/))];
  F.cropfarm_plants ??= [...new Set(pick('cropfarm', /^cropfarm-1$/))];  // szklarnia z grządkami
  F.brunch_seafood ??= [...new Set(pick('brunch', /^brunch-(1|3)$/))];  // bufety z owocami morza (kontrola 29.11)    // azjatycki brunch (dim sum)
  // tester B 28.11: Mixology Class (Ritz-Carlton) dostawała biuro z laptopami (classes-2) – lekcja drinków = bar z koktajlami
  F.day_pass_desert ??= [...new Set(pick('day_pass', /^day_pass-8$/))]; // basen wśród wydm
  F.cocktails ??= [...new Set(pick('happy_hour', /^happy_hour-1$/))];
  F.japanese ??= [...new Set(pick('dinner', /^dinner-8$/))];
  // 29.11: nowe z Canvy – sushi (dinner-10), kuchnia azjatycka (dinner-11), meksykańska (dinner-13)
  F.japanese = [...new Set([...(F.japanese ?? []), ...pick('dinner', /^dinner-10$/)])];
  F.asian ??= [...new Set(pick('dinner', /^dinner-11$/))];
  F.mexican ??= [...new Set(pick('dinner', /^dinner-13$/))];         // sushi / bento (Sushi Sunday w Cargo dostawał stek z makaronem)
  F.indian ??= [...new Set(pick('dinner', /^dinner-7$/))];           // Indian Lunch (Centro Sharjah) dostawał rybę
  // kontrola 28.11 (wieczór): pizza/makaron dostawały stek, „Arabic Night” stek, dim sum w Hutong sałatkę, karaoke pub z zespołem
  F.italian ??= [...new Set(pick('italian', /^italian-\d+$/))];
  // 29.11 – mniej ikonek: wystawy sztuki, obchody Święta Narodowego, obozy i warsztaty dla dzieci, koszykówka
  F.exhibition ??= [...new Set([...pick('culture', /^culture-(1|2|4)$/), ...pick('artfair', /^artfair-1$/), ...pick('museums', /^museums-2$/)])];
  F.nationalday ??= [...new Set(pick('festivals', /^festivals-1$/))];
  F.kids_camp ??= [...new Set(pick('kids', /^kids-3$/))];
  // 29.11: kolędy – jedyny plik carols-1 (kościół) wyłączony; chór na scenie + choinka wieczorem. Warsztaty – do czasu workshop-1 z Canvy: zajęcia plastyczne
  F.carols = [...new Set([...(F.carols ?? []), ...pick('choir', /^choir-1$/), ...pick('xmas', /^xmas-[36]$/)])];
  F.fight ??= [...new Set(pick('sport', /^sport-4$/))];  // ring – tylko walki (plansze 29.11: fight night dostawał stadion i kort)
  F.basketball ??= [...new Set(pick('sport', /^sport-2$/))];      // pizza i makaron w ZEA (dinner-6 = Florencja – nie używać, uwaga Bartosza 29.11)
  F.arabic_food ??= [...new Set(pick('dinner', /^dinner-(5|31|32|33|34|35)$/))];  // + zdjęcia Agi i Julii (29.11)      // meze, kebaby, chleb (wieczór)
  F.dimsum ??= [...new Set(pick('lunch', /^lunch-5$/))];             // koszyczki dim sum
  F.karaoke ??= [...new Set(pick('night_out', /^night_out-5$/))];    // śpiewanie karaoke
  // Aga 28.11: karta Al Fahidi Historical Neighbourhood ma w opisie wieże wiatrowe – tylko zdjęcia z wieżą
  F.lm_corniche_ad ??= [...new Set(pick('lm_corniche', /^lm_corniche-\d+$/))];  // promenada i plaża Corniche w Abu Zabi (przegląd miejsc 29.11)
F.lm_louvre_kayak ??= [...new Set(pick('lm_louvre', /^lm_louvre-\d+$/))];   // kajaki przy Luwrze: Luwr od strony wody, nie namorzyny
F.lm_al_fahidi_wt ??= [...new Set(pick('lm_al_fahidi', /^lm_al_fahidi-(2|3|4|10|13)$/))];
}

// Konkretne miejsca (najważniejsze): event/miejsce/oferta w tym miejscu dostaje zdjęcie tego miejsca (klucz lm_*).
// Sprawdzane w tytule i w miejscu. Działa dopiero, gdy jest plik assets/photos/lm_<nazwa>-<n>.jpg.
const LANDMARKS: [RegExp, string][] = [
  // 30.11 partia 19: nowe miejsca z list urzędów turystyki (zdjęcia obejrzane na arkuszach)
  [/mangrove national park/i, 'lm_p_mangrove_national_park'],
  [/fossil rock/i, 'lm_p_fossil_rock'],
  [/jebel faya|faya palaeolandscape/i, 'lm_p_jebel_faya'],  // 2.12: prawdziwe zdjęcie (Wikimedia, David Joseph Esola CC BY-SA)
  [/al noor mosque/i, 'lm_p_al_noor_mosque'],
  [/flying saucer/i, 'lm_p_flying_saucer'],
  [/souq al jubail/i, 'lm_p_souq_al_jubail'],
  [/al qa?ss?imi palace/i, 'lm_p_al_qassimi_palace'],
  [/hatta heritage village/i, 'lm_p_hatta_heritage_village'],
  [/fili fort/i, 'lm_p_fili_fort'],
  [/moreeb/i, 'lm_p_tel_moreeb'],
  [/arabia.?s wildlife/i, 'lm_p_arabias_wildlife'],
  [/al qurm protected/i, 'lm_p_al_qurm_kalba'],
  [/wadi shees/i, 'lm_p_wadi_shees'],
  [/shees village/i, 'lm_p_shees'],
  [/al khan beach/i, 'lm_p_al_khan_beach'],
  [/sustainability pavilion|^terra\b/i, 'lm_p_terra'],
  [/burj khalifa|at the top\b|dubai fountain/i, 'lm_burj_khalifa'],
  [/^kayak\w* at louvre abu dhabi$/i, 'lm_louvre_kayak'],
  [/^corniche (promenade|beach)\b.*/i, 'lm_corniche_ad'],
  [/louvre/i, 'lm_louvre'],
  [/miracle garden/i, 'lm_miracle_garden'],
  // prawdziwe zdjęcia konkretnych miejsc (Wikimedia/Openverse, 27.11)
  [/Al Jahili Fort/i, 'lm_p_al_jahili_fort'],
  [/dubai desert conservation/i, 'lm_p_dubai_desert_conservation_re'],
  [/hili archaeological/i, 'lm_p_hili_archaeological_park'],
  [/Al Ain Palace Museum/i, 'lm_p_al_ain_palace_museum'],
  [/motiongate/i, 'lm_p_motiongate_dubai'],
  [/sharjah fort|al hisn sharjah/i, 'lm_p_sharjah_fort_al_hisn'],
  [/ras al khor/i, 'lm_p_ras_al_khor_wildlife_sanctua'],
  [/coins? museum/i, 'lm_p_coins_museum'],  // Coins Museum, Al Fahidi – zdjęcie od Agi (28.11)
  // 28.11 partia 10: prawdziwe zdjęcia miejsc z Places (Wikimedia Commons)
  // zdjęcia od Agi (28.11)
  [/al wadi desert/i, 'lm_p_ritz_al_wadi'],
  [/^la perle\b|la perle by dragone/i, 'lm_p_la_perle'],
  [/al hamra golf/i, 'lm_p_al_hamra_golf'],
  [/khor ?fakkan old souq|old souq khor ?fakkan/i, 'lm_p_khorfakkan_old_souq'],
  [/the view at the palm/i, 'lm_p_view_palm'],
  // 28.11 partia 12
  [/^sunset beach\b(?! club)|sunset beach (jumeirah|dubai)/i, 'lm_p_sunset_beach'],
  [/khor kalba mangrove/i, 'lm_p_khor_kalba_mangrove'],
  [/^(?!.*water ?park).*(legoland dubai|^legoland\b)/i, 'lm_p_legoland'],
  [/dubai autodrome/i, 'lm_p_autodrome'],
  [/^masdar park/i, 'lm_p_masdar_park'],
  [/mirfa (public )?beach/i, 'lm_p_mirfa'],
  [/hero balloon/i, 'lm_p_hero_balloon'],
  // 28.11 partia 13
  [/masafi friday market/i, 'lm_p_masafi_market'],
  // 29.11 partia 14: prawdziwe zdjęcia dla miejsc, które miały ikonkę
  [/^manarat al saadiyat$/i, 'lm_p_manarat'],
  [/natural history museum abu dhabi/i, 'lm_p_nhm_ad'],
  [/founder'?s memorial/i, 'lm_p_founders_memorial'],
  [/abrahamic family house/i, 'lm_p_abrahamic'],
  [/wahat al karama/i, 'lm_p_wahat_al_karama'],
  [/buhais geology/i, 'lm_p_buhais'],
  [/jumeirah mosque/i, 'lm_p_jumeirah_mosque'],
  [/hamdan sports complex/i, 'lm_p_hamdan_sports'],
  [/bida+ bint saud/i, 'lm_p_bida_bint_saud'],
  [/wadi al helo/i, 'lm_p_wadi_helo'],
  // 29.11: zdjęcia Julii dopasowane po GPS
  [/jais viewing deck/i, 'lm_p_jais_viewing_deck'],
  [/souk al jami/i, 'lm_p_souk_al_jami'],
  [/king hamad bin isa/i, 'lm_p_king_hamad_park'],
  [/^sky views\b/i, 'lm_p_sky_views'],
  [/^hindi lane/i, 'lm_p_hindi_lane'],
  [/emirates bio farm/i, 'lm_p_emirates_bio_farm'],
  [/manar mall promenade/i, 'lm_p_manar_mall_promenade'],
  [/^1484 by puro/i, 'lm_p_1484'],
  // 29.11 partia 15
  [/reem central park/i, 'lm_p_reem_central'],
  [/lake of expo|expo (2020 )?lake/i, 'lm_p_expo_lake'],
  [/^(?![\s\S]*25 ?hours)[\s\S]*cinema akil/i, 'lm_p_cinema_akil'],  // zdjęcie kina w Alserkal – nie dla pokazów w hotelu 25hours
  [/buraq dam/i, 'lm_p_buraq_dam'],
  [/kalba clock tower/i, 'lm_p_kalba_clock'],
  [/^madha\b/i, 'lm_p_madha'],
  // 28.11 partia 11 – miejsca pod gołym niebem
  [/etihad towers/i, 'lm_p_etihad_towers'],
  [/^khalifa park\b|khalifa park,? abu dhabi/i, 'lm_p_khalifa_park'],
  [/al bateen (ladies )?beach/i, 'lm_p_al_bateen_beach'],
  [/hudayriyat (mar vista|public beach|beach|cycle)/i, 'lm_p_hudayriyat'],
  [/qattara arts|al qattara oasis/i, 'lm_p_qattara'],  // oaza = ten sam fort/centrum sztuki
  [/al boma tower|al bomah tower/i, 'lm_p_masfout_tower'],
  [/kalba hanging gardens?/i, 'lm_p_kalba_gardens'],
  [/sir bani yas/i, 'lm_p_sir_bani_yas'],
  [/emirates national auto museum/i, 'lm_p_enam'],
  [/\baqah beach|^al aqah( public)?( beach)?$/i, 'lm_p_aqah'],  // tylko plaża – nie muzeum aut w Al Aqah (Aga 29.11)
  [/umm al quwain mangrove|uaq mangrove/i, 'lm_p_uaq_mangrove'],
  [/dubai safari/i, 'lm_p_dubai_safari'],
  [/wild wadi/i, 'lm_p_wild_wadi'],
  [/skydive dubai/i, 'lm_p_skydive'],
  [/aquaventure/i, 'lm_p_aquaventure'],
  [/hili oasis/i, 'lm_p_al_hili_oasis'],
  [/al montazah/i, 'lm_p_al_montazah'],
  [/^abra creek crossing|dubai creek abra|abra (ride|crossing) (on|across) (the )?dubai creek/i, 'lm_p_abra_creek'],
  [/^kite beach\b(?! cent)/i, 'lm_p_kite_beach_dubai'],
  [/^kite beach cent/i, 'lm_p_kite_beach_center'],  // Umm Al Quwain (zdjęcia Julii); miasto pilnuje photo_city
  [/^la mer\b|\bat la mer\b|la mer (beach|dubai)/i, 'lm_p_la_mer'],
  [/snoopy island/i, 'lm_p_snoopy_island'],
  [/\bdalma island\b|\bdelma island\b|^dalma\b/i, 'lm_p_dalma'],
  [/mamzar/i, 'lm_p_mamzar'],
  [/sharjah aquarium/i, 'lm_p_sharjah_aquarium'],
  [/al qudra cycl/i, 'lm_p_al_qudra_cycle'],
  [/^al ain zoo/i, 'lm_p_al_ain_zoo'],
  [/Green Mubazzarah/i, 'lm_p_green_mubazzarah'],
  [/Souk Al Bahar/i, 'lm_p_souk_al_bahar'],
  [/dubai aquarium/i, 'lm_p_dubai_aquarium_underwater_zo'],
  [/mohammed bin rashid library/i, 'lm_p_mohammed_bin_rashid_library'],
  [/jubail mangrove/i, 'lm_p_jubail_mangrove_park'],
  [/Sharjah Art Museum/i, 'lm_p_sharjah_art_museum'],
  [/Sharjah Calligraphy Museum/i, 'lm_p_sharjah_calligraphy_museum'],
  [/shindagha museum/i, 'lm_p_al_shindagha_museum'],
  [/Shees Park/i, 'lm_p_shees_park'],
  [/Etihad Museum/i, 'lm_p_etihad_museum'],
  [/Wadi Shawka/i, 'lm_p_wadi_shawka'],
  [/Sharjah Museum of Islamic Civilization/i, 'lm_p_sharjah_museum_of_islamic_ci'],
  [/^al seef/i, 'lm_p_al_seef'],
  [/qasr al hosn/i, 'lm_p_qasr_al_hosn_fort_museum'],
  [/^zabeel park/i, 'lm_p_zabeel_park'],
  [/Bait Al Naboodah/i, 'lm_p_bait_al_naboodah'],
  [/^creek park/i, 'lm_p_creek_park'],
  [/Alserkal Avenue/i, 'lm_p_alserkal_avenue'],
  [/Ajman Museum/i, 'lm_p_ajman_museum'],
  [/Qasr Al Muwaiji/i, 'lm_p_qasr_al_muwaiji'],
  [/quranic park/i, 'lm_p_quranic_park'],
  [/Umm Al Quwain Fort and Museum/i, 'lm_p_umm_al_quwain_fort_and_museu'],
  [/resistance monument/i, 'lm_p_resistance_monument'],
  [/Al Noor Island/i, 'lm_p_al_noor_island'],
  [/^al qasba$/i, 'lm_p_al_qasba'],
  [/Dubai\ Butterfly\ Garden/i, 'lm_p_dubai_butterfly_garden'],
  [/Rain\ Room/i, 'lm_p_rain_room_sharjah'],
  [/Al\ Ain\ Oasis/i, 'lm_p_al_ain_oasis'],
  [/riverland/i, 'lm_p_riverland_dubai'],
  [/fujairah museum/i, 'lm_p_fujairah_museum'],
  [/Najd\ Al\ Maqsar\ Heritage\ Village/i, 'lm_p_najd_al_maqsar_heritage_vill'],
  [/Waterfront\ Market/i, 'lm_p_waterfront_market'],
  [/The\ View\ at\ The\ Palm/i, 'lm_p_the_view_at_the_palm'],
  [/central souk|blue souk/i, 'lm_p_central_souk_blue_souk'],
  [/Mushrif\ Park/i, 'lm_p_mushrif_park'],
  [/spice souk/i, 'lm_p_spice_souk'],
  [/Emirates\ Park\ Zoo/i, 'lm_p_emirates_park_zoo'],
  [/marsa ajman/i, 'lm_p_marsa_ajman'],
  [/^hatta( dam)?$|^hatta kayak/i, 'lm_p_hatta'],
  // tory wyścigów wielbłądów (Al Marmoom, Al Sawan, Al Labsah): prawdziwe zdjęcie startu wyścigu z wielbłądami – nie konie (Aga 27.11)
  [/camel (race ?track|racetrack|racing (track|club))|camel races?\b/i, 'lm_camel_race'],
  [/al ain camel market/i, 'lm_p_al_ain_camel_market'],
  [/Al\ Bidya\ Mosque/i, 'lm_p_al_bidya_mosque'],
  [/Al\ Mahatta\ Museum/i, 'lm_p_al_mahatta_museum'],
  [/Dhayah\ Fort/i, 'lm_p_dhayah_fort'],
  [/Al\ Qudra\ Lakes/i, 'lm_p_al_qudra_lakes'],
  [/Al\ Marmoom\ Desert\ Conservation\ Reserve/i, 'lm_p_al_marmoom_desert_conservati'],
  [/Heart of Sharjah/i, 'lm_p_heart_of_sharjah'],
  [/Yas\ Waterworld/i, 'lm_p_yas_waterworld'],
  [/Fujairah\ Fort/i, 'lm_p_fujairah_fort'],
  [/Ajman\ Fish\ Market/i, 'lm_p_ajman_fish_market'],
  [/Al\ Hayl\ Castle/i, 'lm_p_al_hayl_castle'],
  [/Al\ Ain\ Museum/i, 'lm_p_al_ain_museum'],
  [/Gold\ Souk/i, 'lm_p_gold_souk'],
  [/Dubai\ Garden\ Glow/i, 'lm_p_dubai_garden_glow'],
  [/Safa\ Park/i, 'lm_p_safa_park'],
  [/Suwaidi\ Pearl\ Farm/i, 'lm_p_suwaidi_pearl_farm'],
  [/Al\ Hefaiyah\ Mountain\ Conservation\ Centre/i, 'lm_p_al_hefaiyah_mountain_conserv'],
  // partia 5 (Wikimedia, 28.11 – pełne przeszukanie miejsc z ikonką)
  [/zayed national museum/i, 'lm_p_zayed_national_museum'],
  [/green planet/i, 'lm_p_the_green_planet'],
  [/crocodile park/i, 'lm_p_dubai_crocodile_park'],
  [/bithnah fort/i, 'lm_p_bithnah_fort'],
  [/sheikh zayed mosque fujairah|fujairah.*sheikh zayed (grand )?mosque/i, 'lm_p_sheikh_zayed_mosque_fujairah'],
  [/^jebel hafit$|hafit tombs|beehive tombs/i, 'lm_p_jebel_hafit'],
  [/ferrari world/i, 'lm_p_ferrari_world_abu_dhabi'],
  [/img worlds/i, 'lm_p_img_worlds_of_adventure'],
  [/fujairah heritage village/i, 'lm_p_fujairah_heritage_village'],
  // Abu Dhabi Heritage Village (Breakwater) – prawdziwe zdjęcie stało w ogólnej puli „heritage” i trafiało do Hamriyah w Szardży (Aga 28.11)
  [/abu dhabi heritage village|heritage village[^.]{0,40}\b(breakwater|marina mall)\b/i, 'lm_heritage_village_ad'],
  [/seaworld|sea world/i, 'lm_p_seaworld_yas_island'],
  // partia 6 (druga próba krótszymi nazwami, 28.11)
  [/al hosn grounds|house of artisans/i, 'lm_p_al_hosn_grounds_and_house_of_artisans'],
  [/al rabi tower/i, 'lm_p_al_rabi_tower_and_hiking_trail'],
  [/al wathba wetland/i, 'lm_p_al_wathba_wetland_reserve'],
  [/al zorah nature|al zorah mangrove/i, 'lm_p_al_zorah_nature_reserve'],
  [/(khor )?kalba fort/i, 'lm_p_khor_kalba_fort'],
  [/kalba bird of prey/i, 'lm_p_kalba_bird_of_prey_centre'],
  [/eastern mangroves/i, 'lm_p_eastern_mangroves_boardwalk'],
  [/falaj al mualla/i, 'lm_p_falaj_al_mualla_fort'],
  [/jebel hafit desert park|jebel hafeet desert park/i, 'lm_p_jebel_hafit_desert_park'],
  [/khorfakkan amphitheatre and waterfall|khor ?fakkan waterfall/i, 'lm_p_khorfakkan_amphitheatre_and_waterfall'],
  [/masfout (castle|fort)/i, 'lm_p_masfout_castle'],
  [/mleiha national park/i, 'lm_p_mleiha_national_park'],
  [/wadi wurayah/i, 'lm_p_wadi_wurayah_national_park'],
  [/al qawasim corniche/i, 'lm_p_al_qawasim_corniche'],
  [/al gurm corniche/i, 'lm_p_al_gurm_corniche_park'],
  // partia 7 (Wikimedia/Unsplash, 28.11 wieczór)
  [/warner bros\.? world/i, 'lm_p_warner_bros_world_abu_dhabi'],
  [/hindu temple/i, 'lm_p_hindu_temple_dubai'],
  [/al madam (buried|ghost)|madam ghost/i, 'lm_p_al_madam_buried_village'],
  [/al dhaid fort|dhaid fort/i, 'lm_p_al_dhaid_fort'],
  [/love lake/i, 'lm_p_love_lake'],
  [/fossil dunes/i, 'lm_p_al_wathba_fossil_dunes'],
  [/wasit (nature reserve|wetland)/i, 'lm_p_wasit_nature_reserve'],
  [/emirates palace public|^emirates palace$/i, 'lm_p_emirates_palace_public_areas'],
  // zgłoszenia Agi 27.11: konkretne miejsca dostają własny klucz (prawdziwe zdjęcie albo ikonka), a nie zdjęcie okolicy
  [/twiggy/i, 'day_pass'],
  [/xline|zip ?line/i, 'zipline'],
  [/madame tussauds|wax museum/i, 'waxmuseum'],
  [/al fahidi fort|dubai museum\b/i, 'lm_p_al_fahidi_fort'],  // 6.12: fort otwarty ponownie 26.11.2026 – prawdziwe zdjęcia fortu
  [/^al fahidi historical (neighbourhood|district)\b/i, 'lm_al_fahidi_wt'],
  [/coffee museum/i, 'lm_p_coffee_museum'],
  [/sheikh mohammed centre for cultural|\bsmccu\b/i, 'lm_p_smccu'],  // jak wyżej: budynek centrum, nie okolica  // własne zdjęcie muzeum albo ikonka – nie wieża wiatrowa z okolicy (Bartosz 29.11)
  [/al fahidi|al bastakiya|bastakiya/i, 'lm_al_fahidi'],
  [/sharjah mosque/i, 'lm_sharjah_mosque'],
  [/sheikh khalifa (bin zayed )?(al nahyan )?mosque|al ain grand mosque/i, 'lm_khalifa_mosque'],
  [/al majaz waterfront/i, 'lm_al_majaz'],
  [/grand mosque|sheikh zayed mosque/i, 'lm_grand_mosque'],
  [/etihad arena/i, 'lm_etihad_arena'],
  [/coca[- ]?cola arena/i, 'lm_coca_cola_arena'],
  [/dubai opera/i, 'lm_dubai_opera'],
  [/madinat jumeirah|souk madinat/i, 'lm_madinat'],
  [/expo city|al wasl dome|al wasl plaza/i, 'lm_expo_city'],
  [/aura sky ?pool/i, 'lm_aura'],  // basen na 50. piętrze, nie plaża (zgłoszenie 26.11); bez zdjęcia = ikonka
  [/palm jumeirah|\bthe palm\b|atlantis/i, 'lm_palm'],
  [/arts cent(er|re).*nyu|nyuad arts|(blue hall|red theat(er|re)|black box|east plaza).*nyu/i, 'lm_nyuad'],
  [/teamlab/i, 'immersive'],  // teamLab na Saadiyat: sztuka cyfrowa, nie plaża Saadiyat (kontrola zdjęć 27.11)
  [/guggenheim/i, 'lm_guggenheim'],  // nowy budynek (otwarcie 11.12.2026) – brak wolnych zdjęć; ikonka, nie plaża Saadiyat (Bartosz 29.11)
  [/saadiyat/i, 'lm_saadiyat'],
  [/polonia (polish|restaurant)|poloniadubai/i, 'lm_polonia'],
  [/reem island|\bal reem\b|reem mall|shams abu dhabi|gate towers|reem central park/i, 'lm_reem'],
  [/corniche/i, 'lm_corniche'],
  [/museum of the future/i, 'lm_museum_future'],
  [/global village/i, 'lm_global_village'],
  [/yas marina circuit/i, 'lm_yas_marina_circuit'],
  [/qasr al watan/i, 'lm_qasr_al_watan'],
  [/dubai frame/i, 'lm_dubai_frame'],
  [/burj al arab/i, 'lm_burj_al_arab'],
  [/ain dubai/i, 'lm_ain_dubai'],
  [/jebel jais|\bjais\b/i, 'lm_jebel_jais'],
  [/khor ?fakkan amphitheat|khor ?fakkan waterfall/i, 'lm_khorfakkan_amph'],
  // prawdziwe zdjęcia od testerki Agi (27.11.2026)
  [/jaz[ie]+ra(h)? al hamra heritage|al jazeera al hamra( heritage village)?|jazirat al hamra (heritage|village)|abandoned (pearling )?village/i, 'lm_jazeera_hamra'],
  [/national museum of ras al khaimah|ras al khaimah national museum|rak national museum/i, 'lm_rak_museum'],
  [/al suhub/i, 'lm_suhub'],
  [/al rafisah/i, 'lm_rafisah'],
  [/khor ?fakkan beach/i, 'lm_khorfakkan_beach'],
  [/\bal rams\b|\brams (beach|village|coast)/i, 'lm_rams'],
  // dzielnice z widokiem (tylko miejsca i hotelowe day pass / staycation): hotel w Downtown -> widok na Burj, w Marinie -> Marina
  [/downtown dubai|business bay|dubai mall|address (downtown|boulevard|sky view|dubai mall)|vida downtown|palace downtown|armani hotel|burj (park|views)|souk al bahar|opera district/i, 'lm_downtown'],
  [/dubai marina|\bjbr\b|jumeirah beach residence|the walk\b|bluewaters|marina (mall|walk) dubai|dubai harbour/i, 'lm_marina'],
  [/(?<!bani )yas island|yas bay|yas mall|yas plaza|yas links|yas beach/i, 'lm_yas'],  // nie Sir Bani Yas Island (kontrola 29.11)
  [/al maryah|galleria (mall|island)|maryah island/i, 'lm_maryah'],
  [/al seef|dubai creek|creek harbour|festival city|deira creek|al jaddaf/i, 'lm_creek'],
  [/al majaz|al qasba|al noor island|khalid lagoon|buhaira corniche/i, 'lm_sharjah_water'],
  [/jebel hafeet|jabal hafeet/i, 'lm_jebel_hafeet'],
  [/al marjan|marjan island/i, 'lm_marjan'],
];

const AREAS = new Set(['lm_rams', 'lm_palm', 'lm_saadiyat', 'lm_corniche', 'lm_reem', 'lm_downtown', 'lm_marina', 'lm_yas', 'lm_maryah', 'lm_creek', 'lm_sharjah_water', 'lm_jebel_hafeet', 'lm_marjan']);
const VENUES = new Set(['lm_etihad_arena', 'lm_coca_cola_arena', 'lm_dubai_opera', 'lm_nyuad', 'lm_expo_city', 'lm_louvre', 'lm_museum_future']);

const RULES: [RegExp, string][] = [
  // tester A 22.12: koncerty w kopule 360° ToDA (Dreams of Rumi – sufi, Italian Night 360, Hisaishi) dostawały scenę EDM / plenerową – sala cyfrowa 360°
  [/\bscience show\b|\blive science\b/i, 'science_show'],  // Tesla Science Show at TODA dostawał rodzinę na promenadzie (tester A 27.12)
  [/^(?![\s\S]*science)[\s\S]*\bat toda in dubai\b/i, 'immersive'],
  // tester A 22.12: szermierka (Fujairah World Cup – Junior Foil) dostawała stadion piłkarski (sport-1) → ikonka do zdjęcia 484
  // tester 28.12: postacie z kreskówek / maskotki (Cartoon Network at Festival Bay) dostawały latawiec w parku – ikonka do czasu zdjęcia 485
  [/cartoon network|character meet|meet (?:&|and) greet (?:with )?(?:the |your )?(?:favou?rite )?characters|mascots? (?:show|parade|meet)/i, 'mascots'],
  [/\bfencing\b|\bfoil (world cup|fencing)|\b[ée]p[ée]e\b|\bsabre\b/i, 'fencing'],
  // 1.12: turniej golfowy w klubie jeździecko-golfowym (Al Ain Equestrian, Shooting & Golf Club … Open) dostawał konia
  // tester A 2.12: turnieje EGF – damski turniej dostawał golfistę (mężczyznę), juniorski dorosłego → ikonki do zdjęć 460–461
  [/^(?![\s\S]*\bmen'?s\b)(?=[\s\S]*\b(ladies|women'?s?)\b)(?=[\s\S]*(golf|\blinks\b|els club|\bladies (amateur )?open\b))/i, 'golf_ladies'],
  // tester B 6.12: Junior Dubai Desert Classic dostawał dorosłego golfistę (golf-50)
  [/\bch3\b[\s\S]*\bcamp\b|\bgolf camp\b|\bjunior (amateur )?open\b|\bajga\b|\bjunior\b[\s\S]*\b(desert classic|golf)\b/i, 'golf_kids'],
  [/golf club[\s\S]*\bopen\b/i, 'golf'],
  // tester 11.12: Dubai GP Boat Racing (Nessnass Beach) dostawał stadion piłkarski (sport-1) – wyścigi łodzi motorowych → powerboat
  [/\bpower ?boat|\bxcat\b|\bf1h2o\b|\bboat rac(e|es|ing)\b/i, 'powerboat'],  // 18.12: F1H2O dostawało ring bokserski i stadion
  // tester A 12.12: Crazy Horse Paris (kabaret w Jumeirah Zabeel Saray) dostawał jeźdźców na koniach na pustyni (horse-80) – scena teatralna
  [/crazy horse/i, 'theatre'],
  // turniej / bieg dla dzieci dostawał dorosłych: mecz zawodowców nocą (Manchester City Abu Dhabi Cup – drużyny U8–U16), biegaczy nad morzem (Fujairah Kids Fun Run) – tester B 1.12; ikonki do zdjęć 447–448
  [/\b(kids?|children'?s|junior|youth)\b.*\b(fun ?run|run|dash)\b|\bfun run\b.*\b(kids?|children)\b/i, 'kidsrun'],  // 1.12: jest już zdjęcie kidsrun-1 (dzieci na biegu z przeszkodami)
  [/manchester city abu dhabi cup|\b(kids?|children'?s|junior|youth)\b.*\b(football|soccer)\b.*\b(cup|tournament|league|festival)\b|\b(football|soccer) (cup|tournament) for (kids|children)\b/i, 'football_kids'],
  // gala wręczenia nagród (IIFA Awards w Etihad Arena) to nie sala kinowa – wnętrze areny albo ikonka (kontrola 28.11)
  [/\bawards\b/i, 'awards'],
  // pokaz dronów nocą (Free Drone Shows at The Beach JBR) dostawał pustą plażę o zachodzie (tester B 29.11) – ikonka do zdjęcia 365
  [/drone (light )?shows?|drone display|drones? light/i, 'droneshow'],
  // DJ-e bez słowa „DJ” (Keinemusik w Pacha) i pianiści klasyczni (Denis Matsuev, Minsoo Sohn) – kontrola 28.11
  [/keinemusik|&me\b/i, 'dj'],
  [/(christmas|xmas|festive) tree lighting|tree lighting (ceremony|celebration)/i, 'xmas'],  // zapalanie choinki w klubie golfowym → golfista (tester A 1.12)
  // tradycyjne występy emirackie (harbiya, ayyala, dabke, yowla, tanoura) to nie para salsy ani scena z laserami (tester A 29.11) – ikonka do czasu zdjęcia
  [/harbiya|ayy?ala|dabke|tanoura|tannoura|yowla|razfa|folklor|folk (dance|troupe|performance)|traditional (dance|performance|band)|heritage (dance|performance)/i, 'folklore'],
  // festiwale wiosek emirackich (Emirates Villages Festivals: Al Rams, Al Shuwaib) dostawały scenę EDM z laserami i fajerwerkami (tester A 8.12)
  [/emirates villages? festival/i, 'folklore'],
  // warsztat wieńców świątecznych (Wreath & Sip) dostawał rysowanie w galerii (tester A 8.12)
  [/\bwreaths?\b/i, 'wreath'],
  // skoki przez przeszkody (CSI, Union Cup) to nie wyścig konny (tester A 29.11) – ikonka do czasu zdjęcia
  [/dressage/i, 'dressage'],  // ujeżdżenie ≠ skoki przez przeszkody (Fujairah International Dressage – tester A 30.11; ikonka do zdjęcia 411)
  [/show ?jumping|jumping championship|\bcsi\d|\bcsio\b|\bcsio(y|j|ch|\d)\*?|nations? cup csi|\bcsi(y|yh|j|u\d*|ch|am|p)\d?\*?(?=[\s*-]|$)|\bcsi[a-z0-9]*-a\b/i, 'showjumping'],  // 1.12: też CSIYH1*, CSIJ-A, CSIU25-A, CSICh-A (Al Forsan, ADEC)
  [/matsuev|minsoo sohn/i, 'orchestra'],
  // obóz dla dzieci (Expo City Winter Camp): dzieci, nie scena teatralna z opisu (przegląd 28.11)
  [/\b(winter|summer|spring|holiday|kids'?|children'?s) camp\b/i, 'kids'],
  [/kids zone|soft play|\bplay day\b|play area/i, 'kids'],
  // wszystko na Jebel Jais (park linowy, taras, tyrolka, sanki) pokazuje góry Jais, nie halę wspinaczkową ani miasto
  [/\bjais\b/i, 'lm_jebel_jais'],
  [/bungee/i, 'bungee'],
  // miejsca o konkretnym charakterze: bez własnego zdjęcia lepiej ikonka niż obce (kolejka górska przy akwarium)
  // schroniska dla zwierząt (Stray Dogs Center UAQ, RAK Animal Welfare): psy w schronisku, nie sala zabaw z kategorii kids (Aga 28.11)
  [/stray dogs|animal welfare|animal shelter|dog shelter|\bshelter\b.*\b(dogs?|cats?|animals?)\b/i, 'shelter'],
  [/dolphin/i, 'dolphin'],  // delfinarium to nie rekiny w akwarium (przegląd 27.11)
  [/aquarium|sea ?world|underwater zoo/i, 'aquarium'],
  [/\bzoo\b|safari park|sharjah safari|crocodile|wildlife park|green planet|butterfly garden/i, 'zoo'],
  [/water ?park|waterworld|aquaventure|wild wadi|aqua ?park|montazah/i, 'waterpark'],  // tester 28.12: bez „laguna” – Laguna Restaurant (Millennium Atria) przy gali sylwestrowej dostawał leżaki przy basenie
  // taras widokowy w wieżowcu (panorama miasta); górskie punkty widokowe (Jais, Hafeet, Hatta) dostają zdjęcie gór, nie miasta
  [/^(?!.*\b(jais|jebel|jabal|mountain|hatta|hafeet|wadi|khor ?fakkan)\b).*(observation deck|sky views|at the top|the view at|\bview(ing)? deck)/i, 'viewpoint'],
  [/\bmosque\b/i, 'mosque'],
  [/legoland/i, 'legoland'],
  [/warner bros|img worlds|ferrari world|motiongate|theme park|real madrid world/i, 'attractions'],
  [/trampoline|bounce|flip ?out|flipped park|air maniax/i, 'trampoline'],  // Flip Junior (Flipped Park RAK) dostawał basen na pustyni (tester 27.11)
  [/aventura|ropes course|high ropes|treetop|tree top/i, 'ropes'],  // park linowy na drzewach, nie hala (Aga 27.11)
  [/ninja|tepfactor/i, 'active'],
  // zjazd na linie i skoki to nie samolot nad wydmami (XLine Dubai Marina – Aga 27.11)
  [/zip ?line|xline|jais flight|jais sledder/i, 'zipline'],
  // iFLY = tunel aerodynamiczny w hali, nie skok nad Palmą (kontrola 28.11) – ikonka do czasu zdjęcia
  [/\bifly\b|indoor skydiv|wind tunnel|skydive arena|\bclymb\b/i, 'indoor_skydive'],
  [/skydiv|parachut/i, 'skydive'],
  [/hot air balloon|balloon (flight|ride)/i, 'balloon'],
  [/aviation|skydiv|parachut|paraglid|paramotor|gyrocopter|balloon flight|hot air balloon|seaplane|helicopter|microlight|zip ?line|xline|\bifly\b|jais flight|aerobatic|air ?show|flying (lesson|experience)|scenic flight/i, 'flying'],
  // lodowisko to nie stok narciarski (Dubai Ice Rink dostawał Ski Dubai – tester 27.11): własne zdjęcie albo ikonka
  [/ice rink|ice skating|skating rink/i, 'ice_rink'],
  // spotkanie z Mikołajem: zdjęcie z Mikołajem, nie stok miejsca (zgłoszenie 27.11 „Meet Santa at Snow Abu Dhabi”); do tego czasu ikonka
  // sztuka cyfrowa / immersyjna (teamLab, Infinity des Lumières, ToDA, Museum of Illusions): nie sala z gablotami ani scena teatru (kontrola zdjęć 27.11)
  [/teamlab|infinity des lumi|^theatre of digital art|museum of illusions|immersive (art|exhibition|experience)|digital art/i, 'immersive'],
  // pokaz taneczny na scenie (balet, hip-hop, Riverdance): scena, nie para tańcząca salsę (kontrola zdjęć 27.11)
  [/^(?![\s\S]*\b(brunch|soir[ée]e|dinner|lunch|feast)\b)[\s\S]*(ballet|ballerina|riverdance)|hip[- ]?hop (dance|show|theat)|street dance|dance (show|performance|gala|company|theatre)|boy blue|this is michael|face aux murs|cie hors/i, 'theatre'],
  // zwierzęta inne niż sawanna: motyle, krokodyle, las deszczowy – ikonka, dopóki nie ma zdjęcia
  [/butterfl/i, 'butterfly'], [/crocodile/i, 'crocodile'], [/green planet|rainforest/i, 'rainforest'],
  [/time out market|food hall/i, 'food'],
  [/meet(ing)? santa|santa'?s? (grotto|house|village|visit|meet)|(with|visit|photos? with) santa|santa claus/i, 'santa'],
  [/\bski\b|ski dubai|snow abu dhabi|snow park/i, 'snow'],
  // twarze malowane dzieciom to nie malowanie na sztalugach (Splash Park Face Painting, tester 26.11)
  [/face ?paint/i, 'facepaint'],
  // „sculpt” tylko jako zajęcia; wystawa rzeźby (Alfred Basbous: Sculpting the Line) to nie koło garncarskie
  [/ceramic|pottery|sculpt\w* (class|workshop|course|session)|\bclay\b/i, 'studios'],
  [/painting|paint (and|&) sip|\bpaints?\b|art (class|studio|workshop)|art cent(re|er)|calligraph|drawing|\beasel\b|\bdraw\b|sketch|watercolou?r|printmaking|al marsam/i, 'painting'],
  [/cooking|chocolate(?! factory)|baking|\bbake\b|gingerbread|culinary|top chef/i, 'cooking'],
  // gry planszowe: własne zdjęcie (stół z grami), do tego czasu ikonka – zdjęcia 'community' pokazywały sprzątanie plaży (zgłoszenie 27.11)
  [/clean[- ]?up|cleanup drive|litter pick|beach clean/i, 'cleanup'],
  // szachy to szachownica, nie planszówka typu Catan (zgłoszenie 28.11: Dubai Social Chess Club)
  [/\bchess\b/i, 'chess'],
  [/board ?gam|boardgam|game night|\bchess\b|mahjong|scrabble|clocktower/i, 'boardgames'],
  [/polyglot|language exchange|language & culture|conversation (club|meetup|café|cafe)|conversations over coffee/i, 'community'],
  // ladies-only taniec: bez par z mężczyznami na zdjęciu (zgłoszenie testerki 26.11.2026) – własne zdjęcie albo ikonka
  // ladies night jako wydarzenie (duet w restauracji): zdjęcie ladies night, nie tłum na festiwalu (tester 26.11)
  [/ladies'? ?night/i, 'ladies_night'],
  // sport dla kobiet (Ladies Football, Women's Cycling): bez mężczyzn na zdjęciu – własne zdjęcie albo ikonka (tester 26.11)
  [/\b(ladies|women'?s?|girls)\b.*\b(football|soccer|cycling|cycle|cricket|basketball|volleyball|padel|tennis|run|running|boxing|swim)|\b(football|soccer|cycling|cricket|basketball|volleyball|padel|boxing)\b.*\b(ladies|women'?s?)\b/i, 'sport_ladies'],
  // też „Twerk Ladies”, „Afrobeats Dance Class (Ladies)” – para z mężczyzną na zdjęciu to błąd (kontrola 28.11)
  [/^(?![\s\S]*ladies'? ?night)[\s\S]*(\b(ladies|women)('?s)?\b[\s\S]*\b(dance|dancing|heels|zumba|salsa|belly|twerk|afrobeats)\b|\b(dance|dancing|heels|zumba|salsa|belly|twerk|afrobeats)\b[\s\S]*\b(ladies|women)('?s)?\b)/i, 'dance_ladies'],
  // 19.12.2026 (Bartosz: „tańce z dr James nie wyglądają jak Latino”): salsa/bachata/latino → prawdziwe zdjęcie salsy (Unsplash), nie ogólna para z dance-1
  [/\b(salsa|bachata|kizomba|merengue|cumbia|latin[oa]?)\b[\s\S]*\b(night|moves|dance|dancing|party|social|class|saturdays?|fridays?|thursdays?)\b|\b(salsa|bachata|kizomba)\b/i, 'salsa_ladies'],
  [/\bdance\b|dancing|\bdancers?\b|breakdanc|hip[- ]?hop (dance|crew|theat)|salsa|bachata|kizomba|tango|heels|twerk|afrobeats dance|hip ?hop class|zumba|belly ?dance|riverdance/i, 'dance'],
  [/aqua ?fit|aqua ?aerobic|aqua ?zumba|water aerobic|aqua ?gym/i, 'aquafit'],
  // namorzyny, mokradła, rezerwaty przyrody: własne zdjęcie (albo ikonka), nigdy miejski park z fontanną
  [/mangrove|wetland|nature reserve|bird sanctuary|flamingo(?! beach)/i, 'mangrove'],  // Flamingo Beach (RAK) to plaża, nie namorzyny (29.11)
  // wyścig żaglówek / dhow (Dubai Offshore Sailing Club) – nie paddleboard wśród namorzynów (tester 26.11)
  [/dhow (sailing )?race|sailing race|dhow sailing|offshore sailing|sail ?gp|sail grand prix|sailing championship|modern sailing/i, 'sailing'],  // SailGP: katamarany, nie paddleboard (tester 26.11)
  // wioślarstwo na ergometrach (Masfout X Indoor Rowing w siłowni) – nie kajaki (tester A 27.11)
  [/indoor rowing|rowing[\s\S]*\bgym\b|ergometer/i, 'fitness'],
  // fala w basenie (Surf Abu Dhabi): nie paddleboard wśród namorzynów (tester A 28.11) – ikonka do czasu zdjęcia
  [/surf abu dhabi|surf (park|house)|wave (pool|park)/i, 'surfpark'],
  // Deep Dive Dubai (najgłębszy basen w hali) i kitesurfing to nie paddleboard wśród namorzynów (kontrola 28.11) – ikonka do czasu zdjęcia
  [/deep dive|scuba|\bdiving\b|freediv/i, 'diving'],
  [/kite ?surf/i, 'kitesurf'],
  [/kayak|paddle ?board|\bsup\b|jet ?ski|wakeboard|kite ?surf|\bsurf(ing|board)?\b(?! club| ?(&|and) ?turf)|scuba|diving|deep dive|snorkel|flyboard|regatta|sailing (?!the)|rowing/i, 'watersports'],
  // koncert filmowy (Disney's Frozen Live in Concert, Home Alone 2 in Concert): ekran + orkiestra, nie scena rockowa (przegląd 27.11)
  [/(disney|home alone|harry potter|film|movie)\b.*\bin concert\b|film concert/i, 'cinema_indoor'],
  // zdjęcie świec tylko dla koncertów Candlelight; orkiestra, opera, recital: własne zdjęcie (albo ikonka) – przegląd 27.11
  [/\bcandlelight\b/i, 'candlelight'],
  [/orchestra|symphon|philharmon|quartet|classical|\bbach\b|vivaldi|handel|mozart|beethoven|chopin|tchaikovsky|young maestro|(?<!of the )opera\b|recital|\bpiano|violin/i, 'orchestra'],  // 2.12: \bpiano – „Amapiano Linkup” (impreza) dostawał salę koncertową
  [/\b(and|in) conversation\b|\bconversation with\b/i, 'talk'],  // 2.12: rozmowa z artystką (Italian Cultural Institute) dostawała scenę opery
  [/comedy based on|based on the play/i, 'theatre'],
  [/comedy|stand[- ]?up|comedian|\bthe roast of\b|el daheeh|madcat|simon brodkin|laughter factory|exesanonymous|aakash gupta|mohamed helmy|biswa kalyan|max angioni|paul chowdhry|sapan verma|varun grover|gursimran khamba|angad ranyal|bader saleh|paul de saint sernin|trevor noah|max amini|nurlan saburov|whitney cummings|chai with chandan|steve harvey|apurva in emirates/i, 'comedy'],  // znani komicy bez słowa „comedy” w tytule (przegląd 26.11)
  [/theat(re|er)|playhouse|phantom of the opera|chocolate factory|musical\b(?! night| evening| show| fire| glory)|ballet|on ice\b|\bplay\b(?! ?(&|and) feast| area| day)|pantomime|swan lake|nutcracker|kids'? show|storytelling|live on stage|puppet|magic show|(?<!nitro )circus|acrobat/i, 'theatre'],
  // transmisja meczu / wyścigu w barze sportowym to nie sala kinowa (QC 29.11) – ikonka do czasu zdjęcia
  [/(grand prix|formula ?1|\bf1\b|\bvs\.?\s|rugby|football|\bmatch\b|\bfinal\b)[\s\S]*\bscreening|screening[\s\S]*(grand prix|\bmatch\b|\bvs\.?\s|rugby|sports bar)|premier league screening|\blive premier league\b/i, 'sportscreen'],
  // tester A 19.12: rugby (Dubai 7s) dostawało stadion piłkarski (sport-1) – ikonka do czasu zdjęcia; festiwal pszenicy (Mleiha) – scenę EDM; Union Fortress (pokaz wojskowy, Liwa) – scenę EDM
  [/\brugby\b|\b(emirates |dubai )7s\b|\bsvns\b/i, 'rugby'],
  [/\bwheat (festival|farm|harvest)\b/i, 'cropfarm'],
  [/\bunion fortress\b/i, 'parade'],
  // kino plenerowe (plaża, dach, pod gwiazdami) -> zdjęcie pleneru; zwykły seans w sali -> sala kinowa (albo ikonka, póki zdjęcia nie ma)
  [/(outdoor|open.?air|beach|rooftop|drive.?in|under the stars|garden|park)\b.*(cinema|film|screening|movie)|(cinema|film|screening|movie).*\b(outdoor|open.?air|beach|rooftop|drive.?in|under the stars|garden|park)/i, 'cinema'],
  [/comic ?con\b|(meet ?(&|and) ?greet|cosplay)[\s\S]*animenia/i, 'comiccon'],  // tester A 12.12: spotkania z gośćmi Animenii dostawały scenę EDM z laserami (festivals-3)  // Film & Comic Con: cosplay i fani, nie kino ani targi branżowe w garniturach (expo-50 – tester A 7.12); ikonka do zdjęcia
  [/cinema|film|screening|movie/i, 'cinema_indoor'],
  [/\bjazz\b/i, 'jazz'],
  [/\bdj\b|\btechno\b|afro ?house|amapiano|vini vici|\bedm\b|\brave\b|club night|\bat (bohemia|be beach)\b|artbat|black coffee|ushua[iï]a|upperground|anyma|boris brejcha|sven v[aä]th|nic fanciulli|house rules|music on\b|miguelle|pawsa|blond:ish|camelphat|darque(city)?|shimza|lost frequencies|shimza|mahmut orhan|east end dubs|sonny fodera|indira paganotto|charlotte de witte|luke dean|max dean|joris voorn|josh baker|\bb2b\b|\bat (hive|pacha|b[aâ]oli)\b|pacha icons/i, 'dj'],  // znani DJ-e i kluby DJ (ARTBAT w Ushuaïa, Black Coffee – zespół rockowy/wokalista, tester A 27.11)  // wieczory DJ w beach clubach: nie plaża
  [/arabic music|samra\b|kuwaiti (music|songs?|night)|tarab|\boud\b(?! exhibition| and perfume|.*perfume)|khaleeji|eid concert/i, 'arabic'],
  // tester A 12.12: Rock Skills Introduction (Fujairah Adventures, wspinaczka) dostawał metalowego gitarzystę (rock-1)
  [/rock republic|climbing|bouldering|\brock skills\b/i, 'active'],
  [/\brock\b(?! skills)|\bmetal\b|\bpunk\b/i, 'rock'],
  [/hunting (&|and) equestrian|hunting exhibition|adihex|aaihex/i, 'expo'],  // targi łowieckie, nie wyścigi konne
  // nauka jazdy konnej (Horse Riding Training Course w Mleiha) – nie wyścigi konne (tester 26.11)
  [/hatta horses|horse (trail|trek)s?\b/i, 'horseriding'], // stajnia z przejażdżkami bez słowa „riding” w nazwie (zgłoszenie 28.11)
  [/horse ?riding (lesson|course|training|class|session|experience)|riding (lesson|school|course)|horse ?back rid|horse riding\b(?!.*(race|cup|championship))/i, 'horseriding'],
  [/horse|equestrian|racecourse|endurance ride|show jumping|polo\b|dubai world cup|racing carnival/i, 'horse'],
  // kontrola 29.11: trasa MTB to nie bieg górski, „Adventure Pass” (rafting / park linowy) to nie basen z leżakami – ikonka
  [/mountain bik|\bmtb\b/i, 'mtb'],
  [/adventure pass/i, 'adventure_pass'],
  [/cycling|cyclist|cycle (track|race|ride)|\bbike ride|\bbicycle|velo\b/i, 'cycling'],  // nie „Cycles” (spektakl)
  [/swim|triathlon|aquathlon|open water/i, 'swimming'],
  // bieg z przeszkodami (Spartan, Hurricane Heat, Tigers) – nie jezioro z flamingami w Al Qudra (tester 26.11)
  [/spartan|hurricane heat|obstacle (race|run|course)|tough mudder|tigers? obstacle/i, 'obstacle'],
  // bieg/duathlon w górach (Masfout, Hatta) – nie bieżnia nad morzem (Masfout Trail Run, tester A 27.11)
  [/\b(trail|duathlon|ultra|sky ?run)\b[\s\S]*\b(masfout|hatta|hajar|mountain|wadi|showka|mleiha)\b|\b(masfout|hatta|hajar|mountain)\b[\s\S]*\b(trail|run|duathlon|ultra)\b/i, 'trail_mountain'],
  [/\brun\b|running|marathon|\b(3|5|10|21)k\b|\d+ ?km\b|parkrun|race run|trail race|relay/i, 'running'],
  // tenis to nie padel (Dubai Duty Free Tennis Championships dostawał kort padla – tester A 27.11): własne zdjęcie albo ikonka
  // „Padel Tennis Social” to padel, nie korty Dubai Duty Free (kontrola 28.11)
  [/padel|squash|pickleball/i, 'padel'],
  [/tennis/i, 'tennis'],
  // zawody kulturystyczne na scenie – nie trening na plaży (tester 26.11); po biegach („Run ... Bodybuilding Federation” to bieg)
  [/bodybuilding|physique|mr\.? olympia/i, 'bodybuilding'],
  [/yoga|pilates|meditat(e|ion\b|ing)|breathwork|sound bath|sound healing/i, 'yoga'],
  [/bootcamp|hiit|workout|fitness|crossfit|strength training|circuit training|\bdeka\b|hyrox/i, 'fitness'],  // tester 5.12: DEKA STRONG dostawał kort tenisowy
  [/cricket|\bt10\b|\bt20\b|ilt20|knight riders|dubai capitals|desert vipers|gulf giants|mi emirates|sharjah warriorz/i, 'cricket'],
  [/\bbasketball vs\b/i, 'basketball'],  // 15.12: „Dubai Basketball vs FC Bayern Munich” dostawał stadion piłkarski (FC)
  [/football|soccer|super cup|\bfc\b|pro league|manchester city|arsenal/i, 'football'],  // tester A 9.12: Arsenal Fan Zone dostawał ring bokserski
  [/golf/i, 'golf'],
  [/badminton/i, 'badminton'],  // 1.12: ikonka do zdjęcia 458
  [/runway show|fashion show|catwalk/i, 'fashionshow'],  // 1.12: ikonka do zdjęcia 459
  // 1.12: turnieje golfowe bez słowa „golf” (Yas Links Junior Open, Dubai Creek Ladies Amateur Open, The Els Club Men's Open, Tower Links Senior Open)
  [/\b(yas|tower) links\b|\bels club\b|\b(junior|senior|seniors|ladies|men'?s|amateur) (amateur )?open\b[\s\S]*\b(creek|hills|ranches|links|club)\b|\b(dubai creek|dubai hills|arabian ranches)\b[\s\S]*\b(junior|senior|seniors|ladies|men'?s|amateur) (amateur )?open\b/i, 'golf'],
  // parada zabytkowych aut (Route 71 / Masar 71 Rally) – nie buggy na wydmach (tester A 27.11)
  [/classic cars?|vintage cars?|old cars?|masar 71|route 71/i, 'carshow'],
  [/dragon ?boat/i, 'dragonboat'],  // 27.12: był ring bokserski / stadion
  [/drift (championship|challenge|series|battle|cup)|drifting (championship|show)/i, 'motorsport'],  // 27.12: drift na torze, nie buggy na wydmach
  [/desert challenge|\brally\b|\bbaja\b|dakar rally|rally dakar|off-?road|dune bash|drift(?! beach)/i, 'rally'],
  [/car show|motor show|auto show|car and bike|bike week|custom show|car meet/i, 'carshow'],
  [/nitro circus|motocross|freestyle ?mx/i, 'rally'],  // pokaz motocross, nie bolid F1 (przegląd 27.11)
  [/light village|light festival|festival of lights|lantern festival/i, 'lightfest'],  // instalacje świetlne (The Light Village) – ikonka do czasu zdjęcia (kontrola 29.11)
  [/(f1|grand prix|race) (weekend )?(after-?)?party|house movement/i, 'dj'],  // impreza w weekend F1 to impreza, nie bolid (kontrola 29.11)
  [/abu dhabi grand prix|etihad airways[\s\S]*grand prix/i, 'lm_yas_marina_circuit'],  // 3.12 Bartosz: F1 to nie prototyp wyścigowy – prawdziwy tor Yas Marina
  [/grand prix|formula|\bf1\b|motor|karting|kartdrome|autodrome|driving experience/i, 'motorsport'],
  [/^(?![\s\S]*(exhibition|museum|through time|in society|trade and art|history of))[\s\S]*\bcamels?\b/i, 'camel'],  // wystawa o wielbłądach w muzeum ≠ żywy wielbłąd na uwięzi (Tracks Through Time, ZNM – tester B 30.11)
  [/karaoke/i, 'night_out'],
  [/\bquiz\b/i, 'quiz'],
  [/\bbooks?\b|warraqeen|book (club|fair|launch|presentation|market)|library|reading|poetry/i, 'books'],
  [/\btalk\b|lecture|panel|in conversation|seminar/i, 'talk'],
  // wycieczka z przewodnikiem po souku to nie nocny targ z lampionami (Biennial guided walking tours, Souq Al Mina – tester A 27.11)
  [/guided (walking )?tours?|walking tours?/i, 'walking_tour'],
  [/night market|flea|bazaar|farmers'? market|winter market|christmas market|craft market|food market|urban market|souq|souk/i, 'market'],
  [/workshop|arts (and|&) crafts|craft/i, 'workshop'], // ogólne warsztaty – po tańcu, jodze itd.
  // muzeum nauki (Sharjah Science Museum) to nie galeria z rzeźbą – ikonka do czasu zdjęcia (kontrola 28.11)
  [/science (museum|cent(re|er)|world)|discovery cent(re|er)/i, 'science'],
  [/frieze|biennial|biennale|art fair|art week|art dubai|art abu dhabi|abu dhabi art|art exhibition|gallery|alserkal|jameel arts|421 arts|art foundation|art museum|tashkeel/i, 'artfair'],
  [/teamlab|immersive|digital art|museum|art gallery|biennial/i, 'museums'],
  // na końcu: bieg w parku archeologicznym to nadal bieg
  // fort/zamek ma własne zdjęcie (albo ikonkę) – nie uliczkę starego miasta z wieżą wiatrową
  [/\bfort\b|castle|(?<!dibba al )\bhisn\b|qasr al hosn/i, 'fort'],  // Dibba Al Hisn to miasto, nie fort
  // stanowisko archeologiczne / ruiny (Shimal, Pałac Królowej Saby) – nie zachowana uliczka z wieżą wiatrową (tester 26.11)
  [/archaeolog\w* (site|park)|\bruins\b|queen of sheba|\btombs?\b/i, 'ruins'],
  [/heritage village|heritage area|old village|pearling village|abandoned village|archaeolog|ruins|mud ?brick|historic (district|site|neighbourhood)|al fahidi|al bastakiya|heart of sharjah|qasr al hosn|(?<!dibba al )\bhisn\b/i, 'heritage'],
  // jedzenie i święta (event: brunch świąteczny, kolacja sylwestrowa) – przed plażą/farmą na końcu
  // koncert kolęd / świąteczne śpiewanie – scena z chórem, nie stół z indykiem (tester 26.11)
  // immersyjny spektakl („The Jury Experience: The Deadly Boat Ride”) to nie rejs łódką (tester A 27.11)
  [/jury experience|murder mystery|immersive (theat|show)/i, 'theatre'],
  // chór (One Day Choir 'Unwritten') – nie zespół rockowy (tester A 27.11)
  [/a christmas carol|scrooge|dickens/i, 'theatre'],  // tester A 14.12: sztuka Dickensa dostawała chór (choir-1)
  [/\bcarols?\b|\b(choir|choral)\b[\s\S]*\b(xmas|christmas|festive)\b|christmas (concert|sing|choir)|festive (concert|choir)|season of wonder/i, 'carols'],
  [/\bchoir\b|choral|madrigal/i, 'choir'],  // tester A 9.12: Madrigal Singers (chór) dostawał gitarzystę  // chór bez świąt: własne zdjęcie albo ikonka
  // Chinese New Year w parku to festiwal z lampionami, nie sylwester z fajerwerkami nad wieżowcami; obiad 1 stycznia to obiad (kontrola 28.11)
  [/chinese new year|lunar new year/i, 'festivals'],
  [/new year'?s day\b/i, 'dinner'],
  [/new year|\bnye\b|hogmanay/i, 'nye'],
  // świąteczny koncert / pokaz magii / warsztaty: rodzaj, nie choinka (przegląd 27.11)
  [/\bmagic(ian)? show|magic phil|magic (and|&) illusion|illusionist|mentalist|mind[- ]?read/i, 'theatre'],  // tester A 9.12: mentalista (The Secret Letter) dostawał mężczyzn w galerii  // Joe Labero (iluzjonista) dostawał wokalistę – tester A 2.12
  [/\bmakers\b/i, 'workshop'],  // Little Christmas Makers (prace plastyczne) dostawał koło garncarskie (28.11)
  [/(christmas|xmas|festive)\b.*\bconcert\b/i, 'concert'],
  [/santa|christmas|xmas|\bnatale\b|\bno[eë]l\b/i, 'xmas'],  // brunch z Mikołajem → zdjęcie świąteczne (zgłoszenie 26.11)
  [/\bbrunch\b(?! that burns)/i, 'brunch'],
  // pieczeń w evencie (Festive Roast at Toad in the Hole) dostawała stek w steakhousie (tester B 29.11)
  [/sunday roast|\broast\b|carvery/i, 'roast'],
  [/breakfast/i, 'breakfast'],
  [/dinner|buffet|\blunch\b|sunday roast|\broast\b|tasting menu|by the course|set menu|thanksgiving|turkey|iftar|suhoor/i, 'dinner'],
  [/christmas|xmas|santa|festive|\badvent\b|gingerbread/i, 'xmas'],
  [/boat show|yacht show|boat (&|and) yacht|\bdibs\b/i, 'boatshow'],  // pokaz łodzi na nabrzeżu, nie hala targowa (zgłoszenie 28.11)
  [/\bexpo\b|trade (show|fair)|summit|conference|\bforum\b|(international|games|food|jewell?ery|perfumes?|watch|boat|motor|hunting)\b.*\b(exhibition|show)\b/i, 'expo'],
  [/concert|world tour/i, 'concert'],
  // na samym końcu, tylko gdy nic innego nie pasuje (koncert na plaży to koncert)
  // farma pereł i rejsy łodzią mają własne zdjęcia (albo ikonkę) – nie gaj palmowy
  [/pearl (farm|diving|journey)|\bpearls?\b.*\b(farm|tour|trip)/i, 'pearl'],
  [/speed ?boat|yellow ?boats?|\brib (tour|ride|boat)/i, 'speedboat'],  // szybka łódź (The Yellow Boats) ≠ dhow pod klifami Musandam (tester B 30.11)
  [/\babra\b|\bdhow\b|boat (ride|trip|tour|cruise)|creek cruise|ferry/i, 'boat'],
  [/oasis/i, 'farm'],          // zdjęcie 'farm' to gaj palmowy z falajem = oaza
  [/\bfarm\b/i, 'cropfarm'],  // prawdziwa farma: szklarnie, grządki, zwierzęta
  [/al qudra|love lake/i, 'lakes'],
  // pustynia (wydmy) – też ośrodki na pustyni, np. Ritz-Carlton Al Wadi Desert (nie góry z 'wadi'; zgłoszenie 26.11)
  [/desert (safari|reserve|conservation|park|resort|camp|retreat)|al wadi desert|marmoom|sand ?dunes|dune bash|liwa(?!\))/i, 'desert'],
  [/jebel(?! ali)|hatta|\bwadi\b|mountain|mubazzarah/i, 'daytrips'],
  [/\bbeach\b(?! hotel)/i, 'beaches'],
];

// kategoria (events/places/deals) → klucz zdjęć; sport bez rodzaju → pula różnych sportów
// Czynność w tytule (joga, bieg, warsztaty) wygrywa z miejscem/klimatem w tytule (Time Out Market, targ, plaża):
// „Yoga with POSTURE at Time Out Market” to joga, nie food trucki (Aga 27.11).
const ACTIVITY = new Set(['facepaint', 'yoga', 'running', 'fitness', 'cycling', 'swimming', 'aquafit', 'padel', 'tennis', 'classes', 'painting',
  'cooking', 'workshop', 'quiz', 'boardgames', 'cleanup', 'dance', 'dance_ladies', 'salsa_ladies', 'sport_ladies', 'trampoline', 'obstacle', 'bodybuilding', 'trail_mountain', 'running_kids', 'kidsrun', 'football_kids', 'golf_ladies', 'golf_kids']);
export function ruleFor(text: string): [RegExp, string] | undefined {
  // dekorowanie domków z piernika to święta, nie warsztat garncarski ani kuchnia (Aga 28.11)
  if (/gingerbread/i.test(text)) return [/gingerbread/i, 'xmas'];
  // pokaz baletu / tańca na scenie (Diamonds Ballet Gala, Riverdance, „Music, Dance & Comedy Night”) to scena, nie para tańcząca salsę;
  // ale brunch/kolacja „z baleriną” to posiłek (Prima Ballerina Brunch) – kontrola 28.11
  const show = /ballet|ballerina|riverdance|dance (show|performance|gala|company|theatre)|music,? dance (&|and)|variety (show|night)/i;
  if (show.test(text) && !/\b(brunch|soir[ée]e|dinner|lunch|feast|class(es)?|lessons?)\b/i.test(text)) return [show, 'theatre'];
  // kabaret z kolacją (Paris Paradis – Dinner Show & Live Cabaret) to scena, nie stek w steakhousie; impreza „cabaret party” zostaje imprezą (tester B 1.12)
  if (/\bcabaret\b|dinner show|burlesque/i.test(text) && !/\bparty\b/i.test(text)) return [/cabaret|dinner show|burlesque/i, 'theatre'];
  // tradycyjny taniec emiracki (Ayala, Harbiya, Dabke) wygrywa z „dance” (para salsy) – tester A 29.11
  const folk = RULES.find(([, k]) => k === 'folklore');
  if (folk && folk[0].test(text)) return folk;
  return RULES.find(([re, k]) => ACTIVITY.has(k) && re.test(text)) ?? RULES.find(([re]) => re.test(text));
}

const CAT: Record<string, string[]> = {
  comedy: ['comedy'], music: ['music'], culture: ['culture'], sport: ['sport'], food: ['food'],
  festivals: ['festivals'], festival: ['festivals'], nightlife: ['nightlife'], classes: [], nature: ['nature'],
  community: ['community'], business: ['talk'], family: ['family'], market: ['market'],
  beaches: ['beaches'], parks: ['parks'], museums: ['museums'], attractions: [], active: [],
  kids: ['kids'], markets: ['souk'], studios: [], daytrips: [],
  day_pass: ['day_pass'], ladies_night: ['ladies_night'], brunch: ['brunch'], happy_hour: ['happy_hour'], night_out: ['night_out'], lunch: ['lunch'],
  dinner: ['dinner'], quiz: ['quiz'], breakfast: ['breakfast'], staycation: ['staycation'],
};

// Zdjęcia z widokiem miasta: klucz_miasto (np. day_pass_dubai) – dodawane do puli tylko w tym mieście.
const CITY_SUFFIX: Record<string, string> = { Dubai: 'dubai', 'Abu Dhabi': 'abudhabi', Sharjah: 'sharjah', 'Ras Al Khaimah': 'rak' };
// ...i tylko w dzielnicach, z których ten widok jest prawdziwy (Yas, Saadiyat, Hatta itd. nie dostają panoramy Corniche/Marina).
const SKYLINE_ZONES: Record<string, Set<string> | null> = {
  'Abu Dhabi': new Set(['corniche', 'bateen', 'downtown', 'maryah', 'reem', 'mina']),
  Dubai: new Set(['dxb_marina', 'dxb_palm', 'dxb_downtown', 'dxb_jumeirah', 'dxb_creek', 'dxb_oldtown']),
  Sharjah: new Set(['shj_center', 'shj_heritage']),
  'Ras Al Khaimah': null, // całe miasto
};

// Gdy wpis pasuje do tych rodzajów, a zdjęcia jeszcze nie ma: lepiej ikonka niż obce zdjęcie z kategorii.
const NO_FALLBACK = new Set(['rugby', 'mascots', 'fencing', 'comiccon', 'golf_ladies', 'golf_kids', 'running_kids', 'football_kids', 'speedboat', 'dressage', 'droneshow', 'chess', 'folklore', 'showjumping', 'karting', 'shelter', 'orchestra', 'dolphin', 'zipline', 'skydive', 'balloon', 'ropes', 'waxmuseum', 'lm_sharjah_mosque', 'lm_khalifa_mosque', 'lm_al_majaz', 'butterfly', 'crocodile', 'rainforest', 'immersive', 'santa', 'horseriding', 'ruins', 'carols', 'facepaint', 'sport_ladies', 'sailing', 'obstacle', 'bodybuilding', 'dance_ladies', 'afternoon_tea', 'fort', 'cropfarm', 'pearl', 'boat', 'mangrove', 'cinema_indoor', 'sportscreen', 'legoland', 'trampoline', 'lakes', 'rally', 'carshow', 'aquafit', 'painting', 'cooking', 'workshop', 'aquarium', 'zoo', 'waterpark', 'viewpoint', 'mosque', 'farm', 'bungee', 'flying', 'watersports', 'heritage', 'dance', 'snow', 'ice_rink', 'tennis', 'trail_mountain', 'walking_tour', 'choir', 'surfpark', 'roast', 'indoor_skydive', 'diving', 'kitesurf', 'science', 'awards', 'boatshow', 'italian', 'lm_guggenheim', 'mtb', 'adventure_pass', 'tennis_dd', 'lm_p_coffee_museum', 'lm_p_smccu', 'darts', 'lightfest', 'badminton', 'fashionshow']);

// Pojedyncze pliki z widokiem konkretnego miasta w ogólnej puli (running-2 ma Burj Khalifę): tylko dla tego miasta.
// (Sharjah Half Marathon i bieg w Abu Zabi dostawały panoramę Dubaju – tester 26.11)
const CITY_BY_NAME: Record<string, string> = { 'xmas-118': 'Dubai', 'italian-2': 'Dubai', 'zoo-1': 'Dubai', 'aquapark_sea-1': 'Dubai', 'bungee-1': 'Dubai', 'beaches-5': 'Abu Dhabi', 'dinner-35': 'Dubai', 'skydive-1': 'Dubai', 'zipline-1': 'Dubai', 'sailing-2': 'Dubai', 'viewpoint-1': 'Dubai', 'kitesurf-1': 'Dubai', 'kitesurf-2': 'Dubai',
  'staycation-6': 'Dubai', 'sport_ladies-2': 'Dubai', 'cycling-2': 'Dubai', 'italian-1': 'Dubai', 'cinema-3': 'Dubai', 'boatshow-1': 'Dubai', 'community-5': 'Dubai', 'dj-2': 'Dubai', 'brunch-11': 'Dubai', 'golf-53': 'Dubai', 'golf-62': 'Dubai', 'dj-60': 'Dubai', 'dj-50': 'Dubai', 'night_out-40': 'Dubai', 'night_out-52': 'Dubai', 'nye-40': 'Dubai', 'running-50': 'Dubai', 'yoga-51': 'Dubai', 'day_pass-52': 'Dubai', 'f1screen-60': 'Dubai', 'musical_road-60': 'Fujairah', 'street_food_british-60': 'Dubai', 'dibba_coast-60': 'Fujairah', 'beekeeping-60': 'Dubai', 'rooftop_happy_hour-60': 'Dubai', 'xmas_lobby_sea-60': 'Fujairah', 'ragas-60': 'Dubai', 'seafood_night-60': 'Ras Al Khaimah', 'wellness_villa-60': 'Ajman', 'desert_lunch-60': 'Ras Al Khaimah', 'green_run-60': 'Dubai', 'kids_emotions-60': 'Dubai', 'sports_bar-60': 'Dubai', 'winter_camp-60': 'Dubai', 'kids_run-60': 'Fujairah', 'south_asian_buffet-60': 'Dubai', 'creek_boulevard-60': 'Dubai', 'rooftop_cafe-60': 'Dubai', 'rooftop_dining-60': 'Dubai', 'desert_cafe-60': 'Dubai', 'plant_nursery-60': 'Dubai', 'island_trip-60': 'Dubai', 'breakfast-32': 'Dubai', 'breakfast-31': 'Dubai', 'sushi-80': 'Dubai', 'nightlife-80': 'Dubai',  // 4.12 Gemini: golf z panoramą Dubai Marina; GPT partia 2: panorama miasta w tle
  // zdjęcia Julii – miasto z GPS: namorzyny w Umm Al Quwain
  'night_out-7': 'Dubai',  // tester 4.12: lounge z widokiem na Burj Khalifę – dostał Crafty Fox (Abu Zabi) i Socials (RAK)
  'mangrove-30': 'Umm Al Quwain', 'mangrove-31': 'Umm Al Quwain' };  // panoramy z wieżą jak Burj Khalifa (porządna kontrola 29.11)
const CITY_ONLY = new Map<number, string>([
  [PHOTO_FILES.running?.[1], 'Dubai'],  // running-2
  // bungee-1 to Dubai Marina z wieżowcami – nie dla Bungee at Yas Bay (Abu Zabi, tester B 28.11)
  ...(PHOTO_FILES.bungee ?? []).filter((f) => PHOTO_NAMES.get(f) === 'bungee-1').map((f) => [f, 'Dubai'] as [number, string]),
  // tennis-1: kort z Burj Khalifą w tle – tylko Dubaj (kontrola 28.11)
  ...(PHOTO_FILES.tennis ?? []).filter((f) => PHOTO_NAMES.get(f) === 'tennis-1').map((f) => [f, 'Dubai'] as [number, string]),
  // widok jednego miasta w ogólnej puli – po nazwie pliku (Yas SkyDive Arena dostała skok nad Palmą – Bartosz 29.11)
  ...Object.values(PHOTO_FILES as Record<string, number[]>).flat().filter((f) => CITY_BY_NAME[PHOTO_NAMES.get(f) ?? ''])
    .map((f) => [f, CITY_BY_NAME[PHOTO_NAMES.get(f) ?? '']] as [number, string]),
].filter(([f]) => f != null) as [number, string][]);

// Zdjęcia o bardzo konkretnej treści w ogólnej puli kategorii (oferty biorą zdjęcie z puli typu oferty):
// tylko dla kart, których tytuł/miejsce do nich pasuje. Inaczej każda „night out” miała karaoke, każda kolacja
// – kuchnię indyjską albo teppanyaki, każdy day pass – basen wśród wydm (tester 27.11).
const ONLY_IF = new Map<string, RegExp>([
  // GPT 21.12: piłka w czapce Mikołaja – tylko karty świąteczne
  ['basketball-70', /festive|christmas|holiday|santa|xmas/i],
  // 14.12 GPT święta w stylu ZEA – tylko gdy karta pasuje do sceny
  ['xmas-103', /market|bazaar|\bfair\b|village|souk|stalls?\b|winter wonderland/i],
  ['xmas-108', /carol|choir|sing/i],
  ['xmas-112', /workshop|craft|wreath|bauble|ornament|diy|class|making|decorat/i],
  ['xmas-113', /desert|camp|dune|safari|bedouin/i],
  ['xmas-115', /movie|cinema|film|screening/i],
  ['xmas-116', /santa|famil|kids|child|grotto/i],
  ['xmas-111', /party|night|gala|rooftop|celebrat|ladies|drinks|nye/i],
  ['xmas-104', /beach|resort|pool|day ?pass/i],
  ['santa-61', /\bski\b|snow|frost/i],  // 16.12: ludzie w płaszczach – tylko tam, gdzie jest śnieg (Ski Dubai)
  ['xmas-117', /\btea\b/i],  // 16.12: patera do herbaty tylko przy świątecznej herbatce, nie przy brunchu
  ['xmas-70', /gingerbread/i],  // 16.12: domek z piernika w holu – nie przy kolacjach i brunchach (kontrola AI: słabe)
  // tester B 10.12: Topgolf nocą z panoramą (golf-62) przy turnieju zawodowym (Hero Dubai Desert Classic) – drugi raz po Abu Dhabi Championship 9.12: reguła zamiast PHOTO_PICK
  ['golf-62', /topgolf|driving range|\brange\b|after ?work|social|night|floodlit/i],
  // tester A 10.12: muzyk z gitarą przy stołach (brunch-62) przy after party z DJ-em (Mama's Brunch After Party)
  ['brunch-62', /^(?![\s\S]*(after ?party|\bdj\b))/i],
  // tester A 10.12: gala w sali balowej (nye-50) przy imprezie sylwestrowej na plaży wyspy (Maya NYE Beach Party); fajerwerki nad plażą (nye-4) przy gali w hotelu w mieście
  ['nye-50', /^(?![\s\S]*(beach|island|yacht|boat|festival|jais|fireworks|park\b))/i],  // tester A 15.12: gala w sali balowej przy plenerowych festiwalach sylwestrowych (Sheikh Zayed Festival, RAKNYE)
  ['nye-4', /^(?![\s\S]*gala dinner)/i],
  // tester A 10.12: gala z czerwonymi obrusami w sali balowej (xmas-73) przy kolacji na plaży (Cielo, Five Luxe JBR) i lunchu na dachu (Luchador)
  ['xmas-73', /^(?![\s\S]*(beach|rooftop|terrace|seaside|\bpool|\bjbr\b|fiesta))/i],
  // 9.12 przegląd: sushi z szampanem (brunch-5) przy brunchach w pubach i grillowniach – tylko brunch azjatycki / z owocami morza
  ['brunch-5', /sushi|japan|asian|nikkei|seafood|oyster|surf|sanctum/i],
  // tester A 5.12: kort tenisowy nocą (sport-3) przy DEKA STRONG; jarmark w zimowych płaszczach / nocny jarmark przy przyjeździe Mikołaja na plażę i wieczorze w pubie;
  // targ uliczny z grillem (food-4) przy kolacji z wagyu w hotelowym lobby
  ['sport-3', /tennis/i],
  ['daytrips-81', /^(?![\s\S]*hatta)/i],  // tester B 13.12: górzyste wybrzeże z morzem nie przy Hatta (góry, bez morza) – Hatta Cultural Nights, Hatta Winter
  // tester A 6.12: stadion piłkarski (sport-1) przy biegu w parku i pokazie walki bokserskiej w pubie; wyścig konny (horse-1) przy przejażdżce konnej;
  // Mikołaj w saniach z rodzinami (xmas-74) przy afterparty 21+
  ['sport-1', /^(?![\s\S]*(meydan|racecourse|dragon ?boat|sailing|regatta|rowing|swim|dhow))[\s\S]*(football|soccer|\bfc\b|\bvs\.?\b|league|\bcup\b|stadium|derby)/i],
  // tester A 9.12: drugi wpis 'horse-1' niżej (nie polo) nadpisywał ten w Mapie – warunki połączone
  ['horse-1', /^(?![\s\S]*\bpolo\b)[\s\S]*(rac(e|es|ing)|derby|jockey|racecourse|meydan|endurance|\bcup\b|classic|stakes)/i],
  ['xmas-74', /santa|famil|kids|child|grotto|toy|festive season|elf|elves/i],
  // tester B 5.12: kolarze (mężczyźni) przy Hudayriyat Women's Cycling; sprzedaż staroci w dzień przy RAK Night Market; hala targów książki przy klubie książki
  ['cycling-1', /^(?![\s\S]*\b(women'?s?|ladies|girls)\b)/i],
  // tester A 8.12: mężczyźni na zdjęciu przy ofercie tylko dla pań (Ladies' Brunch w Majdolin dostawał brunch-61 z dwoma mężczyznami)
  ['brunch-61', /^(?![\s\S]*\b(ladies|women'?s?|girls)\b)/i],
  ['brunch-64', /^(?![\s\S]*\b(ladies|women'?s?|girls)\b)/i],
  ['night_out-40', /^(?![\s\S]*\b(ladies|women'?s?|girls)\b)/i],
  ['night_out-52', /^(?![\s\S]*\b(ladies|women'?s?|girls)\b)/i],
  ['day_pass-50', /^(?![\s\S]*\b(ladies|women'?s?|girls)\b)/i],
  ['market-80', /flea|vintage|pre-?loved|second.?hand|car ?boot|antique|thrift|book/i],
  ['books-80', /book ?fair|book festival|literature festival|reading festival|bookends|house of wisdom|book market|book sale/i],
  ['xmas-60', /market|bazaar|\bfair\b|village|souk|stalls?\b|winter wonderland/i],
  ['xmas-71', /market|bazaar|\bfair\b|village|souk|stalls?\b|winter wonderland/i],
  ['food-4', /market|street food|food truck|festival|hawker|night bazaar|carnival/i],
  // 4.12 GPT zamienniki: tematyczne zdjęcia tylko przy pasujących kartach
  ['dinner-80', /arabic|arabian|turkish|lebanese|mezze|emirati|mangal|levant|ottoman|persian|iranian|middle east/i],
  ['dinner-81', /arabic|arabian|emirati|iftar|ouzi|majlis|bedouin|khaleeji/i],
  ['dinner-82', /arabic|arabian|oud|emirati|lebanese|tarab/i],
  ['dinner-83', /arabic|arabian|shawarma|emirati|lebanese|syrian/i],
  ['xmas-80', /tree lighting|light(s|ing)? up|illumination/i],
  ['xmas-72', /tree lighting|light(s|ing)? up|illumination/i],
  ['theatre-81', /musical|ballet|dance|dancers|nutcracker|snegurochka|snow maiden|operetta|folk/i],
  ['theatre-82', /russian|snegurochka|morozko|snow maiden|ded moroz|winter tale/i],
  ['museums-81', /natural history|wildlife|fossil|dinosaur|botanical/i],
  ['diving-80', /khorfakkan|fujairah|dibba|reef|snorkel|\bsea\b|ocean|east coast/i],
  ['theatre-62', /circus|acrobat|aerial|cirque|trapeze/i],  // 4.12: akrobaci tylko przy cyrku
  // tester 4.12: dinner-40 (stek, nocna panorama) dawało Filipino/Polynesian/Asian buffet, Wine and Cheese i grill w Fudżajrze; dinner-35 (Burj Al Arab w tle) przy Arabic Night w Al Barsha;
  // culture-6 (tancerze ludowi) przy sztuce teatralnej (This Room) i malajalamskim show (Alaypayuthey)
  ['dinner-40', /steak|tomahawk|wagyu|entrec|wellington|welly|ribeye|sirloin|\bgrill\b|grill house|chophouse|\bmeat/i],
  // tester A 9.12: drugi wpis 'dinner-35' (kuchnia arabska) nadpisywał ten (okolice Burj Al Arab) – usunięty
  ['dinner-35', /burj al arab|madinat|umm suqeim|jumeirah beach hotel|jumeirah al naseem|al qasr|mina a.salam|marsa al arab|al sufouh/i],
  ['culture-6', /folk|folklore|heritage|traditional|harbiya|ayala|ayyala|dabke|eid al etihad|national day|cultural festival|emirati/i],
  ['dj-60', /beach|pool|day ?party|daytime|sunday|be beach|club \w* beach|cove|sunset/i],
  // GPT partia 2 (4.12): zdjęcia z konkretną treścią tylko do pasujących tytułów
  ['dj-50', /rooftop|sunset|terrace|sky|penthouse|day ?party|daytime|beach/i],  // przegląd Home 4.12: Charlotte de Witte (noc, klub) dostawała zachód słońca
  ['kids_indoor-50', /soft ?play|play ?area|playground|ball ?pit|indoor play|play ?zone|play ?cent(er|re)|kids ?zone/i],
  ['brunch-50', /^(?!.*\bnight\b)/i],  // przegląd Home 4.12: brunch przy basenie w dzień – nie dla „Night Brunch”
  ['concert-50', /^(?!.*(speakeasy|lounge|jazz|acoustic|open mic|cafe|café|piano|candlelight|intimate|unplugged))/i],
  ['concert-51', /^(?!.*(speakeasy|open mic|acoustic|cafe|café|unplugged))/i],
  ['indian_dance-60', /indian|bharat|kathak|ramayana|bollywood|diwali|odissi|kuchipudi|mohiniyattam|classical dance/i],
  ['bbq-60', /bbq|barbecue|barbeque|grill/i],
  ['beaches-61', /ras al khaimah|\brak\b|fujairah|khor ?fakkan|dibba|kalba|marjan|hamra|mina al arab/i],  // góry w tle
  ['fishmarket-60', /fish|seafood|catch/i],
  ['museums-60', /heritage|histor|archaeolog|maritime|pearl|national museum|sharjah museum|emirati|civili[sz]ation|islamic|sustainab|dewa/i],
  ['market-60', /fruit|vegetable|\bdates?\b|mina|fresh|farmers|organic|souq al jubail|jubail/i],
  ['market-61', /ripe|farmers|organic|food|winter|family|artisan|bread|produce/i],
  ['theatre-50', /ballet|nutcracker|swan lake|giselle|sleeping beauty|bolshoi|dance/i],
  ['concert-52', /jazz|sax|trio|lounge music|swing|blues/i],
  ['exhibition-51', /museum|antiq|archae|histor|ancient|louvre|artefact|artifact|civili[sz]ation/i],
  ['exhibition-52', /immersive|digital|light|projection|teamlab|interactive|multimedia/i],
  ['workshop-50', /pottery|ceramic|clay|wheel/i],
  ['workshop-51', /candle|soap|perfume|scent|aroma|balm|skincare/i],
  ['sport-50', /padel/i],
  ['sport-51', /football|soccer|futsal|5.?a.?side/i],
  ['golf-41', /topgolf|driving range|\brange\b|night golf|floodlit/i],
  ['desert-51', /safari|dune|4x4|bashing|desert drive/i],
  ['kids_indoor-51', /trampoline|bounce|jump/i],
  ['cinema-51', /^(?![\s\S]*(outdoor|open.?air|rooftop|under the stars|drive.?in|\bbeach\b|\bgarden\b|\bpark\b))/i],  // 15.12: sala kinowa przy kinie plenerowym (JLT Park)
  ['cinema-50', /outdoor|open.?air|rooftop|under the stars|drive.?in|beach|garden|park/i],
  ['market-51', /night|food|street food|evening|hawker/i],
  ['xmas-51', /dinner|lunch|brunch|feast|turkey|roast|menu/i],
  ['xmas-53', /carol|choir|sing/i],
  ['kids-51', /craft|art|make|workshop|creative|paint/i],
  ['happy_hour-50', /sport|match|game|screen|pub|football|rugby|\bf1\b|grand prix/i],
  ['brunch-53', /asian|japan|chinese|dim sum|sushi|pan.?asian|thai|korean|izakaya/i],
  ['food-51', /burger|taco|mexican|american|street food|diner/i],
  ['food-50', /truck|street food|market|festival|hawker/i],
  ['dinner-51', /arab|leban|emirati|middle eastern|iftar|mezze|ramadan|mandi|turkish|majlis/i],
  ['parks-51', /lake|boat|pond|water/i],
  ['running-51', /trail|mountain|hatta|jebel|jais|hike|ultra|wadi/i],
  ['running-50', /night|glow|evening|neon|moon/i],
  ['nationalday-51', /national day|union day|eid al etihad|heritage|ayyala|folk/i],
  ['dj-40', /beach|pool|day ?party|daytime|be beach|club \w* beach|cove/i],  // GPT 2: DJ przy basenie w dzień
  ['dj-51', /beach|sunset|day ?party|cove|sand/i],  // GPT 2: DJ na plaży o zachodzie
  ['nye-52', /beach|sand|shore/i],  // GPT 2: Sylwester na plaży
  ['nye-51', /terrace|rooftop|beach|view|sea|marina|fireworks/i],  // GPT 2: taras z widokiem na fajerwerki nad morzem  // 4.12: impreza przy basenie, nie klub nocny
  ['italian-2', /beach|mare|\bsea\b|saadiyat|palm|lunch|aperitivo|workcation|pool/i],  // taras przy plaży w dzień – nie dla pubu/klubu golfowego (AI 29.11)
  ['nightlife-3', /beach|surf club|bar du port|\bbdp\b|sunset|sundown|pool|playa|barbossa|aloha/i],
  // 29.11 nowe z Canvy: kuchnie tylko przy swojej kuchni, ring tylko przy walkach, wieczorny brunch tylko wieczorem, sprzątanie plaży tylko przy akcjach eko
  ['dinner-10', /sushi|japanese|omakase|izakaya|teppan|bento|gyoza|ebisu|hiru gozen|baoli|karma/i], ['dinner-11', /asian|chinese|thai|ramen|dim ?sum|noodle|korean|vietnam|shanghai|five spice|cantonese/i],
  ['dinner-12', /italian|pizza|pasta|trattoria|osteria/i], ['dinner-13', /mexican|taco|tex.?mex|latin|cantina|margarita/i],
  ['sport-4', /box|fight|\bmma\b|combat|muay|kickbox|wrestl|\bufc\b/i], ['brunch-11', /night|evening|sundown|sunset|after dark|\bpm\b/i],
  ['community-5', /clean|litter|eco\b|sustainab|plastic|beach day/i],
  // porządna kontrola 29.11: kort pod gołym niebem nie dla zajęć „(Indoor)”; dzienny targ nie dla nocnego; buggy nie dla pokazu motocross;
  // joga na plaży nie dla studia, stajni ani dzielnicy biurowej
  ['padel-1', /^(?![\s\S]*\bindoor\b)/i], ['padel-3', /^(?![\s\S]*\bindoor\b)/i], ['padel-4', /\bindoor\b|padel kingdom/i], ['classes-1', /pottery|ceramic|clay|wheel throwing/i] /* 2.12 Aga: koło garncarskie tylko dla ceramiki */,  // 1.12: kort w hali tylko dla padla w hali
  ['market-3', /^(?![\s\S]*night market)/i],
  // tester A 3.12: pole golfowe Yas Links nie dla salonu gier w Yas Mall ani nabrzeża Yas Bay; marokańska herbata nie dla brytyjskiego afternoon tea (Raffles Salon)
  ['lm_yas-3', /golf|links/i], ['afternoon_tea-30', /morocc|arab|emirati|karak|chai|majlis|mint tea|oriental|bedouin/i],
  ['rally-2', /^(?![\s\S]*(nitro circus|motocross))/i], ['rally-3', /^(?![\s\S]*(nitro circus|motocross))/i], ['rally-4', /^(?![\s\S]*(nitro circus|motocross))/i],
  ['yoga-1', /^(?![\s\S]*(studio|equine|horses|\bdifc\b))/i],
  // zdjęcia Julii o konkretnej treści
  ['dinner-30', /seafood|calamari|fish|squid|fritto/i], ['dinner-31', /arab|leban|turkish|levant|manakish|manousheh|pide|mezze/i],
  ['desert-33', /camp|safari|bedouin|bbq|dinner|overnight|glamping/i], ['desert-34', /camp|safari|bedouin|bbq|dinner|overnight|glamping/i], ['desert-35', /camp|safari|bedouin|bbq|dinner|overnight|glamping/i], ['dinner-32', /arab|leban|levant|falafel|mezze|syrian|middle east/i],
  ['happy_hour-30', /pool|beach|aperol|spritz|aperitivo|sunset|sundown/i],
  ['dinner-33', /arab|leban|levant|emirati|turkish|shawarma|falafel|mezze|syrian|middle east|oriental|iftar|majlis|persian|moroccan|mixed grill|mangal/i], ['dinner-34', /arab|leban|levant|emirati|turkish|shawarma|falafel|mezze|syrian|middle east|oriental|iftar|majlis|persian|moroccan|mixed grill|mangal/i], ['breakfast-34', /arab|leban|levant|emirati|turkish|shawarma|falafel|mezze|syrian|middle east|oriental|iftar|majlis|persian|moroccan|mixed grill|mangal/i], ['lunch-30', /soup|lentil|arab|leban|emirati|iftar|ramadan/i],
  // stek z czerwonym winem tylko tam, gdzie nie zapowiedziano innej kuchni; stolik przy księżycu nie dla lunchu/bufetu
  ['dinner-1', /^(?![\s\S]*(taco|pizza|ramen|thai|asian|filipino|sushi|bento|moules|mussel|dessert|schnitz|street food|greek|cheese|charcuterie|paella|ceviche|seafood|lobster|orient|indian|bhatia|arab|turkish|crab|vegan|vegetarian|pasta|italian|chinese|korean|japanese|mexican|curry|biryani|buffet))/i], ['dinner-4', /^(?![\s\S]*(sultan|diwan|taco|pizza|ramen|thai|asian|filipino|sushi|bento|moules|mussel|dessert|schnitz|street food|greek|cheese|charcuterie|paella|ceviche|seafood|lobster|orient|indian|bhatia|arab|turkish|crab|vegan|vegetarian|pasta|italian|chinese|korean|japanese|mexican|curry|biryani|buffet))/i],
  ['dinner-9', /^(?![\s\S]*(lunch|buffet|brunch))/i],
  // dzienne zdjęcia brunchu nie dla brunchu nocnego / wieczornego
  ...['brunch-1', 'brunch-3', 'brunch-4', 'brunch-6', 'brunch-7', 'brunch-8', 'brunch-9'].map((n) => [n, /^(?![\s\S]*(night|evening|after dark))/i] as [string, RegExp]),
  ['horse-80', /^(?![\s\S]*(race|racing|racecourse|derby|stakes|polo))/i],  // amazonka na pustyni nie dla dnia wyścigów (Al Ain Racecourse, tester A 1.12)
  ['nationalday-1', /^(?![\s\S]*(kids|children|family|morning|workshop|activities))/i],  // nocna flaga nie dla dziennych zajęć dla dzieci (mycaboodle, tester A 1.12)
  ['nye-2', /gala|dinner|degustation|brunch|party|feast|buffet|lounge|restaurant|hotel|resort/i],  // stół sylwestrowy nie dla publicznych fajerwerków (Manar Mall, tester A 1.12)
  ['ladies_night-6', /^(?![\s\S]*(pool|beach|ladies'? day))/i],  // wieczorny dach z panoramą nie dla dziennych ladies day przy basenie
  ['fitness-1', /^(?![\s\S]*(\bindoor\b|\bpark\b|warqa))/i],
  ['fitness-2', /^(?![\s\S]*(\bindoor\b|\bpark\b|warqa))/i],  // treningi nad morzem – nie dla parku w mieście (Al Warqa'a, Bartosz 29.11)
  ...['staycation-1', 'staycation-2', 'staycation-5'].map((n) => [n, /^(?![\s\S]*(urban|city getaway|downtown))/i] as [string, RegExp]),  // widok na morze nie dla hotelu w centrum
  ['boardgames-1', /^(?![\s\S]*chess)/i], ['boardgames-2', /^(?![\s\S]*chess)/i],
  // 29.11 (Bartosz): plaże z AI wyglądające na Karaiby/Florydę/Morze Śródziemne – to nie ZEA; zdjęcie obrócone o 90°
  // tester B 30.11: abra przy wieżach wiatrowych tylko dla abry/zatoki; dhow pod klifami tylko dla dhow/rejsu (Abra w RAK Creek i speedboat na Yas dostawały Musandam)
  ['boat-1', /abra|creek|heritage|wind ?tower/i], ['boat-2', /dhow|musandam|khasab|cruise|sail|fjord/i],
  ['beaches-1', /(?!)/],
  ['beaches-3', /(?!)/],
  ['beaches-4', /(?!)/],
  ['lm_p_sharjah_museum_of_islamic_ci-2', /(?!)/],
  ['lm_p_emirates_park_zoo-2', /(?!)/],  // słoń przy murze – wygląda jak budowa (Bartosz 29.11)
  // prawdziwe zdjęcia ogólne z 28.11 – tylko gdy pasują do treści (Biennale to nie dinozaury, wędrówka po wadi to nie rejs dhow)
  ['museums-81', /natural history|dinosaur|fossil/i],
  ['museums-80', /archaeolog|heritage|histor|artefact|artifact|ancient|antiquit/i],
  // tester A 10.12: dhow pod klifami Musandam (daytrips-4) dawał każdy rejs w Dubaju (Unique Sailing Boat Cruises, Dubai Marina Dinner Cruise) – tylko Musandam/Dibba
  ['daytrips-4', /musandam|khasab|fjord|dibba/i],
  // tester A 10.12: górska droga przez wadi (daytrips-1) była ostatnią siatką dla ~30 wycieczek (jachty, helikopter, balon, kajak, zwiedzanie miast) – tylko góry/wadi
  ['daytrips-1', /wadi|mountain|jebel|jabal|hatta|hajar|jais|off.?road|4x4|musical road|masfout|fossil rock/i],
  // pustynne safari 4x4 tylko przy safari/wydmach – wędrówka po wadi to nie dune bashing; boisko amatorskie tylko przy grze amatorskiej, nie przy meczu ligi (28.11)
  ['daytrips-61', /safari|dune|desert|4x4|off.?road/i],
  // tester A 10.12: daytrips-80 to skalista góra z turystami (wędrówka), nie safari na wydmach – dawał Evening Desert Safari, Premium Red Dunes, BBQ Dinner
  ['daytrips-80', /mleiha|fossil rock|hik(e|ing)|trek|mountain|wadi|jebel|jabal/i],
  ['football-80', /amateur|social|casual|pick.?up|futsal|5.?a.?side|7.?a.?side|kick.?about|league night|beginners?/i],
  ['yoga-2', /beach|sunrise|sea\b|shore/i],
  // kryty basen spa nocą i basen wśród wydm – tylko gdy oferta jest o spa / pustynnym kurorcie (Al Maya, Hilton Yas dostawały spa, 28.11)
  ['day_pass-8', /desert|dune|bab al shams|qasr al sarab|al wadi|telal|mleiha|liwa/i],
  ['mosque-1', /old|historic|heritage|al bidya|village|small|ancient|mud|al badiyah/i],
  // ludzie szkicujący rzeźbę: tylko zajęcia rysunku, nie wystawy (Spices and Wonders, zgłoszenie Agi 27.11)
  ['lm_louvre_in-3', /draw|sketch|art class|workshop|life drawing|atelier/i],
  // kontrola doboru zdjęć 27.11: zdjęcia z konkretną kuchnią / czynnością tylko dla pasujących kart
  // panie śpiewające na scenie: nie dla after party z DJ-em (Mama's Brunch After Party – tester A 28.11)
  // tester B 20.12: „Mama After Dark – Night Swim” (basen na dachu) dostawał śpiewające panie – nie przy basenie / pływaniu
  ['night_out-1', /^(?![\s\S]*(\bswim|pool\b))[\s\S]*(karaoke|open mic|live (music|band)|band|singer|gig|after ?dark|night shift|raise a mic)/i],
  ['dinner-5', /arab|leban|mezze|emirati|turkish|shawarma|middle east|oriental|syrian|iftar|sultan|levant|majlis|persian|moroccan|dawat|journey to the orient/i],
  ['dinner-6', /(?!)/],  // Florencja w tle – to nie ZEA (29.11)
  ['lunch-5', /dim sum|chinese|cantonese|yum cha|asian|teahouse/i],
  // stek / grill w barze na plaży to nie owoce morza (Josper Grill Steak, Mixed Grill Monday – kontrola 28.11)
  ['dinner-3', /seafood|fish|crab|ceviche|lobster|oyster|prawn|surf (and|&) turf|^(?![\s\S]*(steak|grill|mangal|meat|tomahawk|burger|wings))[\s\S]*beach/i],
  ['breakfast-6', /arab|emirati|leban|turkish|middle east|abra|majlis/i],
  ['zoo-1', /\bzoo\b|safari|wildlife park|emirates park/i],
  ['desert-2', /resort|camp|glamping|\bstay\b|ritz|retreat|lodge|hotel/i],
  ['lm_etihad_arena_in-2', /comedy|stand[- ]?up|comedian|talk|keynote|awards|smith/i],
  ['night_out-5', /karaoke/i],
  ['ladies_night-9', /karaoke|sing/i],  // panie śpiewają karaoke – nie przy ladies night z DJ-em (HUSHH, tester A 27.11)
  ['night_out-6', /shisha|hookah|arabic|lebanese|levant|majlis|turkish|moroccan|persian|emirati/i],
  ['dinner-7', /indian|biryani|curry|tandoor|desi|pakistani|dawat|punjabi|bhatia|masala|kerala|thali|nepal|sri lankan|mughal/i],
  ['dinner-8', /teppan|hibachi|benihana|yakiniku|robata/i],  // kucharz przy płycie teppanyaki – nie dla sushi/bento (porządna kontrola 29.11)
  ['day_pass-8', /desert|bab al shams|al maha|qasr al sarab|telal|mleiha|al wadi|liwa|dunes?\b/i],
  // tester B 27.11: świece Candlelight przy recitalu Yuja Wang; wydmy przy biegu na plaży Al Heera i w Ripe Market;
  // stół z indykiem przy zapalaniu choinki; kameralny klub z gitarą przy koncertach w arenie (Home Alone, Encanto) i festiwalu na plaży
  ['candlelight-5', /candlelight/i],
  ['running-3', /desert|dunes?\b|trail|qudra|wadi|mountain|ultra|sand/i],
  ['xmas-1', /brunch|dinner|lunch|feast|roast|turkey|buffet|menu|dining|supper|tea\b|meal|table|restaurant|grill|kitchen/i],
  ['xmas-2', /brunch|dinner|lunch|feast|roast|turkey|buffet|menu|dining|supper|tea\b|meal|table|restaurant|grill|kitchen/i],
  // Christmas Day w Turtle Bay Bar & Grill dostał jarmark świąteczny (zgłoszenie 27.11): jarmark tylko dla jarmarków,
  // choinka na dziedzińcu nie dla posiłków – kolacja/lunch/brunch świąteczny dostaje tylko stół (xmas-1, xmas-2)
  ['xmas-4', /market|bazaar|\bfair\b|village|souk|stalls?\b|winter wonderland/i],
  ['xmas-7', /market|bazaar|\bfair\b|village|souk|stalls?\b|winter wonderland/i],
  ['xmas-3', /^(?![\s\S]*(brunch|dinner|lunch|feast|roast|turkey|buffet|menu|dining|supper|tea\b|meal|restaurant|grill|kitchen|four[- ]course|set menu))/i],
  ['xmas-6', /^(?![\s\S]*(brunch|dinner|lunch|feast|roast|turkey|buffet|menu|dining|supper|tea\b|meal|restaurant|grill|kitchen|four[- ]course|set menu))/i],
  ['concert-5', /^(?![\s\S]*(arena|stadium|festival|beach|park\b|circuit|amphitheat|in concert|district|yasalam|after[- ]race|etihad (live|park)|harbour))/i],
  // kryty basen hotelowy: nie dla klubu plażowego / leżaka na plaży (Yas Beach, Soluna – tester A 28.11)
  // (wcześniej klucz day_pass-7 był w mapie dwa razy i druga linia kasowała pierwszą – Hilton/Crowne Plaza Yas znów dostawały nocne spa)
  ['day_pass-7', /^(?![\s\S]*(beach|sun ?lounger|sunbed))[\s\S]*(\bspa\b|indoor|wellness|hammam)/i],
  // pancakes i kawa: nie dla brunchu wieczornego (Bella's Friday Late Brunch od 18:30 – tester B 28.11)
  ['brunch-2', /^(?![\s\S]*(late brunch|after dark|evening|night|aperitivo|sundowner|\bpm\b))/i],
  ['brunch-10', /tokyo|sut[eē]ki|yashoku|buranchi|tempura|dai pai dong|mekong|akira back|roka\b|boldly asian|shang palace|asian|japanese|chinese|dim sum|sushi|zuma|thai|korean|vietnam|izakaya|yum cha|baikingu|cantonese|nobu|hakkasan|shanghai|noodle|ramen|sake|nikkei|peking|bao\b/i],
  // kontrola 28.11: bar sportowy z ekranami tylko dla pubów/sportu (nie „Rosé Piscine” na plaży); kran z piwem nie przy aperitivo;
  // piwo i skrzydełka tylko przy pubie; zespół w pubie nie przy DJ/after party/karaoke; pełna orkiestra nie przy recitalu;
  // dhow tylko przy wyścigu dhow, katamaran SailGP tylko przy SailGP
  ['happy_hour-10', /^(?![\s\S]*(beach|sunset|sundown|golden hour|pool|piscine|rooftop))[\s\S]*(sport|\bpub\b|tavern|mcgettigan|irish|tap ?house|match|game|screens?|brew|beer|pint|guinness|bingo)/i],
  // 2.12: bar z nalewakami i meczem tylko przy pubie / barze sportowym (dostawały go LPM „Cinq à Sept”, CLAP, Li Jiang)
  ['happy_hour-5', /^(?![\s\S]*(aperitivo|ap[ée]ro|aperol|ros[ée]|champagne|prosecco|spritz|beach|pool|piscine|cocktail|sunset|sundown|rooftop))[\s\S]*(\bpub\b|tavern|mcgettigan|irish|tap ?house|sports? bar|brew|beer|pint|guinness|crafty fox|armada|carine|belgian|foxy)/i],
  // pub w środku (happy_hour-1, -8) nie przy zachodzie słońca / basenie / dachu; taras nad morzem o zachodzie (-2, -3, -4, -9) nie przy pubie
  ['happy_hour-1', /^(?![\s\S]*(sunset|sundown|beach|pool|piscine|rooftop|terrace|sky))/i],
  ['happy_hour-8', /^(?![\s\S]*(sunset|sundown|beach|pool|piscine|rooftop|terrace|sky))/i],
  ['happy_hour-2', /^(?![\s\S]*(\bpub\b|tavern|gastropub|irish|mcgettigan|sports bar|distillery|guinness))/i],
  ['happy_hour-3', /^(?![\s\S]*(\bpub\b|tavern|gastropub|irish|mcgettigan|sports bar|distillery))/i],
  ['happy_hour-4', /^(?![\s\S]*(\bpub\b|tavern|gastropub|irish|mcgettigan|sports bar|distillery))/i],
  ['happy_hour-9', /^(?![\s\S]*(\bpub\b|tavern|gastropub|irish|mcgettigan|sports bar|distillery|guinness))/i],
  ['happy_hour-7', /wings?\b|burger|slider|patties|pint|beer|\bpub\b|sports? bar|mcgettigan|bingo|quiz|bedrock|tap ?house|gastropub/i],
  ['night_out-4', /^(?![\s\S]*(\bdj\b|after ?party|afterparty|karaoke|ap[ée]ro))/i],
  ['orchestra-80', /^(?![\s\S]*(recital|piano|violin|\bsolo\b))/i],
  // 2.12 przegląd całej bazy: arabska orkiestra z oudem tylko przy muzyce arabskiej (dostawały ją Engelbert Humperdinck, The Chainsmokers, Björn Again, Yeng Constantino);
  // wielka scena festiwalowa z laserami nie przy open mic w barze jazzowym ani w speakeasy
  ['concert-8', /arab|tarab|\boud\b|khaleeji|emirati|kuwaiti|haifa|elissa|fairuz|kalthoum|abdel halim|jasmine|kawkab|al sharq|kulthum|dopa world|kfoury|al majed|jassmi|macias|zikr/i],
  ...['concert-1', 'concert-2', 'concert-6', 'concert-7'].map((n) => [n, /^(?![\s\S]*(open mic|speakeasy|jazz ?bar|bingo|acoustic|intimate|listening))/i] as [string, RegExp]),  // tester A 9.12: Bongo's Bingo i kameralny akustyczny Mike Massy dostawali scenę festiwalu z laserami
  // tester A 9.12: arabskie meze (food-1/2) przy kolacji świątecznej we dwoje, azjatyckim menu w Mekong i brunchu z rosé
  ...['food-1', 'food-2'].map((n) => [n, /^(?![\s\S]*(christmas|xmas|festive|boxing day|mistletoe|asian|thai|chinese|japanese|sushi|sake|mekong|ros[ée]\b|riviera|italian|candlelit|for two|new year|nye|alpine|slope))/i] as [string, RegExp]),
  ['sailing-1', /dhow|traditional/i],
  ['sailing-2', /sail ?gp|sail grand prix|catamaran|\bf50\b/i],
]);
// Własne zdjęcia w KATEGORIACH (29.11): pierwszeństwo tylko wtedy, gdy są co najmniej 3 własne zdjęcia BEZ warunku (ONLY_IF).
// Własne zdjęcia z warunkiem (np. szawarma tylko przy kuchni arabskiej) nie chowają zdjęć AI – inaczej „Steak Night” zostawał z ikonką.
{
  const F = PHOTO_FILES as Record<string, number[]>;
  for (const key of Object.keys(F)) {
    if (key.startsWith('lm_')) continue;
    const own = F[key].filter(isOwn);
    const generic = own.filter((f) => !ONLY_IF.has(PHOTO_NAMES.get(f) ?? ''));
    // 30.11 (przegląd zdjęć): stoły świąteczne xmas-1/xmas-2 zostają obok własnych choinek – inaczej 99 świątecznych posiłków miało jedno zdjęcie (xmas-31)
    const keep = key === 'xmas' ? F[key].filter((f) => ['xmas-1', 'xmas-2', 'xmas-6', 'xmas-7', 'xmas-8', 'xmas-9', 'xmas-102', 'xmas-105', 'xmas-109', 'xmas-114', 'xmas-117', 'xmas-100', 'xmas-101', 'xmas-103', 'xmas-104', 'xmas-106', 'xmas-107', 'xmas-108', 'xmas-111', 'xmas-112', 'xmas-113', 'xmas-115', 'xmas-116', 'xmas-118'].includes(PHOTO_NAMES.get(f) ?? '')) : [];
    if (generic.length >= 3 && own.length < F[key].length) F[key] = [...own, ...keep];
  }
}

// Zdjęcia z wieżowcami w ogólnej puli: tylko w miastach z wieżowcami (Ain Al Madhab Gardens w Fudżajrze dostawał park z wieżowcami – tester 27.11)
const TOWERS = new Set(['Dubai', 'Abu Dhabi', 'Sharjah']);
// Zdjęcia z górami w tle: tylko emiraty z górami albo miejsca na wschodnim wybrzeżu / w Hajar (Drift Beach Dubai i Ajman Corniche dostawały plażę z górami – tester B 30.11)
const MOUNTAIN_FILES = new Set(['running-51', 'beaches-7', 'daytrips-81']);  // daytrips-81: górzyste wybrzeże – nie dla Mirfa Public Beach (płaska Al Dhafra, tester A 7.12)
const MOUNTAIN_CITIES = new Set(['Fujairah', 'Ras Al Khaimah']);
// tester A 28.11: śniadanie w łóżku z oknem na wieżowce (Anantara Mina RAK), koktajle z panoramą wieżowców (Bar du Port, RAK)
// tester B 28.11: plaża z wieżowcami (day_pass-3) przy Vida Beach Resort Umm Al Quwain
// 2.12 przegląd: fajerwerki nad wieżowcami (nye-1, nye-3) dostawały kolacje sylwestrowe w Fudżajrze, RAK, Ajmanie i UAQ
const SKYLINE_FILES = new Set(['nye-4', 'nye-40', 'dinner-40', 'night_out-60', 'night_out-8', 'nye-1', 'nye-3', 'ladies_night-6', 'parks-1', 'lunch-3', 'dinner-2', 'night_out-2', 'staycation-6', 'happy_hour-6', 'day_pass-3']);
// Zdjęcia wyłączone (pliki zostają do decyzji właściciela): AI narysowało inny budynek niż prawdziwy
// – Etihad Arena ma pofalowaną, poziomo żłobkowaną fasadę, a nie kopułę ani „czaszę” (zgłoszenie 27.11.2026)
// przegląd 27.11 (Coca-Cola Arena-2 przywrócone: prawdziwa arena JEST okrągła z rombami – zdjęcie z Wikimedia); Opera ma kształt dhow, nie muszli;
// lm_saadiyat-4 i lm_yas-1 pokazują wymyślone budynki (na Yas – ta sama „czasza” co fałszywa Etihad Arena)
// (DISABLED jest zdefiniowane na górze pliku – używa go też blok startowy)
// przegląd 16.12: nocne i zachodowe zdjęcia świąteczne (gala, choinka nocą, taras o zachodzie) przy brunchach i lunchach
const NIGHT = new Set(['dj-1', 'dj-2', 'dj-41', 'nightlife-61',  // 27.12: nocny klub przy imprezach o 14:00
  'brunch-51', 'brunch-62',  // 23.12 (pełny przegląd): wieczorna sala przy brunchach w południe – 12 kart
  'xmas-9', 'xmas-102', 'xmas-52', 'xmas-70', 'xmas-72', 'xmas-73', 'xmas-118', 'xmas-122', 'nationalday-1', 'boxing-1', 'desert-34', 'desert-35', 'lm_dubai_opera-32', 'lm_burj_khalifa-30', 'lm_burj_khalifa-31', 'lm_burj_khalifa-35', 'lm_ain_dubai-32', 'lm_dubai_frame-31', 'lm_dubai_opera-30', 'lm_dubai_opera-31', 'desert-33', 'xmas-34', 'lm_p_la_perle-31', 'nightlife-61', 'sport-1', 'football-80', 'sport_ladies-1', 'tennis-1', 'cricket-2', 'dinner-1', 'dinner-2', 'dinner-4', 'dinner-5', 'dinner-9', 'night_out-1', 'night_out-2', 'night_out-3', 'night_out-4',
  'night_out-5', 'night_out-6', 'ladies_night-1', 'ladies_night-2', 'ladies_night-3', 'ladies_night-5', 'ladies_night-7', 'ladies_night-8',
  'nightlife-1', 'nightlife-2', 'happy_hour-6', 'happy_hour_dubai-1', 'lm_marina-1', 'food-3', 'food-4', 'food-5', 'food-6', 'market-1', 'market-2',
  'festivals-1', 'festivals-2', 'festivals-3', 'cinema-1', 'cinema-2', 'xmas-3', 'xmas-4', 'xmas-6', 'xmas-7', 'nye-1', 'nye-2', 'nye-3', 'nye-4', 'night_out-7', 'night_out-8', 'football-1', 'horse-1', 'motorsport-1',
  'padel-1', 'candlelight-1', 'candlelight-5', 'lm_p_dubai_garden_glow-1', 'lm_p_dubai_garden_glow-2', 'lm_palm-4', 'lm_marina-1', 'happy_hour-6']);
const ALCOHOL_FILES = new Set(['xmas-121', 'xmas-122', 'xmas-102', 'xmas-105', 'xmas-109', 'xmas-111', 'xmas-114', 'pizza_beer-80', 'dinner-9', 'brunch-1', 'brunch-5', 'brunch-8', 'dinner-1', 'dinner-4', 'nye-2', 'nye_italian-60']);  // 30.12: szampan na stole
const SEA_STRICT = new Set(['xmas-9', 'xmas-100', 'xmas-102', 'xmas-104', 'xmas-116', 'happy_hour-61', 'happy_hour-2', 'yoga-1', 'dinner-9', 'dinner-3', 'happy_hour-9', 'xmas-34', 'ladies_night-4', 'day_pass-2', 'fitness-2', 'breakfast-33', 'dinner-50', 'day_pass-50', 'happy_hour-40', 'happy_hour-51', 'nye-51', 'nye-52', 'dj-51', 'yoga-50', 'running-40', 'running-60', 'bbq-60', 'coastal_park-60']);  // + GPT partia 2: morze w kadrze – tylko gdy karta wspomina wybrzeże
const COAST = /beach|seaside|sea view|marina|the palm|palm jumeirah|\bjbr\b|waterfront|corniche|island|creek|shore|coast|harbour|bluewaters|saadiyat|la mer|\bpier\b|lagoon|marjan|\bmina\b|madinat|dibba|fujairah|kalba|khor ?fakkan|al hamra/i;
const SEA_FILES = new Set(['xmas-100', 'xmas-102', 'xmas-104', 'xmas-116', 'happy_hour-61', 'italian-2', 'staycation-1', 'staycation-2', 'staycation-5', 'running-1', 'yoga-1', 'day_pass-6', 'happy_hour-2', 'happy_hour-9', 'ladies_night-4', 'fitness-2', 'running-60', 'beaches-51', 'day_pass-50', 'dinner-50', 'happy_hour-40', 'happy_hour-51', 'running-40', 'yoga-50', 'nye-40', 'nye-51', 'nye-52', 'dj-51', 'moon_beach-70']);  // + GPT partia 2: morze w tle
// Metki rodzajów zdjęć: co na pewno jest w plenerze, a co pod dachem.
const OUTDOOR_KEYS = new Set(['skydive', 'balloon', 'desert', 'camel', 'rally', 'kitesurf', 'beaches', 'sailing', 'boat', 'watersports', 'flying', 'zipline', 'bungee',
  'running', 'cycling', 'golf', 'trail_mountain', 'horse', 'horseriding', 'parks', 'nature', 'mangrove', 'lakes', 'surfpark', 'waterpark', 'daytrips', 'farm', 'cropfarm',
  'droneshow', 'nye', 'day_pass', 'obstacle', 'ropes', 'cricket', 'fort', 'ruins', 'pearl', 'motorsport', 'showjumping', 'dressage']);
const INDOOR_KEYS = new Set(['museums', 'theatre', 'cinema_indoor', 'comedy', 'orchestra', 'candlelight', 'boardgames', 'quiz', 'books', 'trampoline', 'ice_rink', 'snow',
  'indoor_skydive', 'aquarium', 'studios', 'painting', 'cooking', 'workshop', 'classes', 'talk', 'jazz', 'immersive', 'waxmuseum', 'bodybuilding', 'chess', 'science', 'artfair']);
/** Zdjęcie miejsca z innego miasta niż karta (photos/photo_city.json). */
function wrongCity(name: string, city?: string | null): boolean {
  const c = PHOTO_CITY[name.replace(/-\d+$/, '')];
  return !!c && !!city && c !== city;
}
const POOL_ONLY = new Set(['day_pass-1', 'day_pass-2', 'day_pass-4', 'day_pass-40', 'day_pass-5', 'day_pass-52', 'day_pass-6', 'day_pass-60', 'day_pass-7', 'day_pass-8',
  'day_pass_abudhabi-1', 'day_pass_abudhabi-2', 'day_pass_dubai-1', 'day_pass_dubai-3', 'day_pass_rak-1', 'day_pass_rak-2']);
// Lokale przy plaży BEZ basenu – nigdy zdjęcie basenu (dopisywać kolejne potwierdzone)
const NO_POOL = /25 minutes to tulum/i;
// Kluby plażowe, które basen mają, choć opis karty o nim nie mówi
const HAS_POOL = /caf[eé] del mar|\bdrift\b|bohemia/i;
const DAYLIGHT_XMAS = new Set(['xmas-2', 'xmas-8', 'xmas-61', 'xmas-117']);
function allowed(f: number, item: Item, text: string, chosen = false): boolean {
  const n = PHOTO_NAMES.get(f);
  if (!n) return true;
  if (DISABLED.has(n)) return false;
  // zdjęcie nocne przy wydarzeniu/ofercie w dzień (Sunday Roast od 12:30 z księżycem na zdjęciu – zgłoszenie Agi 27.11)
  // day pass / basen to zawsze dzień: nocne zdjęcie Palmy z lotu ptaka przy Weekend Day Pass w Anantara (tester B 28.11)
  if (NIGHT.has(n) && item.kind === 'deal' && item.catKey === 'day_pass') return false;
  // pchli targ / targ rolniczy to dzień: bez godziny wieczornej nie dostaje nocnego targu z lampionami (Dubai Flea Market – tester B 29.11)
  if (NIGHT.has(n) && /\bflea\b|car ?boot|farmers'? market|masafi|friday market/i.test(text) && !/(1[6-9]|2\d):\d{2}/.test(item.whenFull ?? item.when ?? '')) return false;
  // kontrola 29.11: posiłek w dzień (Christmas Day Brunch, New Year's Day Lunch) bez godziny dostawał nocną choinkę / kolację przy księżycu
  if (NIGHT.has(n) && /\b(brunch|lunch|breakfast|christmas day|new year'?s day)\b/i.test(item.rawTitle ?? item.title) && !/night|evening|\beve\b|after|party|late|sundown|sunset|dinner/i.test(item.rawTitle ?? item.title)) return false;
  // przegląd 16.12: odwrotnie – stół w pełnym słońcu przy kolacji (Christmas Eve Dinner)
  if (DAYLIGHT_XMAS.has(n) && /\bdinner\b|\beve\b|\bnight\b/i.test(item.rawTitle ?? item.title) && !/brunch|lunch/i.test(item.rawTitle ?? item.title)) return false;
  if (NIGHT.has(n)) {
    const t = /(\d{1,2}):\d{2}/.exec(item.whenFull ?? item.when ?? '');
    if (t && Number(t[1]) >= 6 && Number(t[1]) < 16) return false;
  }
  // panorama jednego miasta też na ścieżce rodzaju z tytułu (Saturday Run – Khorfakkan Beach dostawał Burj Khalifę – tester A 27.11)
  const only = CITY_ONLY.get(f);
  if (only && only !== item.city) return false;
  // tester A 7.12: to samo po NAZWIE pliku – CITY_ONLY zna tylko pliki z PHOTO_FILES, a ścieżka rodzaju miejsca (PLACE_TYPE/typeFiles) bierze też pliki z paczki
  // (Bungee at Yas Bay w Abu Zabi dostawał skok nad Dubai Marina)
  if (CITY_BY_NAME[n] && CITY_BY_NAME[n] !== item.city) return false;
  // AUTOMATYCZNA KONTROLA (29.11): zdjęcie konkretnego miejsca ma przypisane miasto – nigdy przy karcie z innego miasta.
  if (wrongCity(n, item.city)) return false;
  if (item.city === 'Sharjah' && ALCOHOL_FILES.has(n)) return false;  // Szardża: emirat bez alkoholu – bez szampana i wina na zdjęciu
  if (item.city === 'Al Ain' && SEA_FILES.has(n)) return false;
  // 7.12 Bartosz: klub plażowy bez basenu (Kai Beach, Mamsha/Soul Beach) dostawał basen – zdjęcie basenu tylko gdy karta nie jest „samą plażą”
  if (POOL_ONLY.has(n) && /beach|sand|\bsea\b|sunbed|lounger/i.test(text) && !/pool|swim|resort|hotel|water ?park/i.test(text)) return false;
  // 22.12 Bartosz: 25 Minutes to Tulum (sama plaża, bez basenu) dostawał basen – tytuł i nazwa nie mówią „beach”, mówi to dopiero opis
  // 29.12: rodzina z latawcem na trawie / nad morzem nie pasuje do galerii handlowej, zoo ani wędrówki
  if (/^family-[14]$/.test(n) && /\bmall\b|cent(re|er)\b|\bzoo\b|\bhik(e|ing)\b|\bwadi\b|indoor/i.test(text)) return false;
  if (POOL_ONLY.has(n) && NO_POOL.test(text)) return false;
  if (POOL_ONLY.has(n) && item.kind === 'deal') {
    const full = `${text} ${item.deal?.details ?? ''}`;
    if (/private beach|beach (access|day|club|pass)|waterfront beach/i.test(full) && !/pool|swim|resort|hotel|water ?park/i.test(full) && !HAS_POOL.test(full)) return false;
  }
  // AI 30.11 (cała baza): stół/bar/choinka NAD MORZEM przy lokalach w głębi miasta (pola golfowe, Barsha, Motor City, Al Ain) – tylko gdy karta wspomina wybrzeże
  if (!chosen && SEA_STRICT.has(n) && !COAST.test(text)) return false;  // pokój z widokiem na morze / bieg nad morzem – Al Ain leży w głębi lądu
  // METKI (29.11): zdjęcie plenerowe nie trafia do miejsca pod dachem i odwrotnie (Yas SkyDive Arena – tunel – dostała skok z samolotu).
  // Nie dotyczy zdjęć konkretnego miejsca (lm_*): muzeum może mieć zdjęcie budynku z zewnątrz.
  if (item.kind === 'place' && !n.startsWith('lm_') && !chosen) {
    const k = n.replace(/-\d+$/, '').replace(/_(dubai|abudhabi|sharjah|rak)$/, '');
    if (item.place?.is_indoor === true && OUTDOOR_KEYS.has(k)) return false;
    if (item.place?.is_indoor === false && INDOOR_KEYS.has(k)) return false;
  }
  const re = chosen ? undefined : ONLY_IF.get(n);  // chosen: plik wybrany ręcznie dla tego rodzaju miejsca (PLACE_TYPE)
  // 8.12 przegląd: wystawy w galeriach Alserkal dostawały ulicę z markizami albo kawiarnię z lampkami – wystawa ma pokazywać galerię
  if (n.startsWith('lm_p_alserkal_avenue') && item.kind === 'event' && !/market|food|cafe|café|restaurant|dinner|brunch|lunch|coffee|cinema|film|screening|music|concert|night/i.test(text)) return false;
  if (re && !re.test(text) && !(item.catKey === 'food' && (n === 'xmas-1' || n === 'xmas-2'))) return false;
  if (SKYLINE_FILES.has(n) && !TOWERS.has(item.city)) return false;
  if (MOUNTAIN_FILES.has(n) && !MOUNTAIN_CITIES.has(item.city) && !/khor ?fakkan|kalba|dibba|hatta|masfout|manama|hajar/i.test(text)) return false;
  // świąteczny event z kategorii jedzenie (Christmas Day at Nikki Beach): stół, nie choinka ani jarmark (tester A 27.11)
  // tester A 30.11: nowe prawdziwe zdjęcia choinek w lobby (xmas-5, xmas-30…35) trafiały do Christmas Day Brunch – posiłek dostaje tylko stół (xmas-1, xmas-2)
  // tester B 30.11: to samo dla posiłku z kategorii family (Christmas Day Family Brunch, Orthodox Christmas Brunch dostawały choinkę w lobby);
  // xmas-31 (panettone na bufecie) to zdjęcie posiłku – tylko dla posiłków, nie dla zapalania choinki
  // 23.12 (pełny przegląd): fajerwerki nad wodą przy kolacji sylwestrowej w restauracji lub klubie golfowym – posiłek dostaje stół albo salę (nye-2, nye-50)
  if (['nye-1', 'nye-3', 'nye-4', 'nye-40', 'nye-51', 'nye-52'].includes(n) && /\b(dinner|brunch|lunch|feast|buffet|gala|course)\b/i.test(item.rawTitle ?? item.title)) return false;
  const meal = item.catKey === 'food' || /\b(brunch|dinner|lunch|feast|buffet|roast)\b/i.test(item.rawTitle ?? item.title);
  if (/^xmas-\d+$/.test(n) && meal && !['xmas-1', 'xmas-2', 'xmas-8', 'xmas-9', 'xmas-70', 'xmas-51', 'xmas-61', 'xmas-73', 'xmas-102', 'xmas-105', 'xmas-109', 'xmas-114', 'xmas-117', 'xmas-121', 'xmas-122', 'xmas-123'].includes(n)) return false;
  // 2.12 przegląd: bufet świąteczny (xmas-8) i kolacja na tarasie (xmas-9) dostawały zapalanie choinki, pokazy i imprezy – tylko posiłki
  // tester A 6.12: bufet w sali balowej (xmas-61) i gala przy okrągłych stołach (xmas-73) przy zapalaniu choinki, jarmarku i sezonie w Global Village – tylko posiłki
  if ((n === 'xmas-70' || n === 'xmas-8' || n === 'xmas-9' || n === 'xmas-61' || n === 'xmas-73') && !meal) return false;
  // 14.12 GPT (święta w stylu ZEA): stoły i posiłki tylko dla posiłków
  if (['xmas-102', 'xmas-105', 'xmas-109', 'xmas-114', 'xmas-117', 'xmas-121', 'xmas-122', 'xmas-123'].includes(n) && !meal) return false;
  return true;
}

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

function pool(item: Item): number[] {
  let keys: string[] | undefined;
  const placeText = `${(item.rawTitle ?? item.title)} ${item.where ?? ''} ${item.event?.venue ?? ''}`;
  // Polonia (polska restauracja): oferty i eventy tam -> polskie dania (pierogi, schabowy), miejsce -> szyld + polskie dania
  if (/polonia|polish (cuisine|restaurant|food)|pierogi/i.test(placeText) && PHOTO_FILES.polish_food) {
    return item.kind === 'place' ? [...(PHOTO_FILES.lm_polonia ?? []), ...PHOTO_FILES.polish_food] : [...PHOTO_FILES.polish_food];
  }
  // nazwy z ^…$ (Hatta, Jebel Hafit, Al Qasba) sprawdzamy też na samym tytule – w tekście z miejscem nigdy nie pasowały (kontrola 28.11)
  let lm = LANDMARKS.find(([re]) => re.test(placeText) || re.test(item.rawTitle ?? item.title));
  // konkretne miejsce (muzeum, atrakcja, park…): zdjęcie znanego miejsca tylko gdy to miejsce jest w NAZWIE – nie dlatego, że leży obok
  // (Sharjah Art Museum w „Heart of Sharjah” nie dostaje zdjęcia innego budynku, Souk Al Jami nie dostaje meczetu; kontrola 27.11)
  if (lm && item.kind === 'place' && STRICT_PLACE.has(item.catKey) && !lm[0].test(item.rawTitle ?? item.title)) lm = undefined;
  // prawdziwe zdjęcie konkretnego miejsca (lm_p_*) tylko dla tego miejsca – „The Jam Jar” w Alserkal nie dostaje zdjęcia alei (28.11)
  if (lm && item.kind === 'place' && lm[1].startsWith('lm_p_') && !lm[0].test(item.rawTitle ?? item.title)) lm = undefined;
  // oferta w konkretnym miejscu (Kids Zone w Souk Al Bahar): zdjęcie rodzaju oferty, nie budynku (28.11)
  if (lm && item.kind === 'deal' && lm[1].startsWith('lm_p_')) lm = undefined;
  // zdjęcia Corniche i Wielkiego Meczetu to Abu Dhabi – „Ajman Corniche” czy meczet Szejka Zajeda w Fudżajrze ich nie dostają
  if (lm && (lm[1] === 'lm_corniche' || lm[1] === 'lm_grand_mosque') && item.city !== 'Abu Dhabi') lm = undefined;
  // Całe dzielnice/wyspy (Palm, Saadiyat, Corniche, Reem): ich zdjęcie tylko dla miejsc. Event albo oferta w hotelu
  // na Palmie dostaje zdjęcie swojego rodzaju (koncert, brunch), a nie widok wyspy z lotu ptaka.
  // Wyjątek: hotelowy day pass / staycation w dzielnicy z widokiem dostaje widok (Burj, Marina) obok zdjęć day passu.
  const hotelDeal = item.kind === 'deal' && (item.catKey === 'day_pass' || item.catKey === 'staycation');
  // Miejsce w dzielnicy z widokiem (np. muzeum albo pracownia na Saadiyat): widok wyspy/plaży tylko dla plaż i miejsc
  // bez własnego rodzaju zdjęcia. Muzeum dostaje zdjęcie muzeum, pracownia ceramiki – ceramikę.
  if (lm && AREAS.has(lm[1]) && item.kind === 'place' && item.catKey !== 'beaches') {
    const t = RULES.find(([re]) => re.test(item.rawTitle ?? item.title));
    if (t && PHOTO_FILES[t[1]]) return [...PHOTO_FILES[t[1]]];
    if (t && NO_FALLBACK.has(t[1])) return [];  // Skydive Dubai: ikonka, nie nocna Marina (przegląd 27.11)
    if ((CAT[item.catKey] ?? []).some((k) => PHOTO_FILES[k])) lm = undefined;
  }
  if (lm && AREAS.has(lm[1]) && (!PHOTO_FILES[lm[1]] || (item.kind !== 'place' && !hotelDeal))) lm = undefined;
  if (lm && hotelDeal && AREAS.has(lm[1])) return [...PHOTO_FILES[lm[1]], ...(PHOTO_FILES[item.catKey] ?? [])];
  // Afternoon tea (bywało oznaczone jako staycation/lunch): własne zdjęcie, a do czasu jego zrobienia ikonka (zgłoszenie 26.11.2026)
  if (/afternoon tea|high tea|le go[uû]ter/i.test(item.rawTitle ?? item.title)) return [...(PHOTO_FILES.afternoon_tea ?? [])];
  // świąteczny posiłek (kategoria food) z DJ-em albo w beach clubie: świąteczny stół, nie konsola DJ-a (Christmas Eve at Bab Al Bahr with DJ – tester A 29.11)
  if (item.kind === 'event' && item.catKey === 'food' && /christmas|xmas|\bnoel\b|santa/i.test(item.rawTitle ?? item.title) && !/market|concert|carols?\b|tree/i.test(item.rawTitle ?? item.title) && PHOTO_FILES.xmas) return [...PHOTO_FILES.xmas];
  // świąteczny posiłek bez słowa Christmas w tytule (Jungle Bell Brunch w Amazónico – opis: Christmas brunch) dostawał sushi (tester B 29.11)
  if (item.kind === 'event' && item.catKey === 'food' && /\bchristmas (day|eve|brunch|lunch|dinner|feast)|\bxmas\b/i.test(item.description ?? '') && !/market|concert|carols?\b|tree|new year|\bnye\b/i.test(item.rawTitle ?? item.title) && PHOTO_FILES.xmas) return [...PHOTO_FILES.xmas];
  // bufet emiracki/arabski w evencie (UAE National Day Dinner Buffet, Qasr Al Bahar) dostawał stek z makaronem (tester B 29.11)
  if (item.kind === 'event' && item.catKey === 'food' && /\b(emirati|arabic|lebanese|levantine)\b/i.test(`${item.rawTitle ?? item.title} ${item.description ?? ''}`) && !/christmas|xmas|brunch|new year|\bnye\b/i.test(item.rawTitle ?? item.title) && PHOTO_FILES.arabic_food?.length) return [...PHOTO_FILES.arabic_food];
  // Staycation w hotelu przy plaży („Beach Resort”, Al Aqah, Fujairah): zdjęcie resortu z basenem i plażą (day pass),
  // a nie pokój – zgłoszenie testerki 26.11.2026 (Fairmont Fujairah Beach Resort).
  if (item.kind === 'deal' && item.catKey === 'staycation' && /beach (resort|hotel|club)|resort (&|and) spa|al aqah|beachfront/i.test(placeText) && PHOTO_FILES.day_pass) {
    return [...PHOTO_FILES.day_pass];
  }
  // Oferty (ladies night, brunch, quiz) w znanym miejscu: zdjęcie rodzaju oferty. Budynek tylko dla staycation / day pass.
  if (lm && item.kind === 'deal' && item.catKey !== 'staycation' && item.catKey !== 'day_pass' && CAT[item.catKey]) lm = undefined;
  // Areny i sale (Etihad Arena, Coca-Cola Arena, Opera...): event z rozpoznanym rodzajem (komedia, koncert DJ, teatr)
  // dostaje zdjęcie rodzaju, a zdjęcie budynku tylko gdy rodzaju nie widać – żeby wieczór w arenie nie miał 5 takich samych kart.
  // Rodzaj z tytułu wygrywa ze znanym miejscem (Kayaking at Louvre -> kajaki, Swan Lake w Operze -> teatr).
  // (nazwę samego miejsca wycinamy z tytułu, żeby "Museum of the Future" nie stało się zwykłym "museum")
  const rest = lm ? (item.rawTitle ?? item.title).replace(new RegExp(lm[0].source, 'gi'), ' ') : (item.rawTitle ?? item.title);
  // góry Jais: rodzaj z tytułu (park linowy, taras) NIE wygrywa – to zawsze góry, nie hala wspinaczkowa (wyjątek: sylwester, koncert, festiwal)
  // konkretne miejsce (muzeum, atrakcja, park…) ze swoim prawdziwym zdjęciem: zostaje przy nim – „Al Marmoom Camel Racetrack” to tor, nie pustynia
  const typeHit0 = item.kind !== 'deal' && lm && !(item.kind === 'place' && STRICT_PLACE.has(item.catKey) && PHOTO_FILES[lm[1]]) ? ruleFor(rest) : undefined;
  // (bez biegu: „festival running from 11 to 31 December” to nie bieg – Winter City, tester A 27.11)
  // event w sali/arenie bez rodzaju w tytule: rodzaj z opisu („Cycles – Boy Blue”: „Nine hip hop dancers…” → taniec, nie kampus NYU; zgłoszenie 27.11)
  const typeHitD = !typeHit0 && item.kind === 'event' && lm && VENUES.has(lm[1]) && item.description
    ? RULES.find(([re, k]) => PHOTO_FILES[k] && k !== 'running' && !ACTIVITY.has(k) && re.test(item.description!.replace(new RegExp(lm![0].source, 'gi'), ' '))) : undefined;
  const typeHit = lm && lm[1] === 'lm_jebel_jais' && typeHit0 && !/^(nye|fireworks|concert|festival)/.test(typeHit0[1]) ? undefined : (typeHit0 ?? typeHitD);
  // świąteczny koncert w arenie (Mariah Carey's Christmastime w Etihad Arena): wnętrze areny, nie stół z indykiem (tester B 27.11)
  if (typeHit && lm && VENUES.has(lm[1]) && /^(xmas|carols)$/.test(typeHit[1]) && PHOTO_FILES[`${lm[1]}_in`]) return [...PHOTO_FILES[`${lm[1]}_in`]];
  // koncert klasyczny w sali z prawdziwym zdjęciem wnętrza (Dubai Opera, Etihad Arena): wnętrze tej sali, nie ogólna orkiestra (28.11)
  if (typeHit && ['orchestra', 'theatre'].includes(typeHit[1]) && lm && VENUES.has(lm[1]) && PHOTO_FILES[`${lm[1]}_in`]) return [...PHOTO_FILES[`${lm[1]}_in`]];
  if (typeHit && PHOTO_FILES[typeHit[1]]) return [...PHOTO_FILES[typeHit[1]]];
  // rodzaj rozpoznany, ale zdjęcia jeszcze brak (orkiestra w Expo City / Luwrze): wnętrze sali, jeśli jest – inaczej ikonka, nie scena rockowa
  if (typeHit && NO_FALLBACK.has(typeHit[1]) && !(lm && VENUES.has(lm[1]) && PHOTO_FILES[`${lm[1]}_in`])) return [];
  // koncert w muzeum / w parku Expo City (Dhafer Youssef w Luwrze, Wasla Festival w Jubilee Park): scena koncertowa,
  // nie sala z rzeźbami ani kopuła Al Wasl (tester A 27.11)
  // kontrola 29.11: koncert w parku / muzeum z prawdziwym zdjęciem miejsca (Namma UAE w Khalifa Park, Hamad Alameri w Al Ain Museum) – scena, nie brama parku
  if (lm && item.kind === 'event' && item.catKey === 'music' && PHOTO_FILES.concert
    && (lm[1].startsWith('lm_p_') || lm[1] === 'lm_louvre' || lm[1] === 'lm_museum_future' || lm[1] === 'lm_nyuad' || (lm[1] === 'lm_expo_city' && !/al wasl/i.test(placeText)))) return [...PHOTO_FILES.concert];
  // tester B 5.12: występy w The Arts Center NYUAD (Face Aux Murs – cyrk, Knot – taniec, Cycles – Boy Blue) dostawały zdjęcia kampusu (lm_nyuad-2/3) – scena teatralna
  if (lm && lm[1] === 'lm_nyuad' && item.kind === 'event' && ['culture', 'family'].includes(String(item.catKey)) && PHOTO_FILES.theatre
    && /black box|red theat|blue hall|arts cent|perform|dance|circus|acrobat|theat|play\b|show/i.test(`${placeText} ${item.event?.description ?? ''}`)) return [...PHOTO_FILES.theatre].filter((f) => !DISABLED.has(PHOTO_NAMES.get(f) ?? ''));
  // event w arenie bez rozpoznanego rodzaju: wnętrze tej areny (lm_<arena>_in) + jej zdjęcia z zewnątrz
  if (lm && item.kind === 'event' && VENUES.has(lm[1])) {
    // mecz / walka w arenie (koszykówka, boks, darts): nie wnętrze z koncertu (kontrola zdjęć 27.11)
    if (item.catKey === 'sport') return [];
    // tylko wnętrze, gdy jest: zdjęcia budynku z zewnątrz robione przez AI nie wyglądają jak prawdziwy budynek (Etihad Arena, zgłoszenie 27.11)
    const inside = PHOTO_FILES[`${lm[1]}_in`] ?? [];
    return inside.length ? [...inside] : [...(PHOTO_FILES[lm[1]] ?? [])];
  }
  if (lm) return [...(PHOTO_FILES[lm[1]] ?? []), ...(VENUES.has(lm[1]) ? PHOTO_FILES[`${lm[1]}_in`] ?? [] : [])]; // znane miejsce bez zdjęcia: ikonka, nie obce zdjęcie
  // oferta, której tytuł mówi o czymś innym niż bar/kolacja (Saturday Run Club, Wellness Morning, Pasta Masterclass, Quiz): zdjęcie tej czynności (kontrola zdjęć 27.11)
  if (item.kind === 'deal') {
    const t = item.rawTitle ?? item.title;
    // 2.12: warsztat czekolady w hotelu (Chocolate Creation Experience, Mövenpick Al Marjan) dostawał leżak przy basenie
    // 27.12: wynajem boiska dostawał salę restauracji
    const k = /\bpitch\b.*\b(hire|rental|booking|rent)\b|\b(hire|rental|rent|book)\b.*\b(football )?pitch\b/i.test(t) ? 'football'
      : /chocolate (creation|making|workshop|experience|class)/i.test(t) ? 'chocolate'
      : /kids zone|soft play|play area|hours? of play|play (&|and) pamper/i.test(t) ? 'kids'
      : /horse ?rid(e|ing)/i.test(t) ? 'horseriding' : /water ?park/i.test(`${t} ${item.where ?? ''}`) ? 'waterpark'
      // tester A 28.11: roast → ikonka do zdjęcia (dostawał bowl z awokado, rybę, fontannę czekolady); wings/burgery → pub; owoce morza; azjatycki brunch
      // roast w kategorii brunch („Sunday Roast” w Goose Island / Big Easy) też roast – zdjęcie już jest (kontrola 28.11)
      : /sunday roast|\broast\b|carvery/i.test(t) && !/brunch/i.test(t) && !/day_pass|staycation/i.test(item.catKey ?? '') ? 'roast'
      : /\bwings?\b|sliders?\b|burgers?\b|patties|\bpint\b/i.test(t) && !/^(brunch|staycation|day_pass)$/.test(item.catKey ?? '') ? 'pubfood'
      // brunch w lokalu ze skrzydełkami (Buffalo Wings & Rings: „unlimited wings”) dostawał wypieki w ogrodzie (tester B 28.11)
      : item.catKey === 'brunch' && /\bwings\b/i.test(`${t} ${item.where ?? ''} ${(item.deal as any)?.venue ?? ''}`) ? 'pubfood'
      : /seafood|\bfish\b|lobster|\bcrab|oyster|prawn/i.test(t) && !/^(brunch|staycation|day_pass)$/.test(item.catKey ?? '') ? 'seafood'
      // kontrola 29.11: Seafood Brunch at Feast dostawał wypieki – brunch z owocami morza = bufet z owocami morza
      : item.catKey === 'brunch' && /seafood|lobster|oyster/i.test(t) && PHOTO_FILES.brunch_seafood?.length ? 'brunch_seafood'
      // kontrola 29.11: turniej darta dostawał toast koktajlami – ikonka do czasu zdjęcia
      : /\bdarts?\b/i.test(t) ? 'darts'
      // + nazwa lokalu: Zuma, Hakkasan, ROKA, Akira Back, Shang Palace, „Boldly Asian”, Yashoku/Buranchi (kontrola 28.11)
      : item.catKey === 'brunch' && /dim sum|cantonese|yum cha|chinese|japanese|tokyo|sut[eē]ki|asian|sushi|thai|korean|yashoku|buranchi|baikingu|tempura|peking|dai pai dong|mekong|zuma|hakkasan|roka\b|akira back|shang palace|nobu|clap\b/i.test(`${t} ${item.where ?? ''} ${(item.deal as any)?.venue ?? ''}`) ? 'brunch_asian'
      : /fitness (challenge|session|class)|bootcamp|\bhiit\b/i.test(t) ? 'fitness' : /\bcomedy\b|stand[- ]?up/i.test(t) ? 'comedy'
      : /run club|\bparkrun\b|\bcommunity run\b/i.test(t) ? 'running' : /yoga|pilates|wellness morning|sound ?bath|meditation/i.test(t) ? 'yoga'
      : /mixology|cocktail (class|masterclass)/i.test(t) && PHOTO_FILES.cocktails?.length ? 'cocktails'
      : (/\bsushi\b|\bbento\b|japanese|teppanyaki|gyoza|hiru gozen|ebisu/i.test(t) || /^(lunch|dinner)$/.test(item.catKey ?? '') && /\bzuma\b|izakaya|benihana/i.test(`${item.where ?? ''} ${(item.deal as any)?.venue ?? ''}`)) && item.catKey !== 'brunch' ? 'japanese'
      : /dim sum|yum cha/i.test(t) && item.catKey !== 'brunch' ? 'dimsum'
      : /shanghai|chinese|\bthai\b|pan.?asian|asian|noodle|ramen|korean|vietnam/i.test(t) && /^(lunch|dinner|night_out)$/.test(item.catKey ?? '') ? 'asian'
      : /\btaco|mexican|margarita|tex.?mex|cantina/i.test(t) && /^(lunch|dinner|night_out|happy_hour)$/.test(item.catKey ?? '') ? 'mexican'
      : /salsa|bachata|kizomba/i.test(t) && item.kind === 'deal' ? 'dance'
      : /karaoke/i.test(t) && item.catKey !== 'brunch' ? 'karaoke'
      : /pizza|pasta|italian|serata/i.test(t) && /^(lunch|dinner|night_out)$/.test(item.catKey ?? '') ? 'italian'
      : /arabic (theme )?night|arabian (theme )?night|turkish night|lebanese night|emirati night|arabian night/i.test(t) && /^(dinner|night_out|ladies_night)$/.test(item.catKey ?? '') ? 'arabic_food'
      // staycation z pustynią / obozem (Eco Lodge Private Camp, Staycation with Desert Safari) dostawał pokój z widokiem na morze
      : item.catKey === 'staycation' && /desert|safari|\bcamp\b|eco lodge|glamping/i.test(t) ? 'desert'
      // lekcja gotowania (Pasta Masterclass, Georgian Cooking Masterclass) to nie biuro z laptopami – ikonka do czasu zdjęcia
      : /cooking|pasta masterclass|cookery|culinary class/i.test(t) ? 'cooking'
      : /\bindian\b|biryani|\bcurry\b|tandoor|dawat/i.test(t) && /^(lunch|dinner|night_out)$/.test(item.catKey ?? '') ? 'indian'
      : /gingerbread/i.test(t) ? 'xmas'
      : /masterclass|cooking class|workshop|decorating/i.test(t) ? 'classes' : /\bquiz\b|\bbingo\b/i.test(t) ? 'quiz'
      : /trampoline|flip (out|junior)|flipped park|bounce|maniax/i.test(`${t} ${item.where ?? ''} ${(item.deal as any)?.venue ?? ''}`) ? 'trampoline'
      // gokarty (Al Ain Raceway) dostawały brodzik z fontannami (tester A 29.11) – ikonka do czasu zdjęcia
      : /karting|go-?karts?|kartdrome|raceway/i.test(`${t} ${item.where ?? ''}`) ? 'karting'
      // day pass w pustynnym resorcie (Al Wathba Desert Resort) dostawał basen nad morzem (tester B 28.11)
      : item.catKey === 'day_pass' && /desert (resort|spa|camp|retreat)|bab al shams|al maha|qasr al sarab|telal/i.test(`${t} ${item.where ?? ''} ${(item.deal as any)?.venue ?? ''}`) ? 'day_pass_desert'
      : /^(night_out|happy_hour|ladies_night)$/.test(item.catKey ?? '') && !/ladies|happy|\bhour\b|sundowner|cocktail/i.test(t) && /steak|sushi|paella|pintxo|patties|mixed grill|greek|italian|arabic night|filipino night|mangal|wine and cheese|charcuterie|bbq|barbecue|wings|pizza|taco|burger|moules|seafood|crab|tapas|pasta|curry|ramen|noodle|roast|tomahawk|brisket|slider|gyoza|grill night|theme night|buffet/i.test(t) ? 'dinner' : undefined;
    if (k && PHOTO_FILES[k]?.length) return [...PHOTO_FILES[k]];
    if (k && NO_FALLBACK.has(k)) return [];
  }
  if (item.kind !== 'deal' || !item.catKey || item.catKey === 'other') {
    const hit = ruleFor(item.rawTitle ?? item.title);
    if (hit && PHOTO_FILES[hit[1]]) keys = [hit[1]];
    else if (hit && NO_FALLBACK.has(hit[1])) return [];
  }
  // Event bez rozpoznanego rodzaju z tytułu: ikonka zamiast ogólnego zdjęcia kategorii (to ono dawało złe zdjęcia).
  // wyjątek: event muzyczny bez rodzaju dostaje ogólne zdjęcie sceny koncertowej (gdy już jest)
  // stand-up bez słowa „comedy” w tytule (Sergey Orlov, „Fe Eid Amina”): rodzaj z opisu, nie scena koncertowa (tester A 27.11)
  if (!keys && item.kind === 'event' && PHOTO_FILES.comedy && /^(music|comedy|nightlife)$/.test(item.catKey ?? '')
    && /\b(comedy|stand[- ]?up|comedian)\b/i.test(item.description ?? '') && (/comedy show|stand[- ]?up|comedian/i.test(item.description ?? '') || !/\bplay\b|theat(re|er)/i.test(item.description ?? ''))) keys = ['comedy'];  // tester 16.12: stand-up w „Covent Garden Theatre” (Gaurav Kapoor) dostawał scenę festiwalu
  // 29.11: event bez rodzaju w tytule, ale z jasnym rodzajem w tytule+opisie – zdjęcie tego rodzaju zamiast ikonki
  if (!keys && item.kind === 'event') {
    const td = `${item.rawTitle ?? item.title} ${item.description ?? ''}`;
    if (item.catKey === 'culture' && !/agricultur|jewel|auction|tulip|light village|cosmetic|motor|\bcars?\b|expo\b|trade|perfume|watch/i.test(item.rawTitle ?? item.title) && /\b(exhibitions?|solo show|group show|artworks?|paintings?|sculptures?|gallery|curated|retrospective|artist'?s room|installations?)\b/i.test(td) && !/workshop|class|tour|talk|performance|concert|market|fair\b/i.test(item.rawTitle ?? item.title) && PHOTO_FILES.exhibition?.length) keys = ['exhibition'];
    else if (/eid al etihad|national day|union day/i.test(item.rawTitle ?? item.title) && !/fireworks|drone|airshow|dinner|brunch|buffet|lunch|run\b|race|market|concert|live|cake/i.test(item.rawTitle ?? item.title) && PHOTO_FILES.nationalday?.length) keys = ['nationalday'];
    else if (/^(family|classes|culture)$/.test(item.catKey ?? '') && /\b(winter|holiday|spring|summer) camps?\b|children'?s workshop|kids'? workshop|little .*(makers|elves)/i.test(item.rawTitle ?? item.title) && PHOTO_FILES.kids_camp?.length) keys = ['kids_camp'];
    else if (/basketball/i.test(item.rawTitle ?? item.title) && PHOTO_FILES.basketball?.length) keys = ['basketball'];
    // wieczór DJ-ów w klubie (Soul of Cavo, Eden Presents Ukay) w kategorii music dostawał zespół rockowy / scenę festiwalu – rodzaj z opisu (tester B 1.12)
    else if (item.catKey === 'music' && /deep house|melodic house|afro ?(house|techno)|\btechno\b|tech house|dj sets?\b|\bdjs?\b/i.test(item.description ?? '') && !/orchestra|\bband\b|singer|quartet|choir|symphon|concert/i.test(item.description ?? '') && PHOTO_FILES.dj?.length) keys = ['dj'];
    // 29.11 (Bartosz: „nie mamy z Canvy sportów ani nocnego życia?”): sport i nightlife z rodzajem tylko w nazwie turnieju/imprezy
    else if (item.catKey === 'sport') {
      const tt = item.rawTitle ?? item.title;
      const sk = /desert classic|\bgolf/i.test(tt) ? 'golf'
        : /gran fondo|cycling|\bcycle\b/i.test(tt) ? 'cycling'
        : /\brun\b|run series|road run|marathon|duathlon/i.test(tt) && !/screening|fan ?zone/i.test(tt) ? 'running'
        : /champions league|\bp?fc\b|football/i.test(tt) && !/screening|fan ?zone|live at|bar\b/i.test(tt) ? 'football'
        : /tennis|abu dhabi open/i.test(tt) && !/padel/i.test(tt) ? 'tennis'
        : /\byoga\b/i.test(tt) ? 'yoga'
        : /fight|boxing(?! day)|\bmma\b|combat|\bvs\.? .*(paul|fury|joshua)|\b(paul|fury|joshua) vs\b/i.test(tt) ? 'fight' : '';
      if (sk && PHOTO_FILES[sk]?.length) keys = [sk];
    } else if (item.catKey === 'nightlife' && dayHour(item) && /\bbrunch\b/i.test(item.description ?? '') && PHOTO_FILES.brunch?.length) keys = ['brunch'];  // 27.12: brunch w dzień zapisany jako nightlife
    else if (item.catKey === 'nightlife' && !/bingo|quiz|comedy|karaoke/i.test(item.rawTitle ?? item.title)) keys = ['nightlife', 'dj'];
  }
  // 29.11 (Bartosz: „robić”): wydarzenia bez rodzaju w tytule – ręcznie dobrane ogólne zdjęcia po rodzaju (sprawdzone na planszy)
  if (!keys && item.kind === 'event') {
    const tt = item.rawTitle ?? item.title;
    const hit = EVENT_TYPE.find(([re, cats]) => re.test(tt) && (!cats || cats.test(item.catKey ?? '')));
    if (hit) {
      const fs = hit[2].flatMap((nm) => /-\d+$/.test(nm)
        ? (PHOTO_FILES[nm.replace(/-\d+$/, '')] ?? []).filter((f) => PHOTO_NAMES.get(f) === nm && !DISABLED.has(nm))
        : [...(PHOTO_FILES[nm] ?? [])]);
      if (fs.length) return fs;
    }
  }
  if (!keys && item.kind === 'event') {
    if (item.catKey === 'music' && PHOTO_FILES.concert) keys = ['concert'];
    else return [];
  }
  // Miejsce „kids” bez placu zabaw w nazwie/opisie (muzeum przyrody, farma, mini zoo) nie dostaje zdjęcia sali zabaw (Aga 28.11: RAK Nature's Treasures)
  if (!keys && item.kind === 'place' && item.catKey === 'kids'
    && !/soft play|play ?(area|zone|land|centre|center|ground)|indoor play|kids zone|jungle gym|climbing frame/i.test(`${item.rawTitle ?? item.title} ${item.description ?? ''}`)) return [];
  if (!keys) keys = CAT[item.catKey] ?? [];
  const zones = SKYLINE_ZONES[item.city];
  const suf = zones === null || (zones && item.zone && zones.has(item.zone)) ? CITY_SUFFIX[item.city] : undefined;
  const out: number[] = [];
  for (const k of keys) {
    out.push(...(PHOTO_FILES[k] ?? []).filter((f) => !(CITY_ONLY.get(f) && CITY_ONLY.get(f) !== item.city)));
    if (suf) out.push(...(PHOTO_FILES[`${k}_${suf}`] ?? []));
  }
  return out;
}

/** Zdjęcie dla karty albo null (wtedy karta pokazuje ikonkę). `avoid` = zdjęcie poprzedniej karty. */
const STRICT_PLACE = new Set(['museums', 'attractions', 'parks', 'markets', 'daytrips']);
const VENUE_PHOTO: [RegExp, string][] = [
  [/conrad abu dhabi|etihad towers(?! observation)/i, 'lm_v_conrad_etihad']  /* 1.12 Julka: taras widokowy → własne zdjęcia Etihad Towers */,
  [/bab al qasr/i, 'lm_v_bab_al_qasr'],
  [/\bthe institute\b/i, 'talk'],
  [/nyuad campus|nyu abu dhabi/i, 'lm_nyuad'],  // wydarzenia na kampusie NYUAD (1.12 – karty z ikonką)  // NYUAD Institute: wykłady i panele (1.12 – karty z ikonką)
  [/dubai duty free tennis/i, 'tennis_dd'],  // zdjęcie Agi ze stadionu Dubai Duty Free
  [/bar du port beach/i, 'lm_v_bar_du_port_rak'],  // zdjęcia Julii z GPS (Bar du Port Beach, RAK); miasto pilnuje photo_city
  [/rove al marjan/i, 'lm_v_rove_marjan'], [/anantara mina/i, 'lm_v_anantara_mina'], [/25 minutes to tulum/i, 'lm_v_tulum'], [/hampton by hilton marjan/i, 'lm_v_hampton_marjan'],  // zdjęcia Julii po GPS
];

// 2.12: plik wybrany w PLACE_TYPE szukany też wśród zdjęć schowanych przez „własne zdjęcia najpierw” (camel-1 dla Al Tallah dawał ikonkę)
// 3.12 Bartosz: 100% kart ze zdjęciem, bez ikonek. Zapas: używany TYLKO gdy karta nie dostała żadnego zdjęcia (np. obraz z Canvy jeszcze nie doszedł albo wyłączony)
const PHOTO_FALLBACK = new Map<string, string[]>([
  ['0d5b0671-d4e1-4be8-8d36-b87564137fff', ['golf']],  // Yas Links Abu Dhabi Junior Open
  ['ec2c45a7-effa-467c-83bc-039a107795f7', ['kids_indoor']],  // Playscape: I Dreamt of a City Everyone Calls Home
  ['ac6dc233-20b2-46c3-8dad-85bc101ebc15', ['culture']],  // Sharjah Architecture Triennial: Architecture Otherwise
  ['877d7b78-b10e-4bd4-9f43-201b1639b8bd', ['yoga']],  // Unicorn Yogalates
  ['da95204e-8980-4412-8222-e477e98657fe', ['coffee']],  // 22:22 coffee residency at Raffles Salon
  ['b4396ce9-1328-4c6c-8e87-8bb5d72cf995', ['waterpark']],  // Splash Park Face Painting
  ['4fcd48b9-a639-432f-9666-469de8d4e181', ['xmas']],  // Meet Santa & Snow Park at Ski Dubai
  ['c1cd6770-e8cd-43af-9c20-6f538dbc6a8d', ['motorsport']],  // Race Week at Amazónico (Yas Marina)
  ['a7340248-f84d-42f9-89c2-96d62cbc2994', ['culture']],  // El Hewwi by Manarat Al Saadiyat x 5alifa's Archive
  ['b19b44b9-a1d3-423e-8a39-075066bf4529', ['lunch']],  // National Day Lunch at Zuma, Al Wadi Desert
  ['f46887ee-f1b8-4268-848f-9f66b20fb6b7', ['festivals']],  // UAE National Day Celebrations at Emirates Park Zoo
  ['bcec95a1-fb24-4862-97ea-10cbf0c83798', ['basketball']],  // Ladies Basketball Social Game
  ['3b2c8db3-ea8c-48ce-a1a8-f9105ae543fb', ['xmas']],  // Meet Santa at Snow Abu Dhabi
  ['05c52f3f-534e-4a84-850b-6a20191bcc0b', ['immersive']],  // Alone in the Universe at Jumeirah Beach Hotel
  ['df901f22-30e3-40d8-9586-5ac7af0f7b49', ['motorsport']],  // Abu Dhabi Race Weekend Pop-Up with Whispering Angel
  ['40e0eb9f-2ad7-46cf-af57-ed8d9539030c', ['night_out']],  // Afternoon Lounge
  ['2509a424-94f1-428d-9142-283e95991f80', ['motorsport']],  // Race Weekend at Mika
  ['8ff396b5-4f53-4b84-8d37-92ef686e236c', ['motorsport']],  // Race Weekend Free Lounge at Yas Marina
  ['cce87b2d-d9cc-4d94-a1e5-e6d0e614f250', ['motorsport']],  // Race Weekend VIP Terrace at Ishtar
  ['5f6e7ace-0cf5-4f29-b444-9c2536c40082', ['watersports']],  // Ocean Warriors Weekend Sessions for Kids
  ['8cbcdbf8-c822-43b6-b244-2d1598ecd8ba', ['sport']],  // Friday Indoor Badminton
  ['a02eac3e-17cb-43c2-bf53-441ade0295ca', ['obstacle']],  // Challenge Peak
  ['1672ace7-55e8-40f6-bcce-e45a3c5be3c7', ['kids']],  // Tesla Science Show at TODA in Dubai
  ['15b5ff43-250f-4e64-9f24-4af98acf299d', ['xmas']],  // Santa's Secret Workshop
  ['92d65815-3d1f-4376-b8da-2b644b6b8dac', ['xmas']],  // Meet Santa by the Sea
  ['73341530-bcb8-4297-998d-fc1540b9aeca', ['music']],  // Ppito's Spotlight at Flashback Speakeasy
  ['5ab53761-b7b1-4cb5-9c8a-69577586220a', ['music']],  // A Very Merry Open Mic
  ['ef42c37a-6822-4b69-b296-12930a2e4207', ['sailing']],  // UAE Modern Sailing Championship - Heat 1
  ['ba80fc79-c4e0-4a76-8923-948fcb37900a', ['golf']],  // Sharjah Golf & Shooting Club Ladies Open
  ['19eb362a-d306-49b3-b5e7-2db5224db10e', ['workshop']],  // Tatreez Circle
  ['ebadf8b1-696b-4f3b-81e4-2f76d47fce2a', ['xmas']],  // Santa's Grotto at Wafi City
  ['074d773f-4ad9-44b2-9a68-08f63fffe0f1', ['padel']],  // Sunday Padel Tennis Social (Indoor)
  ['9a82760b-db8c-49bb-8336-5973f4f4ba6d', ['culture']],  // Julien's Auction: Celebrity & Culture Week
  ['a70dc5ed-d842-43aa-b759-dc9f1b5c6cc3', ['workshop']],  // December Drop-In Sessions
  ['e547beea-daa2-4ace-b098-7ba8eda6e2c2', ['dinner']],  // The Shucking Shed
  ['d566947c-c768-44c7-ad33-1fb095d147fc', ['yoga']],  // The Wellness Circle House of Longevity
  ['7bf067ce-c82d-4358-9276-d46627b1a2df', ['xmas']],  // Christmas Tree Lighting at Sofitel Dubai Downtown
  ['79e59ab7-f29c-4e01-8a10-52b2d449f02c', ['powerboat']],  // UIM XCAT World Series - Dubai GP
  ['817798ba-9f85-46e9-b248-c6fb4455e568', ['museums-2']],  // Guggenheim Abu Dhabi opening
  ['69cd86d5-c5fc-4195-9da8-c9d1c8176047', ['culture']],  // Art That Connects People and Cultures
  ['eba2cf48-50ab-4785-b318-bf52ae8d905a', ['festivals']],  // Sole DXB 2026 in Dubai
  ['3ec51386-fb14-40c4-9c72-a4a3514a627b', ['xmas']],  // Breakfast with Santa
  ['615a9348-5b73-4700-bfe5-fb4a0e6fe9fb', ['festivals']],  // FP Runway Show at Palazzo Versace Dubai
  ['1f01d403-2c7c-4ced-ba75-799d48a9ee99', ['xmas']],  // Brunch with Santa Claus
  ['ad4f6b09-3597-4763-8e23-0ed46d227395', ['xmas']],  // Breakfast with Santa
  ['e42eae0e-7797-4d47-b935-ac096bc6454c', ['theatre']],  // New Year Miracles – Children's Musical
  ['84f4817b-c2ae-46b8-ba57-7fdbd76bde96', ['workshop']],  // How to Make a Magazine Today
  ['b645768d-cc7d-4118-a870-6efcd0f88b54', ['talk']],  // Archaeology of the UAE Conference 2026
  ['b6553531-747b-4534-84df-3a05f2ac557c', ['workshop']],  // Al Sadu Weaving Workshop with Sawada Alkhyeli
  ['597d6f4d-43d9-47b6-9602-56cbc3eafc8b', ['football']],  // Arsenal Worldwide Dubai: Fan Zone
  ['64f9f5e4-3401-4f9b-b6ed-320bf26fff90', ['workshop']],  // Making a Place: From Observation to Publication
  ['e827091b-e278-460f-be7f-181c71426e90', ['waterpark']],  // Winter Splash Camp
  ['5cfe4e96-2761-4429-9200-9dfeb194b443', ['kids_indoor']],  // Abu Dhabi Culture Winter Camps
  ['726493bc-8c15-44ec-8833-abfcde33bdc4', ['kids_indoor']],  // Inventshop Winter Camps
  ['eee90aad-142d-4877-b752-60e188fe3ba9', ['workshop']],  // Digital Creator Lab
  ['49e8888a-894d-4436-8f79-041dff76680b', ['workshop']],  // December Drop-In Sessions
  ['4939e0cc-987b-41a0-8d44-e4a7a82eb22a', ['culture']],  // World Arabic Language Day
  ['8bc441c9-8475-4f43-a3ad-d0549eee2b3d', ['festivals']],  // Shams Creative Fest
  ['6590967c-744b-4824-9994-149e117cc06b', ['music']],  // The Language of Love – A Vendamour Production
  ['8b62547c-9901-4a2a-b7e5-03c3f4e43843', ['yoga']],  // Sound Bath & Manifestation Bonfire in Dubai
  ['c4cc809b-83df-4838-a6fc-85ff03b67cc6', ['comedy']],  // Love, Improvised
  ['e976f548-ccbb-4d39-8ea1-fb071f4e7436', ['yoga']],  // Crystalline Kids: Yoga, Creativity, Nature & Horses in Dubai
  ['94452f84-3d5b-47a5-b147-80c01ee7cec4', ['kids_indoor']],  // Etihad Museum Winter Camp (Week 2)
  ['64f22575-b561-4559-a239-493dfdc74577', ['workshop']],  // December Drop-In Sessions
  ['ee8471b4-5573-4943-8343-728543019ec4', ['theatre']],  // Arabian Tale (EN)
  ['8e23052b-42ee-4d0c-9c17-26038f08b803', ['festivals']],  // Khorfakkan Marine Festival
  ['e7c803e0-5d70-478b-b1db-bad10ee5ed43', ['xmas']],  // Christmas Lunch with Santa at Ibn AlBahr
  ['11032540-304b-4cb6-b77a-3d9c4f215843', ['xmas']],  // Christmas Day with Santa at Palm Tree Court
  ['b72e87b2-7712-468f-ac36-86974311a226', ['dinner']],  // Boxing Day at Seagrill Bistro
  ['d389bb40-cf66-47a5-b673-96ed61b4575f', ['workshop']],  // Family Sundays at the Jameel: Best of 2026!
  ['5cc2fc09-0a9b-4cf6-a6bf-dc7105dd404d', ['theatre']],  // V Gostyakh u Morozko (In Russian)
  ['d5f4a8ec-7292-4030-8bc1-7ab7069ccbb1', ['workshop']],  // Night School 2027: Afterimage
  ['8d8ea3ec-b8a4-4f63-acf9-6d5fb50bda4e', ['golf']],  // AJGA x Tommy Fleetwood International Pathway Series x EMAAR South Golf
  ['df208256-9d8c-4504-919c-126c41a6b390', ['sailing']],  // UAE Modern Sailing Championship - Heat 2
  ['4b5ee4aa-f44c-45ec-a834-f3c13a5e3218', ['workshop']],  // Artist-Led Masterclass with Mivan Makia: Reworking the Moving Image
  ['9ff03c0c-0624-461a-91ca-68158fc19e97', ['night_out']],  // Saadiyat Nights
  ['cea0abc1-c8ba-4d11-a4d9-eaf0937ad436', ['kids_indoor']],  // FamilyBeatz - Studio One Hotel, Dubai Studio City
  ['86f70f93-17af-412b-9583-904dc8d828f8', ['music']],  // Right On Time - Stephen Speaks Live in Dubai
  ['768eac50-c503-426a-ac38-a6949b22d66d', ['food']],  // Taste of SLS 2027
  ['97475181-92a9-43f3-b7a7-a0daf17831b1', ['theatre']],  // Breast of Luck in Dubai
  ['ffc7d0dc-4280-482b-9c6b-dde2cbeb6586', ['golf']],  // Abu Dhabi City Golf Club Junior Open
  ['1b054777-a3d2-41fd-9eb5-463dae5f6935', ['golf']],  // Al Ain Equestrian, Shooting & Golf Club Men's Amateur Open
  ['67b52fb5-62f8-4de4-87dc-ceae1f076a48', ['golf']],  // Al Ain Equestrian, Shooting & Golf Club Ladies Amateur Open
  ['062f23f0-486a-4e8f-91a9-da637b699511', ['workshop']],  // Family Sundays at the Jameel: Familiar Faces and Places
  ['8a775105-ef83-44cd-83e7-e01d62c1fad9', ['golf']],  // Arabian Ranches Golf Club Junior Open
  ['d08c7008-9392-4210-8b63-46570a338604', ['food']],  // Taste of Dubai 2027
  ['3a65fc80-0f31-47e7-a0ce-87ca5ad9b807', ['golf']],  // Al Ain Equestrian, Shooting & Golf Club Junior Open
  ['483865a0-209b-4e8e-b706-010b401fb8ea', ['golf']],  // AJGA x Tommy Fleetwood International Pathway Series x Saadiyat Beach G
  ['11ae35b0-df5a-4af9-8bd0-46e8ae857b74', ['workshop']],  // Family Sundays at the Jameel: Traces, Threads and Tales
  ['4b1094c4-f8be-440c-8d73-a490e752b201', ['golf']],  // Arabian Ranches Golf Club Ladies Open
  ['f5f7647d-5cb6-47e6-9e1f-0c42c961234a', ['golf']],  // Saadiyat Beach Golf Club Junior Open
  ['dd1fb90d-4cd9-45fa-b19d-8ab888641402', ['golf']],  // Jumeirah Golf Estates Junior Open
  ['117f9fae-8c7f-4d94-a7ca-951211642e11', ['golf']],  // Sharjah Golf & Shooting Club Junior Open
  ['be5e4061-6614-48a7-9516-c30f68f30f02', ['workshop']],  // Family Sundays at the Jameel: Appearing in Colors and Traces
  ['9f1f34ba-09c1-47c5-b4a7-7ef2a00a99cd', ['festivals']],  // Come on Keralam
  ['7d51caef-5faf-4bfe-8954-b1e8cd72a1ce', ['mosque']],  // Aamnah Bint Ahmad Al Ghurair Mosque
  ['74af1429-501a-4f73-af65-0497c55c6df7', ['workshop']],  // Abu Dhabi Pottery
  ['1e9f88b3-4235-421d-b6d5-56456db9d39b', ['market-3']],  // Ajman Fish Market
  ['e80c2ed8-63bd-4fde-9c4b-c11a426cd115', ['beaches']],  // Al Khan Beach
  ['4c4a9c34-af64-4fb4-9b45-8c7363e2e9dc', ['heritage']],  // Al Qassimi Palace
  ['f7d6be1c-457f-4831-a515-a36caca9c573', ['lakes']],  // Al Wathba Salt Lake
  ['635ec3c5-cb6e-4e2f-8713-8caebc18ffc9', ['attractions']],  // Aljada
  ['669abeb1-02b9-4e8a-bd14-31374f125189', ['mosque']],  // Bin Sultan Mosque
  ['635a9ea0-7107-41e8-b2a4-b8cf1ac1aae5', ['kids_indoor']],  // Brown Bear Magic Cafe & Shop
  ['bf16f379-af00-4a1f-b387-144fcc038538', ['beaches']],  // Dalma Island
  ['5c569953-230f-439e-8067-da075b712612', ['museums']],  // DEWA Sustainability and Innovation Centre
  ['f45115f5-0a58-4ec3-a77f-9bc6f096139e', ['fort']],  // Fili Fort
  ['265c3b25-d417-4c4b-8e1c-67b9bc3fc9ab', ['talk']],  // Free Arabic Classes – Zayed House for Islamic Culture
  ['c9c61846-029b-40d4-90b4-b67a79ff9046', ['museums-2']],  // Guggenheim Abu Dhabi
  // Hindu Temple Dubai: fallback 'culture' zdjęty (tester A 7.12) – cała pula culture dawała z powrotem culture-1 (mężczyźni w galerii), wyłączone w photoOff
  ['e6f2419b-2a3f-4bed-895e-7e9901145ab8', ['horse-1']],  // Dubai Racing Carnival: Fashion Friday – dzień wyścigów w Meydan (tester A 7.12; był stadion piłkarski)
  ['1cf44007-333e-4588-90e0-41bdd8ff1ff0', ['coffee-1']],  // Coffee and Chocolate Event – dzbanki do kawy arabskiej (tester A 7.12; był kebab z meze)
  ['bc8c32c4-44c9-47d1-93d3-bd60426063d6', ['skydive']],  // iFLY Dubai
  ['d1014fc1-12fc-4f5b-96bb-6820697ce23d', ['coffee']],  // Kefi Books, Board Games & Coffee
  ['44b70416-be5f-4650-a37e-72f52a400568', ['attractions']],  // Madar
  ['00b1d305-35b2-467b-90b4-0bca1c50ba54', ['museums']],  // Manarat Al Saadiyat
  ['7edfb67b-cfda-4ca4-9589-51317356ee6c', ['football']],  // Manchester City Challenge
  ['1b69373d-beb0-41c2-bd1f-8c74cd5a877b', ['market-3']],  // Masafi Friday Market
  ['a7340182-7b47-4a5a-8fe2-2a318dc53d6e', ['heritage']],  // Masfout Gate
  ['4420ab76-c2f4-42fc-98f3-e11b5f318919', ['kids_indoor']],  // Museum of Candy
  ['2d58a344-44f7-421f-b594-ac8f8081cdff', ['daytrips-81']],  // Musical Road
  ['d3419435-7245-42e9-b2de-0b4fe252027b', ['quiz']],  // Quiz Room Abu Dhabi
  ['cc900674-70b0-471f-a795-16487ce64709', ['zoo']],  // Sharjah Safari
  ['b2022ba9-84c2-4eca-bc36-49791e1a8185', ['museums']],  // Sharjah Science Museum
  ['791cc180-8743-4559-93e7-2a91a784f3a2', ['workshop']],  // Studio Clay
  ['ebc59fe1-7104-4bb3-9173-c4bb9342d93b', ['desert']],  // Tel Moreeb (Moreeb Dune)
  ['8a46d8f0-4864-49e1-a706-a21dc9c87b11', ['balloon']],  // The Dubai Balloon
  ['edfc80ac-3063-4978-b09f-6d968407548e', ['attractions']],  // The Island of Legends
  ['5ab4df62-dafc-48f9-9f61-7ed6a30e7387', ['workshop']],  // The Workshop
  ['6e59028c-fcb7-4638-9b76-717e02cc9506', ['cropfarm']],  // UAE Flower Farm
  ['b906d314-29d1-4c92-9fb9-207ed16d003b', ['fort']],  // Umm Al Quwain Fort and Museum
  ['e5e2e75a-ae07-4d56-ae38-90a9f75d30cf', ['skydive']],  // Yas SkyDive Arena
  ['ecfd5337-f2de-41dd-a0f9-0d1f8b0951a3', ['dinner']],  // The Blacksmith Bar & Eatery Business Bay · Got the Schnitz
  ['25040f74-214b-4087-9f4f-e9441d7709a6', ['night_out']],  // Bâoli Dubai · House of Baoli Sunday
  ['3246299e-1824-4d31-bbef-7fa818bcecbc', ['dinner']],  // Italian Night at Zest
  ['3f77985a-d517-4e7c-a728-a451c81400cd', ['dinner']],  // Mama Zonia · Lazy Sunday
  ['89cff76e-b686-4737-97fd-7576a22ad3a5', ['night_out']],  // Mama After Dark - Night Swim
  ['963dce26-95a5-4bf3-8520-2f1f04d00623', ['night_out']],  // Soluna Free Flow
  ['f6fbf9a8-a938-4e70-b6f4-0442193358ef', ['night_out']],  // Laguna Beach Taverna & Lounge · Spritz & Sips
  ['bd7ee7f1-b427-4d57-9bce-91d700a59c40', ['food']],  // c.taste · Street Food Night
  ['64006c7f-e77d-4da1-9d9d-9947728da72a', ['night_out']],  // Cooper's Abu Dhabi · Thirsty Thursday
  ['6b9e77c6-fb62-4b16-b103-6f996843a363', ['golf']],  // Tower Links Junior Open
  ['83f09ffc-ef3a-4bf6-a063-d37024cd1528', ['golf']],  // Dubai Creek Ladies Amateur Open
  ['1e5de90f-2ad0-4e0c-bdf9-5ef6e528f6eb', ['golf']],  // Dubai Creek Junior Open
  ['438179f2-e674-4ce1-bf86-723e20a7e2d7', ['golf']],  // Dubai Hills Ladies Amateur Open
  ['907abc4b-c74b-476c-aa0f-1b4b511ba4c0', ['golf']],  // The Els Club Ladies Open
]);

function typeFiles(nm: string): number[] {
  const b = nm.replace(/-\d+$/, '');
  return [...new Set([...(ORIG_FILES[b] ?? []), ...(PHOTO_FILES[b] ?? [])])].filter((f) => PHOTO_NAMES.get(f) === nm && !DISABLED.has(nm));
}

/** Wszystkie zdjęcia, które karta MOŻE dostać (apka wybiera jedno; sąsiednie karty dostają różne). Kontrola zdjęć ogląda całą pulę. */
export function photoPoolFor(item: Item): number[] {
  const got = photoPoolFor0(item);
  if (got.length) return got;
  const row: any = item.event ?? item.deal ?? item.place;
  const fb = row?.id ? PHOTO_FALLBACK.get(String(row.id)) : undefined;
  const viaFb0 = fb ? fb.flatMap((nm) => /-\d+$/.test(nm) ? typeFiles(nm).slice(0, 1) : [...(PHOTO_FILES[nm] ?? [])]) : [];
  // tester B 5.12: cała pula klucza (np. 'workshop') bez warunków dawała robienie świec przy masterclassie wideo – ONLY_IF też tutaj
  const fbTxt = `${item.rawTitle ?? item.title} ${item.where ?? ''} ${item.event?.venue ?? ''} ${item.deal?.venue ?? ''}`;
  const viaFb = viaFb0.filter((f) => allowed(f, item, fbTxt, fb!.some((nm) => /-\d+$/.test(nm))));
  if (viaFb.length) return viaFb;
  // tester A 7.12: karta wyłączona w photoOff.ts (złe zdjęcie → ikonka) nie wraca przez ostatnią siatkę – dostawała dokładnie wyłączone zdjęcie
  // (Dubai Racing Carnival → sport-51, Fury vs Joshua → sport-1). Zdjęcie dla niej tylko z ręcznego wyboru (PHOTO_PICK / PHOTO_FALLBACK).
  if (row?.id && PHOTO_OFF.has(String(row.id))) return offFallback(item);
  // ostatnia siatka (3.12 Bartosz: bez ikonek): nowa karta bez dopasowania dostaje ogólne zdjęcie swojej kategorii
  const ck = String((item as any).catKey ?? '');
  const LAST: Record<string, string> = { classes: 'workshop', studios: 'workshop', family: 'family', kids: 'kids_indoor', museums: 'museums', culture: 'culture', festivals: 'festivals', food: 'food', dinner: 'dinner', lunch: 'lunch', brunch: 'brunch', breakfast: 'breakfast', night_out: 'night_out', nightlife: 'nightlife', happy_hour: 'happy_hour', ladies_night: 'ladies_night', music: 'music', sport: 'sport', active: 'active', attractions: 'attractions', markets: 'market', daytrips: 'daytrips', beaches: 'beaches', parks: 'parks', community: 'community', day_pass: 'day_pass', staycation: 'staycation' };
  const pool = [...(PHOTO_FILES[LAST[ck] ?? ck] ?? PHOTO_FILES['attractions'] ?? [])];
  const ok = pool.filter((f) => !DISABLED.has(PHOTO_NAMES.get(f) ?? ''));  // 4.12: wyłączone (np. zastąpione GPT) nie wracają tylną furtką
  // tester A 5.12: ostatnia siatka też przez allowed() (ONLY_IF, miasto, noc/dzień, posiłek) – karty z photoOff dostawały z puli kategorii
  // dokładnie to, co wyłączono: szisza przy karaoke (Sunday All Star Night), tancerze ludowi przy pokazie VR (Re-Launch Broglio), kort tenisowy przy DEKA
  const txt = `${item.rawTitle ?? item.title} ${item.where ?? ''} ${item.event?.venue ?? ''} ${item.deal?.venue ?? ''}`;
  const fit = ok.filter((f) => allowed(f, item, txt));
  if (fit.length) return fit;
  // 27.12: gdy żadne zdjęcie kategorii nie pasuje, NIE bierzemy dowolnego (ring bokserski przy smoczych łodziach i wyścigach konnych) –
  // wydarzenie i oferta pokazują zdjęcie swojego emiratu (cityNet), a nocna kontrola dobiera właściwe.
  if (item.kind !== 'place') return [];
  return ok.length ? ok : pool;
}

// 7.12 Bartosz („ikonka bez zdjęcia – to się nie może powtarzać”): karta z photoOff (złe zdjęcie wykryte przez kontrolę)
// nie dostaje ikonki, tylko inne ogólne zdjęcie swojej kategorii – bez zdjęć, które wybrałyby dla niej zwykłe reguły (te były złe).
function offFallback(item: Item): number[] {
  const bad = new Set(photoPoolStrict(item));
  const ck = String((item as any).catKey ?? '');
  const LASTK: Record<string, string> = { classes: 'workshop', studios: 'workshop', kids: 'kids_indoor', markets: 'market' };
  const pool = [...(PHOTO_FILES[LASTK[ck] ?? ck] ?? [])].filter((f) => !bad.has(f) && !DISABLED.has(PHOTO_NAMES.get(f) ?? ''));
  const txt = `${item.rawTitle ?? item.title} ${item.where ?? ''} ${item.event?.venue ?? ''} ${item.deal?.venue ?? ''}`;
  return pool.filter((f) => allowed(f, item, txt));
}

/** Plik po nazwie („running-50”), także spośród schowanych i zdalnych; wyłączone pomija. */
function byName(nm: string): number[] {
  if (DISABLED.has(nm)) return [];
  const b = nm.replace(/-\d+$/, '');
  return [...new Set([...(ORIG_FILES[b] ?? []), ...(PHOTO_FILES[b] ?? []), ...REMOTE.keys()])].filter((f) => PHOTO_NAMES.get(f) === nm).slice(0, 1);
}
/** To samo co norm() w scripts/gen-series.py. */
const seriesNorm = (s?: string | null) => (s ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]+/g, ' ').trim();
/** Wydarzenie zaczyna się w dzień (6:00–15:59). */
function dayHour(item: Item): boolean {
  const h = Number(String(item.event?.start_time ?? '').slice(0, 2) || -1);
  return h >= 6 && h < 16;
}
// 27.12: ostatnia deska ratunku zamiast ikonki – prawdziwe zdjęcie emiratu, w którym jest karta (obejrzane). Nocna kontrola dalej widzi taką kartę
// jako „bez zdjęcia” (photo_audit.ts) i dobiera właściwe.
const CITY_NET: Record<string, string[]> = {
  Dubai: ['lm_downtown-32', 'lm_downtown-30'], 'Abu Dhabi': ['lm_corniche-30', 'lm_corniche-31'], 'Al Ain': ['lm_p_al_ain_oasis-1'], Sharjah: ['lm_p_heart_of_sharjah-2'],
  Ajman: ['lm_p_marsa_ajman-1'], 'Ras Al Khaimah': ['lm_marjan-31'], Fujairah: ['lm_p_fujairah_fort-1'], 'Umm Al Quwain': ['lm_p_uaq_mangrove-1'],
};
export const cityNet = (item: Item): number[] => (CITY_NET[String(item.city)] ?? []).flatMap(byName);

function photoPoolFor0(item: Item): number[] {
  const row: any = item.event ?? item.deal ?? item.place;
  // 30.11 (Bartosz: „chcę mieć problem rozwiązany już”): ręcznie wybrane, obejrzane zdjęcie (PHOTO_PICK) wygrywa także z photoOff.
  const pick0 = row?.id ? PHOTO_PICK.get(String(row.id)) : undefined;
  // 24.12: także zdjęcia z Unsplash schowane przez własne zdjęcia miejsca (np. lm_corniche-13) – ręczny wybór zawsze działa
  const pickR = pick0 ? pick0.flatMap((nm) => { const b = nm.replace(/-\d+$/, ''); return /-\d+$/.test(nm) ? [...new Set([...(ORIG_FILES[b] ?? []), ...(PHOTO_FILES[b] ?? []), ...REMOTE.keys()])].filter((f) => PHOTO_NAMES.get(f) === nm && !DISABLED.has(nm)).slice(0, 1) : [...(PHOTO_FILES[nm] ?? [])]; }) : [];
  if (pickR.length) return pickR;  // 7.12: wybór wskazujący wyłączone zdjęcie nie kończy się ikonką
  // 27.12 (Bartosz „Tak”): kolejny termin tego samego wydarzenia (ten sam tytuł, miejsce i miasto, nowe id) dziedziczy zdjęcie wybrane ręcznie.
  // Wpisy robi app/scripts/gen-series.py z PHOTO_PICK. Nocne zdjęcie nie przechodzi na termin w dzień.
  if (item.event && !pick0) {
    const e: any = item.event;
    const s = PHOTO_SERIES.get(`${seriesNorm(e.title)}|${seriesNorm(e.venue)}|${e.city}`);
    const sf = s ? s.flatMap((nm) => /-\d+$/.test(nm) ? byName(nm) : [...(PHOTO_FILES[nm] ?? [])]).filter((f) => !DISABLED.has(PHOTO_NAMES.get(f) ?? '') && !(NIGHT.has(PHOTO_NAMES.get(f) ?? '') && dayHour(item))) : [];
    if (sf.length) return sf;
  }
  if (row?.id && PHOTO_OFF.has(String(row.id))) return offFallback(item);
  // 27.12: DJ grający w dzień (14:00) – plaża albo taras, nie nocny klub z laserami
  if (item.event && /^(music|nightlife)$/.test(String(item.catKey)) && dayHour(item) && /\bdjs?\b|in the booth|day ?party|afro house/i.test(`${item.rawTitle ?? item.title} ${item.event.description ?? ''}`)
    && !/brunch|orchestra|\bband\b/i.test(`${item.rawTitle ?? item.title} ${item.event.description ?? ''}`)) {
    const df = ['dj-51', 'dj-50'].flatMap(byName).filter((f) => allowed(f, item, '', true));
    if (df.length) return df;
  }
  // 29.11 (Bartosz: „Można dopasować do nich AI?”): miejsce-AKTYWNOŚĆ bez własnego zdjęcia dostaje zdjęcie tej aktywności (AI),
  // bo pokazuje, co się tam robi, a nie udaje budynku. Muzea, forty, souki, oazy i zabytki dalej tylko z prawdziwym zdjęciem albo ikonką.
  if (item.kind === 'place') {
    const n = item.rawTitle ?? item.title;
    const own = photoPoolStrict(item);
    // ręcznie wybrany rodzaj (PLACE_TYPE) wygrywa z ogólną pulą kategorii (Orange Wheels dostawała taniec) – nie z prawdziwym zdjęciem (lm_*)
    const typ0 = PLACE_TYPE.find(([re]) => re.test(n));
    if (typ0 && !own.some((f) => (PHOTO_NAMES.get(f) ?? '').startsWith('lm_'))) {
      const tp = typ0[1].flatMap((nm) => typeFiles(nm)).filter((f) => allowed(f, item, n, true));
      if (tp.length) return tp;
    }
    if (own.length) return own;
    const act = PLACE_ACTIVITY.find(([re]) => re.test(n));
    const ap = act ? (PHOTO_FILES[act[1]] ?? []).filter((f) => allowed(f, item, n)) : [];
    if (ap.length) return ap;
    const typ = PLACE_TYPE.find(([re]) => re.test(n));
    if (typ) return typ[1].flatMap((nm) => typeFiles(nm)).filter((f) => allowed(f, item, n, true));
    return [];
  }
  return photoPoolStrict(item);
}

const PLACE_ACTIVITY: [RegExp, string][] = [
  [/board games?|game cafe|\bkefi\b/i, 'boardgames'],
  // Quiz Room (gra w pokoju z teleturniejem, rodziny) – nie quiz w pubie z piwem (kontrola 29.11): ikonka
  [/^(?!hili)(.*fun ?city)|funworks|adventure zone|madcap|oli ?oli|splash 'n' party|play ?(area|zone|land)|soft play/i, 'kids'],
  [/^snow abu dhabi|ski dubai/i, 'snow'],
  [/aquarium/i, 'aquarium'],
  [/picasso artists|the jam jar|art studio|paint/i, 'painting'],
  [/cooking studio|top chef|chocolat|chocolate makers/i, 'cooking'],
  [/\bifly\b|skydive arena|indoor skydiv/i, 'indoor_skydive'],
  [/deep dive/i, 'diving'],
  [/bungee/i, 'bungee'],
  [/trampoline|bounce|flip ?out|air maniax/i, 'trampoline'],
  [/ice rink/i, 'ice_rink'],
  [/flower farm|cactus farm|strawberry farm/i, 'cropfarm_plants'],  // uprawy, nie kozy i kury (UAE Flower Farm dostawał zagrodę – kontrola 29.11)
  [/organic farm|mazaraa|bee garden/i, 'cropfarm'],
  [/infinity des lumi|theatre of digital art|\btoda\b|arte museum|aya universe/i, 'immersive'],
  [/^(?!.*(hanging|dolphin|safari|adventure|fun|theme|water|aqua|national park|mountain|saqr))(.*\bpark\b|.*gardens?\b)/i, 'parks'],
  [/cycle track|bike trail|cycling/i, 'cycling'],
  [/royal stables|horse riding|equestrian/i, 'horseriding'],
];

// 29.11 (Bartosz: „Wariant 2”): miejsce bez prawdziwego zdjęcia dostaje OGÓLNY obraz rodzaju miejsca (fort, muzeum, souk, oaza…),
// wybrane pliki, które nie udają konkretnego budynku. Nazwy jeszcze niewygenerowane (kolejka Canvy) zadziałają same po imporcie.
const PLACE_TYPE: [RegExp, string[]][] = [
  // tester A 10.12: wycieczki z Platinumlist / Arabian Adventures (board_tours) bez reguły dostawały ostatnią siatkę 'daytrips' = górską drogę przez wadi
  // (rejsy jachtem, helikopter, balon, kajak, farma wielbłądów, zwiedzanie miast). Rodzaj wycieczki z nazwy (kolejność ma znaczenie):
  [/hot air balloon/i, ['balloon-1', 'balloon-20']],
  [/helicopter|helidubai/i, ['lm_palm-32']],
  [/camel farm|camelicious/i, ['camel-5', 'camel-31']],
  [/desert e-?jet|jet ski in the desert/i, ['desert-31']],
  [/^kayak in dubai the palm/i, ['watersports-2']],
  [/yas island .*boat tour/i, ['speedboat-1']],
  [/creek .*cruise|dhow cruise|pirate ship cruise/i, ['lm_creek-1', 'lm_p_abra_creek-32']],
  [/yacht|sailing boat cruise|marina .*cruise|dinner cruise|sightseeing boat tour|fishing trip/i, ['lm_marina-34', 'lm_marina-30']],
  [/al ain city tour/i, ['lm_p_al_ain_oasis-2']],
  [/sharjah city tour|sightseeing bus tour in sharjah/i, ['lm_p_heart_of_sharjah-2']],
  [/abu dhabi city tour|highlights of abu dhabi|hop on hop off tour of abu dhabi/i, ['lm_grand_mosque-14', 'lm_grand_mosque-18']],
  [/story of dubai|dubai food tour|half day morning city tour/i, ['lm_al_fahidi-1', 'lm_creek-1']],
  [/modern dubai city tour|dubai hop on hop off|dubai city tour/i, ['lm_burj_khalifa-34', 'lm_downtown-32']],
  [/archaeological tour|valley of the caves/i, ['lm_p_mleiha_national_park-2', 'lm_p_mleiha_national_park-3']],
  [/horse back riding desert hack/i, ['horseriding-1']],
  [/overnight wildlife adventure/i, ['desert_reserve-60']],
  [/big red adventure/i, ['desert-1', 'desert-30']],
  // 2.12 przegląd nowych miejsc (Julka: Yas, lista top-55) i miejsc z ikonką: ogólny obraz rodzaju miejsca
  [/^house of hype/i, ['immersive-2']],
  [/^peaksy/i, ['kids_indoor-1']],
  [/^fun ?works/i, ['kids-4']],
  [/wadi al abadilah/i, ['trail_mountain-1']],
  [/free arabic classes/i, ['talk-2']],
  [/^saqr park/i, ['parks-2']],
  [/maraya art cent/i, ['culture-4']],
  [/shees rest area/i, ['restarea-1']],
  [/museum of candy/i, ['candy_museum-1']],  // obraz w kolejce Canvy – do tego czasu ikonka
  // 1.12 (Bartosz: „Canva nie może?”): nowe miejsca z list urzędów – ogólny obraz rodzaju miejsca (Wariant 2), obejrzane na planszy
  [/al dhafra fort|hassa buweid|al murabbaa watchtower/i, ['fort-3']],
  [/al adwani tower/i, ['fort-1']],
  [/rashid al khader house|bait al serkal|shees heritage museum/i, ['heritage-1']],
  [/kalba ice factory|dubai municipality museum|historical documents centre|sultan al-qasimi centre|holy quran academy/i, ['museums-1', 'museums-80']],
  [/natural history & botanical museum|al dhaid wildlife museum/i, ['museums-81']],
  [/sharjah public library/i, ['books-61']],
  [/^big red$/i, ['desert-1', 'desert-30']],
  [/sonara camp/i, ['desert-33', 'desert-34']],
  [/al tallah camel/i, ['camel-1']],
  [/al zorah marina/i, ['mangrove-2', 'mangrove-3']],
  [/^flag island$|^shajar$|kalba hanging gardens/i, ['parks-63', 'parks-64']],
  [/souq al kabeer/i, ['lm_p_souq_al_kabeer-1', 'lm_p_souq_al_kabeer-2']],
  [/fili heritage souq/i, ['souk-81', 'souk-80']],
  [/pearls kingdom/i, ['waterpark-1']],
  // 1.12: obrazy w kolejce Canvy (pojawią się same po wygenerowaniu; do tego czasu ikonka)
  [/chaos karts/i, ['karting_indoor-1']],
  [/aqua bounce/i, ['watersports-2']],  // 8.12: aquapark_sea-1 ma w tle Dubai Marina, a Aqua Bounce jest w Adżmanie
  [/ajman stud/i, ['horse_stable-1']],
  [/funtastico|quest for adventure/i, ['kids_indoor-1']],
  [/al waraa lake|al hefaiyah lake/i, ['mountain_lake-1']],
  [/al tallah camel/i, ['camel_track-1']],
  [/flag fort|hisn khor ?fakkan|dibba al hisn fort/i, ['fort-2', 'fort-3']],
  [/sharjah maritime museum/i, ['maritime_museum-1', 'museums-80']],
  [/coffee museum/i, ['coffee-1']],
  [/sharjah archaeology museum|masfout museum|manama museum|crossroads of civilizations|al qasimia school/i, ['museums-1', 'museums-80']],
  [/rak nature's treasures/i, ['farm-1']],
  [/^flamingo beach/i, ['beaches-4']],  // 2.12 Julka: na plaży przy Corniche RAK nie widać gór  // 2.12 Julka: to ogród/plener, nie sala muzeum
  [/sharjah science museum|sharjah discovery centre/i, ['kids-3']],
  [/dewa sustainability/i, ['lm_p_solar_park-1']],
  [/421 arts campus|nyu abu dhabi art gallery|bassam freiha|jameel arts centre|art house cafe|art tour at hotel indigo|cultural foundation/i, ['culture-1', 'culture-4']],
  [/mina zayed markets|mina fish market|al mina fish/i, ['lm_p_mina_market-1']],  // 2.12 Julka: ryba na wadze do zmiany → prawdziwe: stoisko z daktylami na targu w Mina (pasaż Port Bazaar odrzucony – w tle wzgórza, nie pasuje do Mina)
  [/carpet souk/i, ['carpets-80']],
  [/souq al kabeer/i, ['lm_p_souq_al_kabeer-1', 'lm_p_souq_al_kabeer-2']],
  [/^old souk$|al ain souk|souq al qattara|souq al zafarana|kuwaiti souq|souk sharq|souq sharia't al dhaid|souk qaryat al beri|fili heritage souq/i, ['souk-81', 'souk-80']],
  [/ripe market/i, ['market-3']],
  [/al jimi oasis|masfout oasis|al dhaid oasis/i, ['oasis-1', 'farm-1']],
  [/moon lake/i, ['lakes-1']],
  [/al waraa lake|muzaira'a dam|lake dibba|kalba dam|al hefaiyah lake|rafisah dam/i, ['dam-1']],
  [/shimal archaeological/i, ['ruins-1']],
  [/uaq ghost village|abandoned masjid dibba|bait mohammed bin khalifa|bait sheikh saeed|al aqah heritage village/i, ['heritage-1']],
  // tester B 30.11: speedboat (The Yellow Boats na Yas) ≠ dhow pod klifami; abra ≠ dhow
  [/yas island boat tour|yellow boats?|speed ?boat/i, ['speedboat-1']],
  [/\babra\b/i, ['boat-1']],
  [/boat tour/i, ['boat-1', 'boat-2']],
  [/sunset desert safari|platinum heritage/i, ['daytrips-61', 'daytrips-80']],
  [/sharjah safari/i, ['zoo-1']],
  [/kalba corniche|fujairah sea view|al khor waterfront|sira khorfakkan/i, ['beaches-2']],
  [/musical road/i, ['daytrips-1']],
  [/sharia rest area/i, ['restarea-1']],
  [/wadi dahir/i, ['hotspring-1']],
  [/orange wheels/i, ['kids-1', 'kids-2', 'kids-4']],
  [/fujairah adventure park/i, ['ropes-1']],
  [/kidzania/i, ['kidzania-1']],
  [/madame tussauds/i, ['waxmuseum-1']],
  [/museum of illusions/i, ['illusions-1']],
  [/teamlab|arte museum/i, ['immersive-1', 'immersive-2']],
  [/bungee/i, ['bungee-1']],
  [/pixoul|gaming/i, ['gaming-1']],
  [/rolldxb|roller/i, ['rollerskate-1']],
  [/real madrid world|hili fun city/i, ['attractions-1', 'attractions-2']],
  [/al ain adventure/i, ['surfpark-1']],
  [/al ain raceway/i, ['karting-1']],
  [/falcon hospital/i, ['falcon-1']],
  [/cat cafe/i, ['catcafe-1']],
  [/bookends|house of wisdom/i, ['books-80', 'books-61']],
  [/courtyard playhouse/i, ['theatre-1', 'theatre-2']],
  [/time out market/i, ['foodhall-1']],
  [/reem flora|flower market/i, ['flowermarket-1']],
  [/ajman dhow yard/i, ['dhowyard-1']],
  [/ajman murals/i, ['murals-80']],
  [/san enertech farm/i, ['cropfarm-1']],
  [/masaar track/i, ['cycling-1']],
  [/dolphin park/i, ['dolphin-80', 'dolphin-2']],
];

// wydarzenie bez rozpoznanego rodzaju: [tytuł, kategorie (opcjonalnie), pliki albo klucze]
const EVENT_TYPE: [RegExp, RegExp | null, string[]][] = [
  // 1.12 (karty z ikonką): obchody Eid Al Etihad / 55 lat ZEA i duże wystawy architektury/sztuki
  [/fireworks|drone show/i, null, ['fireworks-1', 'nye-1', 'nye-4']],  // 3.12 Bartosz: pokaz fajerwerków to fajerwerki, nie flaga (przed regułą Eid Al Etihad)
  [/eid al etihad|national day|union day|55 years of the uae|\b55th\b/i, /community|festivals|culture|family/, ['nationalday-80', 'festivals-1', 'festivals-2', 'fireworks-1']],
  [/triennial|biennial|biennale/i, null, ['culture-4', 'artfair-1']],
  [/carol|christmas concert|christmas sing|\bchoir\b|season of wonder/i, null, ['choir-1', 'xmas-3']],
  [/christmas day|christmas tree lighting/i, null, ['xmas-2', 'xmas-3', 'xmas-4', 'xmas-6', 'xmas-7']],
  [/cinderella|peril at the glasshouse|game'?s afoot|musicals?\b|th[ée][âa]tre|\btheatre\b/i, /culture|family|festivals/, ['theatre-1', 'theatre-2']],
  [/national day (dinner )?buffet|festive national day buffet/i, null, ['arabic_food']],
  [/^(?![\s\S]*(chinese|shanghai|five spice|japanese|sushi|asian))[\s\S]*(buffet|dinner|supper club|feast|asado|turkish night|new year'?s day lunch)/i, /food/, ['dinner']],  // kuchnia azjatycka: ikonka do czasu zdjęcia z Canvy
  [/ripe market|family market|national day market|winterfields/i, null, ['market-3', 'festivals-4']],
  [/santa/i, null, ['santa-1', 'santa-2']],
  [/\bcamp\b|young travellers'? trail/i, /family|classes|culture/, ['kids-3']],
  [/family sundays|children'?s workshop|little (christmas makers|elves)|art activities|playscape/i, null, ['kids-3']],
  [/al dhafra festival/i, null, ['camel-3', 'camel-4']],
  [/maritime heritage/i, null, ['boat-2', 'heritage-1']],
  [/sheikh zayed festival|al hosn festival|arabian days festival|mansour festival/i, /festivals|family|culture|community/, ['festivals-1', 'heritage-1']],
  [/mother of the nation|\bmotn\b|winterfest|winter garden by marjan/i, null, ['festivals-4', 'festivals-2']],
  [/fireworks|new year'?s eve celebrations|welcome 20\d\d/i, null, ['nye-1', 'nye-4']],  // 2.12: nye-4 (fajerwerki nad morzem bez wieżowców) dla emiratów bez wieżowców
  [/wellness festival|festival of health|sound bath|first light at marsana/i, null, ['yoga-1', 'yoga-2']],
  [/skating lessons/i, null, ['ice_rink-1']],
  [/social games|board ?games/i, null, ['boardgames']],
  [/tour the jameel/i, null, ['exhibition']],
];

// 16.12 (pełny przegląd): reguły po tytule i miejscu, które wygrywają z ogólną pulą rodzaju. Tekst = „tytuł @ miejsce”.
// Każde zdjęcie tu wpisane obejrzane przy kartach, które je dostają. Karta wyłączona w photoOff.ts dalej z nich nie korzysta.
const TITLE_FIRST: [RegExp, RegExp, string[]][] = [
  // zajęcia improwizacji: scena ze stołami i laptopami → ćwiczenia aktorskie na sali
  [/improv (drop-?in|for adults|class|workshop)|trial class: improv|drop-in sessions @.*courtyard/i, /^event/, ['improv-70', 'improv-1']],
  // seanse Cinema Akil w hotelu 25hours dostawały galerię obrazów
  [/^(?!.*\blive\b).*25 ?hours.*cinema akil/i, /^event/, ['cinema_indoor-1', 'cinema_indoor-2', 'cinema_indoor-90', 'cinema_indoor-93']],
  [/cinema under the stars/i, /^event/, ['cinema-50']],
  [/cinema beneath the stars/i, /^event/, ['cinema-1']],
  [/photography tour|photo ?walk/i, /^event/, ['walking_tour-1']],  // „Fujifilm” łapało regułę kina
  [/film concert|home alone 2.*live in concert|lord of the rings in concert/i, /^event/, ['lm_etihad_arena_in-1', 'orchestra-80']],
  [/snegurochka|snow maiden|morozko/i, /^event/, ['theatre-82']],
  [/esmeralda/i, /^event/, ['theatre-81']],
  [/swan lake(?!.*brunch)|nutcracker in krasota/i, /^event/, ['theatre-50']],
  [/pluma circus/i, /^event/, ['theatre-62']],
  [/(live|in concert) at al majaz/i, /^event/, ['concert-50', 'concert-51']],  // koncert, nie spektakl („amphitheatre” łapało teatr)
  [/kokan mela|folk akhyan|come on keralam|\bpooram\b/i, /^event/, ['indian_dance-60', 'kathak-60']],
  [/abba reunion/i, /^event/, ['concert-51', 'theatre-40']],
  // jedzenie
  [/raclette/i, /^event/, ['raclette-70', 'raclette-71']],
  [/samgyupsal|k-?pop brunch/i, /^(event|deal)/, ['korean_bbq-1']],
  [/cake mixing/i, /^(event|deal)/, ['cake_mixing-70']],
  [/(festive|christmas( day| eve)?( festive)?) roast/i, /^event/, ['xmas_roast-70', 'xmas-114']],
  [/(festive|christmas) (afternoon|high) tea/i, /^(event|deal)/, ['xmas-117', 'afternoon_tea-50', 'afternoon_tea-1']],
  [/golden hour tea/i, /^deal/, ['afternoon_tea-2']],
  [/festive (set menu|lunch (&|and) dinner)|under the mistletoe/i, /^event:food/, ['xmas-105', 'xmas-109']],
  [/(roka|\bclap\b|b[oō]ta)\b(?!.*(galette|new year|christmas|family brunch))/i, /^event:food/, ['japanese_lunch-70', 'dinner-10', 'sushi_board-1']],
  [/wine tasting|wine (&|and) tapas/i, /^event/, ['happy_hour-8']],
  [/burger championship/i, /^event/, ['food-51']],
  [/taste of dubai/i, /^event/, ['food-50']],
  [/mixology|cocktail (class|masterclass)/i, /^deal/, ['happy_hour-52']],
  [/international (dinner )?buffet|night market @.*restaurant/i, /^deal:dinner/, ['brunch-11', 'dinner-83']],
  [/steak frites (&|and) unlimited/i, /^deal/, ['dinner-4', 'dinner-40']],
  // warsztaty
  [/(gingerbread|cookie).*(decorat|creation|workshop)/i, /^(event|deal)/, ['xmas-97', 'cookie_decorating-1']],
  [/hot cocoa/i, /^(event|deal)/, ['xmas-106']],
  [/candle[- ]making|bakhoor|bukhoor|oud secrets|perfumery/i, /^event:(?!music)/, ['workshop-51']],
  [/(ceramic|porcelain)\b.*workshop|workshop.*\b(ceramic|porcelain)\b/i, /^event/, ['classes-3', 'workshop-50']],
  [/kidzania winter|little christmas makers|little elves|wheely's winter studio/i, /^event/, ['xmas_craft-70', 'kids_art-80']],
  // tester 18.12: program dla dzieci w galerii (Winter Wonderland at … Mall) – spacer nad morzem / latawiec z puli family
  [/winter wonderland at .*mall|mall.*winter wonderland|festive storytime/i, /^event:family/, ['xmas_craft-70', 'xmas_kids_party-60']],
  [/pots of imagination|coral crown|wheely's first winter/i, /^event/, ['kids-51']],
  // rozmowy i wykłady
  [/night school \d{4} |cybersecurity of|through ruby's eyes|ai leadership/i, /^event/, ['talk-1', 'talk-50', 'talk-51']],
  [/honouring the authors/i, /^event/, ['books-61']],
  [/\btaekwondo\b/i, /^event:sport/, ['taekwondo-1']],
  [/@ al (tawyeen|tuwiyain)\b/i, /^event/, ['trail_mountain-1']],  // tester A 29.12: zajęcia Fujairah Adventures w górach Al Tawyeen dostawały ściankę w hali  // tester A 29.12: Arab Cup Taekwondo dostawał stadion piłkarski (sport-1)
  [/\blive at toda\b/i, /^event:music/, ['concert-51', 'concert-1']],  // tester A 29.12: koncert Kasta w ToDA dostawał tunel LED (immersive)
  [/^this room @|^show on \d+ \w+ \d{4}.*@ theatre/i, /^event/, ['theatre-4', 'theatre-40']],
  // sport, zwierzęta, rodzina
  [/ertijaal/i, /^event/, ['horse-1']],
  [/\bmoc ?27\b|motor, outdoor/i, /^event/, ['carshow-80']],
  [/petshop megastore/i, /^event/, ['shelter-80', 'shelter-81']],
  [/^vr games/i, /^event/, ['gaming-1']],
  [/meet (&|and) greet.*animenia/i, /^event/, ['comiccon-1']],
  [/splash '?n'? party/i, /^deal/, ['waterpark-93', 'waterpark-91']],
  [/\bsky ?pool\b(?!.*(aura|night))/i, /^deal:day_pass/, ['day_pass_dubai-3']],
  // dzień dla pań na basenie / plaży dostawał wieczorny bar
  [/lad(ies|y'?s) day|ladies who drift|ladies by the pool|ladies free entry and day pass/i, /^deal/, ['day_pass-5', 'day_pass-40', 'day_pass-1']],
  [/sharjah new year'?s eve fireworks/i, /^event/, ['fireworks-1', 'nye-3']],  // Al Majaz to środek miasta, nie wydmy
  [/emaar nye/i, /^event/, ['lm_burj_khalifa-31', 'nye-1']]  /* 11.12 Bartosz: Burj Khalifa z fontannami */,
  [/festive season at global village|festive market/i, /^event/, ['xmas-103']],  // jarmark wśród palm
  [/festive season at .*(mall|square)|festive winter entertainment|santa's festive experience/i, /^event/, ['xmas-101']],  // choinka w centrum handlowym
  [/wild festive season/i, /^event/, ['xmas-74']],
  // tester B 17.12: brunch / lunch w lokalu o znanej kuchni dostawał zdjęcie z ogólnej puli (pancakes w Barbossie, ryba w Hutongu, ognisko na plaży w PizzaExpress)
  [/barbossa/i, /^deal:(brunch|lunch|dinner)/, ['dinner-13']],
  [/hutong/i, /^deal:(lunch|dinner)/, ['brunch-53', 'lunch-5']],
  [/pizza ?express|bussola/i, /^deal:(brunch|lunch|dinner)/, ['dinner-12', 'italian-2']],
  // tester A 23.12: Animenia (festiwal anime) bez „meet & greet” dostawała scenę EDM z laserami (festivals-3); tester B: „Al Ain Anime” (park) → arabski festiwal z fajerwerkami
  [/\banime(nia)?\b/i, /^event/, ['comiccon-1']],
  // tester A 23.12: Furusiyya (pokaz jeździecki ADREA) dostawała galerię obrazów / rzeźbę (culture-1/2)
  [/furusiyya/i, /^event/, ['dressage-1', 'horseshow-1']],
  // tester A 23.12: wieczory DJ w Cavo (Soul of Cavo, Eden Presents, Global Groove) dostawały wielką scenę koncertową / wokalistę
  [/^(?!.*\b(orchestra|choir)\b).*(@ cavo\b|\bat cavo\b|soul of cavo|cavo'?s global groove)/i, /^event:(music|nightlife)/, ['dj-41', 'dj-1']],
  // tester A 23.12: zespoły grające w pubach McGettigan's / Bla Bla dostawały scenę stadionową z laserami (music-1, concert-7/51)
  [/^(?!.*\b(dj|quiz|bingo)\b).*@ (mcgettigan'?s|bla bla)/i, /^event:(music|festivals|nightlife)/, ['night_out-4']],
  // tester A 23.12: kolacja-pokaz z projekcjami w KRASOTA dostawała arabskie meze (food-1)
  [/@ krasota/i, /^event/, ['food-5']],  // przegląd środowy 23.12: koncert muzyki filmowej (zespół kameralny) dostawał salę kinową; transmisje meczów w pubie – salę kinową
  [/songs of (good )?old cinema|film music (concert|evening)/i, /^event/, ['orchestra-80']],
  [/premier league.*screening|matchday screening/i, /^event/, ['sportscreen-80', 'happy_hour-10']],
  // przegląd środowy 23.12: sylwester na Liwa Village / Al Wathba (Sheikh Zayed Festival) dostawał fajerwerki nad wieżowcami
  [/new year'?s eve.*(liwa village|al wathba|sheikh zayed festival)/i, /^event/, ['festivals-1']],
  // GPT 21.12: lekcja kaligrafii arabskiej (dawniej akwarela z puli „painting”)
  [/calligraph(y|ic)/i, /^event:(?!music)/, ['calligraphy-70']],
  // tester A 3.01.2027: bajki po francusku (Lecture de contes) dostawały muzyków z oudem, sesje storytellingu w 421 – obsadę musicalu
  [/lecture de contes|story ?time|storytelling (session|with)|melodies (&|and) musings/i, /^event/, ['books-61', 'books-1']],
  // tester A 3.01.2027: pokaz iluzji (Joe Labero) w kategorii culture dostawał mężczyzn w galerii obrazów
  [/illusion(ist)? show|illusionist|magic show/i, /^event/, ['theatre-1']],
];
function titleFirst(item: Item): number[] {
  if (item.kind === 'place') return [];
  const t = `${item.rawTitle ?? item.title} @ ${item.event?.venue ?? item.deal?.venue ?? item.where ?? ''}`;
  const hit = TITLE_FIRST.find(([re, kinds]) => kinds.test(`${item.kind}:${item.catKey ?? ''}`) && re.test(t));
  if (!hit) return [];
  return hit[2].flatMap((nm) => typeFiles(nm)).filter((f) => {
    const n = PHOTO_NAMES.get(f) ?? '';
    const only = CITY_ONLY.get(f) ?? CITY_BY_NAME[n];
    return !(only && only !== item.city) && !wrongCity(n, item.city) && !(item.city === 'Sharjah' && ALCOHOL_FILES.has(n));
  });
}

function photoPoolStrict(item: Item): number[] {
  const first = titleFirst(item);
  if (first.length && !PHOTO_PICK.has(String((item.event ?? item.deal)?.id))) return first;
  const row: any = item.event ?? item.deal ?? item.place;
  // Hotel z ofertą (day pass, happy hour…): prawdziwe zdjęcie tego hotelu, także dla ofert (zgłoszenie właściciela 28.11).
  const vtext = `${item.rawTitle ?? item.title} ${item.where ?? ''} ${item.deal?.venue ?? ''} ${item.event?.venue ?? ''}`;
  for (const [re, key] of VENUE_PHOTO) {
    // 7.12: wyłączone zdjęcia hotelu nie wracają tą drogą (luka: Anantara/Hampton/Tulum pokazywały wyłączone zdjęcia)
    const vp = (PHOTO_FILES[key] ?? []).filter((f) => !DISABLED.has(PHOTO_NAMES.get(f) ?? ''));
    if (re.test(vtext) && vp.length && !wrongCity(key, item.city)) return vp;
  }
  // + miejsce oferty: day pass w Telal Resort (Al Ain, puste „where”) tracił zdjęcie pustyni (tester B 28.11)
  const text = `${item.rawTitle ?? item.title} ${item.where ?? ''} ${item.event?.venue ?? ''} ${item.deal?.venue ?? ''}`;
  let p = pool(item).filter((f) => allowed(f, item, text));
  // KONKRETNE MIEJSCA (muzea, atrakcje, parki, targi, wycieczki): tylko prawdziwe zdjęcie tego miejsca albo zdjęcie okolicy (lm_*),
  // nigdy ogólne zdjęcie z AI, które udaje to miejsce (Coffee Museum, Al Majaz, meczety, Aventura – zgłoszenia Agi 27.11). Inaczej ikonka.
  if (item.kind === 'place' && STRICT_PLACE.has(item.catKey)) p = p.filter((f) => (PHOTO_NAMES.get(f) ?? '').startsWith('lm_'));
  // Nowe miejsce (jeszcze nieobejrzane w przeglądzie zdjęć): tylko zdjęcie tego konkretnego miejsca, inaczej ikonka (photoReview.ts).
  if (item.kind === 'place' && item.created && item.created > PHOTO_REVIEWED_AT) p = p.filter((f) => (PHOTO_NAMES.get(f) ?? '').startsWith('lm_'));
  // 29.11 (Bartosz: „robić 2”): karta bez zdjęcia (zablokowana przez miejsce / brak rodzaju) – ręcznie wybrane ogólne zdjęcie, jeśli pasuje.
  // Nie dotyczy kart wyłączonych w photoOff.ts.
  const forced = row?.id ? PHOTO_PICK.get(String(row.id)) : undefined;
  if (forced) return forced.flatMap((nm) => { const b = nm.replace(/-\d+$/, ''); return [...new Set([...(ORIG_FILES[b] ?? []), ...(PHOTO_FILES[b] ?? [])])].filter((f) => PHOTO_NAMES.get(f) === nm && !DISABLED.has(nm)).slice(0, 1); });
  if (!p.length && !(row?.id && PHOTO_OFF.has(String(row.id)))) {
    const tt = item.rawTitle ?? item.title;
    const kc = `${item.kind}:${item.catKey ?? ''}`;
    const fb = FALLBACK_TYPE.find(([re, kinds]) => re.test(tt) && kinds.test(kc));
    if (fb) p = fb[2].flatMap((nm) => /-\d+$/.test(nm) ? (PHOTO_FILES[nm.replace(/-\d+$/, '')] ?? []).filter((f) => PHOTO_NAMES.get(f) === nm && !DISABLED.has(nm)) : [...(PHOTO_FILES[nm] ?? [])]).filter((f) => allowed(f, item, text, true));
  }
  return p;
}

// 29.11: karty wcześniej wyłączone (photoOff), dla których jest już pasujące zdjęcie – wybór ręczny, sprawdzony
const PHOTO_PICK = new Map<string, string[]>([
  ['7ba0eaff-e570-4590-82e2-1fc07e3af435', ['exhibition-40']],  // Alfred Basbous: Sculpting the Line – wystawa rzeźb z brązu; było zdjęcie z wystawy fotografii, takie samo jak przy sąsiedniej karcie (Bartosz 2.01)
  ['c9092e52-2f99-4817-9ebf-0efe02e3564c', ['workshop-50']],  // Hand-Building Ceramics Workshop (13+): Jewellery Box (Manarat Al Saadiyat) – pracownia ceramiki jak przy pozostałych warsztatach z tej serii; dobór dawał ikonkę
  ['c3c5543b-65fe-4675-9dd7-43c0b38e2bfa', ['bowling-1']],  // Yallah Bowling Sunday (Dubai International Bowling Centre) – tor i kule do kręgli; karta miała ikonkę
  ['78eb1764-064f-4a7c-a362-8dc01cce536d', ['market-80']],  // The MINT Market at The Springs Souk – dzienny targ ze stoiskami (ubrania, dekoracje); karta miała ikonkę
  ['2808b5b1-5b6d-4319-aba7-06d6848336ed', ['dhow_dinner-1']],  // tester A 2.01: Rose Royale Dinner Cruise (Yas Bay) – kolacja na statku, a dostawał bufet w plenerze pod palmami
  ['3b2d9833-ca55-4bbe-83d1-f97e9a0cf74c', ['orchestra-80']],  // tester A 2.01: The Grand Voyage – Music of One Piece – koncert orkiestrowy, a dostawał scenę festiwalu EDM
  ['5b427dde-c703-47e4-a4ff-22137aa89213', ['comedy-40']],  // tester A 2.01: AbdelRahman Mohamed Live (ToDA) – stand-up, a dostawał koncert z laserami
  ['5fd99bfb-555f-47da-81fa-c1d81ddcadc0', ['talk-51']],  // tester A 2.01: Travels with Pozner and Urgant – rozmowa dwóch prowadzących na scenie, a dostawał galerię obrazów
  ['70dabf91-9b4d-4fec-93b5-18ce2f85305b', ['theatre-40']],  // tester A 2.01: Every Brilliant Thing (The Junction) – spektakl, a dostawał rzeźbę w galerii
  ['9c0f240a-c482-4ab8-a70a-7b2a617cc776', ['theatre-2']],  // tester A 2.01: Bella's Big Emotion Playdate – musical dla dzieci, a dostawał dwóch mężczyzn w galerii
  ['33a438e2-cb97-4981-9297-d790ad13322c', ['cinema_indoor-93']],  // tester A 2.01: Ciné Voyage at Mi Amie – wieczór filmowy, a dostawał galerię obrazów
  ['570d29d0-60c9-404e-9f0a-f441d9fb0c1f', ['festivals-1']],  // tester A 2.01: Winter Festival Al Wagan Park (Al Ain) – rodzinny festiwal gminy, a dostawał scenę EDM z laserami
  ['e16fab75-d571-4e65-9fc3-c77370a610d2', ['dinner-80']],  // tester A 2.01: Royal Iftar at Emirates Golf Club – iftar przy stole z daniami arabskimi, a dostawał piłkę golfową na tee
  ['4a65270e-2c1f-4517-be89-b88b2d1fe5a2', ['market-80']],  // 1.01: Dubai Flea Market at Discovery Gardens Park – dzienny targ rzeczy używanych pod gołym niebem (start 16:00, dostawał nocny jarmark)
  ['89b86aff-0ffb-4cb2-a84c-1f1ddc981b24', ['expo-51']],  // 1.01: Made of Umm Al Quwain Exhibition – stoiska wystawców z produktami w hali
  ['722c1db3-9ceb-41be-8546-08d36cf0b387', ['polo_match-1']],  // 1.01: Silver Cup 2027 (Al Habtoor Polo) – gracz polo na koniu, a dostawał galerię sztuki
  ['3927b4b8-481d-4027-9ecd-06efd4c177d0', ['polo_match-1']],  // 1.01: Dubai Polo Gold Cup 2027 (Al Habtoor Polo) – gracz polo na koniu, a dostawał galerię sztuki
  ['dcb37181-62d0-4601-bfa1-bb342c37cf78', ['workshop-81']],  // 1.01: Children's Art Workshops (Manarat Al Saadiyat) – zajęcia plastyczne przy stole w pracowni, a dostawał basen
  ['bac21d50-9c5f-4460-9966-169a645bb833', ['day_pass_rak-2']],  // 1.01: Pool Party Saturdays (ShaSha Pool Bar, RAK) – basen w dzień z górami RAK, a dostawał bar we wnętrzu
  ['82256f52-89c0-44e4-91bb-de664a0f527d', ['workshop-50']],  // Hand-Building Ceramics Workshop: Mug Making (Manarat Al Saadiyat) – pracownia ceramiki z gliną; dobór dawał spotkanie przy stole (workshop-80), kontrola zdjęć zamieniała je na ikonkę
  ['3aff1b1c-1e95-4587-a727-3d7079b2c675', ['kids_indoor-1']],  // tester A 1.01: New Year Family Celebration at Hili Mall (Al Ain, bez morza) – sala zabaw w galerii, było: promenada nad morzem (family-50)
  ['b69552a0-af9f-4bb5-8f41-01cd35b23a44', ['lm_al_fahidi-12']],  // 31.12: Al Fahidi, było: piknik nad oceanem
  ['45e560ca-b53e-4885-aa5a-e12e1034d732', ['family-50']],  // 31.12: Yas Bay – promenada, było: piknik nad oceanem
  ['0245d066-91a9-48ba-8dda-09080423a734', ['kids_indoor-50']],  // 31.12: Orange Wheels – sala zabaw, było: piknik nad oceanem
  ['4fd3071f-6d94-4683-a3a0-4dca8090a0f7', ['kids-4']],  // 31.12: Orange Wheels – sala zabaw, było: piknik nad oceanem
  ['de3d879c-7f3c-481f-b9ea-1dc3097bca5a', ['powerboat-1']],  // UIM F1H2O World Championship – 2027 Season Opener (Abu Dhabi) – wyścigowa łódź motorowa na wodzie (31.12 11:07)
  ['8e303daa-ebbd-41ad-bc2f-14c01900846f', ['chocolate-80']],  // Chocolate Rendezvous, Josette – czekolada na marmurowym blacie (oferta czekoladowa, wnętrze)
  ['6015325f-2015-4e8f-8bf7-18a90fd141ed', ['raclette-71']],  // Fondue and Mulled Wine, Bar du Port Abu Dhabi – roztopiony ser i grzane wino przy marinie
  ['59dfc716-38f7-479e-818c-1617df856bec', ['bbq-60']],  // Sunday Unlimited BBQ, Three Bites Later (Al Hamra, RAK) – grill na świeżym powietrzu
  ['98bba8d3-8bc5-46b9-9f38-cf45b2eb663a', ['festivals-1']],  // Zayed Festival New Year's Eve Drone and Fireworks Show – fajerwerki nad festiwalem dziedzictwa (Al Wathba, bez morza) (31.12)
  ['dd30af8d-6871-4b7b-833d-c1d2414408e2', ['festivals-1']],  // Drone Show, Sheikh Zayed Festival – jw., droneshow-1 pokazuje wybrzeże
  ['98c2fb03-da5a-4c1a-84b3-c9ccab0ee189', ['martial_arts-1']],  // Weekly Competitions at Fujairah Martial Arts Club – walka na macie przed widownią (Unsplash)
  ['4d492853-f0da-44ed-90b4-7412a42d05d9', ['lunch-50']],  // New Year's Day Three-Course Lunch, CÉ LA VI – dania na białym obrusie
  ['ce0967d6-6d9c-4d51-87f2-0bcef21211c8', ['sports_bar-60']],  // New Year's Day Brunch, Buffalo Wings & Rings – bar sportowy z jedzeniem
  ['7a6b293c-f4fe-4f2f-a151-daa8f1d491d1', ['lunch-1']],  // New Year's Day Peruvian Lunch, COYA Abu Dhabi – lunch przy oknie
  ['8df13c6c-9809-46ce-89ac-c5c32260cfa6', ['airsoft-1']],  // World Airsoft Games 2027, Al Ain – gracze airsoft w terenie (Unsplash)
  ['c307c5f7-7845-4ff7-a272-6ae977ec004a', ['lunch-1']],  // 30.12: New Year's Day Lunch at Brasserie Boulud – elegancki lunch przy białym obrusie
  ['27dcd897-87a4-44dd-a015-f6c03e4c5b87', ['horse-1']],  // 30.12: Autism-Friendly Emirates Super Saturday – wyścigi konne, jak inne karty Meydan
  ['117c56cf-f59f-40d5-b8ed-31fd9a8c9865', ['ladies_night-1']],  // 30.12: (Women Only) The Pretty Little Evening – same kobiety, było: DJ mężczyzna
  ['45c55cd2-1441-44aa-9906-8ffc81a17ac3', ['fun_run_park-60']],  // 30.12: The Big Heart Foundation Race – bieg w parku, było: galeria sztuki
  ['5781c588-c608-4006-b6c4-d89333bb91f2', ['market-80']],  // 30.12: The MINT Mix – dzienny targ pod gołym niebem
  ['30c945f5-d213-4858-b5c4-4dc0a14d25f3', ['roast-1']],  // 29.12: The Nine – brytyjski gastropub
  ['3e9a0115-9835-400f-b971-b043c11c5fef', ['kids_indoor-1']],  // 29.12: Flipped Popup w galerii, było: latawiec na trawie
  ['7b3213dd-09ed-4842-b754-e0f244188a0d', ['facepaint-2']],  // 29.12: Fujairah Mall – malowanie twarzy, było: latawiec
  ['10978191-08dd-4eff-af8e-4bb08879eba9', ['kids_indoor-50']],  // 29.12: Hili Mall Funzone, było: piknik nad morzem
  ['dd2fee1b-0c95-4513-867e-3069e74c3142', ['happy_hour-61']],  // 29.12: Bar Du Port – drinki o zachodzie, było: mezze
  ['ab19d7de-ce09-41e6-8580-a61b7f7f90ff', ['day_pass-40']],  // 29.12: Rosé All Day przy basenie, było: kebab
  ['d623c476-fba7-4000-a039-f7feeeefae9b', ['dj-40']],  // 29.12: Soleil Pool + DJ od 11:00, było: zachód na plaży
  ['a19b67b0-f8f8-49ed-b6c8-645a65842997', ['dance_ladies-60']],  // 29.12: Latin Jazz, było: biuro
  ['28069678-1aab-4c6d-92d8-4daf27292f62', ['day_pass-60']],  // 29.12: Ladies Day przy basenie, Praia
  ['0b5f04bb-0681-4243-b754-09a59d72091c', ['petting-80']],  // 29.12: Emirates Park Zoo, było: piknik nad morzem
  ['e49b3881-31ba-4c05-8280-986372fa970f', ['lm_ain_dubai-31']],  // 29.12: parada na Bluewaters, było: piknik nad morzem
  ['b693a9ba-394c-4923-86b5-c9b920f9e64a', ['nye-3']],  // 29.12: Al Noor Island – fajerwerki nad wodą, było: pustynia
  ['6f8514a0-b114-43e3-97f8-364e4b46211f', ['sushi-80']],  // Stargaze Evening Brunch – sushi i koktajle wieczorem nad mariną (jak na ulotce hotelu)
  ['c26290ff-087c-4c5e-a124-b0373dcb572e', ['breakfast-7']],  // bufet noworoczny IC RAK (7:00–15:30), było: kolacja z lampionami (29.12)
  ['22498a06-1dab-4701-a6f9-59e645674250', ['facepaint-2']],  // Reform Carnival Garden Takeover – karnawał w ogrodzie: stoisko z malowaniem buzi, chorągiewki, plener
  ['6a7edf7e-3eae-4a93-b188-156317e163db', ['brunch-2']],  // New Year's Day Brunch at Bisou – stół brunchowy w restauracji (bez basenu i morza)
  ['210173e9-9c37-445d-a59c-78bca5c3a64b', ['fitness-1']],  // Fitness Warrior Bootcamp, Corniche Family Park – trening grupowy na trawie nad wybrzeżem
  ['51d93228-94bd-477e-a617-97c2293ac00d', ['kids_indoor-1']],  // Fun Day Tuesday, Funworks – kryty park zabaw z karuzelą i autkami
  ['01135ccb-5dda-4c3b-b63f-edb23fc5b4eb', ['diving-80']],  // Extreme Water Sports Fujairah – centrum nurkowe w Al Bidyah, nie SUP (tester B 29.12)
  ['2a0afc41-df18-4195-8210-1706a723da48', ['desert-50']],  // Bassata Village – obóz na pustyni RAK, nie fort z armatą (tester A 29.12)
  ['3fb0e436-c677-4741-b1b3-6906ae4f8abb', ['trail_mountain-1']],  // Introduction To Climbing, Al Tuwiyain – wspinaczka w górach Fudżajry, nie ścianka w hali (tester A 29.12)
  ['07a2b408-68c5-4343-9411-f0698c0a726d', ['trail_mountain-1']],  // Rock Skills Introduction, Al Tawyeen – j.w.
  ['44ecfe50-3e5a-4f04-8124-38985fcdb136', ['taekwondo-1']],  // Arab Cup Taekwondo Championships 2027 – zamiast stadionu piłkarskiego (tester A 29.12)
  ['2f621caf-4f5b-46e6-9ad7-3c19e2a27b6a', ['concert-51']],  // Kasta Live at TODA – koncert zespołu, nie tunel LED (tester A 29.12)
  ['b4941023-b504-4d6e-8a8e-29080760b829', ['happy_hour-40']],  // BDP Sunsets (Bar du Port, Yas Marina) – drinki o zachodzie, nie stek w steakhouse (tester A 30.12)
  ['1e211a45-8393-485e-a542-564985b08d27', ['happy_hour-80']],  // Little Christmas (McGettigan's Souk Madinat) – spritz i przekąski, nie zespół w pubie (tester A 30.12)
  ['cacd2e96-0506-4e8e-8361-1cd07c2b4303', ['books-61']],  // Sharjah Literature Festival 2027 – spotkania autorskie, nie dwaj mężczyźni w galerii obrazów (tester A 30.12)
  ['a749d99e-f462-4190-bab8-4be690dbe524', ['dj-41']],  // Thursday DJ Night at West Bay Lounge – DJ, nie otwarta kuchnia z ogniem (tester A 30.12)
  ['7fde142f-2d72-45ec-8ae9-3c4119b46b0b', ['dj-2']],  // Skyline Thursdays (The Penthouse, FIVE Palm) – klub z DJ-em, nie zespół w pubie z cegły (tester A 30.12)
  ['1c6b74eb-e5ac-4154-8479-396bc4dde1a2', ['arabic-1']],  // Hani El Omary, Layal Abboud & Hala Kassir – arabski koncert w hotelu, nie fajerwerki nad nabrzeżem (tester A 30.12)
  ['d7429683-e826-4746-8b3f-4b936fca0d55', ['horse_stable-1']],  // Ajman Arabian Horse Beauty Championship – pokaz koni arabskich, nie przejażdżka po wydmach (tester B 30.12)
  ['09c8188c-807c-435d-b7ac-a34261df1f3e', ['crazy_golf-40']],  // 3D Blacklight Minigolf Dubai – minigolf, nie automaty do gier (tester B 30.12)
  ['7efdacb3-4253-4cb2-b995-e897cc27daa7', ['theatre-1']],  // Afrobysara – Family of the Year: rodzinna komedia muzyczna w teatrze, nie klub z piwem (tester B 30.12)
  ['a2d25277-cd45-4086-ba11-371ba706616c', ['lunch-5']],  // New Year's Day Lunch at Shang Palace – chiński lunch (dim sum, herbata), w dzień
  ['dcb3e870-ba37-4328-81b2-11975f99b2d0', ['hike_rocks-40']],  // Yibir Caves Hike (loop) – grupa na skalistym szlaku w górach
  ['90201da4-9e99-4ab5-a08b-eb0c2af02df0', ['football-1']],  // Sharjah Week of the Stars 2027 – mecz piłkarski na stadionie
  ['3a834aa9-3002-42bf-b47f-360d33c32dfb', ['saluki-1']],  // Arabian Saluki Championship – wyścig chartów saluki na pustyni
  ['f06d08d9-bb8b-45e1-b7c0-d16b0397e97b', ['lunch-2']],  // Business Lunch at Da Vinci's – włoski lunch (makaron), bez morza (hotel przy lotnisku)
  ['6fdc57bf-59f0-42fa-b457-94a77570b3ee', ['lm_p_bull_butting-1']],  // Fujairah Bull Butting – prawdziwe zdjęcie z areny (Commons, 28.12, obejrzane)
  ['50e770ca-5193-4162-807d-687cd7bafd93', ['lm_p_uaq_mangrove-3']],  // Night Crab Hunting UAQ – prawdziwe mangrowce UAQ, było: ścianka wspinaczkowa (28.12)
  ['dc1faecc-53ae-4f52-8830-7fd4cc4d590c', ['painting-51']],  // Fujairah Artists Street Forum – malowanie, było: hala targowa (28.12)
  ['40905661-5aea-4e31-9a11-db4bf127bff6', ['culture-6']],  // Umm Al Quwain Carnival – tańce ludowe, było: scena koncertowa (28.12)
  ['4452d812-28f3-4e9c-8e72-04231db92a1a', ['kids_indoor-1']],  // Season of Joy at Al Wahda Mall – gry i rękodzieło w galerii, a dostawał piknik z latawcem (tester A 28.12)
  ['8af7a5ff-b341-4ae1-9afa-3c1d331bcac0', ['nye-50']],  // NYE Gala Dinner at Laguna Restaurant – gala w hotelu, było: leżaki przy basenie (tester A 28.12)
  ['8451e674-5520-4947-ad97-37fe63e213cf', ['xmas-103']],  // DXB Winter Festival – zimowy jarmark między palmami (27.12, obejrzane)
  ['8217cb6c-c4c4-4712-bd84-ecea10a29b4e', ['brunch-50']],  // New Year Brunch, Al Maya Island 10:00 – stół przy basenie w dzień (27.12, obejrzane)
  ['69c87953-8300-40f0-9122-4d85fd438067', ['market-80']],  // Drop Day, Safa Park – targ z ubraniami w dzień (27.12, obejrzane)
  ['3822d197-30c4-42dd-ac9a-4ff4c3d659f5', ['parks-50']],  // Barrio Fiesta, Zabeel Park 08:30 – park w dzień (27.12, obejrzane)
  ['b22c01e2-f5c1-4f74-acef-84d0eb2a7809', ['dinner-4']],  // Dine & Delight – stek i czerwone wino (27.12, obejrzane)
  ['ecfd5337-f2de-41dd-a0f9-0d1f8b0951a3', ['dinner-40']],  // Got the Schnitz – talerz z sałatą (jak dotąd) (27.12, obejrzane)
  ['3f77985a-d517-4e7c-a728-a451c81400cd', ['brunch-50']],  // Lazy Sunday, Mama Zonia od 13:00 – posiłek w dzień (27.12, obejrzane)
  ['494c0d3f-8510-41ee-8ffa-4ee9dbe76fc8', ['running-50']],  // Speed Interval Session (Running), Zabeel Park 31.12 19:30 – wieczorny bieg w mieście (ten sam cykl co 122d9553); karta była bez zdjęcia
  ['c22f3c96-d558-44d5-8b08-a14466d5f16c', ['holi-1']],  // Rang Barse Holi 2027 – tłum w kolorowym proszku (Unsplash, obejrzane 27.12); żadne zdjęcie z paczki nie pokazywało Holi
  ['3a8f1073-0cd0-48dc-9bcc-d71362b2a917', ['classic_moto-1']],  // Classic Retro Moto Show – zabytkowy motocykl na zlocie (Unsplash, obejrzane 27.12); w paczce były tylko samochody i motocross
  ['5d2a0ffe-6bd5-49fa-8adf-b29d8973690b', ['taekwondo-1']],  // Fujairah Open 2027 (PULSE) – turniej taekwondo w hali (kontrola 27.12)
  ['37361863-94f6-44f3-a0ba-2b6509cb731b', ['nye-52']],  // New Year's Eve Beach Gala at Sandy Beach Hotel (sylwestry 26.12, obejrzane)
  ['37dd6d0d-8efa-4509-ab3e-50c3417f47d0', ['nye-50']],  // New Year's Eve at The Els Club (sylwestry 26.12, obejrzane)
  ['b1714eeb-622e-4d97-8bee-7eabfbe31806', ['nye-2']],  // MYA's Grand Opera New Year's Eve (sylwestry 26.12, obejrzane)
  ['195d1401-aa27-4142-a0c2-2a7525369df9', ['nye-50']],  // Yalumba New Year's Eve Masquerade Ball (sylwestry 26.12, obejrzane)
  ['97b8c72b-2b6b-4abe-bb6a-2e6792e4b945', ['nye_italian-60']],  // New Year's Eve at Bentley Kitchen (sylwestry 26.12, obejrzane)
  ['b8f1872e-e051-43df-a188-30bed2c50a1b', ['nye-50']],  // COYA's Golden Incan New Year's Eve (sylwestry 26.12, obejrzane)
  ['a9226ff2-5ee5-4422-b307-378b2ce257a2', ['nye_italian-60']],  // New Year's Eve Canapé Party (sylwestry 26.12, obejrzane)
  ['ae9378d3-ff57-4d1d-bbd8-235999bcc73a', ['brunch-51']],  // New Year's Day Lunch at COYA Dubai (sylwestry 26.12, obejrzane)
  ['bf33062f-0a31-4553-a410-88e03ad14936', ['orchestra-80']],  // Composed in the UAE – orkiestra (WhatsApp + Cultural Foundation 26.12)
  ['c979469b-4334-42ed-a60b-a06da00ffb66', ['concert-8']],  // Journey of Emirati Music – muzycy na scenie amfiteatru (WhatsApp + Cultural Foundation 26.12)
  ['25c656a6-620f-4ff5-8b42-92a5ba39510d', ['orchestra-80']],  // Zaman Al Wasl – orkiestra (WhatsApp + Cultural Foundation 26.12)
  ['91becfc9-5d67-4d67-9b68-b5ef08fa6149', ['heritage-1']],  // Al Malid Night – tradycja emiracka, nie koncert z laserami (WhatsApp + Cultural Foundation 26.12)
  ['fbc174b2-4652-4b02-b64b-25f05a1f96c2', ['theatre-1']],  // Kaori and Por Sorte – taniec współczesny (WhatsApp + Cultural Foundation 26.12)
  ['6b70c579-fac4-4bcf-b86b-bd8c563df634', ['theatre-40']],  // The Tiger Who Came to Tea – spektakl dla dzieci (WhatsApp + Cultural Foundation 26.12)
  ['7003543e-a19a-4c3f-8892-f79f3ac71202', ['theatre-81']],  // Don Quixote – hiszpańskie stroje (WhatsApp + Cultural Foundation 26.12)
  ['b04ab64f-ebbb-4670-922e-150f8dd570d9', ['theatre-50']],  // Sleeping Beauty – balet (WhatsApp + Cultural Foundation 26.12)
  ['c5de062a-2aec-415a-8bb9-56fbaf69187e', ['nightlife-2']],  // NYE Claw BBQ – impreza (WhatsApp + Cultural Foundation 26.12)
  ['f522d99e-6167-4276-8183-73929ff367b7', ['concert-7']],  // INNA w Rixos Al Mairid – występ wokalistki (WhatsApp + Cultural Foundation 26.12)
  ['39f9830e-8f34-4972-8a38-314d287c3e70', ['market-2']],  // Al Rams Heritage Market – wieczorny targ (WhatsApp + Cultural Foundation 26.12)
  ['c17ef0c5-2b39-44a0-a869-52b5b3adccda', ['brunch-1']],  // 50 Shades of Blue (DRIFT Beach) – sobotni brunch nad morzem w dzień; karta w kategorii nightlife dostawała ikonkę (kontrola 26.12, 11:07)
  ['bb1cd4ab-f43d-462d-a276-884365e43259', ['market-80']],  // Weekend Beach Market at The Beach JBR – dzienny targ pod gołym niebem z ubraniami i dodatkami (kontrola 26.12)
  ['00294580-c627-4334-afd9-98c39401d7c2', ['taekwondo-1']],  // Fujairah Martial Arts Club Championships – zawody sportów walki w hali, taekwondo jest w programie (kontrola 26.12)
  ['33f1b3db-39c0-40cf-96f6-fe4b853fd526', ['hike_rocks-40']],  // Daftah Via Ferrata – grupa w skalistym wadi w górach Hadżar; ścianki halowe nie pasują (kontrola 26.12)
  ['45b78dcc-f710-4f84-846e-82a05b86abd8', ['sport-51']],  // Winter Football Pitch Hire (Danat Al Ain) – wieczorny mecz na małym boisku, a dostawał salę restauracji (kontrola 26.12)
  ['66faf5f7-bb3b-4fc3-94a1-399c7fed6f84', ['fitness-1']],  // Strength & Core Free Workout Session (Al Tawar Park) – trening grupowy na trawie zamiast meczu piłki 5-osobowej (tester A 26.12)
  ['316ec5cd-d7d3-4e9b-a51e-a80df965443a', ['horse_racing-60']],  // Jebel Ali Race Meeting – dzień wyścigów za dnia, tor i trybuna (jak wcześniejsza karta Jebel Ali Racing; kontrola 25.12)
  ['7736e711-164f-4ea3-ac6c-ebb1028c3504', ['park_workout-1']],  // Free Wellness Sessions at The Ripe Market – Academy Park – zajęcia grupowe na trawie w parku, a dostawał ring bokserski (kontrola 25.12)
  ['64efc20a-bd00-42c2-acd4-d9de39c7f472', ['happy_hour-8']],  // Cheese & Grape Night (Hotel Indigo) – deska serów i wino, a dostawał taras z koktajlami (tester B 25.12)
  ['37ea13b8-f44a-4fe8-88a5-2582216d1446', ['food-51']],  // The Burger Social (Open Sesame) – burger z dodatkiem, a dostawał piwo i skrzydełka (tester B 25.12)
  ['a4fe42c6-9c11-4cdc-9c99-25a4d4d77e3a', ['food-51']],  // Soul Food Deal (Atlon Bar & Bistro) – danie i napoje w bistro, a dostawał plażowy lounge z ogniskiem (tester B 25.12)
  ['8a70f06a-1f6c-4363-8db9-3853a2a87890', ['cinema_indoor-90']],  // Home Alone (Alserkal) – seans filmu, a dostawał rzeźbę w galerii (tester A 25.12)
  ['dccd688f-2b38-44bf-af7d-b6ed8dfbebaf', ['dj-41']],  // Darmon in the Booth (Bâoli) – DJ w lokalu, a dostawał scenę festiwalu z laserami (tester A 25.12)
  ['4c2e9e2a-9a7b-4f78-8444-1f25f83c71d3', ['dj-51']],  // Afro House Afternoon with MoBlack (Nammos, plaża, popołudnie) – a dostawał nocną scenę z laserami (tester A 25.12)
  ['55b4951a-fc57-46a9-aa1c-568ba825e4fd', ['e_catamaran-40']],  // Electric Catamaran Ride by Louvre Abu Dhabi
  ['380168c2-03c6-49cb-858f-1eda754652b4', ['lm_grand_mosque-31']],  // Grand Mosque Photo Tour with a Photographer
  ['a2b354af-99b9-4e10-a2ee-4524366cf8c8', ['horseriding-50']],  // Sunset Horse Ride with Emirati Dinner
  ['d1529d07-12c3-46c0-9bb3-87753244ea47', ['lm_p_etihad_towers-2']],  // Abu Dhabi Layover City Tour
  ['29f14aa0-b495-41ad-82ee-bad607833c1e', ['lm_grand_mosque-14']],  // Grand Mosque, Etihad Towers and Guggenheim Tour from Dubai
  ['6c66f483-d998-42ac-8671-e81916e96422', ['food_tour-40']],  // Private Old Dubai Food Tour with 12 Tastings
  ['a55b766e-dae7-46b5-b6bd-b871be993933', ['lm_burj_khalifa-33']],  // (25.12: -1 nie ma w paczce → ikonka; -33 obejrzane)  // Dubai Layover Tour with Burj Khalifa Ticket
  ['6fb61d3d-f398-4b16-aa17-c0ad36b3276a', ['flower_boat-40']],  // Private Flower Boat Cruise in Dubai Marina
  ['3af164f2-7143-4b3e-83ae-3a7abdef4c88', ['bbq_boat-40']],  // Self-Drive BBQ Boat in Dubai Creek Harbour
  ['07163c56-39ed-48e7-9d29-44899ec67b14', ['lm_p_hatta-2']],  // Private Hatta Mountain Tour from Dubai
  ['6383491e-7e1c-4b04-9082-79e5b772b965', ['wakesurf-40']],  // Wakesurfing or Wakeboarding in Dubai Marina
  ['4264a565-c948-45d5-8b2c-7fee7b201b18', ['lasertag-40']],  // Hyper Tag
  ['160e7330-3997-49b5-bd15-cb75852d30a2', ['lm_dubai_opera-30']],  // Dubai Opera Architecture Tour
  ['2d04a7f3-46e0-482e-a557-bc2239354e58', ['parasailing-40']],  // Parasailing near Burj Al Arab
  ['995c42df-991e-426a-82f2-be0ca4cd55fd', ['parasailing-40']],  // Parasailing at Al Marjan Island
  ['26355819-5974-4c1e-b6ce-9f134a2aa348', ['beach_kayak-41']],  // Kayaking off Al Marjan Island
  ['d47da63c-d3ad-4836-bd83-360006969b9d', ['jetski-1']],  // Jet Ski Ride in Al Jazirah Al Hamra
  ['b23e8c3b-6a4d-4e3e-a121-b8957fc5e2f5', ['desert-34']],  // Desert Dinner at Bedouin Oasis Camp
  ['48615c6e-22bf-402d-9b7d-81e67c0bbea5', ['microlight-40']],  // Microlight Flight over Ras Al Khaimah
  ['439676de-ab25-4a95-9343-2805f46f8ece', ['lm_p_wadi_shawka-1']],  // Guided Wadi Shawka Hike from Dubai
  ['769e00dc-33ac-49be-85f1-cbceda43e2f1', ['hike_rocks-40']],  // Rainbow Valley Guided Hike
  ['e949feef-38ed-4960-b142-9047cbca0df9', ['lm_p_fujairah_fort-1']],  // Private Fujairah and Khorfakkan Sightseeing Tour
  ['da965910-1b2b-4884-97cc-53b4badfc0b5', ['lm_p_central_souk_blue_souk-1']],  // Sharjah Half-Day City Tour
  ['9fced74e-1f0b-473e-b962-e7417c10cc4f', ['beach_horse-40']],  // Private Beach Horse Ride in Umm Al Quwain
  ['7af29cd0-e65c-4645-9604-e7b5bd6d8497', ['desert-3']],  // Sunset Camel Trek with BBQ Dinner and Stargazing
  ['e454e6b3-3011-4f8e-b732-beb2f0fbd86b', ['horseriding-50']],  // Horse Ride and Stable Visit at Al Marmoom Oasis
  ['b0aadcb3-f830-435c-95d6-db85b1c67d3f', ['jetcar-40']],  // Jet Car Ride near Burj Al Arab
  ['5852fe77-e48b-47b1-942f-25e8492b2593', ['selfdrive_boat-40']],  // Self-Drive Boat in Dubai Creek Harbour
  ['3cbfc10c-755d-4a1f-b89c-892e5ca9e75c', ['lm_grand_mosque-31']],  // (25.12: -1 nie ma w paczce → ikonka; -31 obejrzane)  // Grand Mosque Half-Day Tour from Dubai
  ['5a308116-1404-406f-a7eb-71951777b4f0', ['desert-51']],  // Morning Desert Safari from Abu Dhabi
  ['4c278313-e48f-499e-8c9c-644d0c8db490', ['desert-35']],  // Overnight Desert Camp from Abu Dhabi
  ['3a48ae15-8b86-4363-add4-a1222777ddff', ['camel-80']],  // Morning Desert Safari in Ras Al Khaimah
  ['f2487856-490e-4ef9-ae8a-7db01716489d', ['lm_p_al_qawasim_corniche-2']],  // Private Deep-Sea Fishing Trip in Ras Al Khaimah
  ['38f8a313-1bd4-4c9b-a3ae-db34cbac1243', ['lm_p_wadi_shawka-2']],  // Private Desert Drive and Wadi Shawka Pools from Dubai
  ['974e4dc0-a9d2-4890-9b45-258fd7743779', ['lm_p_ajman_museum-2']],  // Northern Emirates Private Day Tour from Dubai
  ['4b36ceca-9006-4d9b-b36e-95a0c5315b6f', ['lm_grand_mosque-15']],  // (25.12: lm_louvre-1 nie ma w paczce → ikonka; meczet -15 obejrzany)  // Grand Mosque and Louvre Abu Dhabi Tour
  ['92d9e250-6372-4e27-8d6d-6adf9303d977', ['lm_p_etihad_towers-21']],  // Abu Dhabi City Coach Tour with the Grand Mosque
  ['ddee5be2-2f19-4297-929a-189f666cf23f', ['lm_p_etihad_towers-1']],  // Abu Dhabi Island-Hopping Cruise
  ['9954c536-b30d-4412-8ada-3e54bc4beb95', ['jetski-1']],  // Jet Ski Ride at Radisson Blu Abu Dhabi
  ['ac972f41-49bf-45fb-87da-4130a4e79349', ['desert-81']],  // Abu Dhabi City Tour and Desert Safari in One Day
  ['ea03824c-33b1-47c7-a2ff-294f74a77625', ['lm_p_baps_mandir-1']],  // BAPS Hindu Mandir and Grand Mosque Tour from Dubai
  ['cb06a535-adcf-4fc5-b989-e1b4fc2e6e62', ['lm_p_abra_creek-3']],  // Old Dubai Walking Tour with Abra Ride
  ['76fd7a41-bf68-4593-a77a-27e6fe755110', ['lm_burj_al_arab-31']],  // Jet Ski Tour to Burj Al Arab
  ['1536ec0d-fb14-4832-b482-2afd9857b5e1', ['buggy-1']],  // Self-Drive Desert Buggy with Optional BBQ Dinner
  ['b19960ef-be2e-4c00-803f-04a26a93263e', ['quad_bike-2']],  // Quad Bike or Buggy Ride at Al Badayer
  ['e826c5b2-09bd-4ef6-befe-f73c2a496f58', ['lm_p_hatta_heritage_village-1']],  // Hatta Day Tour from Dubai with Kayaking
  ['2181ff0e-1e7e-4a58-856b-63b5c11cf3fd', ['lm_p_spice_souk-1']],  // Perfume-Making Workshop and Souk Walk
  ['b9443be5-d8ef-471a-98c7-8ce26871b5de', ['flyboard-1']],  // Flyboard Session at Dukes The Palm
  ['35d71acf-dbf9-4b55-a201-8ec7d3a2f883', ['lm_p_al_ain_zoo-2']],  // Al Ain Zoo Safari Truck Experience
  ['f49721b3-9d13-4497-a3ef-93d9cdfa644e', ['desert-80']],  // RAK safari (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['68b0d272-311d-47d0-b11b-2adfc76c5270', ['trail_mountain-1']],  // Wadi Hike Hajar (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['1b7241ef-7c29-41ae-a847-fdaf96fb6892', ['lm_p_al_bidya_mosque-1']],  // East Coast (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['c1e0e705-197b-4972-9fc1-afc12732763c', ['lm_p_al_ain_camel_market-1']],  // Al Ain (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['b0217c66-5a20-41c8-a8d6-b77e4eed5a6b', ['lm_grand_mosque-15']],  // Guided Walk (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['07f704c3-da4e-4715-b3e9-95a0d9887ce0', ['desert-1']],  // AD safari (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['be1b29f5-6257-4557-9541-d662d7213844', ['lm_grand_mosque-30']],  // Mosque+Palace+Etihad (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['7c124fa2-d923-4b95-9f22-b9654b7d1994', ['falcon-1']],  // Falcon (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['48c1bc95-95d7-4cce-9201-d839872a2e2f', ['carshow-80']],  // Cars (Viator/GetYourGuide partia 1, 24.12, obejrzane)
  ['61142719-cf54-4d70-a7eb-decbd6e8d14d', ['lm_corniche-13']],  // Corniche Abu Dhabi 60-Minute Sightseeing Boat Tour (wycieczki partnerskie 24.12, obejrzane)
  ['4a628b63-62cb-40cf-a129-e10e31af0086', ['lm_grand_mosque-14']],  // Epic Abu Dhabi Day Tour from Dubai with Lunch (wycieczki partnerskie 24.12, obejrzane)
  ['f41c94af-4c73-47ed-b435-ccf21aa6633d', ['dressage-1']],  // The ADREA Tour – Abu Dhabi Royal Equestrian Arts (wycieczki partnerskie 24.12, obejrzane)
  ['b58fe3cb-d6be-412b-aa48-4e1fc6fcc21c', ['karting-1']],  // Karting at Al Forsan (wycieczki partnerskie 24.12, obejrzane)
  ['59e9ff63-c94a-4ce3-a58e-eec0e1fb92cb', ['climbing-93']],  // Xtreme Adventure for Kids at Al Forsan (wycieczki partnerskie 24.12, obejrzane)
  ['4247aa27-4528-4b72-a8cf-a8692abec7f9', ['mangrove-2']],  // Guided Mangrove Kayak Tour at Reem Central Park (wycieczki partnerskie 24.12, obejrzane)
  ['813ae47b-e643-46a1-9abe-8e2e75f08e4b', ['lm_p_mleiha_national_park-2']],  // Mleiha Archaeological Centre (wycieczki partnerskie 24.12, obejrzane)
  ['24b9b1a4-7a86-4e64-a7e8-35cc4874b98e', ['stars_desert-1']],  // Mleiha Stargazing (wycieczki partnerskie 24.12, obejrzane)
  ['2f81b70d-55e7-4865-b111-ab10271e2b54', ['desert_tent-1']],  // Mleiha Overnight Desert Camping (wycieczki partnerskie 24.12, obejrzane)
  ['b181bb55-adf6-42f3-b990-e21bba35dcdc', ['lm_p_mleiha_national_park-3']],  // Mleiha Panorama Lounge (wycieczki partnerskie 24.12, obejrzane)
  ['1d79fab2-4fd4-4d8b-a9f3-de4be1196b25', ['sandboard-1']],  // Mleiha Sandboarding & 4x4 Drive (wycieczki partnerskie 24.12, obejrzane)
  ['ae22c12c-3073-4230-8c0e-926c3083d342', ['horseriding-1']],  // Horse & Pony Riding at Mleiha (wycieczki partnerskie 24.12, obejrzane)
  ['34232911-ffde-4739-83b1-78cfdf785637', ['softplay-92']],  // Flipped Pop-Up Sharjah (wycieczki partnerskie 24.12, obejrzane)
  ['84e491da-f83a-4da7-a2c5-87a532e821d2', ['arcade-90']],  // Adventure Island City Centre Deira (wycieczki partnerskie 24.12, obejrzane)
  ['5b8b975a-d709-4dbc-9de7-f2719c7d6ddf', ['neon_game-1']],  // Adventure Island JBR (wycieczki partnerskie 24.12, obejrzane)
  ['85cd6b23-3408-4210-9bfc-393fd8648503', ['kids_indoor-50']],  // Adventure Parx & Café (wycieczki partnerskie 24.12, obejrzane)
  ['10c525de-a4f1-4914-a4ff-31264109894b', ['smash_room-1']],  // The Smash Room City (wycieczki partnerskie 24.12, obejrzane)
  ['6fc9df31-b739-49fe-bbd2-020fb41fccd5', ['bowling-93']],  // HUSHH Games Pass (wycieczki partnerskie 24.12, obejrzane)
  ['9bdcf376-1952-443c-9d78-9804685d6e8c', ['waterpark-50']],  // Grand Hyatt Dubai Waterpark (wycieczki partnerskie 24.12, obejrzane)
  ['4172be98-ca0a-4791-8662-1802d8f4c754', ['lm_p_dubai_aquarium_underwater_zo-3']],  // Shark Walker at Dubai Aquarium (wycieczki partnerskie 24.12, obejrzane)
  ['31a2773d-c0f2-4130-9dad-0cbf3c4c47d3', ['shark-1']],  // Shark Dive at Dubai Aquarium (Certified Divers) (wycieczki partnerskie 24.12, obejrzane)
  ['039e26d1-0c4b-4833-b167-03dfda8ad3dc', ['sealion-1']],  // Sea Lion Encounter at Atlantis, The Palm (wycieczki partnerskie 24.12, obejrzane)
  ['a82a8533-84af-4e39-901b-9d987cbfe088', ['lm_palm-11']],  // Dolphin Bay at Atlantis, The Palm (wycieczki partnerskie 24.12, obejrzane)
  ['2710faf6-8990-4371-934a-04b47885c96a', ['dolphin-80']],  // Swimming with Dolphins at Dubai Dolphinarium (wycieczki partnerskie 24.12, obejrzane)
  ['f44d4e90-5e7b-41b1-b5e0-b462f68e682c', ['balloon-20']],  // Sunrise Hot Air Balloon Flight over the Dubai Desert (wycieczki partnerskie 24.12, obejrzane)
  ['25ac09b4-0f07-4b89-bc3c-cf149a291972', ['lm_palm-33']],  // Gyrocopter Flight over Dubai Marina (wycieczki partnerskie 24.12, obejrzane)
  ['bcbbef5a-6b49-4914-a4e5-ab8dc4d164e7', ['jetski-1']],  // Jumeirah Jet Ski – 30 Minutes (wycieczki partnerskie 24.12, obejrzane)
  ['893b1750-a084-47bd-bade-5516a94e9864', ['lm_burj_al_arab-31']],  // Banana Boat, Donut Ride & Wakeboarding in Jumeirah (wycieczki partnerskie 24.12, obejrzane)
  ['d3a88177-61c2-4c81-a317-497d7125cd43', ['yacht_night-1']],  // Lotus Royale Megayacht Dinner Cruise (wycieczki partnerskie 24.12, obejrzane)
  ['91c4ac06-4956-4845-89da-8417170f7a7d', ['dhow_night-1']],  // Ocean Empress Dhow Dinner Cruise (wycieczki partnerskie 24.12, obejrzane)
  ['b6cade2f-d43f-42c3-b737-fa2426f6c191', ['lm_marina-11']],  // Alexandra Sea Lounge Dinner Cruise (wycieczki partnerskie 24.12, obejrzane)
  ['7181321c-9f50-4504-9c80-3428567208da', ['lm_dubai_frame-30']],  // Dubai City Tour with Dubai Frame, Creek, Souks & Blue Mosque (wycieczki partnerskie 24.12, obejrzane)
  ['ed3b0fa0-d9ed-460e-b00c-d325dea43b2e', ['dome_tent-1']],  // Al Marmoom Domes Desert Glamping (wycieczki partnerskie 24.12, obejrzane)
  ['e3b84bd0-faf5-4c37-b5b4-6991bf5ea3ea', ['dinner-81']],  // Emirati Cooking Class & Bedouin Dinner (wycieczki partnerskie 24.12, obejrzane)
  ['a497ecfd-b9b8-4919-90c2-ee77f3effd6e', ['horseriding-50']],  // Desert Horse Riding with Buffet Dinner & Shows (wycieczki partnerskie 24.12, obejrzane)
  ['f5017226-0115-4c7d-b515-eb67c4c9d4ab', ['desert-83']],  // Dubai Desert Flying Dress Photo & Video Tour (wycieczki partnerskie 24.12, obejrzane)
  ['9972b275-5405-4985-987f-742091e8088f', ['lm_yas_marina_circuit-1']],  // Yas Marina Circuit Passenger Rides (wycieczki partnerskie 24.12, obejrzane)
  ['2975e280-170d-4282-949c-5664ef919d48', ['lm_grand_mosque-17']],  // Light & Peace Museum and Diya Experience (wycieczki partnerskie 24.12, obejrzane)
  ['ba24166f-8597-4de0-97b6-778937eedcb5', ['lm_palm-12']],  // Love Boats Dubai Sightseeing Tour (wycieczki partnerskie 24.12, obejrzane)
  ['2808b5b1-5b6d-4319-aba7-06d6848336ed', ['dinner-83']],  // Rose Royale Dinner Cruise at Yas Bay (wycieczki partnerskie 24.12, obejrzane)
  ['ba1b732a-ee24-48db-a33e-a29c6105004b', ['aquarium-1']],  // Bu Tinah Dhow at The National Aquarium (wycieczki partnerskie 24.12, obejrzane)
  ['0ea11b3f-058b-4923-ae44-906fea4c9330', ['camel-81']],  // Camel Trekking from Abu Dhabi (wycieczki partnerskie 24.12, obejrzane)
  ['19df5fd5-e874-441b-9e81-d258622574c7', ['quad_bike-2']],  // Quad Biking from Abu Dhabi (wycieczki partnerskie 24.12, obejrzane)
  ['37eeb66f-66c7-47e6-b9d3-2ebe31ad6f52', ['rally-3']],  // Dune Buggy from Abu Dhabi (wycieczki partnerskie 24.12, obejrzane)
  ['aebaa025-27ef-41d1-9e4d-def42feb5817', ['daytrips-61']],  // Abu Dhabi Desert Sunrise Safari (wycieczki partnerskie 24.12, obejrzane)
  ['ef50621d-afd5-4fd0-bc58-f66f7877567e', ['desert-51']],  // Private Liwa Full Day Safari (wycieczki partnerskie 24.12, obejrzane)
  ['fc7ac805-ad45-430b-bb6d-944969763811', ['lm_p_al_ain_oasis-1']],  // Al Ain Day Tour from Abu Dhabi (wycieczki partnerskie 24.12, obejrzane)
  ['3a721a90-c91a-4e6c-b967-495b71693728', ['lm_creek-30']],  // Dubai Day Tour from Abu Dhabi (wycieczki partnerskie 24.12, obejrzane)
  ['fb84c31c-3524-44e4-864d-a7585c7e5e8f', ['lm_p_hatta-2']],  // Private Hatta Safari with Honeybee Garden (wycieczki partnerskie 24.12, obejrzane)
  ['15b45ca7-bde8-4323-a216-e610ee85ddb8', ['lm_marina-6']],  // Dubai Marina Luxury Abra Cruise (wycieczki partnerskie 24.12, obejrzane)
  ['de4d31bf-3e5b-4982-8adc-02aa072b2098', ['lm_p_abra_creek-31']],  // Dubai Canal Sunset Abra Tour (wycieczki partnerskie 24.12, obejrzane)
  ['a5d49e03-6325-49e7-b59c-72e4a8951106', ['speedboat-1']],  // The Yellow Boats Dubai 99-Minute Tour (wycieczki partnerskie 24.12, obejrzane)
  ['12123265-c29e-4be2-83b2-9747aca04cb7', ['lm_downtown-13']],  // Dubai by Night City Tour (wycieczki partnerskie 24.12, obejrzane)
  ['63eb2a94-45ee-4074-92cc-6bd058498d5f', ['lm_al_fahidi-2']],  // Culture on Wheels – Old Dubai Trolley Tour (wycieczki partnerskie 24.12, obejrzane)
  ['95745d71-54af-4bee-98d7-bb2580ec57c2', ['supercar-1']],  // Supercar Drive with Photo & Video Shoot (wycieczki partnerskie 24.12, obejrzane)
  ['53e2d0fe-e04c-400e-ae2c-0394b127e867', ['kayak_sea-1']],  // Kayak & Paddle Board Rental on Palm Jumeirah (wycieczki partnerskie 24.12, obejrzane)
  ['4c2579ce-0a98-4ed3-a911-f8fe79ffd0b5', ['quad_bike-1']],  // Guided Quad Bike Tour in Ras Al Khaimah (wycieczki partnerskie 24.12, obejrzane)
  ['f7b20653-9acd-4c4d-939c-7520c7d6b5f7', ['buggy-1']],  // Ras Al Khaimah Buggy Safari with BBQ Dinner & Shows (wycieczki partnerskie 24.12, obejrzane)
  ['feab0e93-6472-460e-9841-cb3511919ca2', ['camel-2']],  // Camel Trekking in Ras Al Khaimah (wycieczki partnerskie 24.12, obejrzane)
  ['13cb51aa-2eba-49b1-8256-a10264adddee', ['desert-81']],  // Bedouin Oasis Desert Chalets for Two (wycieczki partnerskie 24.12, obejrzane)
  ['ac537318-dfd9-45a6-a39a-8750dcd052d5', ['lm_p_dhayah_fort-1']],  // Private Ras Al Khaimah & Fujairah Tour (wycieczki partnerskie 24.12, obejrzane)
  ['28d06d23-5f39-4ce9-a003-b1a7298d4889', ['scuba-1']],  // Beginner Scuba Diving in Fujairah from Dubai (wycieczki partnerskie 24.12, obejrzane)
  ['fe948880-f45c-42ae-bd82-14c7a1fe5a6f', ['rally-2']],  // Mleiha Self-Drive Dune Buggy from Dubai & Sharjah (wycieczki partnerskie 24.12, obejrzane)
  ['c814dda9-cca1-4ff2-8ffc-98949b458cc9', ['lm_burj_al_arab-4']],  // Dubai Jetcar Ride (wycieczki partnerskie 24.12, obejrzane)
  ['59c499bd-7f4f-4db9-9cd7-eeb9fa5ab562', ['efoil-1']],  // eFoil Surfing Lesson in Dubai (wycieczki partnerskie 24.12, obejrzane)
  ['1648dbd3-4104-433c-9387-db057e92678a', ['clear_kayak-1']],  // Clear Kayak Ride in Jumeirah (wycieczki partnerskie 24.12, obejrzane)
  ['50562b3b-48ba-4977-8f4f-320935b2ea03', ['tow_boat-1']],  // Private Speedboat Tubing in Jumeirah (wycieczki partnerskie 24.12, obejrzane)
  ['614dcf16-b0dd-4f47-905c-323917e2a086', ['lm_al_fahidi-5']],  // Secrets of Old Dubai – Outdoor Puzzle Game (wycieczki partnerskie 24.12, obejrzane)
  ['43fe1ffb-fb35-4e77-a2d3-d12c40cda8c0', ['lm_corniche-12']],  // Abu Dhabi Hidden Gems – Treasure Hunt App Tour (wycieczki partnerskie 24.12, obejrzane)
  ['fe11226b-49c3-4fa9-b352-f8d682076e22', ['mangrove-3']],  // Rhino Rides Self-Drive Speedboat in Abu Dhabi (wycieczki partnerskie 24.12, obejrzane)
  ['993e086f-4690-429e-8479-4556b1027ee1', ['gym_circuit-1']],  // One Pulse – wyzwanie fitness na 12 stacjach w hali (The Dome); było zdjęcie walki bokserskiej
  ['a8140668-4112-4207-957e-ad59c329faa8', ['chess_hall-1']],  // Al Ain Winter International Chess Festival – sala turniejowa z zegarami; chess-1/2 mają wieżowce w tle
  ['a9d79f4b-155a-47f9-8bd4-ad0eb8623a98', ['mussels-1']],  // Mussel Thursday (Open Sesame) – garnek małży z frytkami; było zdjęcie z widokiem morza
  ['7c46bdd1-c31e-4e31-8a2c-1871041f03c1', ['dj-51']],  // Irenee in the Booth (Bâoli, 14:00) – DJ na plaży przed zachodem zamiast nocnego klubu (kontrola 24.12)
  ['94bb9760-f0b9-4f29-82b7-7a104197bcb7', ['dj-51']],  // Arkadyan in the Booth (Bâoli, 14:00) – jw. (kontrola 24.12)
  ['c28a84cc-d328-481f-8612-c27282899900', ['dj-51']],  // Samm & Ajna in the Booth (Bâoli, 14:00) – jw. (kontrola 24.12)
  ['8c737d71-fdfc-4206-98e1-af90dce853dc', ['sports_bar-60']],  // St. Stephen's Day Sporting Line-up – pub z meczem na ekranach za dnia (kontrola 24.12)
  ['c03423e1-b517-40bf-b167-fa65d3a6d9b1', ['dragonboat-1']],  // Dragon Boat Challenge 2027 – smocze łodzie zamiast stadionu (kontrola 24.12)
  ['f4f25b31-3282-412f-952c-c9b707afc898', ['xmas-8']],  // Christmas Day Brunch at Majdolin (Szardża) – świąteczny bufet bez alkoholu (kontrola 24.12)
  ['12feaa93-12f4-4ddf-9dae-eb55c9555307', ['balloon-1']],  // Hot Air Balloon Winter Group Offer – balony nad pustynią zamiast basenu (kontrola 24.12)
  ['7f78bf28-9f09-42d6-9888-2a3d18a23287', ['desert-81']],  // Ladies' Day at The Rage Oasis – zimowy obóz na pustyni w Liwie o zmierzchu (kontrola 24.12)
  ['6b809406-c274-4e92-b5d3-9272ab1eb94b', ['nye-50']],  // Redroof New Year's Party – Welcome 2027 – pełny przegląd 23.12
  ['9c6bcb3e-2aeb-4cb1-a278-764d30b2552d', ['nye-50']],  // New Year's Eve: Midnight Sparkle – pełny przegląd 23.12
  ['bbded16b-a5ac-40cc-a5a5-35810d611240', ['nye-50']],  // New Year's Eve Hollywood Glamour Party at carine – pełny przegląd 23.12
  ['6dad460f-926a-4df8-99fb-b24499e65dd1', ['nye-50']],  // Pawsa – New Year's Eve at Pacha ICONS – pełny przegląd 23.12
  ['41b2b41b-d3d5-4541-b11d-b944a0750e04', ['kids-51']],  // Once Upon a Winter Camp – pełny przegląd 23.12
  ['4b7b1083-c107-40ee-bf61-a05d87842112', ['tennis_dd-80']],  // Mubadala Abu Dhabi Open 2027 – pełny przegląd 23.12
  ['6c02735f-bcf9-45a8-81ab-538e30b6b0c3', ['market-51']],  // Winter District – pełny przegląd 23.12
  ['87ec4430-aea7-4da7-9f70-9b1bf5d23c44', ['running-2']],  // Mushrif Park Run 2: 16km/10km/5km/3km – pełny przegląd 23.12
  ['22a08180-ba05-4d28-ad1f-afdbb0ea70e3', ['lm_jazeera_hamra-2']],  // RAK Art Festival 2027 – pełny przegląd 23.12
  ['551d09b7-ba1e-4155-ad44-10d8f07e4816', ['ruins-1']],  // Bida Bint Saud – lm_p_bida_bint_saud-1 wyłączone, zapas dawał dhow na morzu (tester B 29.12)
  ['6f902435-3e5d-4862-96ab-68cf5e5b2028', ['lm_p_fujairah_museum-2']],  // Fujairah Museum – pełny przegląd 23.12
  ['9f6ca0c0-8c15-4ee8-9d43-9a60dd384793', ['lm_p_qasr_al_hosn_fort_museum-1']],  // Qasr Al Hosn fort museum – pełny przegląd 23.12
  ['02296d61-46d8-4ca4-b7d5-530f2d52123a', ['happy_hour-52']],  // Classic Tuesday – pełny przegląd 23.12
  ['b9a428e6-7609-4013-a0ad-9274507404cf', ['happy_hour-80']],  // Cinq à Sept – pełny przegląd 23.12
  ['20252afa-ce5c-4bed-842f-2cf055627802', ['day_pass-60']],  // Friday Ladies Day – pełny przegląd 23.12
  ['266856f8-f5c0-4231-9382-5f0ee27a117c', ['brunch-2']],  // Sunday Brunch – pełny przegląd 23.12
  ['2722f929-e94c-4023-b2d4-9d8d58b63086', ['sports_bar-60']],  // The Smashsmith Burger – pełny przegląd 23.12
  ['34afcfb7-aa38-4410-8ff9-fcc85146a9cd', ['night_out-51']],  // Saturday After Party Packages – pełny przegląd 23.12
  ['353cccee-b691-4633-9fc0-b680af15904f', ['dinner-10']],  // Ceviche Thursdays – pełny przegląd 23.12
  ['682470c3-83e2-4ea0-8057-1e3699edac20', ['brunch-53']],  // Gyoza & G&T Tuesdays – pełny przegląd 23.12
  ['71379c75-6733-4b18-887b-2d33435b9c8b', ['night_out-6']],  // Greek Tuesdays – pełny przegląd 23.12
  ['77f7c07c-3ee8-4c38-a89a-47cad9a3ee80', ['brunch-64']],  // Hinky Dinks Brunch – pełny przegląd 23.12
  ['7f779286-80bc-4f67-b66d-7d3caf365c42', ['day_pass-60']],  // Pool Day Pass – pełny przegląd 23.12
  ['8a53c6de-bc2a-4acb-ba74-02ee0496a41a', ['dinner-83']],  // Filipino Night – pełny przegląd 23.12
  ['9acac3e0-eec9-4431-a16d-a3602e58dbdf', ['padel-3']],  // Padel & Pilates Sunday Morning – pełny przegląd 23.12
  ['eeae370c-8560-4f37-8b4b-859e88e6a810', ['staycation-6']],  // 36 Hours Staycation Escape with AED 120 F&B Cashback – pełny przegląd 23.12
  ['1eecc209-8703-40f3-881a-f3ddbf5bc924', ['brunch-8']],  // Mama's Boxing Day Brunch – pełny przegląd 23.12
  ['5bf0e530-c9dc-4fc6-9b55-e328e7b115b6', ['brunch-51']],  // Sundown Society Brunch – pełny przegląd 23.12
  ['cbb95765-48b7-4d84-9d56-687256a2d2c4', ['brunch-51']],  // Friday Night Brunch – pełny przegląd 23.12
  ['d4701192-1c92-49d6-b028-d272e5a84d3c', ['dinner-7']],  // Spice Up Your Lunch – kuchnia indyjska, 23.12
  ['2f2d98b2-bd0b-43a3-ba51-6f811274d14f', ['day_pass-1']],  // Pool & Beach Day Pass Anantara Mina – 23.12, obejrzane
  ['7562aa4a-ac33-4f38-b67c-619570a91e7f', ['day_pass-2']],  // Island Day Pass InterContinental RAK (infinity) – 23.12, obejrzane
  ['72a3df45-be4a-4b33-aec3-20bfa3c7809e', ['happy_hour-61']],  // Golden Hour at Beach House – 23.12, obejrzane
  ['341ededa-4f16-411b-9432-5b529b1f6757', ['lunch-50']],  // Three-Course Lunch at Sea Breeze – 23.12, obejrzane
  ['31f3b28f-9465-42b9-ba53-caa8e94ff750', ['afternoon_tea-51']],  // Mangrove Afternoon Tea – 23.12, obejrzane
  ['0dbf51a9-7773-4c64-927f-0167583f67fd', ['dinner-5']],  // Flavours to Share – 23.12, obejrzane
  ['2b294ae9-b6a1-432a-90ae-1f99b7ff3fec', ['italian-2']],  // From Italy to the World – 23.12, obejrzane
  ['31e5ae88-6b5f-4be4-8af1-8617cc528a93', ['yoga-1']],  // Full Moon Reset – joga o zmierzchu – 23.12, obejrzane
  ['06216f4b-ca85-4ae9-a680-b2f0f80aba41', ['workshop-50']],  // COBA warsztat w glinie – 23.12
  ['d35a80ae-32d7-45e9-b418-9b64c0ba0140', ['nye-50']],  // Rib & Herb Sylwester – 23.12, obejrzane
  ['6fb68f75-820a-4adb-8ffa-621f43c74757', ['theatre-1']],  // Wonder Workshop (pokaz magii) – 23.12, obejrzane
  ['06736ae9-6300-4c58-b5f7-a5e328b03535', ['xmas-106']],  // Lil' Chef: Build Your Own Gingerbread House – pierniki i kakao; po przetasowaniu puli dostawało choinkę nocą na placu (przegląd środowy 23.12)
  ['a3dbd7fd-6b76-46fc-8483-1dfc59a657bb', ['xmas-74']],  // Christmas Holiday Celebrations at Emirates Park Zoo – Mikołaj w saniach w ogrodzie, rodziny; dostawało toast szampanem na dachu (przegląd środowy 23.12)
  ['f06778f3-5905-4daf-95bb-68158636a2dc', ['xmas-101']],  // Christmas Event, Fujairah Mall – choinka w atrium centrum handlowego (przegląd środowy 23.12)
  ['ba4e6946-49b1-4931-b545-f2245ce20e73', ['xmas-98']],  // Qabila Christmas Edition, Be Beach – bombki; dostawało pierniki z kakao (przegląd środowy 23.12)
  ['01a1359f-d35d-47a7-8bbd-3e1d0fd17be5', ['showjumping-70']],  // Sharjah Nation Cup CSIOY – młodzi jeźdźcy przy parkurze (GPT 21.12, obejrzane)
  ['26682a7f-b9ac-46f5-8ec1-a34533c1eef1', ['basketball-70']],  // Dubai Basketball Festive Bundle – piłka w czapce Mikołaja, boisko (GPT 21.12, obejrzane)
  ['4aa22a9d-019e-4dbf-ba28-650af8170a1a', ['calligraphy-70']],  // An Introduction to Arabic Calligraphy (House of Wisdom) – lekcja kaligrafii (GPT 21.12, obejrzane)
  ['a117ad59-0ac9-4e3c-b150-07c3f7fe4897', ['nye-2']],  // NYE Dinner with Fireworks Views at Movie Club – kolacja sylwestrowa z fajerwerkami za oknem; było kino (przegląd środowy 23.12)
  ['52b0d5b4-4c91-46c8-813a-622e593750cc', ['cinema-50']],  // Family Festive Movie Night (The Hills Club) – seans pod gwiazdami na trawie; było kino w sali (przegląd środowy 23.12)
  ['41b6f77b-bc79-4789-a8d5-6b7e7ea4e597', ['concert-50']],  // Samaa Festival (poezja, qawwali, Creek Park) – scena plenerowa nocą; było EDM z laserami (przegląd środowy 23.12)
  ['e196807d-77f5-452f-a978-92e45532f550', ['classes-2']],  // Nikon Photography Classes (Teenovation) – zajęcia przy stole z prowadzącą; była impreza na dachu (przegląd środowy 23.12)
  ['053312af-50a4-4420-9a9c-5fdebfe398b5', ['dj-51']],  // URBN Christmas Eve (DJ-e, Be Beach) – DJ na plaży o zachodzie; była choinka na plaży za dnia (przegląd środowy 23.12)
  ['e64c3aab-6dd7-4193-ab44-7e41043a34c8', ['shelter-80']],  // Christmas Dog Walk (Stray Dogs Center UAQ) – psy ze schroniska; była choinka nocą (przegląd środowy 23.12)
  ['6391351e-74d6-498c-8073-98aed8f900e8', ['xmas-104']],  // Christmas Beach Day at Sole Mio – choinka na plaży; były pierniczki (przegląd środowy 23.12)
  ['8f9a939f-e586-4eef-a669-3821132afa6e', ['horseshow-1']],  // Party at the Polo (Al Habtoor Polo) – koń na terenie pokazów z namiotami; był stadion piłkarski (przegląd środowy 23.12)
  ['6a17b5e5-b7cb-4438-b8de-7ab695cfbfb4', ['horseshow-1']],  // Emaar Polo Cup (photoOff) – koń na terenie pokazów z namiotami zamiast stadionu piłkarskiego (przegląd środowy 23.12)
  ['3bfbd8e3-5d79-43d2-8ee2-35e83d678303', ['showjumping-71']],  // Sharjah Nation Cup CSIO4* (photoOff) – skoki przez przeszkody (GPT 21.12, obejrzane) (przegląd środowy 23.12)
  ['d0233388-6bc4-464e-9d14-6157697a1e94', ['rugby-1']],  // Dubai 7s (photoOff) – mecz rugby (przegląd środowy 23.12)
  ['56288406-4227-405d-8f3f-37edfbba2333', ['kids_art-80']],  // Tashkeel Winter Camp 4–6: Abstract Clay (photoOff) – dzieci na zajęciach plastycznych (przegląd środowy 23.12)
  ['165d0514-27a9-4c2f-a760-0a82385433e9', ['kids-51']],  // Tashkeel Winter Camp 4–6: Playful Typography (photoOff) – dziecięce rękodzieło przy stole (przegląd środowy 23.12)
  ['ce79fd6b-7668-4bcf-ab83-3b43585776b0', ['active-1']],  // Junior Climbers Program, Yas SkyDive Arena (photoOff) – kryta ścianka wspinaczkowa (przegląd środowy 23.12)
  ['19c82e7b-972f-49df-be49-e848ab3fbd08', ['dj-41']],  // NYE at Rock Bottom Café (photoOff) – impreza w klubie z DJ-em (przegląd środowy 23.12)
  ['38590d1d-9a57-436c-9f33-81b847e4d0c7', ['xmas-6']],  // Enchanted Gardens at House of Wisdom (photoOff) – choinka na dziedzińcu z łukami o zmierzchu (przegląd środowy 23.12)
  ['d61c9c4f-6036-4b99-84ff-8fcaad46c151', ['xmas-6']],  // Enchanted Gardens (House of Wisdom) – jak wyżej; był latawiec w parku (przegląd środowy 23.12)
  ['52c9c6b7-1eea-4e92-9d2d-cda09b98fa21', ['wheat_festival-70']],  // The Wheat Festival, Mleiha (photoOff) – pole pszenicy, chleb, rodziny za dnia, góry (GPT 21.12, obejrzane) (przegląd środowy 23.12)
  ['b1c28649-49e2-432a-a30d-2d18533726f5', ['xmas-121']],  // Fiestas Navidenas at La Nina (photoOff) – świąteczny stół z winem, bez kuchni lewantyńskiej (przegląd środowy 23.12)
  ['aa7623ee-42f8-4e33-9d57-f803f9805b44', ['brunch-8']],  // Martin Go Live at McGettigans JLT 15:00 (photoOff) – zespół na żywo za dnia przy stołach (przegląd środowy 23.12)
  ['368c372a-4b60-422d-841b-744405f43284', ['books-1']],  // Al Qasimia University Ramadan Majlis (photoOff) – arabska kawa i daktyle przy książce (przegląd środowy 23.12)
  ['1782be09-6d47-4126-a433-1437c3d1941e', ['lm_yas_marina_circuit-11']],  // Emirates Drift Championship (Yas Marina Circuit) – prawdziwy tor Yas Marina z samochodami na starcie; rally-1 (buggy na wydmach) odrzucone przez kontrolę zdjęć (kontrola 23.12)
  ['1a5b63b7-f4f9-49d1-ab1a-320af752f354', ['sports_bar-60']],  // Cooper's Boxing Day Brunch (pub Cooper's, Park Rotana, Abu Zabi, 12:00–16:00) – znajomi przy stole w pubie za dnia; brunch-62 (scena nocna) odrzucone przez kontrolę zdjęć (kontrola 23.12)
  ['0a09cde8-e451-4867-847e-44820ca8f07e', ['bowling-1']],  // Yallah Bowling Sunday 9pm at Dubai Bowling Centre – kule przy torze, bez napisów (kontrola 23.12)
  ['7689b24a-c8f1-44cc-9add-40c029ac8881', ['sailing-2']],  // UAE Modern Sailing Championship - Heat 1 (DOSC) – nowoczesne żaglówki regatowe na tle Dubaju, jak Heat 2 (kontrola 23.12)
  ['717cf559-e114-4e9a-a867-8fdc9fc2e0b6', ['lm_p_mushrif_park-1']],  // The Morning Hike – Wake the Right way – poranny marsz w Mushrif Park; prawdziwe zdjęcie tego parku (kontrola 23.12)
  ['72bb4479-aa22-4b87-8195-44f9bc5d70ce', ['parks-61']],  // Walk & Talk: Weekly Stroll & Social – wieczorny spacer towarzyski w Dubaju; promenada ze spacerującymi, jak przy karcie 80cbe86e (kontrola 23.12)
  ['8001ecc3-8eb9-4192-a069-0f2b6b143ba9', ['day_pass-60']],  // Christmas By The Pool, MiMi’s – 23.12, obejrzane
  ['d7858bfc-24ce-4cb8-87cc-9e263205665f', ['day_pass-40']],  // Poolside New Year Brunch, Aloft Al Ain – 23.12, obejrzane
  ['258e8d91-7aee-464a-93ff-d755987db7fd', ['lm_al_fahidi-4']],  // Traditional Dubai Tour – prawdziwe Al Fahidi – 23.12, obejrzane
  ['f7d12d10-1d2a-4f7d-9764-6daea3904e8e', ['dj-41']],  // Bioxial at Bâoli (DJ set) – gitarzysta akustyczny (tester B 23.12)
  ['76dfdbff-75c8-4abc-ae82-045cdc4ec8ed', ['night_out-8']],  // Ladies-Only Winter Bonfire Night (plaża, UAQ) – kobieta przy barze z barmanem; ognisko na plaży (tester B 23.12)
  ['070c11fe-7bad-463f-beb0-663e0e56cb5b', ['comedy-3']],  // Bad Weather: True Crime Edition – komediowy kryminał z improwizacją, nie scena plenerowa (tester A 23.12)
  ['8d77f850-71f5-4a34-a038-f385b6c34bf1', ['theatre-40']],  // Lungs (sztuka, The Junction) – rzeźba w galerii (tester A 23.12)
  ['f3ee836f-ff11-48c2-b875-00118f0a8f9e', ['cinema_indoor-1']],  // Narnia: The Magician's Nephew (Reel Cinemas) – mężczyźni w galerii (tester A 23.12)
  ['df15d417-1187-491e-bc59-ecedde942b04', ['xmas-101']],  // Winter Village Show (Bawadi Mall, atrium) – latawiec w parku (tester A 23.12)
  ['e2b977b4-dfce-4a7c-b222-c2ce0e08eecb', ['workshop-81']],  // Spring Arts Camp (Jameel Arts Centre) – latawiec w parku (tester A 23.12)
  ['3d6d4acd-e0c5-4d4d-a8db-88d6784f0d86', ['jazz-1']],  // Francesco Cafiso Duo (saksofon jazzowy) – koncert w hali (tester A 23.12)
  ['b3d9114d-4aa6-4d6c-bdab-47adc5f6d98d', ['lm_p_baps_mandir-1']],  // BAPS Hindu Mandir Abu Dhabi – Platinumlist 22.12 (obejrzane, prawdziwe zdjęcie tej świątyni, GPS)
  ['693c1b98-f242-4c0b-bd53-8f0cac28161f', ['smash_room-1']],  // The Smash Room Al Quoz – Platinumlist 22.12 (obejrzane)
  ['df36b7e5-578b-41ee-a942-2265fb06552e', ['cricket_indoor-1']],  // WIKIT – Platinumlist 22.12 (obejrzane)
  ['59a88b8b-f980-4446-9c4c-d1f3875f0fc8', ['neon_game-1']],  // Activate Dubai – Platinumlist 22.12 (obejrzane)
  ['5a1c914c-b042-4cd5-857c-62ee84b85f25', ['butterfly_leaf-1']],  // Abu Dhabi Butterfly Gardens – Platinumlist 22.12 (obejrzane)
  ['f3c39eb6-22ba-4536-b4ba-f4dc3209c083', ['golf_indoor-1']],  // Five Iron Golf Mina Seyahi – Platinumlist 22.12 (obejrzane)
  ['0db4b788-9ac3-4978-9c68-2bcb283e455c', ['golf_indoor-1']],  // Five Iron Golf Business Bay – Platinumlist 22.12 (obejrzane)
  ['e265a27b-5d49-4987-ae7f-1657f4bbe052', ['softplay_room-1']],  // Koala Kids Dubai Mall – Platinumlist 22.12 (obejrzane)
  ['c958354f-06df-4189-a961-df61fd1ac955', ['softplay-90']],  // KidsZone Souk Al Bahar – Platinumlist 22.12 (obejrzane)
  ['955800f2-1360-4c2d-bc75-ab3baf3b7ef3', ['dinosaurs-90']],  // Dinosaurs: The Immersive Odyssey – Platinumlist 22.12
  ['b29ce964-6bab-435e-8fb4-6f20fb669bd4', ['kids_indoor-50']],  // 360 Play Adventure Land – Platinumlist 22.12
  ['2562196b-f648-40cb-84dd-930545097065', ['trampoline-1']],  // 360 Play Jump Trampo – Platinumlist 22.12
  ['d6bc3ac9-c50a-4221-bc32-66c6ce6e23ed', ['kids_slides-1']],  // Air Maniax Al Quoz – Platinumlist 22.12
  ['05582c6d-64ce-445d-b619-e2d343a14172', ['kids_slides-1']],  // Air Maniax Marina Mall – Platinumlist 22.12
  ['9f6e5c32-93a4-4145-947e-d2e484ea1d77', ['family-1']],  // Al Barari Playground – Platinumlist 22.12
  ['5c76c57f-53b4-465f-b385-f60be4804edf', ['naturekids-1']],  // XPark Jr – Platinumlist 22.12
  ['7f5c2c36-e09c-4957-86fa-d10c741a36e2', ['skatepark-80']],  // XPark – Platinumlist 22.12
  ['98e6a3f6-7ab1-46a6-8d11-69a3e4bb42d2', ['arcade-91']],  // TR88HOUSE – Platinumlist 22.12
  ['e03da23b-1528-4436-9789-367fc218f16a', ['kids-4']],  // Leo & Loona Dalma Mall – Platinumlist 22.12
  ['f6f82581-1066-45d8-9bac-e8bec673978a', ['active-1']],  // Loco Bear – Platinumlist 22.12
  ['afe7a3c8-9c7e-4e8c-984b-9ef494d301ff', ['arcade-92']],  // Glitch Arabia – Platinumlist 22.12
  ['3af48bb0-4a3a-4263-9377-a26a8e09c274', ['gaming-1']],  // Lucky 8 Arcade & Billiards – Platinumlist 22.12
  ['291b7b8a-1ca0-45fd-a460-5c4d49b164ad', ['softplay-90']],  // Koala Kids Al Quoz – Platinumlist 22.12
  ['8905b9e2-8ddd-4ccc-b8e3-a215057c2863', ['arcade-90']],  // PlayDXB – Platinumlist 22.12
  ['31de1d6c-5a10-4c5e-b5d5-79489048a951', ['escape-90']],  // Prison Island Dubai – Platinumlist 22.12
  ['940c6b4e-a7e1-4909-8475-b5c22a590227', ['kids_indoor-51']],  // Trampo Extreme Dubai Mall – Platinumlist 22.12
  ['8f1aca95-3a0e-4e82-b4f5-d5e08e3f1f09', ['trampoline-1']],  // Trampo Extreme Nakheel Mall – Platinumlist 22.12
  ['9af05000-a557-40bf-ad37-99ff98aff732', ['softplay_room-1']],  // Titter Totter – Platinumlist 22.12
  ['c5eef5fa-950a-44d1-8fb6-d2b5f417ecd3', ['kids_indoor-50']],  // Gogo Village – Platinumlist 22.12
  ['ecb33190-69b9-452f-a9b3-57fb014741e4', ['active-1']],  // Black Bunny Dubai – Platinumlist 22.12
  ['d94734f6-f0a7-48bb-b25d-0e16d43f02ac', ['lm_al_fahidi-2']],  // Bayt Al Khanyar Museum – Platinumlist 22.12
  ['3e44b4fe-63db-4adc-bbeb-3152ef34c4f9', ['climbing-92']],  // Adventure Park by Emaar – Platinumlist 22.12
  ['faf98c8d-6d06-4f5c-924b-f733da8da7aa', ['softplay-90']],  // Ready Set Go – Platinumlist 22.12
  ['a6d16ce9-2ae0-4742-bf74-42b9ca9a6aff', ['paintball-90']],  // Ground Zero Laser Tag Sharjah – Platinumlist 22.12
  ['340dd853-34b2-43ca-a785-6961853b3207', ['diving-80']],  // Reef Oasis Dive Club Fujairah – Platinumlist 22.12
  ['75e69886-db53-4c80-94ca-8dbe29bbc1f9', ['jetski-1']],  // Nemo WaterSports – Platinumlist 22.12
  ['1e1e3638-abf6-45fd-bfbb-220c6ed23026', ['seafood_buffet-70']],  // Ocean Feast, Giardino – bufet owoców morza (GPT 22.12)
  ['33f6adf0-6e27-489d-8aa1-91fa59c2aa0c', ['chinese_dinner-70']],  // A Taste of Winter, Maiden Shanghai – chińska kolacja (GPT 22.12)
  ['005ee031-55c0-478f-bc68-7970b5b636e5', ['food-5']],  // menu degustacyjne w sali (22.12, oferty Platinumlist)
  ['b39d78d6-9889-4683-80d9-81a225a917d9', ['dinner-4']],  // steki w restauracji (22.12, oferty Platinumlist)
  ['e5c35799-f317-49e9-a4f2-8e874a7cc017', ['food-5']],  // menu degustacyjne (22.12, oferty Platinumlist)
  ['630a77d4-400e-41ef-82b7-c054800cb3cc', ['lunch-2']],  // dzienny brunch bez alkoholu (22.12, oferty Platinumlist)
  ['292f0caa-5851-4ce7-84e2-258a37170ddd', ['lm_creek-30']],  // rejs po Dubai Creek (22.12, oferty Platinumlist)
  ['afef8904-9a5e-4230-8fba-d0cdcfcd6082', ['bowling-90']],  // kręgle i jedzenie w SOCO (22.12, oferty Platinumlist)
  ['5547b822-1af6-4c91-84eb-23939dfe9e89', ['desert_nye-1']],  // Sylwester w obozie na pustyni (22.12, było nye-40 = Hongkong)
  ['599b708b-da52-42d2-bfb9-76bb005a54ed', ['nye-3']],  // rejs dhow z Dubai Marina, fajerwerki nad wodą (22.12, było nye-40 = Hongkong)
  ['9edc8a49-de3e-4851-8157-8c407c1f1474', ['nye-1']],  // rejs jachtem w Marinie, fajerwerki nad wodą (22.12, było nye-40 = Hongkong)
  ['cd1947d9-9feb-4d0b-b36a-d525df322ae5', ['nye-2']],  // kolacja na jachcie z widokiem na fajerwerki (22.12, było nye-40 = Hongkong)
  ['f1c0df95-76fa-4f1f-b261-a4134b4e4587', ['nye-50']],  // gala w hotelowej restauracji (22.12, było nye-40 = Hongkong)
  ['66efaf5c-6602-4510-bb8c-f47b52e96ea5', ['nye-2']],  // kolacja galowa (22.12, było nye-40 = Hongkong)
  ['ebc311e1-e523-4911-8dac-1a5474024016', ['day_pass-50']],  // The Palm Escape, The Tap House – dzień na plaży, a dostawało basen (22.12)
  ['5a1c170a-ba67-4e4b-ba94-f3b690a1bf6d', ['beaches-1']],  // Day pass: 25 Minutes to Tulum – sama plaża, bez basenu (Bartosz 22.12)
  ['6de03fcb-2932-4a60-8b26-302b832aaf54', ['day_pass-3']],  // Dog-Friendly Sunday, 25 Minutes to Tulum – plaża z leżakami, bez basenu (22.12)
  ['6af47a26-4956-4f2e-8419-762633c38632', ['watersports-1']],  // Unlimited Non-Motorised Watersports, Bab Al Nojoum – kajaki/SUP, a dostawało basen (22.12)
  ['c6d8e265-859e-4b7e-bdfb-c4c4744fa772', ['sport-4']],  // Jake Paul vs Doumbé – Public Weigh-Ins (CoveBeach): ring bokserski jak przy gali; dostawał stadion piłkarski (kontrola 22.12 11:07)
  ['d3266102-fdd5-436b-aded-39a210ffa715', ['ice_bath-1']],  // Ice Bath Sessions at Embody Fitness (ICD Brookfield Place) – wanna z lodem (Unsplash); bot zdjęć odrzucił trening nad morzem, karta była bez zdjęcia (kontrola 22.12)
  ['0d51489c-d878-4df6-aefd-a28eb5daea24', ['sports_bar-60']],  // Boxing Day Brunch – The Yard Sports Bar (Topgolf Dubai): brunch w barze sportowym; karta była bez zdjęcia (kontrola 22.12)
  ['36a60335-df30-4539-9ee4-b99f127e655c', ['market-2']],  // Shams Creative Fest (Sharjah Media City) – targ małych firm z warsztatami; dostawał scenę EDM z fajerwerkami (tester A 22.12)
  ['1679043c-4f47-4a3e-b1a5-81b0a098039e', ['lm_p_la_perle-31']],  // La Perle New Year's Day 2027 Show – pokaz La Perle; dostawał koncert w hali z laserami (tester A 22.12)
  ['aa29ab9f-0f51-4ae7-8e70-aa1ffe7e38c4', ['cinema_indoor-2']],  // Dinner in America (pokaz filmu w Cinema Akil) – dostawał galerię z obrazami (tester A 22.12)
  ['77879474-4615-4d65-ad02-745ebdad537f', ['bowling-92']],  // Yallah Bowling Sunday 9pm (Dubai Bowling Centre) – kręgle, to samo zdjęcie co karta miejsca; było bez zdjęcia
  ['d46890dd-a221-4295-9623-b7e3226230b6', ['improv-70']],  // Adult Musical Theatre Workshop (Courtyard Playhouse) – grupa na warsztatach aktorskich; było bez zdjęcia (improv-1 jest wyłączone)
  ['72a73f22-d301-4a9b-8da4-ba5b2dcec18d', ['trampoline-1']],  // Winter Break Kids Activities (Flipped Popup, Sahara Centre) – park trampolin dla dzieci; było bez zdjęcia
  ['fff5a3c0-6a94-494f-a456-cd3ee2a9ebcc', ['dinner-3']],  // Unlimited Mussels & Fries (Three Cuts, Nakheel Mall, Palma) – owoce morza; było bez zdjęcia
  ['4a9ed2e4-fc29-414b-85ed-c31503d57b37', ['flyboard-1']],  // UAE Flyboard Championship – Round 1 – zawody flyboardu, nie było zdjęcia tego sportu (Unsplash)
  ['8db9fc54-683e-4867-9d82-7b72c7f7e90a', ['trail_mountain-1']],  // Shawka Hump Race – bieg górski w Shawka (RAK), karta była bez zdjęcia
  ['89cff76e-b686-4737-97fd-7576a22ad3a5', ['day_pass-7']],  // tester B 20.12: Mama After Dark – Night Swim (basen wieczorem) – śpiewające panie / restauracja
  ['ab4bf879-76c3-4148-9e7d-71a8942e448f', ['happy_hour-8']],  // tester B 20.12: Wine and Cheese (McGettigan's Souk Madinat) – grillowane mięso z Burj Al Arab zamiast wina i serów
  ['b5a23c3f-ba61-4e83-81ff-135b1b3738df', ['dinner-3']],  // tester B 20.12: Moules Frites (Belgian Beer Cafe) – pub z meczem zamiast owoców morza
  ['83c2db52-af77-4281-a19f-0c82145674ed', ['ladies_night-95']],  // tester B 20.12: COCO Ladies Day (restauracja z sziszą) – basen infinity nad morzem
  ['466413ca-ba86-4737-92f2-fc61f0c0158d', ['jazz-1']],  // tester A 20.12: Jahari Stampley Trio (jazz, Black Box NYUAD) – dziedziniec kampusu bez występu
  ['5b47fa60-aa2d-44fb-aea4-d444dd0ddf1a', ['workshop-81']],  // tester A 20.12: Children's Urban Imagination Lab (warsztat dla dzieci) – latawiec w parku
  ['5432f80b-909c-499a-9142-387c27ee9e01', ['chess-1']],  // tester A 20.12: Weekend Kids Chess Tournament – piknik z latawcem
  ['700b433d-a2a9-40cf-8d87-c636239259f2', ['happy_hour-1']],  // tester A 20.12: Spritz @ The Ritz (Sorso) – zespół rockowy w pubie z cegły
  ['69a571c7-f884-4b2f-832a-1473ff84e103', ['happy_hour-50']],  // tester A 20.12: Live Sports Deals (Blacksmith) – koktajle z panoramą zamiast pubu z meczem
  ['680e11f2-95d7-4135-b59d-27a8a1a8a470', ['dinner-34']],  // tester A 20.12: Golden Menu Journey (Enigma – kuchnia perska) – stek w steakhouse
  ['eb9cf753-32c1-44ca-8c6d-6dd1fe31c4cd', ['xmas-98']],  // tester A 20.12: Christmas Day at Fujairah Mall – rodzina na promenadzie
  ['7674fc4c-52e7-4f23-9652-3aed762b15cd', ['polo_match-1']],  // Party at the Polo (Al Habtoor Polo Resort) – 19.12: gracz polo na koniu na trawie (Unsplash); karta była bez zdjęcia
  ['89427333-4fdf-4bce-9f5f-ec6a65840841', ['coffeefest-70']],  // Caffeinection Brewtality Smackdown (Al Ain) – 19.12: barista parzący kawę przy stoisku; karta była bez zdjęcia
  ['9d9c06d1-b616-44d6-bffc-7e070199c377', ['workshop-51']],  // Perfume Workshop: Scent & Sparkle (XVA) – 19.12: stół warsztatowy z olejkami i słoiczkami; karta była bez zdjęcia
  ['a967eb11-59dc-4c6f-a874-97985f189b64', ['lm_p_hatta-1']],  // Suhailah Lakes Free Sunrise Hike (Hatta) – 19.12: góry Hatty nad wodą; karta była bez zdjęcia
  ['1773775e-22f4-4a2c-81ab-c2bb8cd9fca6', ['salsa_ladies-1']],  // Thursday Free Salsa and Bachata Classes – 19.12: para w figurze salsy (Unsplash) zamiast dance-1
  ['0b6d2cb7-a33c-44fe-8217-2574b9125884', ['workshop-81']],  // tester A 19.12: Look Closely and Click! (warsztat fotografii, Sharjah) – piknik z latawcem
  ['29a685b1-2bf3-4b6a-979a-da1e515df689', ['workshop-81']],  // tester A 19.12: Jingle Bucket Hats (warsztat, The Yard Alserkal) – rodzina z latawcem
  ['ce410dbf-90ce-4efb-943e-415a4deb3eba', ['workshop-81']],  // tester A 19.12: Merry & Bright Tote Bags (warsztat, The Yard) – spacer nad morzem
  ['da832818-69dd-4c69-931e-9e2fe92c6c54', ['workshop-81']],  // tester A 19.12: Festive Play (warsztaty Alserkal Littles) – scena musicalu
  ['2463471a-a517-42fb-b172-65526cf89068', ['xmas-91']],  // tester A 19.12: Festive by the Sea, Kite Beach – choinka w atrium centrum handlowego
  ['fa4d70ce-6bf5-490a-b546-e5db4f1ce9aa', ['lm_nyuad-1']],  // tester A 19.12: recital w Red Theater NYUAD – dziedziniec kampusu
  ['c11ead7e-cdae-487f-9925-117d038f1c6d', ['market-2']],  // tester A 19.12: Winter Garden, Marjan HQ Park (zimowy targ) – scena EDM
  ['0b4e8b1e-8f73-49cc-8017-d3f4694996a5', ['happy_hour-2']],  // Afro Oasis Ladies Day at Lumi Beach (UAQ) – drinki na plaży (18.12)
  ['f7fd1cbf-b54c-45c9-8b37-9ac2cabd9127', ['happy_hour-30']],  // Salt & Spritz, Lumi Beach – spritz przy basenie nad morzem (18.12)
  ['6a6d44d3-2391-4e3c-8477-8dc1a7ab4bc2', ['happy_hour-1']],  // BOGO Bliss, Lumi Beach – wznoszenie toastu, inne zdjęcie niż dwie sąsiednie karty (18.12)
  ['3e052880-66b4-458d-9bad-f09f9001f9da', ['parks-60']],  // Rolla Square Park (Szardża) – ogólny park z trawnikiem i palmami (18.12)
  ['077b5fc0-6a4c-4b99-bd23-8cd0436992b5', ['souk-80']],  // Souq Al Rolla (Szardża) – ogólny kryty suk (18.12)
  ['deae1326-b1c4-40fd-aaa5-40eeaa484409', ['lm_p_nhm_ad-33']],  // Nature's Hidden Wonders Winter Camp – prawdziwe zdjęcie muzeum (szkielety dinozaurów); automat dał basen z kulkami (18.12)
  ['e66ea535-eeb5-48ea-bcd8-bc6dacb4c1cc', ['hike_ladies-1']],  // PinkVenture New Year Edition – kobieta na szlaku w suchych górach za dnia (Unsplash; kontrola AI zdjęła nocne fajerwerki; ikonka 18.12)
  ['6892079f-90f1-464d-a963-4cf936e9c855', ['running-3']],  // Liwa Signboard Challenge Run – biegacze na pustyni (kontrola AI zdjęła promenadę nad morzem; ikonka 18.12)
  ['a7accf9a-2849-495a-a941-aeffeaa6ffce', ['green_run-60']],  // Desert Palm X-Country Run 3 – bieg alejką wśród drzew, w głębi lądu (kontrola AI zdjęła nabrzeże; ikonka 18.12)
  ['cef49386-94a9-4111-86f1-1597adb888a8', ['ladies_night-1']],  // The Pretty Little Evening (Women Only) – same kobiety przy stoliku (ladies_night-61 wyłączone: logo) (kontrola AI zdjęła DJ-a i mężczyzn; ikonka 18.12)
  ['f42ee49d-2ad9-48a1-bb1f-be5cd43ffbd9', ['park_workout-1']],  // Strength & Core free Workout Session – trening siłowy grupy na trawie w parku (kontrola AI zdjęła mecz rakietowy; ikonka 18.12)
  ['99fffac3-d07b-4e2d-b290-cf7f8a61edd7', ['dj-51']],  // New Year's Eve Day Party at Al Maya Island – DJ i taniec na plaży przed zmrokiem (kontrola AI zdjęła nocny klub nightlife-2; karta z ikonką 18.12)
  ['00a2b4e3-0abd-4a9e-a655-2ce1bff2117b', ['kids_indoor-1']],  // tester 18.12: Peaksy: sala zabaw, nie latawiec w parku
  ['0ed2d668-f954-47f2-962e-c0c285becb35', ['cooking-1']],  // tester 18.12: Lil' Chef pizza: wałkowanie ciasta, nie spacer nad morzem
  ['20ee1a5b-82a0-4c21-9a6e-7dd11395eb78', ['xmas_craft-70']],  // tester 18.12: Winter Wonderland RAK Mall: warsztaty w galerii
  ['8938f143-4222-4989-aad0-8364f44e1d99', ['xmas_kids_party-60']],  // tester 18.12: Winter Wonderland Mall of UAQ: Mikołaj i zajęcia dzieci
  ['3f8190fa-b608-469c-89d1-ebe0a92df9b0', ['ice_rink_kids-70']],  // tester 18.12: obóz łyżwiarski: dzieci na lodzie
  ['71c8d836-a46d-4aa9-af30-2eade68ee084', ['expo-51']],  // tester 18.12: Surfex: hala targowa, nie galeria obrazów
  ['8b9cffe4-855f-441e-a65e-656344f9579d', ['workshop-51']],  // tester 18.12: warsztat perfum, nie fajerwerki
  ['bdc80077-90da-4fc8-8573-b572b1ae8ddc', ['xmas_craft-70']],  // tester 18.12: Al Foah Mall: warsztaty dzieci
  ['cbf38c0a-a147-4aef-ab95-b7fb44194a71', ['heritage-50']],  // tester 18.12: Union Fortress: wioska dziedzictwa
  ['e5c68fba-a14c-4a17-966e-d792c4fdfba1', ['xmas_kids_party-60']],  // tester 18.12: bajki świąteczne dla dzieci
  ['ebdf24fd-eda5-4f67-b4a9-f638e3955477', ['santa-40']],  // tester 18.12: trening z Mikołajem w galerii, nie para salsy
  ['eee1d5d0-d957-4aac-a5b9-b3c107767cf7', ['music_camp-80']],  // tester 18.12: doświadczenie z dźwiękiem, nie spacer nad morzem
  ['ced2e492-7244-457b-853a-2360b4f83faf', ['lm_p_nhm_ad-32']],  // tester 18.12: medytacja w Muzeum Historii Naturalnej: wnętrze muzeum
  ['3b19e934-ea04-4496-844c-372d27adba7f', ['xmas-103']],  // tester 18.12: Winterfest JLT: stragany i lampki w parku, nie scena EDM
  ['25afcc43-3ed8-47cd-b002-02ea29350cd1', ['xmas-111']],  // tester 18.12: świąteczna impreza na dachu, nie lobby
  ['640940d0-c6fd-43f9-bf2c-5e694c523d6c', ['nightlife-3']],  // tester 18.12: wieczór z DJ-em nad plażą, nie pierniki
  ['f4c1720e-0181-49e3-8a82-f755c1009dad', ['rooftop_happy_hour-60']],  // tester 18.12: 16:00–19:00 na dachu: zachód, nie noc
  ['c7d50768-8ab4-49a1-99e1-12167b6b115c', ['walking_tour-1']],  // tester 18.12: rzeźby plenerowe, nie galeria w hali
  ['676a0583-cbfc-4538-88ef-0de00bbb7bf9', ['salsa_ladies-70']],  // Ladies Night: Cool Latin Moves (Réunion, Sofitel RAK) – Bartosz 20.12: Unsplash słaby → GPT salsa_ladies-70 (same kobiety, sukienki)
  ['87a270bc-aed3-4f95-91dc-fa65e41f809d', ['flowerfarm-1']],  // The Second Winter Farmers' Gathering (RAK) – ogród z grządkami zamiast gry planszowej
  ['4abf83b0-95e5-48c0-a190-ba0c1afbedc8', ['brunch-11']],  // Starlight Brunch (CÉ LA VI Dubai) – wieczorny brunch z widokiem na Downtown, nie dzienne śniadanie (kontrola 17.12)
  ['3cdb9079-500a-4a7f-b20a-7e674bc67da6', ['dinner-50']],  // Romantic Dinner at the Beach (Fairmont Ajman) – stolik na plaży o zachodzie
  ['0e3c2ae8-a852-4ed2-a5d9-2b1ec39cc409', ['happy_hour-8']],  // Wine and Dine at Bar Muda – wino i deska serów
  ['d3bace22-4233-4d1c-a0ff-0702189fda4b', ['cooking-1']],  // Little Pizzaioli – warsztat gotowania, nie gotowa pizza
  ['d5411d8b-d6ee-49ba-a8b5-8e812418322e', ['ice_rink_kids-70']],  // Ice Skating Winter Camp (Zayed Sports City) – dzieci na lodowisku (GPT 14.12, wcześniej niewidoczne przez zły format nazwy)
  ['c8cd768c-3a6a-48c7-aaad-ea02c338129e', ['xmas_roast-70']],  // Christmas Eve Festive Roast – świąteczna pieczeń w restauracji w dzielnicy z ogrodami, bez morza (GPT 14.12) (przegląd 16.12)
  ['f541e1c0-f47b-491d-afc5-7526ed0aad94', ['dinner-30']],  // Seafood Dinner Buffet – owoce morza, nie kebaby (przegląd 16.12)
  ['54f9ab91-ad77-477a-81a1-c7930dd7e462', ['festivals-1']],  // New Year's Eve Celebration at Sheikh Zayed Festival – sylwester na Sheikh Zayed Festival – lampiony, stroje i fajerwerki zamiast sceny z laserami (przegląd 16.12)
  ['93a704d1-b9c5-4a92-8536-ddd87a3e1f1d', ['nye-3']],  // New Year's Eve 2027 Dinner at Majdolin – sylwester w Majdolin – fajerwerki nad miastem, bez alkoholu (Szardża) (przegląd 16.12)
  ['bbd378ca-a468-412c-a11b-9c1e1e26f7fe', ['nye_italian-60']],  // New Year's Eve Mediterranean Set Menu at Pappas Taverna – sylwestrowa kolacja śródziemnomorska (przegląd 16.12)
  ['0a17fa27-0ee0-483e-9c73-69040dc90401', ['nye-2']],  // New York, New Year Eve Set Menu at Brooklyn Chop House – sylwestrowe menu (przegląd 16.12)
  ['b8633096-7cc7-4c58-b1ca-464765571c2b', ['nye-1']],  // The Final Slope – New Year's Eve at Time Out Market Dubai – sylwester w Time Out Market (Downtown) (przegląd 16.12)
  ['ecfbcb0c-5339-43d3-adb3-2caec3226c65', ['music-5']],  // Las Migas at Public Art Abu Dhabi Biennial – Las Migas – gitara (przegląd 16.12)
  ['192cd92d-3146-4717-83ce-f1fe534b07c8', ['concert-2']],  // Leonid Agutin in Dubai – piosenkarz w Dubai Opera, a dostawał saksofonistę w klubie (przegląd 16.12)
  ['a77c8d41-a0a0-4730-ab48-732aa743a45f', ['exhibition-52']],  // Santa's Little Presents – pokaz w sali 360° TODA, a dostawał basen nocą (przegląd 16.12)
  ['859ca3e7-8bb2-46b4-a7c4-e2504d58d33e', ['facepaint-40']],  // Winterland at Al Qana – malowanie twarzy i zabawy dla dzieci, a dostawała latawiec w parku (przegląd 16.12)
  ['05a670c0-49b3-4c20-b04a-19a262d594a5', ['kids_heritage-70']],  // Al Hamriyah Children's Festival (15th edition) – festiwal dziecięcy w wiosce dziedzictwa (przegląd 16.12)
  ['5cfe4e96-2761-4429-9200-9dfeb194b443', ['kids_heritage-70']],  // Abu Dhabi Culture Winter Camps – obozy Departamentu Kultury, a dostawały salę zabaw (przegląd 16.12)
  ['ec2c45a7-effa-467c-83bc-039a107795f7', ['kids_art_park-60']],  // Playscape: I Dreamt of a City Everyone Calls Home – instalacja w parku rzeźby, a dostawała salę zabaw (przegląd 16.12)
  ['b58401cb-872b-419e-85ae-c60840f918b6', ['immersive-1']],  // Al Ain AI – cyfrowa wystawa o AI (przegląd 16.12)
  ['fa541171-07ac-4084-a8a0-3592b1610b30', ['museums-80']],  // The Valley of Inventions – wystawa zegarmistrzowska, a dostawała obrazy (przegląd 16.12)
  ['c8bea190-842a-409c-bf9e-b3da266f4a50', ['concert-50']],  // Evanescence – Abu Dhabi Grand Prix After-Race Concert – koncert, a dostawał pusty tor (przegląd 16.12)
  ['9bc841dc-87f5-46f5-954b-ce5d1a586216', ['breakfast-82']],  // Galette des Rois at BOTA – wypieki (przegląd 16.12)
  ['53d08a90-0ea6-49c2-9187-5d9816598609', ['orchestra-80']],  // TREES - Sam Green x UAE National Orchestra – sala The Red Theater, a dostawała plener (przegląd 16.12)
  ['8e3cb3c7-3629-4d39-a650-d2a0e512771d', ['breakfast-33']],  // Morning Matcha Club – matcha (przegląd 16.12)
  ['bd7ee7f1-b427-4d57-9bce-91d700a59c40', ['food-4']],  // Street Food Night – uliczne jedzenie (przegląd 16.12)
  ['6e1de641-7a84-4087-8657-6fdecae0dc51', ['lm_grand_mosque-14']],  // Private Abu Dhabi City Tour – wycieczka po Abu Zabi – prawdziwe zdjęcie (przegląd 16.12)
  ['a2e16499-76f5-4588-b3a9-fe6871204a24', ['waterpark-93']],  // Splash 'n' Party – park wodny dla dzieci, a dostawał prace plastyczne (przegląd 16.12)
  ['a5075f83-6e1c-40db-b5e3-c731e5f626cd', ['lm_khorfakkan_amph-30']],  // Asian Youth Archery Championship Closing Ceremony – ceremonia w amfiteatrze Khorfakkan (przegląd 16.12)
  ['8e23052b-42ee-4d0c-9c17-26038f08b803', ['lm_khorfakkan_beach-31']],  // Khorfakkan Marine Festival – festiwal nad morzem, a dostawał scenę EDM (przegląd 16.12)
  ['c3943445-c416-4314-b2f8-7a5ab4cfd3ee', ['xmas-114']],  // Christmas Madness Brunch, McGettigan's JLT – świąteczny brunch w pubie; stół z indykiem, piwem i crackerami, bez nocnej gali (kontrola 16.12, 11:07)
  ['219fa3ba-3a18-4090-b456-02d456c003ec', ['darts-1']],  // PDC Dubai Darts Masters – turniej darta w hali (kontrola 16.12)
  ['6353d08d-00ef-4552-a834-a638bc48dd12', ['fitness-1']],  // Fitness Bootcamp, Corniche Family Park – trening grupowy na trawie przy wybrzeżu (kontrola 16.12)
  ['80cbe86e-766a-41b0-8edc-8d46059e8ba3', ['parks-61']],  // Walk & Talk: Weekly Stroll & Social – wieczorny spacer towarzyski w Dubaju; promenada ze spacerującymi, bez panoramy (kontrola 16.12)
  ['236158db-f014-4ed1-badb-2c23f108f841', ['concert-51']],  // Rockstar Anirudh XV – koncert, a dostawało salę kinową (tester 16.12)
  ['40fbda4c-f963-4402-8465-757c39b869c6', ['comedy-60']],  // Gaurav Kapoor: BUNTY – stand-up, a dostawało scenę festiwalu (tester 16.12)
  ['932cf005-aca4-424e-9cee-069d4b76b009', ['horse-1']],  // Dubai World Cup – wyścigi konne, a dostawało stadion piłkarski (tester 16.12)
  ['927ed06f-9fe6-4ab0-b112-f97b53961632', ['waterpark-50']],  // Winter Splash at Dubai Hills – park wodny, a dostawało latawiec w parku (tester 16.12)
  ['1a3c7692-61d3-4b3d-8dfc-4137975913af', ['petting-80']],  // Zoo Holidays – zoo, a dostawało scenę EDM z fajerwerkami (tester 16.12)
  ['45d68cac-4f67-4604-9a99-92dd549b6c38', ['day_pass-40']],  // The Mermaid Kingdom (basen hotelowy) – a dostawało piknik z latawcem (tester 16.12)
  ['bdead47a-10ed-4e90-9dbf-f9fd75f02f5c', ['shelter-80']],  // Pet Lovers' Gathering – psy, a dostawało rodzinę na promenadzie (tester 16.12)
  ['cea8ad54-7cc6-469d-aba1-651070b1d805', ['lm_p_mohammed_bin_rashid_library-30']],  // Beyond the Book – zajęcia w bibliotece (tester 16.12)
  ['fd2e8e8b-07b3-4132-96d4-2a8a505dbc75', ['lm_p_mohammed_bin_rashid_library-30']],  // Hallucito! – zajęcia w bibliotece, a dostawało latawiec (tester 16.12)
  ['b78661d8-897d-424b-a2ce-27ec41d8a859', ['facepaint-2']],  // Splat Party (Kidz Factory) – malowanie dzieci, a dostawało basen hotelowy (tester 16.12)
  ['50819bfe-e28e-4574-b3e2-e84df0f22800', ['theatre-1']],  // Magic Phil – występ dla dzieci, a dostawało scenę z laserami (tester 16.12)
  ['ecaac10d-7bfa-4fbb-a0df-c525c9c85337', ['folklore-1']],  // Emirates Villages Games – dziedzictwo, a dostawało ring bokserski (tester 16.12)
  ['a2a7db85-7aec-438d-bb75-dc3434070742', ['trail_mountain-1']],  // Shimal Hidden Village – góry RAK, a dostawało wydmy (tester 16.12)
  ['64438162-1ec9-4ff9-b20e-a5be911a35bc', ['lm_ain_dubai-20']],  // Winter Wonderblue – Bluewaters, a dostawało scenę EDM z fajerwerkami (tester 16.12)
  ['38fd0cb1-1e3f-48c3-abd4-72cacd8bd2e3', ['dj-60']],  // AWAKEN at Kyma Beach – DJ w dzień, a dostawało nocną scenę z laserami (tester 16.12)
  ['3f4b5987-e280-479e-9a93-50770d621f77', ['sportscreen-80']],  // Premier League screenings w pubie – ekran, nie stadion (tester 16.12)
  ['b2a6d2f8-5050-4100-9711-57766a5c0d5b', ['sportscreen-80']],  // jw. Liverpool vs Tottenham (tester 16.12)
  // 15.12.2026 (wtorek, czego brakuje): nowe karty, zdjęcia obejrzane przed zatwierdzeniem
  ['42bd96e9-178c-4c4b-b8f3-8728f1f46e8f', ['nye-2']],  // New Year's Eve Gala Dinner at Kanpai – stół przy oknie z fajerwerkami (AI: nye-40 = Hongkong)
  ['96c757b8-10d1-4bc7-bcd6-c7a675235f16', ['fireworks-1']],  // New Year's Eve at JLT Park – plenerowe fajerwerki (AI: nye-40 = Hongkong)
  ['67b87025-ef3f-4d6d-b4ef-7e9fb0e6ee3d', ['football-1']],  // Al Jazira FC vs Al Dhafra FC – 16:50, zachód 17:35: druga połowa przy światłach
  ['d1075d48-89c5-4244-9156-5bfa91949f48', ['football-1']],  // Hatta FC vs United FC – jw.
  ['ff2b0206-ce36-4198-bb15-3bc5fa40df37', ['football-1']],  // Kalba FC vs Baniyas FC – jw.
  ['426559e8-10c6-4dd5-a2a1-843cdc0a3e8a', ['basketball-1']],  // Dubai Basketball vs FC Bayern Munich – „FC” dawało stadion piłkarski
  ['79af3e8f-6f04-44ac-87eb-f6de05d374c6', ['basketball-1']],  // Dubai Basketball vs Fenerbahce Beko Istanbul – „vs” dawało stadion piłkarski
  ['918912e3-e6b6-441f-b3c7-f5061917921c', ['basketball-1']],  // Dubai Basketball vs Maccabi Rapyd Tel Aviv – „vs” dawało stadion piłkarski
  ['45f0c797-54f5-4460-bdd3-9a8c3d8b8b04', ['festivals-1']],  // New Year's Eve BBQ Dinner at Al Marmoom Oasis – obóz na pustyni z fajerwerkami, nie sala balowa
  ['8e42898f-470c-4bd2-8f92-9523eb3f16df', ['fireworks-1']],  // New Year's Eve at Global Village: Seven Countdowns – plenerowe fajerwerki, nie sala balowa
  ['441574c6-b8f8-4e81-bf6a-f464581b40c0', ['festivals-1']],  // Manama Spring Festival – festyn rodzinny, nie scena z laserami
  ['97b1ed68-f050-4f6b-acaf-6c7a6465617d', ['market-2']],  // etisalat Market Outside the Box (MOTB) – targ plenerowy, nie scena z laserami
  ['2c92d62a-60fa-44d2-a8de-707809669d89', ['dinner-10']],  // Christmas Eve at AKA Sushi – japońskie menu, nie indyk
  ['956b952f-6509-44ca-ab4b-cfd4e04184fb', ['dinner-10']],  // Christmas Day at AKA Sushi – japońskie menu, nie indyk
  ['4011658a-70ad-43fd-936f-b9b1a9dc5134', ['theatre-1']],  // Christmas Eve with Joe Labero – Illusion Show – pokaz iluzji na scenie, nie choinka
  ['5c5ea8b1-5ebd-4fe1-b430-c261233d1773', ['painting-50']],  // Explore Vision 2027 (Dubai Ladies Art Club) – kobiety malują, a dostawało stół z mężczyzną w kandurze (było workshop-80, tester A 21.12)
  ['d4e9e09d-a3dc-4dc7-8659-24ebfa9cccb6', ['market-2']],  // Business Stars – stoiska młodych przedsiębiorców wieczorem, a dostawało grę planszową (było community-1, tester A 21.12)
  ['c65f778e-2564-4359-9199-9249925efbdc', ['nye-52']],  // DJ SAV – New Year Dance Party (Palma Beach UAQ) – sylwester na plaży, a dostawał parę tańczącą salsę (było dance-1, tester A 21.12)
  // 15.12.2026 przegląd przed premierą: arkusze Home (7 dni) i Places – złe albo powtarzające się zdjęcia, nowe obejrzane
  ['555c9d9a-5a98-415f-b494-b486c9b7cb92', ['lm_louvre-8']],  // Spices and Wonders: Sailing the Indian Ocean – wystawa w Luwrze, a dostawała deski na morzu (było watersports-2)
  ['3d185dfe-2e30-4872-828e-5b9079aa63ad', ['football_kids-1']],  // Winter Break Sports Camp – obóz sportowy, a dostawał ring bokserski (było sport-4)
  ['f6b0aa00-c414-4001-8e9b-7a32aab3e1c8', ['lm_p_hatta-2']],  // Hatta Festival at Leem Lake – góry Hatta z napisem zamiast ogólnej drogi w górach (było daytrips-1)
  ['8f6cc703-970d-4268-a220-d5fbadfdd159', ['lm_p_hatta_heritage_village-2']],  // Hatta Cultural Nights (6th Edition) – prawdziwe Hatta Heritage Village (było daytrips-1)
  ['08fa6689-3685-4371-ae8f-819c110c423a', ['theatre-2']],  // Improv Drop-in: Being Present – improwizacja, a dostawała stół warsztatowy (było workshop-80)
  ['37e5a85f-06ee-41d3-b080-8e24fdeb38fc', ['immersive-2']],  // Dopamine Land: A Multisensory Experience – wystawa światła, a dostawała galerię obrazów (było exhibition-53)
  ['170f5ab5-4548-4269-ae28-952c98477e6b', ['talk-51']],  // Be the CEO of Your Future (Teenovation x National Bonds) – warsztaty dla młodzieży, a dostawały latawiec w parku (było family-1)
  ['7c6ee74b-8867-4dc4-950f-25087b9ba4ef', ['talk-1']],  // Future Minds – obóz nauki, a dostawał piknik nad morzem (było family-4)
  ['d2c10837-25eb-48ea-b629-fb9a5e734667', ['sport-3']],  // Tennis Winter Camp – tenis, a dostawał latawiec w parku (było family-1)
  ['45c8f407-84df-4b2c-8d00-e7f63056c1fe', ['ice_rink-1']],  // End of Year Skating Night – lodowisko, a dostawało piknik (było family-4)
  ['d4666b93-627b-4bc8-b285-024cda8509e1', ['immersive-1']],  // Winter Wonderverse at House of Hype – atrakcja w House of Hype, a dostawała piknik nad morzem (było family-4)
  ['4373c1f9-b24f-47bf-9650-cdbf282760e2', ['xmas-107']],  // Bolt and Pixel Elf Hunt at d3 – świąteczna zabawa w d3, a dostawała piknik nad morzem (było family-4)
  ['b7dd2f84-befd-4b24-b392-5a33368bf5d2', ['festivals-1']],  // MOTN Abu Dhabi – festiwal z koncertami, a dostawał piknik (było family-4)
  ['46b14b92-368d-4abc-b1ea-d5343d4f30fc', ['lm_p_al_shindagha_museum-1']],  // The Young Travellers' Trail: From Desert to Oasis Winter Cam – prawdziwe Al Shindagha Museum (było family-4)
  ['441e7e8c-6af1-4d34-95d7-b974ccbfba84', ['horseriding-1']],  // AHPC Festive League – liga polo, a dostawała bombki (było xmas-98)
  ['4939e0cc-987b-41a0-8d44-e4a7a82eb22a', ['books-61']],  // World Arabic Language Day – dzień języka arabskiego, a dostawał galerię obrazów (było culture-4)
  ['b4b8c326-c81e-482d-8e4d-5df543e881b3', ['festivals-1']],  // The Rage Oasis By Athar – wydarzenie na pustyni w Liwie, a dostawało gaj palmowy (było farm-1)
  ['1d8c90a4-d922-4c12-a6e8-663e1ff2fe38', ['horse-1']],  // Dubai Racing Carnival: Festive Friday – wyścigi konne pod światłami – karta była bez zdjęcia (było -)
  ['c24bf253-7497-40dd-9ff9-6ffaf71e9fa3', ['horse-80']],  // FEI Endurance World Championship 2026 – rajdy konne na pustyni – karta była bez zdjęcia (było -)
  ['1a8c63a5-01d2-4142-bef6-2b472a6a353f', ['cycling-1']],  // 11th Al Salam Championship - Arqoub Al Sidayrah – wyścig kolarski – karta była bez zdjęcia (było -)
  ['85f8a061-41ec-48b7-ac25-b739c17058dd', ['fun_run_park-60']],  // Mushrif Park Run 1: 16km/10km/5km/3km – bieg w parku – karta była bez zdjęcia (było -)
  ['7811a04a-f623-4637-b7f8-df9a39a4f9ad', ['running-1']],  // 14th Sharjah International Open Para Athletics Meeting 2027 – lekkoatletyka na bieżni – karta była bez zdjęcia (było -)
  ['17028a27-0656-4317-a5db-4a0706a1cb67', ['theatre-1']],  // The Secret Letter by Anandhu – pokaz mentalisty, a dostawał galerię obrazów (było culture-1)
  ['f6fb96ee-6f46-4bc3-ad9c-3da3c1096b6b', ['concert-51']],  // Zikr Ft Amandeep Khayal in Dubai – koncert, a dostawał rzeźbę (było culture-2)
  ['cf072bcd-5256-48ad-9c3d-79c8e55a7fda', ['festivals-1']],  // Al Ain Retro Event – festyn w parku, a dostawał rzeźbę (było culture-2)
  ['672dc253-62c5-42fb-8739-ecb3c3f1a326', ['music-6']],  // Teenovation '80s Neon Dance Night – impreza taneczna, a dostawała piknik (było family-4)
  ['ce117df9-095f-4f85-aceb-9151bdf01f2d', ['bjj-1']],  // Future Champions Karate Performance – sporty walki, a dostawało promenadę nad morzem (było family-50)
  ['4419e1a6-26fd-4d6a-a014-26e0e12aa9dc', ['market-80']],  // Little Entrepreneur Market – targ, a dostawał promenadę nad morzem (było family-50)
  ['a1bbf307-2ea5-4ba9-bb62-de09e7b065a4', ['bowling-90']],  // SOCO Opening: The Hangout – kręgle i gry, a dostawał festyn na pustyni (było festivals-1)
  ['c4587b91-8cc5-4973-bddf-9752fc99f2df', ['nightlife-61']],  // TOKYOLISTENING: LISTENING Bayt with chebmoha – mała sala odsłuchowa, a dostawała wielki koncert (było music-1)
  ['e36910d8-06eb-43ea-865c-ea564aaf7fcc', ['nightlife-1']],  // TOKYOLISTENING: What You Carry as Home with aburecordings – mała sala odsłuchowa, a dostawała wielki koncert (było music-4)
  ['47ef85a4-66d9-4244-ad6a-3c93abaf33e3', ['music-5']],  // Live Acoustic Music with MATT – muzyka akustyczna, a dostawała wielki koncert (było music-1)
  ['21ce670f-050a-46ff-9412-f64e683bb624', ['music-5']],  // Live Music with Ben Jacobs – muzyka akustyczna, a dostawała wielki koncert (było concert-7)
  ['8cea8b42-9575-4b4f-b2a5-27190069135b', ['trail_mountain-1']],  // Kilimanjaro & K2 Trek – Training Hike #1: Hebs Village 1000  – wędrówka w górach, a dostawała ring bokserski (było sport-4)
  ['5f5c5bf0-0773-48f3-ab28-7abfd14857c6', ['santa-40']],  // Santa's Grotto at Air Maniax (18-20 December) – Mikołaj, a dostawał trampoliny (było trampoline-1)
  ['53173f2d-507b-4471-857c-583783db41e6', ['dance_ladies-60']],  // Latin Jazz (Ladies) – taniec, a dostawał warsztat plastyczny (było workshop-81)
  ['3d3c36fd-796c-44b6-9a67-a052cdda143e', ['orchestra-80']],  // Festival Academy: Intensives, Open Rehearsals and Masterclas – próby i kursy mistrzowskie, a dostawały stół warsztatowy (było workshop-80)
  ['8c80173d-73f8-4d31-87e6-1b3c6f623b0b', ['orchestra_xmas-60']],  // Kids & Classics: Christmas Edition – świąteczna klasyka, a dostawała ciemna choinka (było xmas-95)
  ['091ae217-0adc-4420-a683-60f3f319b295', ['sportscreen-80']],  // Premier League screening: Brentford vs Newcastle – mecz, a dostawało kino (było cinema_indoor-93)
  ['2c676c4d-b757-4b97-b954-5aad174aca6c', ['running-50']],  // Glow Run - DSF X Hatta Wadi Hub – nocny bieg (było running-2)
  ['f8048e43-19dc-4277-a94b-59ae4061dadc', ['running-50']],  // SKECHERS Xmas Night Run at Winter City: 10k/5k/3k/1k – nocny bieg, a dostawał dzień (było running-2)
  ['8188a04d-4db0-42f2-a89d-6b14a46123bd', ['xmas-120']],  // Festive Season at Souk Madinat Jumeirah – ciemne zdjęcie z czerwoną taśmą na pierwszym planie (było xmas-34)
  ['c5e5af7b-3751-44c9-852a-e910420091c1', ['xmas-6']],  // Elf Camp in Winter City – drugi wpis zdjęty jako duplikat (było xmas-97)
  ['c938a236-246a-4614-a865-4de345f1fb92', ['waterpark-50']],  // AquaFun Dubai – park wodny, a dostawał ściankę wspinaczkową (było active-1)
  ['34381212-7fd8-4830-aadc-f25516a5af87', ['lm_p_autodrome-2']],  // Dubai Autodrome & Kartdrome – prawdziwy Autodrome, a dostawał trampoliny (było active-1)
  ['19424f79-d459-449f-a229-597c80bf1cc0', ['lm_creek-30']],  // Creek Harbour Viewing Deck – taras widokowy nad Creek, a dostawał kolejkę górską (było attractions-60)
  ['9ad761a4-69c1-4efb-91ec-dc95fa98a4e1', ['escape-92']],  // GAME OVER Escape Rooms – escape room, a dostawał morze (było lm_maryah-3)
  ['209f2772-a8c0-4396-970e-0781e659d2e1', ['souk-81']],  // Ajman Gold Souq – suk, a dostawał pchli targ (było market-80)
  ['bb8b1aba-fa99-4dd3-a5fc-cf659173f327', ['waterpark-50']],  // Dubai Hills Splash Park – wodny plac zabaw, a dostawał zwykły park (było parks-50)
  ['98386ae5-2d7d-46c7-b0c3-6b33dbab0341', ['waterpark-90']],  // Murjan Splash Park – park wodny, a dostawał park po zmroku (było parks-62)
  ['3af3f91f-58dd-4791-a612-2df9891e29b9', ['mangrove-60']],  // Al Rams Mangroves – namorzyny, a dostawał park (było parks-60)
  ['2ed21d11-e07b-41ab-aeae-4130a0c22409', ['petting-80']],  // The Zoo Wildlife Park UAQ – zwierzęta, a dostawał park (było parks-64)
  ['a6580709-89e2-479d-9ac0-8b74c71aa195', ['fort-3']],  // Awhala Fort – fort, a dostawał ciemną salę muzeum (było museums-1)
  ['59df6883-b92e-40b6-9a7d-8515ba41390c', ['fort-2']],  // Al Mazraa Fort – fort, a dostawał ciemną salę muzeum (było museums-1)
  ['a9404db8-4230-42c3-b2c6-c8d77dade588', ['coastal_park-60']],  // Fujairah Corniche – nadmorska promenada, a dostawał park (było parks-50)
  ['69812193-e697-4b05-8302-3faccf737d20', ['coastal_park-60']],  // Al Khor Waterfront – nabrzeże, a dostawał park (było parks-64)
  ['b1c97961-338d-4257-a93d-ef7e2a9c3362', ['beach_lake-60']],  // Zakher Lake – jezioro, a dostawał park (było parks-62)
  ['ad82cf62-be40-4b97-89aa-686e023ffc7a', ['beaches-7']],  // Al Luluyah Beach – plaża z górami (wschodnie wybrzeże); beaches-51 było na 16 kartach (było beaches-51)
  ['41a58f4e-dac0-4ae9-8611-add701c9a118', ['beaches-7']],  // Dibba Al Hisn Beach – jw. (było beaches-51)
  ['e80c2ed8-63bd-4fde-9c4b-c11a426cd115', ['beaches-6']],  // Al Khan Beach – beaches-51 było na 16 kartach (było beaches-51)
  ['709fdb38-1644-4d38-ac3f-815ed48ce9dc', ['beaches-6']],  // Ajman Open Beach – jw. (było beaches-51)
  ['76c48ce2-e52b-4172-9c41-8a7f38548d0a', ['beaches-60']],  // Al Zorah Public Beach – jw. (było beaches-51)
  ['08996438-89c6-450d-a522-60a38401ac89', ['day_pass-3']],  // Cove Beach – klub plażowy z leżakami (było beaches-51)
  ['8434f209-0b48-4d2d-8833-fcea51c3b035', ['beaches-60']],  // Dubai Islands Beach – jw. (było beaches-51)
  ['4ff51f6b-427b-43ee-8d75-c3dc986b2ca0', ['beaches-6']],  // Al Rams Beach – jw. (było beaches-51)
  ['ed973b54-cf7c-49ce-854a-6233eb995461', ['lm_p_hatta-1']], // 15.12 Hatta Winter – zapora Hatta zamiast daytrips-1 (słabe)
  ['df208256-9d8c-4504-919c-126c41a6b390', ['sailing-2']],  // UAE Modern Sailing Championship - Heat 2 – regaty, a dostawało kort padla (tester A 15.12)
  ['ef42c37a-6822-4b69-b296-12930a2e4207', ['sailing-2']],  // UAE Modern Sailing Championship - Heat 1 – jw. (tester A 15.12)
  ['2afa3ae5-bd77-4927-8956-4186d476602e', ['xmas-9']],  // Festive BBQ & Movie Night (DoubleTree Fujairah) – BBQ i film pod gwiazdami, a dostawało salę kinową (tester A 15.12)
  ['484cb442-7841-46ca-a246-5219aaad3e99', ['comedy-40']],  // Papa Don't Preach ft. Atul Khatri – stand-up, a dostawało wokalistę na scenie (tester A 15.12)
  ['967db789-e2dc-4ae3-b171-afa2b3af84fe', ['comedy-3']],  // Wednesday Night Improv: Maestro (Courtyard Playhouse) – impro komediowe, a dostawało warsztat przy stole (tester A 15.12)
  ['b29c3e68-5d49-4f38-8267-8cd2533662fb', ['xmas-101']], // 14.12 Galleria Winter Wonderland
  ['59f9dcf3-c022-48cf-9935-a22510ef2b12', ['dinosaurs-90']], // 14.12 Dinosaurs Immersive Odyssey
  ['66f83146-3d62-4a4f-9400-6fd72d0f8566', ['talk-51']], // 14.12 Being Raise Ready
  ['22d52562-aa62-4dea-855a-bb4a8592ac3a', ['xmas-103']], // 14.12 Symphony of Healers market
  ['90896003-e9b8-43f6-b2b0-c6d81afdf9d2', ['karting_indoor-1']], // 14.12 No Grip DXB
  ['56a52ac7-a4a1-44a6-bbde-06213c6520b5', ['arcade-90']], // 14.12 PAC-MAN Live
  ['b7544932-4d70-4398-a1f1-62a1bfef54e5', ['arcade-92']], // 14.12 Quiz Room Dubai
  ['396aeff5-fc2a-4125-b620-ed816f91e59c', ['escape-91']], // 14.12 Brain Game Dubai
  ['09c8188c-807c-435d-b7ac-a34261df1f3e', ['arcade-91']], // 14.12 3D Blacklight Minigolf
  ['40b53028-f613-4249-8ccd-eb99f8be228e', ['fun_run_park-60']], // 14.12 Walkathon (był ring bokserski)
  ['f3dafd72-ae05-42b6-8a65-1f167668ea8f', ['zoo-1']], // 14.12 Animal Enrichment Family Day, Dubai Safari
  ['e573d9a7-6e70-4000-a4c9-73ebb3541cdb', ['kids_indoor-50']], // 14.12 LEGO Fest Hunt
  ['edc08914-9d61-4a44-9199-a6959d0c0ce9', ['diving-80']], // 14.12 Ocean Dive Center
  ['e6304e9c-f000-4214-b517-9e917135bda6', ['diving-90']], // 14.12 Al Mahara Diving Center
  ['c298b8f8-d740-4326-acdb-182d3700cde1', ['diving-91']], // 14.12 Bermuda Diving Center
  ['5eacbbe5-e870-4f43-8e7f-c8c95f0d665b', ['diving-90']], // 14.12 Okaydive
  ['81c9db50-1931-40dd-8214-954ca97b4d74', ['diving-80']], // 14.12 Al Boom Diving
  ['52af4ac5-0054-464f-b0f4-c3519101bc4f', ['diving-91']], // 14.12 Al Jazeera Diving & Swimming Center
  ['bc09c7bc-99bd-44e1-865f-493ab5fd6112', ['paintball-90']], // 14.12 Pursuit Games Paintball
  ['2d2d933e-3f5e-48dc-b095-0fb95699d3fc', ['arcade-90']], // 14.12 Xstrike
  ['46ef1ca7-d03b-40f1-b104-e87d322f0192', ['karting-1']], // 14.12 RAK Track
  ['a3a705d9-1645-479f-8ab5-c57e78a05a33', ['arcade-91']], // 14.12 Battleworld RAK
  ['7c4a1100-c0dd-43ef-8bf7-b587b87c80c7', ['watersports-2']], // 14.12 Jet Ski Abu Dhabi – Waves Marine
  ['3439b23f-143e-4b7a-81f1-2c558fefb467', ['watersports-1']], // 14.12 Al Hamra Watersports
  ['a18558c9-4fa7-4dfc-b2e8-26efe539f33b', ['skatepark-80']], // 14.12 Skate Park at The Blocks
  ['f06c5bac-7f05-4886-9789-c6c9af6c83ed', ['skatepark-80']], // 14.12 Masaar Skate Park
  ['d4d15cbc-4657-4929-a1a2-5f39f051e2e0', ['ice_rink-1']], // 14.12 Skate Gate
  ['711a33f1-9f10-4fbd-8e25-c70ac7da6761', ['waterpark-91']], // 14.12 Jungle Bay Waterpark
  ['b716f4b9-1ff2-41f7-b699-eef1581e92b9', ['horse_stable-1']], // 14.12 Kaber Stables
  ['e813ee5e-fb77-4ef4-94a2-f9dd6b189a21', ['arcade-90']], // 14.12 Magic Planet City Centre Ajman
  ['e6c35a82-bbc8-4dc9-8374-95b18b99b85e', ['beaches-6']], // 14.12 Longbeach Campground
  ['a1afa7e2-ce8b-4c76-bcc8-a6fae868c2f2', ['dam-1']], // 14.12 Wadi Al Hayl Dam
  ['52be4feb-db82-44d9-84c9-53fdb07c1af0', ['fishmarket-2']], // 14.12 Al Maerid Fish Market
  ['c4720d7d-304a-4d2d-be61-5ed7c61fac20', ['fishmarket-60']], // 14.12 Fujairah Fish Market
  // 14.12.2026: zdjęcia z Unsplash (obejrzane) – miejsca czekały ukryte bez pasującego zdjęcia
  ['05afd3c9-3271-40a9-b1bc-df1003a7d530', ['rollercoaster-90']],  // The Storm Coaster (Dubai Hills Mall) – wagoniki na torze
  ['ccef48fc-7615-481b-9971-eec09015ddec', ['dinosaurs-90']],  // Dino World (RAK) – model dinozaura w parku
  // tester A 14.12: obozy zimowe z basenem z kulkami / piknikiem nad morzem, spektakle dla dzieci z latawcem
  ['043aeb1e-5130-4ee6-990e-c5adb1aa1e03', ['lm_p_the_green_planet-1']],  // Winter Camp: Rainforest Edition – wnętrze Green Planet, nie basen z kulkami
  ['12217407-e18f-45e3-a74c-03dba3de3db7', ['kids_art-80']],  // Winter Camp Alliance Française AD – zajęcia plastyczne
  ['90672b54-f314-40f4-b067-74342913b76e', ['kids_art-80']],  // Winter Camp (Full Week) Alliance Française AD – zajęcia plastyczne
  ['84822dd3-3645-4e90-858d-1ca6e2481df8', ['kids_art-80']],  // Creativity and Excellence Camp (RAK) – nie piknik nad morzem
  ['23a394b3-8e1f-412b-a26f-85cad981cb56', ['theatre-40']],  // Youth Matinées (Abu Dhabi Festival) – spektakle, nie piknik
  ['ba1235ec-bf97-45f7-8717-494eb621739d', ['theatre-40']],  // Toilet Monster Kids Storytime – spektakl improwizowany, nie latawiec
  ['065e3409-84a3-4dae-b60e-f122ea30ddd8', ['theatre-2']],  // Al Laila Byerja'u – teatralny musical w ToDA, nie scena EDM z laserami
  // 13.12.2026 słabe/złe zdjęcia z raportu (AI WEAK/BAD) – dobrane ręcznie, każde obejrzane
  ['2a0afc41-df18-4195-8210-1706a723da48', ['heritage-51']],  // Bassata Village – wioska, nie park rozrywki
  ['82f57486-d26d-4c12-8f91-a7fe30b00143', ['boat-1']],  // Ajman Marina – łódź w marinie, nie park rozrywki
  ['888d0ba6-5a0e-4034-92ac-fb12b9b673d1', ['heritage-51']],  // Hamriyah Heritage Village – fort i dziedziniec
  ['b5b3476c-8394-470c-9e99-4fbd99d67fc5', ['fishmarket-2']],  // UAQ Fish Market – targ rybny
  ['d12f3807-4bdb-4299-9fcf-0bebdcb2da8f', ['kids_indoor-1']],  // Orange Wheels Al Mamsha – sala zabaw
  ['d21c15c0-9125-4bb3-9fd6-acec460130e9', ['dam-1']],  // Fujairah Dam – tama w górach
  ['f7becb86-d864-4966-9cc3-5747c2ccbd98', ['dj-50']],  // Clay Nikkei After Party – DJ na tarasie
  ['c407ca9d-ee48-4b9f-a6b8-5ed8d1148289', ['bbq-60']],  // Logs & Embers NYE – grill na plaży
  ['7f330c0b-faad-4dd5-ac63-89e29f1e6821', ['dinner-1']],  // The Mayfair Affair NYE – kolacja
  ['ddfc1497-b85c-4266-b66b-06e6777166a3', ['dj-50']],  // Coco NYE – lounge z DJ-em
  ['c22e4757-b3c3-4aae-bf9c-bd9a3f33d11f', ['cookie_decorating-1']],  // Cookie & Gingerbread Decoration
  ['e4066a6b-1890-43cd-ab05-ff42f802d224', ['xmas-60']],  // Festive Village at Dubai Safari Park – wioska na zewnątrz
  ['29266187-33d7-435e-8def-32dd9f634b9b', ['xmas-74']],  // Santa Arrives on the Beach – Mikołaj
  ['b18e4ccf-6a75-4dd5-ae8c-203f28de43d2', ['santa-61']],  // Letter to Santa at Yas Mall – Mikołaj w środku
  ['d2d676db-6619-4510-b1bf-d5c70960da89', ['horseriding-1']],  // Winter Equestrian Camp – jazda konna
  ['ef86b45f-4b64-451e-a85a-edb019eb770f', ['kids_indoor-1']],  // Winter Camp at Reem Mall (Orange Wheels)
  // tester A 13.12: klub książki → książki i kawa (nie mężczyźni w galerii); wyścigi aut na Autodromie → tor (nie bolid F1 nocą); recital oud/kanun → oud (nie skrzypce); obóz golfowy dzieci → golf_kids (nie basen z kulkami); kolacja z sake → kuchnia azjatycka
  ['11fd37a8-a629-4966-8721-a7c896a20795', ['books-2']],  // Al-Bat'a (The Slow) – Milan Kundera, klub książki
  ['31c5d1f4-3949-4f6f-b5a2-43200110cfae', ['lm_p_autodrome-2']],  // NGK Spark Plugs Race Weekends (Dubai Autodrome)
  ['411b389c-ec2a-43ca-82e8-fc121068898b', ['arabic-2']],  // Emirati Recital Series (oud, kanun)
  ['4316b4a9-accb-4f50-9824-30179851b95c', ['golf_kids-50']],  // CH3 Winter Camp – golf dla dzieci 5–8 (The Els Club)
  ['0f6fb766-1a9e-4604-8532-41697c206fcc', ['dinner-11']],  // Sake Cellar Dinner (BOCA)
  // tester B 13.12: filmy w Reel/VOX (tytuł bez słowa film/screening) dostawały rzeźbę w galerii; garncarstwo – ceramikę; klub książki – książki; festiwal w Waterfront Market – halę targu
  ['6d0c10fb-0848-4637-ae27-ac5524f9c7d3', ['cinema_indoor-1']],  // Dune: Part Three
  ['bdd8b29f-5f88-458f-8751-9502aa48879b', ['cinema_indoor-1']],  // Avengers: Doomsday
  ['fbcc943e-7d3b-4dd2-a2a5-defcc620fcfb', ['cinema_indoor-1']],  // Home Alone (Big Screen Re-release)
  ['d613d980-f403-44a7-b72b-a684bb12c1ec', ['cinema_indoor-1']],  // Dune: Part Three Premiere
  ['79020d42-1bba-476a-a3a2-e0a474e67a52', ['cinema_indoor-1']],  // Marcel le Père Noël et le Petit Livreur de Pizzas
  ['b3279b16-2801-4429-8fbc-922a4a0c5fef', ['workshop-50']],  // Coil Method Pottery Workshop
  ['f6d88a9e-21e3-4768-aab5-3bfee051f20d', ['books-2']],  // Read, Reflect, Repeat
  ['f222dea8-171a-4cb5-a415-e22a7dcf4020', ['lm_p_waterfront_market-1']],  // The Festive Season
  ['78b81524-8a51-4a9c-b11b-f27d8939184e', ['paintball-90']],  // Action Park Dubai – paintball, łucznictwo (nie trawnik w parku)
  // 12.12.2026 przegląd czekających wydarzeń: zdjęcia dopasowane ręcznie (pula sport/biegi nie pasowała)
  ['2099c049-c9a3-4fc7-8e8d-99e2ce0a5632', ['cycling-60']],  // Al Salam Championship – Amateur Men (kolarstwo)
  ['def28199-e2a8-49a7-b6e7-c22d2743612e', ['cycling-2']],  // Al Salam Championship – Elite Men (kolarstwo)
  ['31c5d1f4-3949-4f6f-b5a2-43200110cfae', ['motorsport-1']],  // NGK Race Weekends – Dubai Autodrome
  ['95fc3b10-4979-43f2-9fce-d9196186f7bb', ['showjumping-1']],  // FBMA Ladies National Show – skoki
  ['e8ca65d1-fff9-4351-9363-622bdf3878fb', ['showjumping-1']],  // Al Forsan National Show – skoki
  ['2a505ecc-8f27-46c9-9d6a-90858449a5e4', ['cinema_indoor-2']],  // Reel Cinemas 24h maraton filmowy – kino, nie bieg
  ['7355ff06-508d-430f-8e0d-b64f0e403767', ['culture-2']],  // Roudhah Al Mazrouei – wystawa w galerii, nie wycieczka
  ['0bb28ef5-6950-48ae-9d26-7d80d597481b', ['kids_art-80']],  // Storytelling & Art Making (Manarat) – warsztat plastyczny, nie teatr
  ['304abfe8-8135-41b3-928d-87d676b69efb', ['dj-41']],  // Tom Higham – DJ przy basenie, nie koncert
  // tester A 12.12.2026: ogólna pula sport (stadion piłkarski sport-1, kort tenisowy sport-3, piłka 5-osobowa sport-51) przy wyścigach rowerowych, rajdzie pustynnym, bootcampie, smoczych łodziach
  ['339325c9-8bd3-4d05-94d5-042ab0e71726', ['mtb-1']],  // 11th Al Salam Championship – Desert Race (MTB, Al Qudra) – nie stadion
  ['c7a392fa-a501-47e7-b0d4-7b40f87dfb90', ['cycling-60']],  // Al Salam Championship – Women's Race (kolarstwo) – kolarka na czele, nie tenisistka
  ['86c192f2-e168-49db-87d1-90b035957d6b', ['desert-31']],  // Rahal Desert Crossing (Western Region) – wydmy, nie stadion
  ['583b9917-73a9-4495-aab3-3d64ae48f0da', ['fitness-1']],  // Bootcamp by Lions Sports (Corniche Family Park) – trening grupowy, nie mecz piłki
  ['e3c1de73-0ab7-4bc1-80dd-1415ecdb8853', ['watersports-2']],  // Dragon Boat Race (DIMC, Jebel Ali Beach) – wiosłowanie na morzu przy plaży; rowing-1 (ergometry w hali, widoczna marka) odrzucone 23.12
  ['07a2b408-68c5-4343-9411-f0698c0a726d', ['active-80']],  // Rock Skills Introduction (Fujairah Adventures) – wspinaczka, nie gitarzysta metalowy
  ['09bfc6b6-90ce-4512-b45c-009eaee649b6', ['trail_mountain-1']],  // Hiking Skills (Fujairah Adventures) – szlak górski, nie warsztat przy stole
  ['c04bf2d2-e001-4220-92f9-c8af46615d9f', ['carshow-80']],  // The Collectors Hub at DSF Auto Season (pokaz aut) – nie scena EDM z fajerwerkami
  ['ef8dcbd3-8cc0-4429-ba7b-8cfb685b6693', ['shelter-80']],  // Christmas Paws & Play (RAK Animal Welfare Centre) – psy ze schroniska, nie scena teatru
  ['13411461-a172-4f3b-94d8-6e2c41f0b340', ['orchestra-80']],  // Trees – Sam Green x UAE National Orchestra (NYUAD) – orkiestra, nie pusty dziedziniec kampusu
  ['b8bc818c-2943-4314-8909-31498792ef8e', ['festivals-1']],  // Winter Garden by Marjan (rodzinny ogród zimowy) – nie scena EDM z laserami (tester B 10.12)
  // tester A 10.12: wycieczki do Abu Zabi z odbiorem w Dubaju (miasto karty Dubaj – reguła rodzaju odrzuca zdjęcie z Abu Zabi)
  ['a7154d06-ef1e-48b4-8172-1a32e47c3444', ['lm_grand_mosque-14']],  // From Dubai: Full Day Abu Dhabi City Tour – nie górska droga
  ['9b835d60-638f-43e4-819b-68b6a8035ad4', ['lm_louvre-1', 'lm_grand_mosque-18']],  // Louvre & Grand Mosque Tour From Dubai
  ['20daaea4-bedb-4852-a6b0-c211fc24fea2', ['immersive-2']],  // The Fixies New Year Adventure (ToDA) – spektakl dla dzieci w sali cyfrowej, nie spacer rodziny nad morzem
  ['04acd033-2ac5-46a9-89cd-2fecbabfe4ee', ['concert-2']],  // Teacher's Thursday (Wanderers) – występ wokalisty, nie scena festiwalu
  ['2ba4aa36-3d98-4dcc-936b-a2a200204f32', ['festivals-1']],  // Winter Season – New Shahama (gmina AD, targ i zabawy) – nie scena EDM
  ['85ab39d2-04c7-401f-aceb-ea27018c1088', ['festivals-1']],  // Winter Season – Shakhbout City Square – nie scena EDM z laserami
  ['4b0b4404-d851-4e1d-98d7-b556dde5dc04', ['dj-51']],  // Bioxal at Bâoli (14:00) – DJ w dzień przy plaży, nie scena koncertu
  ['a648d8e1-7225-4a4f-99cb-1d1547d2937b', ['dj-51']],  // Sebastien Leger at Bâoli (14:00)
  // 9.12 środowy przegląd całej bazy (plansze): karty z zastępczym zdjęciem po kontroli AI i pojedyncze złe rodzaje
  ['1cf44007-333e-4588-90e0-41bdd8ff1ff0', ['coffeefest-70']],  // Coffee and Chocolate Event (Al Ain, park) – stoisko z kawą i czekoladą w parku (GPT 7.12, obejrzane)
  ['5b6ee20a-0312-4490-8ee6-40618f8ea8c8', ['community-1']],  // Texas Holdem (Poker) – gra przy stole, nie rzeźba w galerii
  ['1b4c0d0f-9f47-420f-b210-e24504c4035d', ['community-1']],  // Free Ludo Games – gra planszowa przy stole, nie latawce w parku
  ['35ecfe64-fc76-4a72-99a6-0698b37839df', ['kids-4']],  // Playnest Sensory Session (XPark Jr) – sala zabaw z basenem kulek, nie plaża
  ['bfbc4aa5-0f19-4413-b854-56c00fddc228', ['santa-61']],  // Beyond Frost & Wonder (Ibn Battuta Mall) – świąteczna wioska z Mikołajem w centrum handlowym, nie koncert
  ['3e0d21ad-7f8a-462b-b044-b6893093f5bb', ['kids_art-80']],  // Christmas Party at Gogo Village – dzieci robią świąteczne ozdoby, nie nocny jarmark
  ['e42eae0e-7797-4d47-b935-ac096bc6454c', ['theatre-82']],  // New Year Miracles – Children's Musical – noworoczny spektakl na scenie, nie spacer po plaży
  ['1b41df58-a360-4f90-becf-89c630b51276', ['lm_khorfakkan_amph-30']],  // Kuwaiti Samra Night – amfiteatr w Khorfakkan (jak inne koncerty tam), nie wokalista rockowy
  ['b20942f1-31a8-4bb1-9be8-55f956003ebd', ['arabic-60']],  // Rhythms of Tradition (Qasr Al Hosn) – muzyka tradycyjna, nie galeria
  ['1a7e59ef-6816-4434-9e2b-732fb3a3e833', ['arabic-60']],  // Rhythms of Tradition (Al Maqta Museum) – muzyka tradycyjna, nie wnętrze muzeum
  ['20787f35-20d1-41ee-ab6a-e919384ad2a6', ['lm_p_nhm_ad-30']],  // Yoga Beneath the Dinosaurs – prawdziwe zdjęcie Natural History Museum (szkielet dinozaura), nie plaża
  ['ae3c7f6d-2b87-4650-9b1c-910c19d971f9', ['dinner-11']],  // A Celebration to Share at Mekong – kuchnia azjatycka
  ['d8c223c7-68d8-4d91-8feb-d4386b4b82f1', ['dinner-11']],  // Spoons of the Season – lekcja gotowania kuchni tajskiej (Anantara), nie biuro
  ['3bb7320a-40cb-40c7-8f0c-0dc85c90b230', ['yoga-51']],  // Full Moon Gong Bath Meditation – medytacja w grupie, nie spotkanie przy laptopach
  ['597d6f4d-43d9-47b6-9602-56cbc3eafc8b', ['sportscreen-80']],  // Arsenal Fan Zone (Meydan) – kibice przed ekranem, nie ring bokserski
  ['f84aab0a-b9ce-4621-9c72-1b96fbaa6ba0', ['fitness-1']],  // Bootcamp (Lions Sports) – trening w plenerze, nie ring
  ['2bd34fff-aa93-480b-8e70-a9160b6009ef', ['concert-1']],  // Björn Again (zespół – hołd dla ABBA) – koncert, nie DJ
  ['8bf54c2b-d2af-416e-a4f2-a6cb9e90d88b', ['talk-1']],  // TEDx Al Falah Youth – wystąpienia na scenie, nie galeria
  ['b645768d-cc7d-4118-a870-6efcd0f88b54', ['talk-1']],  // Archaeology of the UAE Conference – sala konferencyjna, nie galeria
  ['c00bd5d4-502f-454b-bc19-879759968b2a', ['theatre-1']],  // Le Porteur D'Histoire (The Junction) – spektakl, nie galeria
  ['d566947c-c768-44c7-ad33-1fb095d147fc', ['yoga-51']],  // The Wellness Circle (ZOYA, Ajman) – zajęcia wellness w grupie; joga na plaży odpadła (brak morza), a zastępstwem była gra planszowa
  ['10f8fd9f-55d3-477b-b136-97ebd4bb95f0', ['nye-52']],  // Welcome 2027 at Vida Umm Al Quwain – fajerwerki nad plażą (bez wieżowców)
  ['9c72f3a7-4b31-4f3d-8c95-bf88758e26e1', ['chocolate-80']],  // Chocolate Creation Experience (Mövenpick Marjan) – warsztat czekolady, nie basen
  ['498f2532-67e0-4fba-9414-69d186e9c315', ['golf-50']],  // Abu Dhabi Championship 2027 (Yas Links) – turniej, a dostawał Topgolf nocą (tester B 9.12)
  ['0ec96c16-cb75-490b-b232-c591f8919c10', ['yoga-1']],  // Stillness Under the Stars (Anantara Mina, plaża) – joga i medytacja, a dostawała wydmy z samotną postacią (tester A 9.12)
  ['dd7e85c9-fe1d-4024-8324-351e768557b0', ['dinner-50']],  // 7.12 Winter Flavours by the Beach (Sharjah Ladies Club): stół na plaży, bez ludzi i alkoholu
  // 7.12 Bartosz: Kai Beach (Saadiyat) nie ma basenu – prawdziwe zdjęcia plaży Saadiyat (Julka) zamiast basenu z day passa
  ['f3305766-4d13-4d83-a8b8-4732ec56389c', ['lm_saadiyat-31']],
  ['b7b64cd6-4042-47dc-a7de-e0bc79b6aef8', ['lm_saadiyat-30']],
  ['9117a1eb-a823-468e-a2d5-20c10129cd7a', ['lm_saadiyat-31']],
  ['9247677c-9da8-4f7b-b6bb-0f998d914565', ['lm_saadiyat-30']],
  ['744dc045-75e0-4d0f-adb1-b72ad6331706', ['lm_saadiyat-31']],
  ['7ee5b391-31e7-45a1-a5d4-7918f6a75e71', ['lm_p_smccu-2']],
  ['b815c3f4-f217-4655-a164-3e3c9658a7e0', ['immersive-1', 'immersive-2']],  // Echoes of Japan w TODA (cyfrowa sztuka immersyjna) – zamiast sceny festiwalowej z laserami (tester B 7.12)  // Emirati Hospitality Experience (Dinner) w SMCCU – budynek centrum zamiast shawarmy z frytkami (tester A 7.12)
  ['0727d0e8-5f58-4dcf-9628-5568a43ff424', ['nationalday-50']],  // Eid Al Etihad (final day), Umm Al Emarat Park – 5.12: była ikonka zamiast zdjęcia
  ['8f143759-5067-46a8-ad4a-18733d8c85da', ['nationalday-51', 'nationalday-50']],  // Eid Al Etihad, Umm Al Emarat Park – inne zdjęcie niż karta obok
  ['2d58a344-44f7-421f-b594-ac8f8081cdff', ['musical_road-60']],  // Musical Road (6.12 GPT)
  ['2d6b7b2c-6cb9-4012-8826-592d8d2f7789', ['fun_run_park-60']],  // Fun Run at Al Wathba Park (6.12 GPT)
  ['615a9348-5b73-4700-bfe5-fb4a0e6fe9fb', ['runway-60']],  // FP Runway Show at Palazzo Versace Dubai (6.12 GPT)
  ['65bad5e5-28f7-4a9a-af27-b600c7a42e57', ['nye_italian-60']],  // New Year's Eve Italian Gala Dinner at Cinque Trattoria (6.12 GPT)
  ['6f2ce19b-581a-417e-8b71-671199cac60d', ['street_food_british-60']],  // British Street Food Night (6.12 GPT)
  ['7780c71c-6ab1-4222-8cbd-94059d1e36e0', ['dibba_coast-60']],  // Fujairah Sea View (Dibba coast) (6.12 GPT)
  ['97342bac-78ba-433a-a5b5-0405189b0c1c', ['orchestra_xmas-60']],  // UAE National Orchestra – Winter Concert: A Festive Evening with the Orchestra (6.12 GPT)
  ['a565fb7e-b3ce-4d19-a9eb-e511481a50fa', ['xmas_kids_party-60']],  // Christmas Festive Afternoon at XPark Jr (6.12 GPT)
  ['a969e8e5-bf49-429d-bb11-dacb108a1751', ['beekeeping-60']],  // Terra's Novice Beekeeping Course at Expo City Dubai (6.12 GPT)
  ['b39976a2-9b8b-42c4-b68d-6776ba6a1a49', ['rooftop_happy_hour-60']],  // Level 47 Happy Hour (6.12 GPT)
  ['d4a203fb-e9b9-42d5-b331-24f9928ab29f', ['xmas_lobby_sea-60']],  // Christmas Tree Lighting Ceremony (6.12 GPT)
  ['e6362e1f-d947-4c1e-934c-7bde4a03eb70', ['kathak-60']],  // Srijan – The Infinite Cycle of Creation (Kathak Dance) (6.12 GPT)
  ['ee09a799-2887-4169-a1a4-89f0eaedc02d', ['horse_racing-60']],  // Jebel Ali Racing – Saturday Race Day (6.12 GPT)
  ['c32141ca-273a-41d5-986b-894f9da02e18', ['day_pass-2', 'day_pass-1']],  // Drift Beach Dubai – 5.12 Aga: klub z basenem infinity, nie zatłoczona plaża (zdjęcie ogólne, nie udaje miejsca)
  // tester 5.12 (po sprawdzeniu photo-audit): karty, które po regułach wciąż miały złe zdjęcie
  ['cded4c15-8ff4-4163-8c60-5a5b4473114f', ['night_out-5']],  // Sunday All Star Night (Lucky Voice – karaoke) – nie plażowy lounge
  ['230683ef-f60c-45c4-b6e7-9d7e76e6d21c', ['theatre-50']],  // Knot / Just One Tile – taniec w Black Box NYUAD, nie kampus
  ['3cf05b0e-e81e-4f72-9d40-8becaa3f565c', ['theatre-40']],  // Face Aux Murs – cyrk w Red Theater NYUAD, nie kampus
  ['7311686c-af14-413f-b937-1663f22dc3f9', ['cycling-60']],  // Hudayriyat Women's Cycling – kolarka na czele na drodze przez pustynię, nie sami mężczyźni
  ['f3171b67-9c46-44c6-be9e-af66445d6e1c', ['xmas-51']],  // Wagyu, Fire & Mistletoe – świąteczna kolacja, nie arabskie meze
  ['83d6c337-f2b7-4a05-9732-14a2aa1d052a', ['xmas-74']],  // Santa's Arrival by the Beach (Anantara) – Mikołaj w saniach wśród palm, nie europejski jarmark (tester A 5.12)
  ['64717288-a088-421c-867e-59b13b76e510', ['theatre-40']],  // Cycles – Boy Blue (taniec w The Arts Center NYUAD) – scena, nie kampus (tester A 5.12)
  ['d4f89e03-a8f2-4011-84c0-5f4ec13f70f3', ['f1screen-60']],  // GP Abu Dhabi – pokazy w Buffalo Wings (Bartosz 4.12: było zdjęcie piłki)
  ['9b68b624-9229-48de-88bb-ebdf71f1af3e', ['golf-1', 'golf-50']],  // Meydan Golf
  ['893eeab1-e716-4d2a-a3fb-ffb691ac03c1', ['golf-50', 'golf-1']],  // Emirates Golf Club
  ['de593fb3-9bbf-462e-84e8-439339709ee8', ['golf-51', 'golf-1']],  // Al Zorah Golf Club
  ['7616215a-5a76-4a4e-b44f-8dad4d63fa0b', ['watersports-1', 'watersports-2']],  // Sira Khorfakkan – woda, nie ścianka
  ['031d648d-3c5f-4aaa-8134-fcbbf4759231', ['market-60', 'fishmarket-60']],  // Mina Zayed – stoisko z bliska (Bartosz 4.12)
  ['1e9f88b3-4235-421d-b6d5-56456db9d39b', ['fishmarket-60']],  // Ajman Fish Market
  ['87b6ce51-c716-4e5c-a15e-d86952cdd5c0', ['market-61']],  // Ripe Market
  ['683badee-78fd-4857-8958-007a665cc113', ['gaming-1']],  // True Gamers – gaming zamiast kolejki (Julka/Bartosz 4.12)
  ['58f40a05-9870-4c7c-9fac-9a54f8099d1e', ['lm_p_seaworld_yas_island-2', 'dolphin-80']],  // SeaWorld – bez flamingów z wężem (Julka/Bartosz 4.12)
  ['b99bc8bc-dcb9-4f93-8796-1b3a9ec58714', ['workshop-50']],  // Ceramics Studio Manarat – koło garncarskie zamiast leżaków (Julka/Bartosz 4.12)
  ['e118608a-964f-4dd7-b48e-9a34d89ad2f3', ['quiz_room-1']],  // TEPfactor – gry ruchowe w pokojach, nie ścianka (przegląd miejsc 4.12)
  ['e74526fc-ae5c-4906-9166-486ce528d0eb', ['bowling-91']],  // Central Yas Bay – kręgle i gry, a dostawało pole golfowe (było lm_yas-3)
  ['7f4ff6b3-df04-441e-9b41-7517bf797f5e', ['zoo-1']],  // Emirates Park Zoo – zoo zamiast fontanny (przegląd miejsc 4.12)
  ['c73a7995-0dec-47ea-8044-7580d74d2e56', ['ruins-1', 'heritage-1']],  // Hili Archaeological Park – wykopaliska zamiast fontanny (przegląd miejsc 4.12)
  ['d578dd42-e18a-41e7-b5e2-6718e81003dd', ['museums-1', 'museums-2']],  // Kalba Ice Factory (przegląd miejsc 4.12)
  ['b2022ba9-84c2-4eca-bc36-49791e1a8185', ['science_show-1']],  // Sharjah Science Museum (przegląd miejsc 4.12)
  ['6bec31a0-ff01-4832-9b59-e9f02a1ff839', ['golf-41']],  // Topgolf (przegląd miejsc 4.12)
  ['396c8a4e-3e8f-47f2-b957-bb49f0b1ed5a', ['lm_madinat-1', 'lm_madinat-2']],  // Souk Madinat – prawdziwy Madinat, nie europejski jarmark (przegląd miejsc 4.12)
  ['35bae0be-d310-4202-a375-3c16f3ef1244', ['cycling-60']],  // Al Qudra Cycle Track – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['125d8b6c-948a-46c8-ad12-9ac87a6ecf98', ['beach_lake-60']],  // Al Qudra Lakes – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['b237a4b4-a601-4275-a66b-17e24414211d', ['beach_lake-60']],  // Love Lake – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['29f6c88d-ac5d-46d7-b3d6-04592e903e16', ['mangrove-61', 'mangrove-60']],  // Mangrove National Park – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['791ff1ca-cf2e-4aec-b015-a2710a84fc9a', ['mangrove-61']],  // Khor Kalba Mangrove Centre – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['423f893a-426f-45fa-9589-bbc5f3c8be21', ['mangrove-60']],  // Umm Al Quwain Mangrove Beach – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['9f2ddb76-215e-4d83-875e-19ea07130526', ['wetland-60', 'mangrove-60']],  // Al Zorah Nature Reserve – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['9dd7def3-ea5b-45fb-bff9-669289909f3d', ['mangrove-61']],  // Al Zorah Mangrove Kayaking – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['13b64412-c7e8-4e62-8e3c-1ac78bff423a', ['desert_reserve-60']],  // Al Marmoom Desert Conservation Reserve – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['39867cb3-4d3e-4a6a-8c5d-558e320a7f27', ['coastal_park-60']],  // Al Gurm Corniche Park – GPT 4.12 (szare zdjęcia trawy wyłączone)
  ['c3bfa8b6-c61a-4124-88e2-26b2d4c9d5f7', ['mangrove-60', 'mangrove-1']],  // Eastern Mangroves boardwalk – kajaki w namorzynach (4.12 Julka: zdjęcie do zmiany, szara woda)
  ['ca5e557b-876b-4dae-bd9c-f2033dc534e6', ['mangrove-61', 'mangrove-2']],  // Kayaking the Eastern Mangroves – kajaki w namorzynach (4.12 Julka: zdjęcie do zmiany, szara woda)
  ['b77e3943-3824-4cf9-93d2-2a36cc18a5c2', ['science_show-1']],  // Gabby's Dollhouse Bubble Festival Stage Show (przegląd Home 4.12 po wyłączeniu family-3)
  ['228dea0a-baf3-4d93-8181-1327d02f5fa7', ['kids_indoor-1']],  // Madagascar Theme Party (przegląd Home 4.12 po wyłączeniu family-3)
  ['84bc3038-f017-411c-9b70-893eeed9d6ee', ['xmas-52']],  // Christmas Tree Lighting Ceremony (przegląd Home 4.12 po wyłączeniu family-3)
  ['b1fa44cf-7899-46af-92ea-4b154b098172', ['market-51']],  // Al Hamra Residences Festival – wieczorne stoiska z jedzeniem i światełkami
  ['d6d4e76a-6054-4097-98f9-db234e06e945', ['indian_dance-60']],  // Ramayana w Hili Oasis – taniec indyjski (dance-1 to salsa)
  ['6b82434d-bb9f-4404-b7a4-9f18ac0596df', ['bbq-60']],  // B&B Bites & Barbecue Night, Al Hamra Residence
  ['c6dfdbe5-bcfe-4d03-8164-3a9e33423cfa', ['arabic-60']],  // Arabic Music Night 2026 – oud, kanun i darbuka w majlisie (Bartosz 4.12: muzyk wyglądał europejsko)
  ['7cfad5c2-953a-425b-81ac-2a4209f3da23', ['arabic-60']],  // Arabic Music Night at TODA – oud, kanun i darbuka w majlisie (Bartosz 4.12: muzyk wyglądał europejsko)
  ['4fcd48b9-a639-432f-9666-469de8d4e181', ['snow-80']],  // Meet Santa & Snow Park at Ski Dubai – stok Ski Dubai, nie lobby hotelu (przegląd Home 4.12)
  // 4.12 GPT partia 2: karty bez pasującego zdjęcia (photoOff) dostają obejrzane zdjęcie
  ['69cd86d5-c5fc-4195-9da8-c9d1c8176047', ['exhibition-40']],  // Guggenheim AD – galeria rzeźby
  ['7bf067ce-c82d-4358-9276-d46627b1a2df', ['xmas-52']],  // Sofitel – choinka w lobby
  ['ac6dc233-20b2-46c3-8dad-85bc101ebc15', ['exhibition-50']],  // Sharjah Architecture Triennial – instalacja
  ['6590967c-744b-4824-9994-149e117cc06b', ['concert-51']],  // The Language of Love – koncert wieczorem
  ['e827091b-e278-460f-be7f-181c71426e90', ['waterpark-50']],  // Winter Splash Camp
  ['40e0eb9f-2ad7-46cf-af57-ed8d9539030c', ['happy_hour-51']],  // Afternoon Lounge Mika – marina o zachodzie
  ['3a65fc80-0f31-47e7-a0ce-87ca5ad9b807', ['golf_kids-50']],  // Al Ain Junior Open
  ['1b054777-a3d2-41fd-9eb5-463dae5f6935', ['golf-51']],  // Al Ain Men's Amateur Open
  ['67b52fb5-62f8-4de4-87dc-ceae1f076a48', ['golf-52']],  // Al Ain Ladies Amateur Open – piłka na tee
  ['4b1094c4-f8be-440c-8d73-a490e752b201', ['golf-52']],  // Arabian Ranches Ladies Open – piłka na tee
  ['86f70f93-17af-412b-9583-904dc8d828f8', ['concert-51']],  // Stephen Speaks – koncert
  ['db99e9cf-1277-4d25-bdf7-9c2b514eed64', ['brunch-53']],  // Shang Palace – kuchnia chińska
  ['e547beea-daa2-4ace-b098-7ba8eda6e2c2', ['brunch-40']],  // The Shucking Shed – ostrygi
  ['4958e9d0-b545-4b9b-9d64-f7df80b0dc24', ['brunch-53']],  // Dassai Sake – kuchnia japońska
  ['8b62547c-9901-4a2a-b7e5-03c3f4e43843', ['desert-50']],  // Sound Bath – ognisko wieczorem
  ['e6143600-50e1-4875-9ae3-e341e93386b9', ['lunch-50']],  // Business Lunch Al Ain – bez morza
  ['64006c7f-e77d-4da1-9d9d-9947728da72a', ['happy_hour-50']],  // Thirsty Thursday AD – pub, bez panoramy
  ['4d429a6c-4b80-47ea-af24-c4b42f42c85c', ['brunch-53']],  // Streets of Japan – kuchnia japońska
  ['68d761d3-9826-4a7d-b340-db664476bd22', ['brunch-53']],  // SHIO Sea Fu – sushi

  // 3.12 przegląd strony głównej (Abu Dhabi):
  ['ca441e59-3acd-413a-9760-493933804991', ['orchestra-80']],  // koncert orkiestry w Luwrze – orkiestra, nie puste schody
  ['3b2c8db3-ea8c-48ce-a1a8-f9105ae543fb', ['snow-1']],  // Meet Santa at Snow Abu Dhabi – śnieg (3.12 przegląd Home: był stół na plaży)
  // 3.12 przegląd wszystkich zdjęć z Home (Bartosz: „miałeś sprawdzić wszystkie”)
  ['cb9e3e0f-9ba0-40d7-b381-e26d835da58d', ['food-1']],  // Emirati and Arabic Buffet – arabski stół, nie wrapy z frytkami
  ['0f45d4b8-80be-44b1-a634-f107258a9f01', ['lm_p_abra_creek-1']],  // Creek Sightseeing Cruise – łódź na Creeku, nie mezze
  ['226c3c79-e324-45a2-b420-8bc81ff1854d', ['science_show-1']],  // Live Science Show (Tesla) – pokaz naukowy, nie taras Madinat
  ['a2bad64d-36fa-48e5-a745-8154fd7ed503', ['science_show-1']],  // Live Science Show in the 360° Hall
  ['ebadf8b1-696b-4f3b-81e4-2f76d47fce2a', ['santa-4']],  // Santa's Grotto at Wafi – choinka, nie świąteczne ciasto
  ['793f8cfa-b55e-4b32-9d8b-b149487fb225', ['painting-1']],  // Abstract Art of UAE – malowanie, nie dziecięce wycinanki
  ['8ff396b5-4f53-4b84-8d37-92ef686e236c', ['lm_yas_marina_circuit-1']],  // Race Weekend Free Lounge – tor Yas Marina, nie prototyp
  ['cce87b2d-d9cc-4d94-a1e5-e6d0e614f250', ['lm_yas_marina_circuit-1']],  // Race Weekend VIP Terrace at Ishtar
  ['b5d626d9-c842-4d37-bb7a-c767045e05f6', ['market-1']],  // RAK Eats Festival – nocny targ z jedzeniem, nie korytarz galerii
  ['6a05ba38-1ff3-4c52-9299-38dcedf7df80', ['food-1']],  // Arabian Theme Night – arabskie dania, nie tacos
  ['d9fbd787-00f6-4583-877c-dbd3f21d30e4', ['island_trip-60']],  // The World Islands – 4.12 Bartosz: zamiast zdjęcia z Wikimedia
  ['1017aa7c-f38c-4df6-bc18-38a6fd436103', ['creek_boulevard-60']],  // Marsa Boulevard (5.12)
  ['5f2d6e2a-7c0f-43a8-993b-2f3aecc25ee6', ['rooftop_cafe-60']],  // Roofline by DIFC (5.12)
  ['6e9f2d5e-ca23-4335-8d2d-561558b8130d', ['rooftop_dining-60']],  // ZETA Seventy Seven (5.12)
  ['03de5f18-1db5-4443-aa21-23980ae9b4e5', ['desert_cafe-60']],  // Hidden Desert Café (5.12)
  ['63bae767-ac00-46cb-80f3-3ebc449b72db', ['plant_nursery-60']],  // Green Trend Landscape & Mihbash Café (5.12)
  ['0d699ba4-f756-4c34-aa39-5b469006b364', ['ragas-60']],  // Aatmanaad - Inner Peace Through Ragas and Rhythm in Dubai (5.12 GPT)
  ['1582501d-4016-492b-9503-397e63939f5e', ['seafood_night-60']],  // Saturday Ocean Bounty Theme Night (5.12 GPT)
  ['299e23b4-3f71-4442-81db-516b157410c7', ['wellness_villa-60']],  // Private Wellness Villa (5.12 GPT)
  ['4bedc8f4-a3a8-4e8d-ae88-c94b644dbc60', ['desert_lunch-60']],  // Zuma Ras Al Khaimah Desert Pop-up Lunch (5.12 GPT)
  ['a054b132-f28d-48ac-a5a0-61bcf009cd0f', ['green_run-60']],  // Dubai Investments Green Run 2027 - 3KM and 5KM (5.12 GPT)
  ['a80b55d4-3a1f-421c-b961-03f06cf0b5c4', ['kids_emotions-60']],  // Bella's Big Emotion Playdate (5.12 GPT)
  ['aa59dc36-c63d-4429-8663-d47cb59a6cc6', ['sports_bar-60']],  // Double Shift Happy Hour (5.12 GPT)
  ['ce8a4558-f03b-48bd-9be2-3c9c2f3fd931', ['winter_camp-60']],  // Expo City Dubai Winter Camp (5.12 GPT)
  ['ede06b5c-531a-4f73-b8cb-7884e2ee8568', ['kids_run-60']],  // Fujairah Kids Fun Run 2026 (5.12 GPT)
  ['f0befb82-ba8a-47a1-95a9-2bb053807816', ['south_asian_buffet-60']],  // South Asian Night (5.12 GPT)
  ['1f4c18ca-f89a-4069-8139-ad184f3f7b93', ['dressage-1', 'horseshow-1']],  // Furusiyya, pokaz w ADREA (5.12)
  ['75f6cffa-b317-4697-9d20-4a1665a27757', ['family-50', 'nationalday-50']],  // National Day Family Festival, Lagoon Walk Mina Al Arab (5.12)
  ['a2f1a2a1-c338-4e51-8b8c-cb30ae4b19ea', ['kids_art_park-60']],  // 4.12: naturalne zdjęcie wystawy w parku  // 2.12 Bartosz: Children's Biennale jest NA ZEWNĄTRZ w Umm Al Emarat Park – nie sala galerii
  ['a21dd3ee-7219-4279-be99-6eb1ada1b07f', ['lm_burj_khalifa-19', 'lm_burj_khalifa-30', 'lm_burj_khalifa-31']],  // 2.12 Aga: Dubai Fountain – potrzebny pokaz fontann (prawdziwe zdjęcia z pokazem nocą)
  // 2.12 uwagi Julki
  ['1eaf3cf4-0c02-4938-aebe-531f1b9b26c0', ['lm_p_mohammed_bin_salem_mosque-1']],  // Mohammed Bin Salem Mosque (RAK) – prawdziwe zdjęcie z Wikimedia
  // 2.12: ogólne zdjęcia rodzaju (Bartosz: Julka i Aga nie będą w tych miejscach). Pliki z Canvy (467–471) dojdą po imporcie – do tego czasu ikonka
  ['8a46d8f0-4864-49e1-a706-a21dc9c87b11', ['tethered_balloon-40']],  /* 21.12: tethered_balloon-1 z Canvy odrzucone */  // The Dubai Balloon – balon na uwięzi (nie balon nad pustynią)
  ['d3419435-7245-42e9-b2de-0b4fe252027b', ['quiz_room-1']],  // Quiz Room Abu Dhabi – teleturniej, nie quiz w pubie
  ['7edfb67b-cfda-4ca4-9589-51317356ee6c', ['football_skills-1']],  // Manchester City Challenge
  ['6e59028c-fcb7-4638-9b76-717e02cc9506', ['flowerfarm-1']],  // UAE Flower Farm (RAK)
  ['cc900674-70b0-471f-a795-16487ce64709', ['safari-1']],  // Sharjah Safari – bez panoramy miasta (zoo-1 ma wieżowce)
  ['4b0c69d2-2b7e-47eb-affd-621b2dc9434f', ['lm_yas-3']],  // Bungee at Yas Bay – 8.12: bungee-1 to Dubai Marina z wieżami (nie Abu Zabi); do czasu prawdziwego zdjęcia widok Yas
  ['bf4c29e8-1999-45f0-8ea6-51dd1bed4ebf', ['flying-1']],  // ActionFlight RAK – lot mikrolotem nad wydmami i górami
  // golf: prawdziwe zdjęcie golf-2 (pole w Dubaju, bez gór); tunele do skoków: indoor_skydive-1 z Canvy (import 3:07 – do tego czasu ikonka)
  ['bc8c32c4-44c9-47d1-93d3-bd60426063d6', ['indoor_skydive-1']],  // iFLY Dubai
  ['e5e2e75a-ae07-4d56-ae38-90a9f75d30cf', ['indoor_skydive-1']],  // Yas SkyDive Arena
  ['a84e2b07-e986-4081-b2a5-349e38c34067', ['xmas-106', 'xmas-5']],  // Nutcracker Colour and Hot Cocoa Workshop – Aga: koło garncarskie nie pasuje; dziadki do orzechów przy choince
  ['b8ef7e38-85e6-466a-ac19-0bb4e01591e8', ['petting-80']],  // Children's Farm Sharjah – Aga: kury na pierwszym planie i panorama Dubaju; docelowo cropfarm-3 z Canvy
  ['efe471cb-e423-4700-9e8a-ca35241c09fd', ['petting-80']],  // Fili Petting Farm
  ['673192f9-469d-48f5-9598-8dfe5f8f96f9', ['shelter-80']],  // RAK Animal Welfare Centre – pies bez krat
  ['a5c2cfb0-573d-483f-aec6-e3327f2d447c', ['lm_p_dubai_safari-2']],  // Dubai Safari Park – słonie zamiast nosorożca
  ['cbd8a965-95c5-4dda-9f33-d95384d145fc', ['lm_jazeera_hamra-2']],  // Al Jazeera Al Hamra – widać wioskę
  ['ba49757a-ecfb-4b75-b120-dfcc79c88d24', ['cinema_indoor-1', 'cinema_indoor-2']],  // Snow Cinema – kino, nie zjeżdżalnia
  ['10af6295-a94d-48c2-8008-dadc47283de4', ['farm-1']],  // RAK Nature's Treasures – ogród/plener, nie sala muzeum
  ['e0e95d4f-8153-4afb-950c-a76f1f0dacaf', ['beaches-4']],  // Flamingo Beach RAK – bez gór
  ['5c569953-230f-439e-8067-da075b712612', ['lm_p_solar_park-1']],  // DEWA – park solarny, bez dziecka
  ['c4cc809b-83df-4838-a6fc-85ff03b67cc6', ['improv-1']],  // Love, Improvised (The Junction) – improwizacja (30.11)
  ['d8d22006-29a4-4d78-8623-eb6d5da9a984', ['theatre-1']],  // arabska sztuka teatralna, World Trade Centre (30.11)
  ['03bd20b0-38dd-43a4-9f4f-04cfdc9d0e07', ['ladies_night-6']],  // Her Table Gathering – kobiety przy stole na tarasie (30.11)
  ['12d00efb-637d-46b0-8442-6dd6bf8ada12', ['expo-1']],  // Connect Pop Up ADNEC – hala targowa (30.11)
  ['163fe664-0a3f-4154-97b4-169d49e94f62', ['nightlife-2']],  // Bongo's Bingo – scena z DJ-em i tłumem (30.11)
  ['2698106a-621f-436e-a94a-8b9d547761e7', ['brunch-4']],  // New Year's Day Lunch Mozaique – bufet hotelowy (30.11)
  ['2b3b4e93-db64-4767-8dcb-9f7786e61c84', ['market-2']],  // Ramadan Nights JLT – nocny targ, rodziny (30.11)
  ['35eb6532-27ab-47ad-abe4-edd5957234bd', ['lm_louvre_in']],  // Storytelling Tours – wnętrze Luwru (30.11)
  ['44239fcb-2ef4-4b66-98b5-fa4fcee95dbf', ['cropfarm-1']],  // Al Dhaid Agriculture Exhibition – uprawy (30.11)
  ['5ca055ed-cbe4-48ed-88a6-e0861d03d7f8', ['painting-1']],  // RISO Station – pracownia plastyczna (30.11)
  ['8229077f-5ddc-4c1f-bca1-bf8f537bfbd8', ['painting-1']],  // DIY Postcard Station – pracownia plastyczna (30.11)
  ['5cab8f05-2160-4d2e-9303-cc928f53f27b', ['culture-4']],  // Focal Point – galeria (30.11)
  ['5d0398e7-2d51-4550-aafc-aa9b38f2fe98', ['immersive-1']],  // Imaginary Future Show Krasota – sala z projekcjami (30.11)
  ['7fe756c4-5c98-4b84-b79b-71a44db3af00', ['immersive-2']],  // Imaginary Dubai Show Krasota – sala z projekcjami (30.11)
  ['703e2d61-6a1f-45a0-a569-0a3cf2e8f135', ['theatre-1']],  // Dreamspeak w The Junction – scena teatru (30.11)
  ['78a1213a-3f5f-4d10-b6e6-786f60b1d3ec', ['nye-1']],  // Dubai Shopping Festival – fajerwerki nad Dubajem (30.11)
  ['8c9142dc-3708-4669-a54b-d3f75c3ffe92', ['talk-1']],  // Why Do I Love Like This? – prelekcja (30.11)
  ['96e65fb1-6ec8-406e-870a-0d68bd842f72', ['nye-2']],  // Ajman Saray NYE – stół sylwestrowy, fajerwerki (30.11)
  ['a69070cb-11f7-4ffb-948d-af4bfdf290e1', ['theatre-2']],  // Miraculous Live Stage Show – musical na scenie (30.11)
  ['b3c86476-2b79-42ec-bdc5-c9c8f1a4f226', ['music-2']],  // Desi Fusion – koncert festiwalowy (30.11)
  ['bbda9dad-98b3-4511-a0d4-42775ca7954e', ['music-3']],  // Juan Musika Festival – koncert (30.11)
  ['bd31de13-7bd8-4e69-a52d-74433b4218be', ['fitness-1']],  // ActivateMe Festival – trening grupowy (30.11)
  ['bd33c8a3-f960-4ab6-851f-024f4f5e92fb', ['music-5']],  // Busking Bluewaters – muzyk z gitarą (30.11)
  ['1deb9a6f-5119-4edf-bc18-3699a545cea6', ['day_pass-3']],  // Bla Bla Dubai (JBR) – plaża z leżakami i wieżowcami (30.11)
  ['854b43dc-4779-4b74-b3bc-a8ffae3da5e6', ['lm_rafisah']],  // Al Khor Kayak – zapora Al Rafisah (30.11)
  ['c1f87478-2500-47a7-9cd6-a2a1ea26f1ef', ['parks-2']],  // Dolphin Park – park z trawnikiem i palmami (30.11)
  ['468be126-c222-4408-a4f6-cad6214f330e', ['kids_art-80']],  // La Fontaine's Fables camp – czeka na zdjęcie z Canvy (30.11)
  ['f6145b19-8f95-4578-9580-16061b41f21f', ['kids_art-80']],  // Little Elves Workshop – czeka na zdjęcie z Canvy (30.11)
  ['81b8af65-8340-4a26-a8a2-efc817cf4e81', ['sushi-80']],  // Sundown at Turtle Bay (sushi) – czeka na zdjęcie z Canvy (30.11)
  ['fa3053fc-4598-431a-878c-87b4857e2d44', ['sushi-80']],  // Kanpai Hours (japońskie) – czeka na zdjęcie z Canvy (30.11)
  ['764f4ac6-e3fa-44ec-88d0-e97563c41c6b', ['crab-80']],  // Thursday Crab Club – czeka na zdjęcie z Canvy (30.11)
  ['985b0d2d-a2c7-453b-b23a-454038afcd76', ['crab-80']],  // Midnight Crab Club – czeka na zdjęcie z Canvy (30.11)
  ['7553c09d-bbe3-4ca9-8d90-ee4506ca5cb0', ['desert_theatre-1']],  // Sharjah Desert Theatre Festival – czeka na zdjęcie z Canvy (30.11)
  ['894fa971-1439-4468-8971-580a641ec3a1', ['pizza_beer-80']],  // Pizza & Brew – czeka na zdjęcie z Canvy (30.11)
  ['315fcd0a-ca86-4555-b413-beac32a60889', ['lego-1']],  // czeka na zdjęcie z Canvy (lego-1) – do tego czasu ikonka (30.11)
  ['c95bc913-cd3b-44c0-b4ef-d2c578acf281', ['lego-1']],  // czeka na zdjęcie z Canvy (lego-1) – do tego czasu ikonka (30.11)
  ['de28ead0-7a9f-44a7-a9b7-54b4960199be', ['chess-1']],  // czeka na zdjęcie z Canvy (chess-1) – do tego czasu ikonka (30.11)
  ['f6427c77-4d34-4b56-b3ac-34efcf67f002', ['skatepark-80']],  // czeka na zdjęcie z Canvy (skatepark-1) – do tego czasu ikonka (30.11)
  ['688179de-cce8-4acf-bf7c-7d7af6953974', ['kids_art-80']],  // czeka na zdjęcie z Canvy (kids_art-1) – do tego czasu ikonka (30.11)
  ['04a5c899-51c1-4a39-ba32-d1b2bfbdfaf2', ['kids_art-80']],  // czeka na zdjęcie z Canvy (kids_art-1) – do tego czasu ikonka (30.11)
  ['10fbc772-0bb4-4c0c-83ad-1cbc795d5727', ['kids_art-80']],  // czeka na zdjęcie z Canvy (kids_art-1) – do tego czasu ikonka (30.11)
  ['19eb362a-d306-49b3-b5e7-2db5224db10e', ['weaving-2']],  // czeka na zdjęcie z Canvy (weaving-1) – do tego czasu ikonka (30.11)
  ['b6553531-747b-4534-84df-3a05f2ac557c', ['weaving-2']],  // czeka na zdjęcie z Canvy (weaving-1) – do tego czasu ikonka (30.11)
  ['0686576c-ad94-493b-b26a-2e34cdcd3e04', ['wreath-80']],  // czeka na zdjęcie z Canvy (wreath-1) – do tego czasu ikonka (30.11)
  ['64f22575-b561-4559-a239-493dfdc74577', ['improv-1']],  // czeka na zdjęcie z Canvy (improv-1) – do tego czasu ikonka (30.11)
  ['a70dc5ed-d842-43aa-b759-dc9f1b5c6cc3', ['improv-1']],  // czeka na zdjęcie z Canvy (improv-1) – do tego czasu ikonka (30.11)
  ['3735b58c-5a79-41ab-9576-be1850103d24', ['parade-1']],  // czeka na zdjęcie z Canvy (parade-1) – do tego czasu ikonka (30.11)
  ['fc5d2d67-4fd4-4d71-8693-c09027894d53', ['parade-1']],  // czeka na zdjęcie z Canvy (parade-1) – do tego czasu ikonka (30.11)
  ['3d445bb8-2824-49ee-8433-3a0c24c8f57a', ['triathlon-80']],  // czeka na zdjęcie z Canvy (triathlon-1) – do tego czasu ikonka (30.11)
  ['10c67c12-82d6-4cf1-aa64-6f05ebc3c992', ['chocolate-80']],  // czeka na zdjęcie z Canvy (chocolate-1) – do tego czasu ikonka (30.11)
  ['70f9ea87-dde6-4bfa-a7eb-3561bfa77457', ['chocolate-80']],  // czeka na zdjęcie z Canvy (chocolate-1) – do tego czasu ikonka (30.11)
  ['a2c0488f-a8ee-4042-aa65-a1b1fa84f67a', ['mtb-1']],  // czeka na zdjęcie z Canvy (mtb-1) – do tego czasu ikonka (30.11)
  ['b33ca189-4d37-4f01-8b31-93af61ff5e67', ['rowing-1']],  // czeka na zdjęcie z Canvy (rowing-1) – do tego czasu ikonka (30.11)
  ['ff56c7bf-b513-44b2-93ca-cbea41821e05', ['saluki-1']],  // czeka na zdjęcie z Canvy (saluki-1) – do tego czasu ikonka (30.11)
  ['b809dd87-914e-4b53-a585-31500be611d0', ['calisthenics-1']],  // czeka na zdjęcie z Canvy (calisthenics-1) – do tego czasu ikonka (30.11)
  ['022f7691-5353-4534-918a-5413f3a5eeda', ['walking_tour-1']],  // czeka na zdjęcie z Canvy (walking_tour-1) – do tego czasu ikonka (30.11)
  ['d2f30bd1-3718-47f1-a2bf-12eab7038682', ['walking_tour-1']],  // czeka na zdjęcie z Canvy (walking_tour-1) – do tego czasu ikonka (30.11)
  ['1477e1db-b0fa-48dd-a453-0d0f9b6f58d7', ['bee_garden-80']],  // czeka na zdjęcie z Canvy (bee_garden-1) – do tego czasu ikonka (30.11)
  ['8bdf228a-77ea-4b0a-b9be-a0318b43b137', ['music_camp-80']],  // czeka na zdjęcie z Canvy (music_camp-1) – do tego czasu ikonka (30.11)
  ['8d0dc0a1-e975-42c2-991b-2959a468c0f0', ['rafting-1']],  // czeka na zdjęcie z Canvy (rafting-1) – do tego czasu ikonka (30.11)
  ['b0b05d58-0931-42e6-9e1f-fb2ac0419d99', ['ropes-1']],  // 2.12: Adult Adventure Pass w Fudżajrze to park linowy (Fujairah Adventure Park), nie rafting w Al Ain
  ['8f9d6d1c-82fb-434e-8665-291eefc4bec3', ['rafting-1']],  // czeka na zdjęcie z Canvy (rafting-1) – do tego czasu ikonka (30.11)
  ['a02e6a7f-a3ac-4e82-9f2e-3d61c5a890ff', ['rafting-1']],  // czeka na zdjęcie z Canvy (rafting-1) – do tego czasu ikonka (30.11)
  ['1cfcb561-f3ef-4ca7-addc-4dabd7bb7c36', ['rafting-1']],  // czeka na zdjęcie z Canvy (rafting-1) – do tego czasu ikonka (30.11)
  ['cdf4fbbe-ac8f-49c9-aeb8-ee0a3bf0d23a', ['kidzania-1']],  // czeka na zdjęcie z Canvy (kidzania-1) – do tego czasu ikonka (30.11)
  ['d55b884c-1bb7-4adb-87f7-b6512bd126f9', ['kidzania-1']],  // czeka na zdjęcie z Canvy (kidzania-1) – do tego czasu ikonka (30.11)
  ['0bf12b17-83d6-46e9-9ddb-1ce9f092517a', ['falcon-1']],  // czeka na zdjęcie z Canvy (falcon-1) – do tego czasu ikonka (30.11)
  ['47a65c95-2066-43bf-b386-87e37f40ae26', ['rollerskate-1']],  // czeka na zdjęcie z Canvy (rollerskate-1) – do tego czasu ikonka (30.11)
  ['0c287570-5a1c-463e-ae45-aa19fc0eeb4d', ['carshow-80']],  // czeka na zdjęcie z Canvy (carshow-1) – do tego czasu ikonka (30.11)
  ['8e1c35ad-56a1-4bc7-9e3d-929a087f3cae', ['carshow-80']],  // czeka na zdjęcie z Canvy (carshow-1) – do tego czasu ikonka (30.11)
  ['56c582da-6cdc-4c7b-be1d-4032c15da8ae', ['carshow-80']],  // czeka na zdjęcie z Canvy (carshow-1) – do tego czasu ikonka (30.11)
  ['2987faab-e28c-40da-bba5-02b6c32f7d72', ['dragonboat-1']],  // czeka na zdjęcie z Canvy (dragonboat-1) – do tego czasu ikonka (30.11)
  ['cab8c08c-03fe-4513-9ace-536f0efdae54', ['powerboat-1']],  // czeka na zdjęcie z Canvy (powerboat-1) – do tego czasu ikonka (30.11)
  ['eba12564-03cc-41d0-b0e5-1307313f1f5d', ['powerboat-1']],  // czeka na zdjęcie z Canvy (powerboat-1) – do tego czasu ikonka (30.11)
  ['2d60f48f-ac8b-440a-aea1-38b5a84a671a', ['happy_hour-7']],  // Weekend Brunch Buffalo Wings – piwo i skrzydełka (30.11 – karty z ikonką)
  ['3dd16c36-0fd1-45a2-9f37-51a6e4ffb6bd', ['italian-1']],  // Bella's Late Brunch (Ciao Bella, Media One) – włoskie przy marinie (30.11 – karty z ikonką)
  ['5806d720-e595-490a-8be4-617cb82e2995', ['day_pass-2']],  // Delano Dubai – basen infinity nad morzem (30.11 – karty z ikonką)
  ['87f78776-fa49-4b1e-88b4-3b486c4d16a1', ['day_pass-1']],  // Taj Exotica The Palm – basen nad morzem (30.11 – karty z ikonką)
  ['a7d8db20-f4d0-46bc-9a35-58d3daaa4c15', ['day_pass_dubai-1']],  // Level 47 – basen z panoramą Burj Khalify (30.11 – karty z ikonką)
  ['29175c15-e8d0-4d52-849b-03111cc3a1d8', ['brunch-3']],  // Ocean Bounty Seafood Night – bufet owoców morza (30.11 – karty z ikonką)
  ['3b494fc7-752e-4f96-a2c7-917cd69db011', ['brunch-3']],  // Seafood Night Zest Al Ain – bufet owoców morza (30.11 – karty z ikonką)
  ['4c29a291-6dd6-4b21-bc8c-c65f1df94c67', ['brunch-3']],  // Seafood Night Ajman Hotel – bufet owoców morza (30.11 – karty z ikonką)
  ['be01a9df-5244-4a2a-891c-df724bb716cc', ['brunch-3']],  // Seafood Night The Market Hilton – bufet owoców morza (30.11 – karty z ikonką)
  ['39ba5a56-9be8-4b1f-b022-f2f46180d878', ['dinner-5']],  // Meet Your Meat Match Majdolin – szaszłyki i mezze (30.11 – karty z ikonką)
  ['4d651b23-1957-44ca-a2f1-58dd3c3fe250', ['brunch-4']],  // Journey of Flavors – bufet z kucharzami (30.11 – karty z ikonką)
  ['b137f1ff-75bb-4758-aea2-bf46710834d6', ['dinner-4']],  // Entrecôte Night – stek (30.11 – karty z ikonką)
  ['f3841500-4037-4957-a8e8-d9479ca3db49', ['dinner-3']],  // Sunset Dinner on the Beach Al Maya – owoce morza nad plażą (30.11 – karty z ikonką)
  ['6c3ab9ad-d348-409e-851b-6fb9e22d3713', ['happy_hour-5']],  // Foxy Hours Crafty Fox – pub z piwem (30.11 – karty z ikonką)
  ['e1b75605-8cf2-4166-9d78-ef2901283dc8', ['happy_hour-1']],  // Happy Hour Dubai Hills – toast przy barze (30.11 – karty z ikonką)
  ['b5ad0c4f-aeb0-4a63-a649-5d2ef5b8fef8', ['ladies_night-4']],  // La Vie en Rosé Surf Club – różowe nad morzem (30.11 – karty z ikonką)
  ['d1033c8e-ee94-4e12-8097-08827a46c465', ['night_out-6']],  // Ladies shisha Al Maha – lounge z sziszą (bez ludzi) (30.11 – karty z ikonką)
  ['f3c58035-304d-4c73-80cd-9a17dd27c1db', ['ladies_night-2']],  // Ladies Night Claw BBQ RAK – koktajle bez ludzi (30.11 – karty z ikonką)
  ['fc0bb7f1-ef8c-4f68-9190-693bf2483e79', ['ladies_night-2']],  // Papas Ladies' Night – koktajle bez ludzi (30.11 – karty z ikonką)
  ['6a28e660-b89a-4d0a-8b09-4efa4203d979', ['lunch-5']],  // Lunch Set Menu (kuchnia azjatycka) – dim sum (30.11 – karty z ikonką)
  ['8cf75e32-13fc-47aa-b6fb-257113df429a', ['lunch-1']],  // Business Lunch Vera Versilia – lunch biznesowy (30.11 – karty z ikonką)
  ['2f8edaef-3b8b-4cf6-9ab6-4072c081cc56', ['night_out-6']],  // Shisha With Mezzeh – lounge z sziszą (30.11 – karty z ikonką)
  ['66b82941-e9c1-480c-adab-a243b3956a18', ['happy_hour-8']],  // Overlook Wine & Charcuterie – wino i deska (30.11 – karty z ikonką)
  ['72d18785-2276-41b8-acc4-b857a941e6dc', ['cooking-1']],  // Pasta Masterclass – lepienie makaronu (30.11 – karty z ikonką)
  ['96ca965a-d0fd-446b-8bdb-e2488c61363d', ['salsa_ladies-2']],  // Salsa Social – 19.12: prawdziwe zdjęcie wieczoru salsy (Unsplash) zamiast ogólnej pary dance-1
  ['972d4364-1e7a-477f-bdd7-75d3587aebe2', ['dinner-3']],  // Dine & Drink Ajman Beach Hotel – kolacja nad plażą (30.11 – karty z ikonką)
  ['affd0f8e-28a0-4a78-b5e9-ee097d9aafbd', ['happy_hour-2']],  // Sundown Splash Al Maya – drinki na plaży (30.11 – karty z ikonką)
  ['b5a23c3f-ba61-4e83-81ff-135b1b3738df', ['happy_hour-5']],  // Moules Frites Belgian Beer Cafe – pub z piwem (30.11 – karty z ikonką)
  ['f6fbf9a8-a938-4e70-b6f4-0442193358ef', ['happy_hour-4']],  // Spritz & Sips Laguna Beach – spritz nad morzem (30.11 – karty z ikonką)
  ['4b5ee4aa-f44c-45ec-a834-f3c13a5e3218', ['talk-1']],  // 8.12: talk-50 wyłączone (Alpy na ekranie)  // tester 5.12: talk-2 niedostępne → dostawał robienie świec (workshop-51)
  // było: ['talk-2']  // Masterclass Mivan Makia – wykład (30.11 – karty z ikonką)
  ['813cb08f-c2d3-4b6c-ac29-5ebbf0ff4094', ['painting-1']],  // Paper Collage Workshop – pracownia plastyczna (30.11 – karty z ikonką)
  ['d5f4a8ec-7292-4030-8bc1-7ab7069ccbb1', ['talk-2']],  // Night School Jameel – wykład (30.11 – karty z ikonką)
  ['32c260fe-62c3-48d2-900e-d7d5bb868c27', ['expo-1']],  // Ataya Exhibition ADNEC – targi (30.11 – karty z ikonką)
  ['561178f5-9073-496a-8f17-736ce1f4d8fc', ['expo-1']],  // Sharjah Education Week – targi (30.11 – karty z ikonką)
  ['7383f66e-1b13-496f-9ad0-f546a9208dfc', ['talk-1']],  // Abu Dhabi Sustainability Week – konferencja (30.11 – karty z ikonką)
  ['8595aa44-084a-4e0c-a0dd-e26aed60942e', ['parks-60']],  // Polski Piknik – piknik w parku (tester A 5.12: family-3 wyłączone → dostawał sprzątanie plaży z wieżowcami)
  ['0238993b-1262-4536-8c69-607219ece872', ['expo-1']],  // Jewels of Emirates Al Ain – targi (30.11 – karty z ikonką)
  ['dd20472b-c1c1-4f34-be92-d3b95c8349d7', ['expo-1']],  // Jewels of Emirates Abu Dhabi – targi (30.11 – karty z ikonką)
  ['2166356d-4faa-4582-8275-5a77eb4b6a70', ['theatre-1']],  // Mohandis Al Thauq Al Aam – spektakl (30.11 – karty z ikonką)
  ['31562be5-c9b1-4f1a-b623-e81b7b478417', ['festivals-1']],  // Al Murabbaa Arts Festival – arabski festiwal nocą (30.11 – karty z ikonką)
  ['3eea7803-b7bf-4b4b-aac6-a31c24c09f62', ['immersive-2']],  // VR Quantum Dome – cyfrowa instalacja (30.11 – karty z ikonką)
  ['4d5e671b-749e-4e37-846b-8355c5e69612', ['cinema_indoor-2']],  // Ciné-Apéro – mała sala kinowa (30.11 – karty z ikonką)
  ['72ed3f56-cd27-418f-97ab-08605de93ac6', ['expo-1']],  // Middle East Cosmetics Show – targi (30.11 – karty z ikonką)
  ['8e208c6f-7cda-4c1b-b930-6d6f46185599', ['immersive-1']],  // Holly Jolly Holiday ARTE Museum – cyfrowe muzeum (30.11 – karty z ikonką)
  ['b645768d-cc7d-4118-a870-6efcd0f88b54', ['talk-2']],  // Archaeology of the UAE Conference – wykład (30.11 – karty z ikonką)
  ['ca1bd774-a10b-4dd9-aac9-6388120a8873', ['painting-1']],  // Book an Easel – malowanie przy sztalugach (30.11 – karty z ikonką)
  ['0038f5ea-505a-4dd4-bc93-969c96609560', ['lm_etihad_arena_in-1']],  // Disney's Encanto Live in Concert – wnętrze Etihad Arena (30.11 – karty z ikonką)
  ['9c097fec-dbe9-4ded-b6d5-710d58d5aabb', ['lm_etihad_arena_in-1']],  // Disney's The Lion King Live in Concert – wnętrze Etihad Arena (30.11 – karty z ikonką)
  ['a0240b60-9103-4c39-a83f-9611b91a33a8', ['lm_etihad_arena_in-1']],  // Disney's Frozen Live in Concert – wnętrze Etihad Arena (30.11 – karty z ikonką)
  ['15b5ff43-250f-4e64-9f24-4af98acf299d', ['santa-60', 'santa-4']],  // Santa's Secret Workshop – Mikołaj z dziećmi (30.11 – karty z ikonką)
  ['1672ace7-55e8-40f6-bcce-e45a3c5be3c7', ['science_show-1']],  // Tesla Science Show – dzieci i eksperyment (30.11 – karty z ikonką)
  ['3fb592c6-6302-4b8f-bfb2-5c9a81b40c02', ['festivals-2']],  // Chinese New Year – czerwone lampiony (30.11 – karty z ikonką)
  ['58e25761-3e1c-4460-97f8-c9939c6d9468', ['xmas-70']],  // Christmas at 261 Lawn & Terrace – świąteczny stół na dziedzińcu (30.11 – karty z ikonką)
  ['6598c402-7edc-42ba-8b3c-d13b5562928f', ['cinema_indoor-1']],  // Ciné-goûter – sala kinowa (30.11 – karty z ikonką)
  ['d69315f1-a896-429d-9cbb-25f1d718501b', ['xmas-72']],  // Christmas Tree Lighting Swissôtel – choinka w hotelowym lobby (30.11 – karty z ikonką)
  ['e12fb032-125c-48b8-b65d-df984f1f11ff', ['kids-4']],  // Boo Boo Laand – sala zabaw (30.11 – karty z ikonką)
  ['fb451528-75ed-4312-98d6-058dee9af117', ['xmas-1']],  // Christmas Day Jumeirah Golf Estates – świąteczny stół (30.11 – karty z ikonką)
  ['15a54ed4-432c-4479-81ab-58c119d752ce', ['droneshow-1']],  // Drone, lights and laser shows The Beach JBR – pokaz dronów (30.11 – karty z ikonką)
  ['1793a44c-baa7-4415-addf-fc7e031bac37', ['lm_p_al_shindagha_museum-1']],  // Sikka w Al Shindagha – dzielnica Al Shindagha (30.11 – karty z ikonką)
  ['40af3235-5a2e-4445-a255-427e9e542a9c', ['festivals-1']],  // Union Parade Sheikh Zayed Festival – arabski festiwal (30.11 – karty z ikonką)
  ['768b15d4-a312-456e-b66c-3b920be66b82', ['festivals-1']],  // Al Manama Festival – arabski festiwal (30.11 – karty z ikonką)
  ['af670346-2f19-44f2-8ce1-cf2da360b0e3', ['market-2']],  // Ramadan Nights Expo Sharjah – nocny targ, rodziny emirackie (30.11 – karty z ikonką)
  ['b1fbfa71-34fc-4ef0-bff8-71db5644859f', ['expo-1']],  // Arabian Travel Market – targi (30.11 – karty z ikonką)
  ['c8c6006b-eaa9-4954-b891-c4c65478114f', ['festivals-1']],  // Emirates Villages Festivals Masfout – arabski festiwal (30.11 – karty z ikonką)
  ['51919f00-7e5e-4f85-9169-cd4f14c922df', ['brunch-4']],  // Boxing Day brunch Mina's Kitchen – bufet (30.11 – karty z ikonką)
  ['8722d3fd-bd3b-4bee-bea3-94495f8bcd82', ['brunch-7']],  // Cirque de Cuisine Candyland – bufet deserów (30.11 – karty z ikonką)
  ['993ea95e-e223-4d8f-9834-7cd408c533ff', ['dinner-4']],  // Prime Boxing Day Prime52 Steakhouse – stek (30.11 – karty z ikonką)
  ['de4fac33-ae83-493e-9338-b01bd310557b', ['brunch-10']],  // Naughty Noodles Brunch – stół azjatycki (30.11 – karty z ikonką)
  ['fb1fbc54-78c3-47b9-bde6-13df1521e2ac', ['ladies_night-4']],  // Ladies Day Wet Cherry FIVE LUXE JBR – koktajle nad morzem (30.11 – karty z ikonką)
  ['17420a30-dd8f-456a-b04c-5b18e4133d90', ['expo-1']],  // Wa'ad Luxury Event – targi (30.11 – karty z ikonką)
  ['c5ebfc86-5c0e-4e6e-bff6-f7a645c15af0', ['market-3']],  // Ripe Market przy Grand Prix – targ rękodzieła (30.11 – karty z ikonką)
  ['0c4f5222-9e11-44fa-a2cf-18404a6123fd', ['orchestra-80']],  // Abu Dhabi Festival – muzyka klasyczna (30.11 – karty z ikonką)
  ['386f4e3c-509c-49e2-86e4-4b7e8f860f6b', ['music-1']],  // DYSTINCT1 NYE Concert – koncert festiwalowy (30.11 – karty z ikonką)
  ['3b3b2703-038d-49dd-9e19-97e59dd020a8', ['lm_khorfakkan_amph-30']],  // Koncert w Khorfakkan Amphitheatre – amfiteatr (30.11 – karty z ikonką)
  ['e1ef4108-d4ce-4a86-aadc-5df16bb3e96e', ['lm_coca_cola_arena_in-1']],  // Hala Mohanlal w Coca-Cola Arena – wnętrze areny (30.11 – karty z ikonką)
  ['fbc3ed68-a33d-43d9-9f1d-6087cf1f74a9', ['dj-2']],  // Indo Warehouse NYE Penthouse – DJ nocą (30.11 – karty z ikonką)
  ['18eedfd2-442c-4824-a7db-5f9916b651da', ['nightlife-3']],  // White Party Drift Beach – impreza na tarasie nad plażą (30.11 – karty z ikonką)
  ['65218c05-781f-4ab2-ba26-94ec7ea196da', ['darts-1']],  // Dubai Darts Masters – rzutki (30.11 – karty z ikonką)
  ['70ef0326-940c-4ccb-91aa-883935546df5', ['happy_hour-10']],  // Beşiktaş vs Galatasaray w sports barze – kibice w pubie (30.11 – karty z ikonką)
  ['7fb85e90-64cf-4c12-a7f7-4119a023f247', ['padel-1']],  // Padel Social – padel (30.11 – karty z ikonką)
  ['a45ed924-2cae-4177-8f98-7048acf84921', ['basketball-1']],  // Dubai Basketball – koszykówka (30.11 – karty z ikonką)
  ['b3b61c6a-f149-4ce5-bc0a-0b1e42014e36', ['basketball-1']],  // Dubai Basketball – koszykówka (30.11 – karty z ikonką)
  ['b72d2db7-b28b-41ac-a2ff-1c41d48bcfda', ['basketball-1']],  // Dubai Basketball – koszykówka (30.11 – karty z ikonką)
  ['e9a9591b-a9d2-492d-9d59-eba186cdfbda', ['basketball-1']],  // Dubai Basketball – koszykówka (30.11 – karty z ikonką)
  ['c56fcbae-d3e6-411a-9ff6-e1167a96b7a7', ['sport-4']],  // Jake Paul vs Doumbé – ring bokserski (30.11 – karty z ikonką)
  ['dc92c33b-22f7-4792-9ac4-7662d09eece6', ['horseshow-1']],  // Arabian Horse Championship Fujairah – pokaz koni arabskich (30.11 – karty z ikonką)
  ['11d073f8-67c8-46e0-a9a0-9cf6691e9a02', ['lm_p_jumeirah_mosque-3']],  // Jumeirah Mosque – prawdziwe zdjęcie meczetu (30.11 – karty z ikonką)
  ['d1014fc1-12fc-4f5b-96bb-6820697ce23d', ['boardgames-2']],  // Kefi Books, Board Games – gra planszowa (30.11 – karty z ikonką)
  ['6ed15171-5df9-48ff-b009-dcd0620950e1', ['lm_p_souk_al_bahar-1']],  // Time Out Market w Souk Al Bahar – budynek Souk Al Bahar (30.11 – karty z ikonką)
  ['2b89e75e-e98a-4fbb-b97d-f9b99230d650', ['beaches-2']],           // Mirfa Public Beach – spokojna plaża bez gór (Julka 29.11)
  ['c688a453-cacf-4211-b534-dabac30427cb', ['cropfarm-1']],          // Mazaraa Farm – bez wieżowców w tle (Julka 29.11)
  ['9b2015d7-f4d3-458b-b7ab-a2abad2d36c7', ['music-5']],             // Live Entertainment at Fresca Pool Bar – muzyk w barze, nie koncert na stadionie (Julka 29.11)
  ['170724c0-4f2f-475c-acba-10ab8bd0a707', ['day_pass-4']],  // Ladies' Day at The Lean – hotel bez plaży (AI 29.11)
  ['e91eb6af-d2f1-4e22-a14c-6adf1890097f', ['day_pass-4']],  // Day pass: Courtyard by Marriott World Trade Center – hotel bez plaży (AI 29.11)
  ['0bf8de25-2411-4941-af57-a5caf5e9d25f', ['dinner-11']],            // Lost in Shanghai (Hakkasan) – kuchnia chińska
  ['dd22361a-0264-4eef-b649-a21d08d413a6', ['dinner-13']],            // Taco Tuesday – tacos
  ['94558efc-fca6-4e01-aa21-d03e9f88b8c3', ['dinner-4']],             // Wagyu & Fries Tuesdays – stek
  ['94452f84-3d5b-47a5-b147-80c01ee7cec4', ['lm_p_etihad_museum-2']],  // Etihad Museum Winter Camp (Week 2) – prawdziwe Etihad Museum (było kids_indoor-1)
  ['6483a98e-924e-4719-b3af-8651474c4e53', ['kids-3']],  // Young Travellers' Trail (obóz w muzeum)
  ['cfe4be7b-6abe-46a1-860e-0f371e1308ab', ['zoo-1']],                // Wild Winter Camp w Dubai Safari Park – żyrafy na safari
  ['2b136d6b-ca50-4fb5-aea3-e9bd258356db', ['day_pass-4']],
  ['765d0318-e5ad-4d08-bfed-678dc5ceff8f', ['day_pass-4']],            // Vida Emirates Hills – pole golfowe, nie morze
  ['7295628e-c7ae-4407-a3f4-ec9ec16b94ad', ['day_pass-4']],            // Palazzo Versace – nad Creekiem, bez plaży           // Pool Day Access (hotel w mieście) – basen bez plaży
  // 7.12 Bartosz: żadnej karty z ikonką zamiast zdjęcia
  ['795fab6d-a63d-43a5-9e5c-f302b98b995a', ['naturekids-1']],  // Nature Tots at Terra Garden
  ['0c71dd8e-fe23-4cf5-900b-6271a65b3440', ['food-50']],  // Sole DXB Food Festival
  ['798b0580-90a9-41d7-86d3-4be29401cd24', ['xmas-2']],  // Winter Wonderland by Al Barari
  ['8af288df-a1ca-4cf2-b02f-7a5913ad63b6', ['dance_ladies-60']],  // Latin Jazz – zajęcia tańca latynoskiego tylko dla pań, nie saksofonista w klubie (tester A 8.12; było jazz-1, regres z 2.12)
  ['d5177548-c7b1-4d7b-940e-03655b79cbc3', ['sportscreen-80']],  // Fury vs Joshua Live Screening
  ['3c0a7119-7cf1-4d63-9637-43f81b254ba6', ['folklore-1']],  // Emirates Villages Festivals: Qidfa
  ['2b00c7b3-d20e-4574-9361-9076394139a9', ['concert-50']],  // Tamaas Festival
  ['3fb592c6-6302-4b8f-bfb2-5c9a81b40c02', ['lightfest-1']],  // Chinese New Year
  ['cc1db7cb-6147-40f1-860c-dbc197bd60b1', ['dibba_coast-60']],  // Abandoned Masjid Dibba – wybrzeże Dibby, do czasu prawdziwego zdjęcia meczetu
  ['c1f87478-2500-47a7-9cd6-a2a1ea26f1ef', ['parks-63']],  // Dolphin Park
  ['c96cb8d8-780a-4364-836f-a4bbd542ae42', ['ragas-60']],  // Hindu Temple Dubai – do czasu prawdziwego zdjęcia świątyni (30.12: jedyne wolne zdjęcie z Wikimedia ma kolejkę i barierki – wyłączone 3.12)
  // 8.12 słabe zdjęcia z kontroli AI – zamienniki obejrzane w powiększeniu
  ['6dc0f4f6-5cf5-4c2e-922e-27d1576c9134', ['exhibition-53']],  // Yusuf – Line As Witness (1x1 Art Gallery): biała galeria zamiast tramwaju
  ['f755dc52-9e71-4131-9d62-5746f4a13656', ['exhibition-40']],  // The Worlds We Carry (Firetti Contemporary): galeria z obrazami
  ['8aa7b28a-869c-4bf4-b6cf-55292c39e289', ['lm_heritage_village_ad-2']],  // Abu Dhabi Heritage Village: budynek wioski (Aga)
  ['f89c0c60-0d82-4889-9f66-fc043c0c2d4e', ['parks-51']],  // Al Majaz Waterfront: park nad laguną z fontanną (brak dobrego prawdziwego zdjęcia)
  ['3255e4c8-0042-424d-aa27-69c0a1edc839', ['cactus-1']],  // Cactus Farm Asimah: szklarnia z kaktusami (obraz rodzaju miejsca, Unsplash)
  ['167cf99d-32e9-4fa1-bc9e-b913061697ad', ['lm_p_al_hamra_golf-1']],  // RAK Seniors Open: prawdziwe pole Al Hamra zamiast wydm
  ['ebc51592-6ade-4f33-a706-5f2233836883', ['lm_p_zayed_national_museum-1']],  // Tracks Through Time (ZNM): cała łódź w muzeum
  ['ee6c2f55-bda1-4164-b3e8-c62f34587789', ['lm_p_zayed_national_museum-1']],
  ['954fd533-7bdf-4da7-bea8-432637062f02', ['day_pass_dubai-3']],  // Sheraton JBR day pass: basen z wieżami JBR/Marina
  ['119f033a-8a91-4b2e-815c-2c12ae2256c0', ['dinner-50']],  // NYE Pearl Garden, Fairmont Ajman: kolacja przy plaży (bez panoramy miasta)
  ['ab0b7d47-151e-4bda-8ee5-bb47b51ce47f', ['lm_p_alserkal_avenue-1']],  // miejsce Alserkal Avenue: ulica z galeriami zamiast kawiarni
  ['d1014fc1-12fc-4f5b-96bb-6820697ce23d', ['books-2']],  // Kefi Books, Board Games & Coffee: książki i kawa zamiast kolejki górskiej
  ['2b89e75e-e98a-4fbb-b97d-f9b99230d650', ['beaches-4']],  // Mirfa Public Beach: płaska plaża zamiast górskiej drogi (wadi)
  ['1b69373d-beb0-41c2-bd1f-8c74cd5a877b', ['market-60']],  // Masafi Friday Market: stragan z owocami zamiast nocnej ulicy z jedzeniem
  ['930ea6bb-af37-4547-80db-3aad6e87b305', ['immersive-1']],  // Christmas at Arte Museum: sala z projekcjami zamiast białej galerii z rzeźbą
  ['da0f07b0-3505-4579-a487-3fcb4b398eb9', ['droneshow-1']],  // DSF Light Show JBR: drony nad plażą zamiast plaży w dzień
  ['865dca14-64d2-4db2-8768-dd364247caa2', ['lm_grand_mosque-14']],  // Moon light show w Wielkim Meczecie: sam meczet z basenem (nie mamy nocnego zdjęcia) zamiast białej galerii
  ['ee161460-39ce-45e5-93e7-37153be385d1', ['xmas-70']],  // Gingerbread House Christmas Fun (Al Ain): piernikowy domek
  ['aa1a26b0-f5a1-4c72-bd7e-e7bf84f751b3', ['diving-80']],  // Deep Dive Dubai: nurkowanie zamiast ścianki wspinaczkowej
  ['d3b712b6-1cdd-46f2-af20-8b12e1d18959', ['beaches-5']],  // Al Bateen Beach: plaża z panoramą Abu Zabi zamiast prześwietlonego zachodu
  ['124e0e93-622f-4591-8d14-7061174c6fc8', ['parks-64']],  // Masdar Park: park z żaglami cienia zamiast pustego nieba z małym budynkiem
  ['b7f07333-9556-4c05-8fc6-47acf13ef1bb', ['beaches-5']],  // Al Bateen Ladies Beach: jw. (prześwietlony zachód wyłączony)
  ['bd4b1ae8-7916-4e1c-9164-5332e8cc60ee', ['lm_p_al_qasba-1']],  // Al Qasba: kanał z diabelskim młynem zamiast krzywego kadru z krzesłami
  ['833210a7-de38-4f17-95fd-8ecdee747585', ['creek_boulevard-60']],  // Marsa Ajman: promenada nad wodą z restauracjami zamiast pustego chodnika
  ['e7830f2b-65d3-482f-b7cc-062f90da3c4f', ['lm_p_dubai_aquarium_underwater_zo-2']],  // Dubai Aquarium: ostre zdjęcie akwarium zamiast rozmazanego
  ['7f4ff6b3-df04-441e-9b41-7517bf797f5e', ['lm_p_emirates_park_zoo-2']],  // Emirates Park Zoo (Abu Zabi): prawdziwe zdjęcie zamiast safari z panoramą Dubaju
  ['669abeb1-02b9-4e8a-bd14-31374f125189', ['mosque-1']],  // Bin Sultan Mosque (Masfout): mały tradycyjny meczet zamiast sali muzeum
  ['af6a20cd-bb08-432f-ae0e-9ade4bc49454', ['lm_p_abra_creek-31']],  // Abra Creek Crossing: abra z flagą zamiast samego nieba
  ['238dbcb9-2fe8-4ce9-b3b7-f6b91fc83f63', ['oasis-1']],  // Al Qattara Oasis: gaj palmowy z falajem zamiast ciemnego dziedzińca centrum sztuki
  ['e3517d5c-8215-4490-9fc7-73d9984dc83d', ['lm_p_hatta-2']],  // Hatta Wadi Hub: góry Hatta zamiast wybrzeża (w Hatta nie ma morza)
  ['7d51caef-5faf-4bfe-8954-b1e8cd72a1ce', ['mosque-1']],  // Aamnah Bint Ahmad Al Ghurair Mosque: meczet zamiast kolejki górskiej
  ['a5261d9b-0b12-48cf-9085-15dea6660e89', ['lm_p_mleiha_national_park-3']],  // Fossil Rock (park Mleiha): skalny grzbiet zamiast górskiej drogi
  ['f45115f5-0a58-4ec3-a77f-9bc6f096139e', ['fort-3']],  // Fili Fort: fort zamiast sali muzeum
  ['265c3b25-d417-4c4b-8e1c-67b9bc3fc9ab', ['classes-2']],  // Free Arabic Classes: grupa przy stole zamiast wykładu z Alpami na ekranie
  ['46f389a7-1ca9-4df4-9045-f3229723e998', ['ropes-1']],  // Sky Adventures
  ['396c8a4e-3e8f-47f2-b957-bb49f0b1ed5a', ['lm_madinat-30']],  // Souk Madinat Jumeirah (Julka)
  ['0c0480c5-ae1e-47d0-bd34-415ebf271778', ['lm_p_manar_mall_promenade-31']],  // Restaurant Village – prawdziwa promenada Manar Mall (Julka)
  // 9.12: nowe karty z nocy bez zdjęcia (zasada: żadna karta z ikonką)
  ['2cc7df6f-5c81-43d9-9ce0-5f0e208ce1fc', ['powerboat-1']],  // UIM XCAT World Championship – Round Two: katamaran wyścigowy
  ['254fd672-0d7b-4e7f-92d6-63d7d3a82e3f', ['xmas-61']],  // Boxing Day Chef's Brunch: świąteczny bufet (słowo „Boxing” dawało ring bokserski)
  ['a529ca8a-f6d9-4217-ba8a-e34e717207fd', ['lm_burj_khalifa-30']],  // Evening Quest Walk, Dubai Boulevard: prawdziwe Downtown wieczorem
  ['b89135ec-3bf5-47b8-ac91-f5f26c2d400f', ['cookie_decorating-1']],  // Cookie Decorating Workshop (ICD Brookfield): lukrowanie pierników (Unsplash)
  ['9eaf203c-99f0-49c0-bd93-7bb999a4fbb5', ['cheese_making-1']],  // Desert Nomad Feta-Style Cheese Workshop: domowy biały ser (Unsplash)
  ['96020b28-7ab0-4f6e-94b4-0c782a1c98bd', ['park_workout-1']],  // Strength & Core, Al Twar Park: trening grupowy na trawie, bez morza (Unsplash)
  // 9.12: dzielnica z pinezki zmieniła pulę zdjęć (widok miasta tylko w dzielnicach, gdzie jest prawdziwy) – 36 ofert obejrzanych;
  // tam, gdzie nowe zdjęcie nie pasowało do lokalu (plaża przy pubie, Burj Khalifa przy Palmie), zostaje zdjęcie sprzed zmiany.
  ['dfb9e5c0-01c8-478c-bdd0-60100741b3d0', ['happy_hour-30']],  // ENVY · Back For More? (Two-for-one beverages) – jak przed zmianą
  ['4ef9d434-13e9-454c-a639-356c15b7b6ea', ['happy_hour-52']],  // Bar du Port Dubai · BDP Sunsets – jak przed zmianą
  ['9a138062-f763-4611-beb7-2503b33da4f8', ['day_pass-3']],  // Bohemia Beach Club · Beach Day Pass (Fri-Sun, sofa setting) – jak przed zmianą
  ['a84a5832-f608-4dd3-8589-25124f55e235', ['day_pass-50']],  // Bohemia Beach Club · Beach Day Pass (Mon-Thu, sofa setting) – jak przed zmianą
  ['424dccfa-eb5a-44c7-9c84-faccf420dd6c', ['day_pass-50']],  // Drift Beach · Chic Wednesdays – jak przed zmianą
  ['22a6f658-104b-413b-bfea-49b846483dd6', ['happy_hour-80']],  // Cocktails by the Pool – jak przed zmianą
  ['7681d2e0-b883-4548-a80d-210a8c412c04', ['happy_hour-1']],  // Crafty Hour – jak przed zmianą
  ['17b630e5-e956-4dca-8236-86dfe13cee71', ['happy_hour-1']],  // ikandy ultralounge – jak przed zmianą
  ['2c6c7095-f62a-47d9-9248-75a0ae067f18', ['day_pass-40']],  // Daily Pool Pass with Viya Fit – jak przed zmianą
  ['9dc7045d-cf1a-4186-a29e-366105f41ccb', ['day_pass-40']],  // PJ O'Reilly's · Dip & Dine – jak przed zmianą
  ['f3db5956-457f-46b7-b795-5dc6fd2c7574', ['happy_hour-80']],  // Lucky Voice · Double Fun Happy Hour Thursday and Sunday – dobrane ręcznie
  ['0cac2513-a630-4bdb-8577-1659f0e4d7fa', ['happy_hour-1']],  // Lucky Voice · Double Fun Happy Hour Tuesday, Wednesday, Frid – jak przed zmianą
  ['03fcb784-5b69-4b73-98e2-a9ad38ba38b3', ['happy_hour-1']],  // Armada Bar & Urban Eatery · Extended Happy Hour – jak przed zmianą
  ['cf34e1de-a2d1-4bf8-a76a-8c37d048e41e', ['happy_hour-8']],  // The Black Sheep British Gastropub · Extended Happy Hour – jak przed zmianą
  ['5e1e5d5c-f8e5-46fb-87a6-9fafc9d995ef', ['happy_hour-1']],  // Mama Zonia – jak przed zmianą
  ['d6b164b6-48aa-42a5-98a9-aebc5edcadc0', ['happy_hour-80']],  // The Rose & Crown Dubai · Happy Hour – jak przed zmianą
  ['40a3ba08-f7e3-484f-90ac-e6ce230867f4', ['happy_hour-9']],  // Revo Cafe – jak przed zmianą
  ['0fd7a51b-7692-4a87-849f-2617db2eda3a', ['happy_hour-7']],  // The Tap House - Club Vista Mare · Happy Hours – jak przed zmianą
  ['ad49e5a2-c675-4e32-83e1-801daa2e3271', ['happy_hour-80']],  // Mosaico · L'ora d'Oro Golden Hour Special - Solo Aperitivo – jak przed zmianą
  ['05ad1646-d54a-4445-ab7e-ebe6e819b6b0', ['day_pass-60']],  // Kempinski Central Avenue Dubai – jak przed zmianą
  ['15b3bcb9-5b2c-4d02-891b-6513f05ecda7', ['day_pass-60']],  // Khalidia Palace Hotel Dubai · Pool Daycation Access – dobrane ręcznie
  ['834c2929-9a95-48dd-acea-429577f3646e', ['day_pass-40']],  // Poolside Staycation – jak przed zmianą
  ['ba08398e-ccbc-4951-8038-4de0c8ae9b8f', ['day_pass-50']],  // Gigi Rigolatto · Private Beach Sunbed – jak przed zmianą
  ['e3ace58c-26d7-49bb-95c9-f83eb965fa2a', ['happy_hour-1']],  // Melrose Bar & Lounge · Producer's Sundays – jak przed zmianą
  ['32ab0874-e09a-4a34-971a-0fac30ed60b3', ['day_pass-50']],  // Serpenti Beach Club day pass – weekdays (fully redeemable) – jak przed zmianą
  ['b24caa82-7edf-41a8-94d4-471afbaba25d', ['day_pass-5']],  // Serpenti Beach Club – jak przed zmianą
  ['e184a65d-d32b-4405-ba5b-c0825a328d8b', ['happy_hour-80']],  // Fi'lia · Spritz O'Clock – jak przed zmianą
  ['37dc41e6-20f5-4a7a-9b05-fb979fcbfcd4', ['happy_hour-50']],  // Distillery Gastropub Souk Al Manzil · Sunday Afterhours Happ – jak przed zmianą
  ['4ed854a3-f3c8-4bb3-85d6-aae7b8a2d1ff', ['day_pass-4']],  // Resort Beach & Pool · Weekday Beach & Pool Pass – jak przed zmianą
  ['6386e8e7-814c-428b-9809-1712fb9a5d89', ['day_pass-40']],  // Resort Beach & Pool · Weekend Beach & Pool Pass – jak przed zmianą
  ['1b93de52-8f41-4c54-b478-8ab1d1409424', ['brunch-1']],  // Sunlit Christmas by the Sea (Shore House, Ritz-Carlton RAK) – dzienny brunch przy plaży: stół z owocami morza i morze w tle (xmas-1 to nocna kolacja we wnętrzu)
  ['636d231e-2fc5-4076-b0f8-78921a34538e', ['lm_ain_dubai-32']],  // Dubai Marina Dinner Cruise – wieczorny rejs z widokiem na Ain Dubai: oświetlone koło nocą znad wody (lm_marina-30 było dzienne)
  ['e5a2e2ec-0057-41d0-80e2-3fe7292768ec', ['lm_marina-7']],  // Dubai Marina Two-Hour Yacht Tour With Dining – statek z jadalnią w Marinie zamiast samej panoramy
  // 10.12 nocna praca: zdjęcia wycieczek (Day Trips) – rejs → łódź, safari → wydmy/obóz, Abu Zabi → Abu Zabi
  ['052d8645-4084-4e63-ae37-27cafc6b537e', ['lm_marina-5']],  // Private Luxury Yacht Cruise in 35FT – rejs jachtem: jachty w porcie zamiast samej panoramy Mariny
  ['0c830326-38e0-40bc-be95-a35467f61648', ['lm_p_abra_creek-4']],  // Dubai Creek Luxury Dinner Dhow Cruise – drewniane dhow na Creek zamiast pustego nabrzeża z abrami
  ['11c1c735-678b-4ef5-9588-6ba05796436e', ['sailing-2']],  // Unique Sailing Boat Cruises in Dubai – żaglówka na wodach Dubaju zamiast panoramy bez łodzi
  ['14229276-b233-4a6b-9a2b-476119a772c9', ['desert-81']],  // Caravanserai Desert Dinner – kolacja w obozie na pustyni (nie dune bashing)
  ['2f749fff-8a91-47e7-8ca4-4bd44a458cc5', ['desert_reserve-60']],  // Morning Heritage Safari Al Marmoom – rezerwat z oryksami zamiast tego samego zdjęcia auta na wydmach
  ['331e5c05-a483-4400-96d4-2d4dc91133dc', ['desert_reserve-60']],  // Exclusive Desert Experience (Dubai Desert Conservation Reserve) – rezerwat z oryksami
  ['34958332-8732-4364-aadc-c47e1f6b7a0a', ['mangrove-61']],  // Kayak in Dubai The Palm – kajaki zamiast deski SUP i skutera
  ['3593449e-9ba8-4f6f-8477-e689e9f90fab', ['desert-3']],  // Red Dunes Safari, Sandboard & Camel Ride – karawana wielbłądów na czerwonych wydmach
  ['37014548-093a-4df6-98f8-767cbb7db75e', ['desert-80']],  // Evening Heritage Safari Al Marmoom – obóz na pustyni o zachodzie słońca
  ['3d4b52ae-8ca9-4f2c-ad96-fa4657787e8a', ['lm_marina-7']],  // 90 Mins Guided Sightseeing Boat Tour (Marina) – statek wycieczkowy w Marinie zamiast nabrzeża bez łodzi
  ['3ff79d69-d063-44a3-bf01-3ea7cb313351', ['lm_marina-6']],  // Fishing Trip Boat Tour – łódź na wodzie Mariny zamiast nabrzeża
  ['4f5b1ee5-f559-4f65-8f76-e47936b6806e', ['desert-50']],  // Sahara Desert Oasis Dinner Without Dune Bashing – wieczorny obóz z ogniskiem (bez jazdy po wydmach)
  ['5cb2a3a1-f985-4a15-ad14-e217b119b68a', ['lm_marina-3']],  // Dubai Marina Three-Hour Yacht Tour with Lunch – jachty w Marinie
  ['636d231e-2fc5-4076-b0f8-78921a34538e', ['lm_marina-7']],  // Dubai Marina Dinner Cruise – rejs: statek wycieczkowy w Marinie (zasada nocnej pracy 10.12: rejs → zdjęcie łodzi; Ain Dubai nocą nie pokazywało łodzi)
  ['6a84175e-6272-4b0e-ae57-7f5dc4f2c4a8', ['lm_marina-5']],  // 2 Hour Yacht Tour in Burj Coastline – jachty w porcie
  ['89920ab9-b3bd-4c40-af1b-84b1e01c5aaa', ['speedboat-1']],  // Black Boats Atlantis Tour – rejs motorówką zamiast widoku Palmy z góry
  ['9a70bb1a-b52f-4351-bb59-c1bdf2ab6be8', ['lm_marina-5']],  // Dubai Harbour Superyacht Experience – jachty w porcie
  ['a3445e35-7bb3-47d0-8533-b3aeed1bc270', ['speedboat-1']],  // 75-minute Yas Island Sightseeing Boat Tour (Abu Zabi) – łódź bez panoramy Dubaju (lm_yas-1 wyłączone: wymyślony budynek)
  ['b87a9bdc-38ef-44db-b1c7-8f48cd079741', ['desert-34']],  // Overnight Red Dune Desert Safari – nocny obóz na pustyni
  ['e6f0f73b-fae0-45b5-920a-c2c264fd8dba', ['speedboat-1']],  // Xclusive Yachts Speed Boat Tour – motorówka zamiast panoramy Mariny
  ['eb2cd326-6814-4d17-9a18-27295b2efb25', ['lm_creek-2']],  // Creek Sightseeing Cruise (Al Seef) – łodzie na Creek zamiast pustego nabrzeża
  ['f606c77d-58cb-4f61-8da0-a1bc421d29f6', ['desert-51']],  // Morning Desert Adventure – terenówki na wydmach za dnia (różnorodność, nie to samo zdjęcie co 14 innych safari)
  ['fc646210-de06-4560-9f3e-b2e6fd3ff4ed', ['lm_creek-30']],  // Pirate Ship Cruise (Dubai Creek Harbour) – łodzie na wodach Creek zamiast pustego nabrzeża
  // 10.12 nocna praca: zatwierdzone wstrzymane wycieczki
  ['14885aa6-cf4b-467a-a286-91edc2f87dd4', ['lm_al_fahidi-1']],  // Private Traditional Dubai City Tour – stary Dubaj (Al Fahidi) zamiast Downtown
  ['2c8841e2-5d75-4ba0-82f5-da9ead473fcb', ['desert-3']],  // Sunset Camel Safari – karawana wielbłądów na wydmach
  ['3f3b4b24-b13a-4083-b3d2-4eb8ae99ba55', ['lm_marina-7']],  // Dubai Marina Royal Dinner Cruise – dhow w Marinie zamiast nabrzeża bez łodzi
  ['973e6854-386c-4e95-85f3-6c515460e536', ['desert_reserve-60']],  // Royal Shaheen Falconry Safari (Dubai Desert Conservation Reserve) – rezerwat (falcon-1 to szpital sokołów)
  ['b6dccbb5-4245-43fc-a285-830e8a253038', ['lm_creek-2']],  // Golden City of Dubai (Bastakiya, Creek) – łodzie na Creek zamiast górskiej drogi (Hatta)
  ['e377af3b-6a4b-4664-83b3-755546d45bfb', ['lm_marina-6']],  // Dubai 1-Hour Marina Ain Cruise – łódź na wodzie Mariny
  // 10.12.2026 (kontrola czwartkowa): nowe wycieczki z board-tours – zdjęcia obejrzane przed zatwierdzeniem
  ['57a86448-20fa-471e-b872-2c18d9da4ef2', ['lm_marina-33']],  // Sunseeker Superyacht Experience (Dubai Harbour) – jachty przy nabrzeżu; inne niż lm_marina-5 przy Dubai Harbour Superyacht Experience
  ['9ce1110c-5193-49f5-ad9b-e3b7835c5ed4', ['lm_p_wadi_shawka-2']],  // Al Ghail Mountain Tour by 4WD (RAK) – szutrowa droga w górach Wadi Shawka (RAK), nie górska droga z domyślnego daytrips-1
  ['4a2fd5c4-71d4-451b-ac74-8ab8bd8fd5d4', ['quad_bike-1']],  // Yamaha 90 CC Quad Bike (Szardża) – quad na wydmach z daleka, bez twarzy (Unsplash)
  ['48e6e9f1-fe39-455e-82ba-ca8cdbeb92c8', ['desert-35']],  // Ras Al Khaimah Desert Safari, BBQ Dinner & Shows (Bassata) – wieczorny obóz z latarniami (desert-80/81/34 już przy innych safari)
  ['a8f11ac3-fc31-4c15-90aa-0ffe2e982876', ['desert-82']],  // Jeep Wrangler Self-Drive Desert Safari (RAK) – terenówki pod czerwoną wydmą (inne niż desert-51 przy Morning Desert Adventure)
  // 10.12.2026 kontrola czwartkowa: przypięte obejrzane zdjęcia starszych zatwierdzonych wycieczek (każda wycieczka ma wpis PHOTO_PICK); podobne karty rozróżnione
  ['1009f999-2304-4d94-91e9-c337255990ba', ['daytrips-80']],  // Wadi Adventures (RAK) – skaliste góry i pustynia, jak dotąd
  ['14f0264f-b01b-4526-9155-5cb73f46485d', ['speedboat-1']],  // Luxury Speed Boat Tour by The Black Boats – motorówka, jak dotąd
  ['32f0726a-27d1-42d5-8d46-027bbc2926b6', ['daytrips-61']],  // The Fort – Lisaili Desert Experience – terenówka na wydmach, jak dotąd
  ['f4b75363-70f3-493e-9b67-6f51a149d49e', ['daytrips-61']],  // Morning Desert Safari (dune bashing, sandboard, wielbłąd) – terenówka na wydmach, jak dotąd
  ['168adf60-ab54-4adc-8de3-6072bfe295f4', ['desert-33']],  // Desert Safari & BBQ Dinner with Starlit Show – wieczorny obóz (zamiast daytrips-61 na 7 kartach)
  ['38a7e1c7-f0f7-4c24-bb96-e0a89d0f8f93', ['desert-51']],  // The Ultimate Safari Experience & BBQ Dinner – terenówki na wydmach (zamiast daytrips-61; daytrips-3 wyłączone)
  ['7fe471b2-5061-4dcc-99e0-67dd0c350fab', ['camel-81']],  // Premium Red Dunes Safari with Camel Ride – przejażdżka na wielbłądach o zachodzie (zamiast daytrips-61)
  ['990b6527-a64a-47d5-b387-10d175500ba5', ['desert-83']],  // Evening Desert Safari – wydma o zachodzie słońca (zamiast daytrips-61)
  ['e0da0c0e-0bf1-4020-9f5c-e1412b8fcd75', ['daytrips-61']],  // Red Dunes Desert Safari, Dune Bashing, Shows – terenówka na wydmach, jak dotąd (daytrips-2 wyłączone)
  ['1fc5585c-d86e-4268-ad75-2629af6c376e', ['lm_grand_mosque-14']],  // Hop On Hop Off Tour Of Abu Dhabi – Wielki Meczet, jak dotąd
  ['62f8042b-efc7-44e0-89b3-0d512354e176', ['lm_grand_mosque-18']],  // Private Highlights of Abu Dhabi – Wielki Meczet, jak dotąd
  ['274fd266-d6b5-4455-8b1c-0c698474b871', ['lm_downtown-30']],  // Private Highlights of Dubai City Tour – Downtown (inne niż Big Bus)
  ['a359866d-bd1a-4323-8f47-dc8de90c73ee', ['lm_downtown-32']],  // Dubai Hop On Hop Off Tour by Big Bus – Downtown z góry, jak dotąd
  ['a03700d2-733e-4782-9af2-7127b3b1ab93', ['lm_burj_khalifa-34']],  // Modern Dubai City Tour – Burj Khalifa, jak dotąd
  ['e4828e41-31e7-4af1-bbb7-7f468db4c027', ['lm_burj_khalifa-33']],  // Dubai City Tour With Blue Mosque And Burj Khalifa – Burj Khalifa za dnia (inne niż Modern Dubai City Tour)
  ['2af1e080-46a3-4f49-8be6-8469a140c2ab', ['lm_yas_marina_circuit-1']],  // Yas Marina Circuit Venue Tour – tor nocą z hotelem W (lm_yas_marina_circuit-13 miało banery z logo ADNOC)
  ['49bf657e-6c9b-4878-ac41-2605485c8a20', ['balloon-1']],  // Rising Sun Hot Air Balloon Ride (RAK) – balony nad wydmami, jak dotąd
  ['58db8e2d-285a-4aba-b6d7-68b1ab1e4d8d', ['lm_p_al_ain_oasis-2']],  // Private Al Ain City Tour – oaza Al Ain, jak dotąd
  ['5ed3c9ff-c04f-4e42-b1a6-04159bdb1911', ['lm_p_al_qasba-1']],  // Hop-On Hop-Off Sharjah – Al Qasba z kołem (inne niż Private Sharjah City Tour)
  ['f7c52c33-b080-40f2-a4ce-0bb56a84a1f7', ['lm_p_heart_of_sharjah-2']],  // Private Sharjah City Tour – Heart of Sharjah, jak dotąd
  ['624f915c-fbf6-4533-8f69-a0e0f8e02d1b', ['camel-5']],  // Guided Camel Farm Tour – wielbłąd na farmie, jak dotąd
  ['62569975-f936-487e-b669-bcb6bf704b8f', ['lm_p_mleiha_national_park-2']],  // Archaeological Tour (Mleiha) – grobowiec w Mleiha, jak dotąd
  ['d919f773-e786-4925-9d6b-2d116f1b81d2', ['lm_p_mleiha_national_park-3']],  // Valley Of The Caves Tour (Mleiha) – skała Mleiha, jak dotąd
  ['68bc44f0-3354-40ee-9a1d-01de9ab65364', ['desert-30']],  // Big Red Adventure Tours: Dune Buggy – wydmy, jak dotąd
  ['6a23182b-335e-42dd-88af-034fc675bf37', ['lm_al_fahidi-8']],  // Private Authentic Dubai Food Tour – kawiarniane ławki w Al Fahidi (zamiast lm_al_fahidi-1 na 4 kartach)
  ['6ad6709b-20da-4464-acbf-1f2fc3dec906', ['lm_al_fahidi-13']],  // Story of Dubai Tour – uliczka z wieżą wiatrową w Al Fahidi
  ['be1d0d80-aa2c-4743-99b5-34e8f28b9fe1', ['lm_al_fahidi-3']],  // Dubai: Half Day Morning City Tour – wieża wiatrowa Al Fahidi
  ['aecc7609-a6ac-492b-bfa6-ca7ee7bc3577', ['horseriding-1']],  // Sunset Horse Riding at Al Marmoom – jazda konna na pustyni, jak dotąd
  ['e49a0da5-3109-43ae-9218-66a41c8f7861', ['horseriding-1']],  // Horse Back Riding Desert Hack (Szardża) – jazda konna na pustyni, jak dotąd (inne miasto niż Al Marmoom)
  ['c3802682-3298-4247-9d82-2cc774542659', ['lm_palm-32']],  // Dubai Helicopter Tour – Palma z góry, jak dotąd
  ['99972871-4bf2-4a94-b5c7-1c5a7781da7f', ['boat-1']],  // Sharjah Boat Tours – drewniana łódka, jak dotąd
  ['f733e6c6-f57a-4b2b-acaf-c6e606b1a9d0', ['daytrips-4']],  // Snorkeling Trip in Fujairah – łodzie na morzu przy górach, jak dotąd
  ['81a8dc0c-0a00-42a9-9452-d960a1c0f185', ['lm_marina-6']],  // Speed Boat at Dubai Marina by Splash Tours – łódź na wodzie Mariny (zamiast speedboat-1 jak Black Boats)
  // 10.12.2026 – słabe zdjęcia z audit/photo_issues.txt (AI WEAK), obejrzane
  ['06243fb9-0423-4d50-9ab6-ebeaba9109be', ['snow-80']],  // Santa's Winter Wonderland w Ski Dubai – śnieg i choinki zamiast ogrodu z palmami
  ['3899f70c-6576-4979-82f9-81ad40debd74', ['kids_art-80']],  // Winter Art Camp (Picasso Artists) – dziecięce prace plastyczne zamiast spaceru
  ['5c6c3e3c-0a92-462f-ac6b-015bac2a3c66', ['concert-50']],  // Rihanna Tribute Show w Global Village – scena plenerowa zamiast detalu ściany
  ['c7049dc0-31aa-4457-8186-9afbba9c29bb', ['books-1']],  // Storytelling with Amal w księgarni Bookends – książki zamiast sceny teatru
  ['4fcba347-9f4e-4074-a100-919d6e8017ab', ['day_pass-52']],  // Poolside lunch w FIVE LUXE JBR – basen nad morzem zamiast panoramy Mariny
  ['2e0f09d2-af06-4ef6-81ae-542de9c76ec9', ['xmas-9']],  // Christmas Eve Dinner in the Sand (Nikki Beach) – świąteczny stół na plaży zamiast lobby
  ['4aa630eb-6712-4be5-95bc-feedcc8a4ce5', ['immersive-1']],  // Echoes of Japan w TODA (sztuka cyfrowa) – sala immersyjna zamiast tarasu
  ['0447da8c-cb5e-4648-a09e-4171374f361b', ['running-40']],  // Elite Running Race (Hazza bin Zayed Stadium) – biegacze, bez Burj Khalifa (było bez zdjęcia)
  ['a550f345-454a-4746-b3bb-38104d47594b', ['trail_mountain-1']],  // Kebdah Canyon Loop (Szardża) – górski szlak (było bez zdjęcia)
  ['42a70158-151d-425f-9651-751bed12a415', ['brunch-62']],  // After Dark Friday Brunch (Malibu Sky Lounge) – wieczorny brunch (było bez zdjęcia)
  // 11.12.2026 kontrola 03:07 (część G): karty bez zdjęcia z audit/photo_missing.txt – zdjęcia obejrzane
  ['3dd5a7d9-5fb3-41d6-956c-9feb946ed531', ['roast-50']],  // British Street Food Buffet – bufet z brytyjską klasyką (stacja z pieczenią i Yorkshire puddings), lokal w głębi lądu
  ['98b2f096-2198-41d6-9fcb-9faffc681e14', ['turkish_tea-1']],  // Çay at Kiyi – turecka herbata w szklance i baklawa (Unsplash)
  ['b7948085-f74e-4378-8dbc-a92232d117f1', ['sports_bar-60']],  // Smokehouse Saturdays – dzienny bar sportowy z meczem na ekranach, jedzenie i napoje
  ['ef33b71f-7642-4045-b430-62a1e7685c3a', ['community-1']],  // Mahjong Sessions at Ranches Restaurant – znajomi przy grze stołowej z kawą (zdjęcia mahjonga bez twarzy dziecka nie ma także na Unsplash)
  ['d673c1fb-2d9f-4bb7-a1cf-06aec4504eda', ['park_workout-1']],  // Strength & Core Free Workout Session, Al Tawar Park – trening siłowy na trawie w parku (Unsplash)
  // 11.12.2026 kontrola 11:07 (część G): karty bez zdjęcia z audit/photo_missing.txt – zdjęcia obejrzane
  ['2bcf8e5d-a008-459d-94d4-6e9e1fae1bc3', ['sushi_board-1']],  // Festive Sushi Saturday (Emirates Golf Club) – deska z sushi nigiri, bez widoku morza (klub w głębi lądu; Unsplash)
  ['6236280d-b9c0-4efc-b557-dc76a3de3853', ['powerboat-1']],  // Dubai GP Race Weekend (XCAT, Nessnass Beach) – wyścigowe katamarany motorowe przy brzegu
  ['fc5bb7e9-90b7-4530-9179-41ab9d19f5c7', ['fun_run_park-60']],  // Race Village and Race Bag Collection (maraton w Abu Zabi, Bainuna Park) – biegacze przy bramie startowej w parku, bez panoramy Dubaju
  ['c649faf4-dc2f-417d-b516-645328c21e4c', ['japanese_lunch-1']],  // Yuraku Lunch Special (japońska restauracja, Asiana Hotel) – japoński zestaw obiadowy (Unsplash)
  ['f71f93aa-ca9f-4912-93be-8320f6d2518e', ['wings-1']],  // Wingsday Wednesday (Wingers) – skrzydełka z sosem (Unsplash)
  ['25358f2a-e039-4b1a-8621-bd3f664ce2b5', ['museums-60']],  // Happy Holiday Camp 2026 – obóz w muzeach Szardży, a dostawał latawiec (było family-1)
  ['3a5decff-9ba5-4d16-8ec5-f4dde3cc6dc8', ['xmas_bbq-70']],  // Flames of Christmas – zdjęcie GPT 11.12 (przyspieszenie przed premierą)
  ['5c40426a-57d2-4b33-bf19-b30d9775541f', ['lm_p_etihad_museum-2']],  // Roots of the Union Winter Camp – prawdziwe Etihad Museum (było family-1)
  ['69498408-7b33-47e7-944b-3499ab6dc6fb', ['valentine-70']],  // Valentine's Day at Taier Al Monal – zdjęcie GPT 11.12 (przyspieszenie przed premierą)
  ['a65c75ba-577a-46a7-be93-e0c751c25988', ['mafia-70']],  // Mafia Game Night – zdjęcie GPT 11.12 (przyspieszenie przed premierą)
  ['d5411d8b-d6ee-49ba-a8b5-8e812418322e', ['ice_rink-1']],  // Ice Skating Winter Camp – lodowisko, a dostawało promenadę nad morzem (było family-50)
  ['ed81afd1-f7be-4107-9acd-15a824ed5b43', ['football_day-70']],  // Al Ain FC vs Hatta FC – zdjęcie GPT 11.12 (przyspieszenie przed premierą)
  ['ee4faa61-75cc-4fa3-98b8-a9c2b5d3e314', ['raclette-70']],  // Dimanche au Port – zdjęcie GPT 11.12 (przyspieszenie przed premierą)
  ['00567a8f-04ad-40ba-936e-14f571f3f64e', ['trampoline-1']],  // Flipped Park Ras Al Khaimah – nowe miejsce z Google 12.12
  ['8eded69a-5eec-4176-a217-a3dc2e695a10', ['kids_indoor-51']],  // Flipped Abu Dhabi – nowe miejsce z Google 12.12
  ['9437b695-b01a-43da-be3b-5a9a12ab022c', ['trampoline-1']],  // Flipped Park Sharjah – nowe miejsce z Google 12.12
  ['124b25b0-e172-4689-9779-00c80d527839', ['kids_indoor-51']],  // Trampo Al Ain – nowe miejsce z Google 12.12
  ['ca8059f4-82bc-41ba-a739-1dd2bd3413f3', ['trampoline-1']],  // Jump Boxx – nowe miejsce z Google 12.12
  ['ee98484f-e1fa-4751-acd9-b95f574f758b', ['kids_indoor-51']],  // Sky Zone Ibn Battuta – nowe miejsce z Google 12.12
  ['500ae51f-a795-40c6-91f8-d6cae6cddead', ['trampoline-1']],  // Street Maniax – nowe miejsce z Google 12.12
  ['036f58ed-3cad-4f77-b7f1-5dff427511ef', ['softplay-90']],  // Kidz Factory Al Jimi Mall – nowe miejsce z Google 12.12
  ['4e8f498b-400b-4b83-8914-0f3740c6b97b', ['softplay-91']],  // Kidz Factory Al Hamra Mall – nowe miejsce z Google 12.12
  ['0cfc3b3e-7a60-46aa-9f38-f28879eecc00', ['softplay-90']],  // Cheeky Lolo – nowe miejsce z Google 12.12
  ['87349bef-8a01-45a2-abf1-c23be547ef49', ['kids_indoor-50']],  // Cheeky Monkeys Al Ain – nowe miejsce z Google 12.12
  ['a72edf47-a221-42b5-bbec-52d403c124a8', ['softplay-90']],  // Cheeky Monkeys RAK – nowe miejsce z Google 12.12
  ['14dd7ccf-8334-4672-b6ae-1c202ffc0134', ['softplay-91']],  // Funix Entertainment – nowe miejsce z Google 12.12
  ['1ad01516-28ed-4925-8569-024267eaad40', ['softplay-90']],  // Sprinkles Play – nowe miejsce z Google 12.12
  ['17dec9ff-1a43-4d26-bcc6-e88dcabd7ca6', ['kids_indoor-50']],  // Leo & Loona Dubai – nowe miejsce z Google 12.12
  ['4ee068b4-f40f-4abd-82a2-8b2150cc23ca', ['softplay-90']],  // Kids HQ – nowe miejsce z Google 12.12
  ['f60d18e2-b1ae-443d-a044-79ae4fa203ad', ['softplay-91']],  // Oktopus Park – nowe miejsce z Google 12.12
  ['9e758143-e7f6-4826-833c-31ba70b0e2e2', ['softplay-90']],  // Happynest Playhouse – nowe miejsce z Google 12.12
  ['fcc206c1-36ea-4691-922e-f7c7295b7437', ['kids_indoor-50']],  // Wheeplay – nowe miejsce z Google 12.12
  ['e060af36-cdd7-4736-a62f-a1cf0235d92d', ['softplay-90']],  // Fabyland Sharjah Central – nowe miejsce z Google 12.12
  ['d968699c-a0a8-48a3-a1e5-3f3369eec873', ['softplay-91']],  // Kids Nation Makani Zakher – nowe miejsce z Google 12.12
  ['2db1bc9b-874f-4e0a-a7fa-f64544a06b73', ['softplay-90']],  // Orange Hub WTC Mall – nowe miejsce z Google 12.12
  ['d0f21470-33a3-4b69-b0de-1ff1df865f54', ['kids_indoor-50']],  // Orange Hub UAQ – nowe miejsce z Google 12.12
  ['2d7a451c-ee64-4d9f-98b2-5d35b7016f4c', ['arcade-90']],  // Magic Planet City Centre Sharjah – nowe miejsce z Google 12.12
  ['c66cf6fd-4904-43fe-8663-ad059b22b591', ['arcade-91']],  // Sci Fi Land Al Ain – nowe miejsce z Google 12.12
  ['8b836892-5543-4fbb-a97a-98dc899ac7c1', ['arcade-92']],  // Battleworld Al Ain – nowe miejsce z Google 12.12
  ['a92b6d56-4adc-4727-98cb-d663474eb393', ['arcade-93']],  // Rush Racing eSports – nowe miejsce z Google 12.12
  ['250c06a7-ca9b-41bd-9408-14d33564288b', ['arcade-90']],  // Hello Park – nowe miejsce z Google 12.12
  ['6a0d5fcf-120b-4ea8-91ef-9c2c4fd690f8', ['arcade-91']],  // Tridom Indoor Theme Park – nowe miejsce z Google 12.12
  ['cefda1a8-e854-4c59-a703-5f7cb814d7d8', ['arcade-92']],  // Adventureland Sharjah – nowe miejsce z Google 12.12
  ['03b754fe-35d4-44bb-a69f-59555e7fca66', ['escape-90']],  // LockOut Escape Room Abu Dhabi – nowe miejsce z Google 12.12
  ['07a042db-62ab-4027-9100-5348dffb0f43', ['escape-91']],  // Quest Escape Rooms – nowe miejsce z Google 12.12
  ['3fae33f1-bb60-4e6d-8d4a-56e1f560521b', ['escape-92']],  // NoWayOut Escape Rooms – nowe miejsce z Google 12.12
  ['73d17e98-e6ae-49b9-8b7a-8cc845e320c0', ['escape-93']],  // Phobia Escape Games Dubai – nowe miejsce z Google 12.12
  ['bead590d-98c5-45e4-bbdb-62d0a5b1aac2', ['escape-90']],  // Findout Escape Rooms – nowe miejsce z Google 12.12
  ['e24df8df-cea2-4b76-a925-f050ef0bedf4', ['escape-91']],  // Escape Hunt Dubai – nowe miejsce z Google 12.12
  ['eff637c7-41dc-43b1-b26f-b47e39fbdc42', ['escape-92']],  // Escapology Sharjah – nowe miejsce z Google 12.12
  ['5f8a93a2-e318-4584-ae55-83abaf6526e9', ['escape-93']],  // Prison Island Abu Dhabi – nowe miejsce z Google 12.12
  ['90610ecf-6323-4759-a374-674d70ea5a32', ['escape-90']],  // Prison Island Sharjah – nowe miejsce z Google 12.12
  ['1fde6a8d-490e-4817-a54f-18fbe6fe9591', ['horror-90']],  // Horror Rooms by NoWayOut – nowe miejsce z Google 12.12
  ['a13edbd7-b203-45a0-ab36-83d0cc32a86f', ['horror-91']],  // Fear Factory Abu Dhabi – nowe miejsce z Google 12.12
  ['472012cd-8f69-4328-9df2-be5311ebc0a6', ['bowling-90']],  // Switch Bowling – nowe miejsce z Google 12.12
  ['6ba4ea87-85bf-4cad-b18d-cf2a26013195', ['bowling-91']],  // Tiger Strikes Megaplex – nowe miejsce z Google 12.12
  ['794dbdc3-2d86-40ee-ba78-4fed50cd8d65', ['bowling-92']],  // Dubai Bowling Centre – nowe miejsce z Google 12.12
  ['c65947bc-1927-4587-8dec-563199dd6a38', ['bowling-93']],  // Dubai International Bowling Centre – nowe miejsce z Google 12.12
  ['b68cc5c1-1e00-4781-bccd-1da2802850d3', ['bowling-90']],  // Lane 88 – nowe miejsce z Google 12.12
  ['9967112a-fa50-4267-aa32-d1ce0c0a7d33', ['bowling-91']],  // Khalifa International Bowling Centre – nowe miejsce z Google 12.12
  ['8ead27c7-57f8-420c-a1f3-42caa9e23add', ['bowling-92']],  // Strikers Bowling – nowe miejsce z Google 12.12
  ['f689bf1e-e392-402f-bbf0-3229381faf2c', ['bowling-93']],  // Palma Bowling Club – nowe miejsce z Google 12.12
  ['7fbfff22-77f0-4634-8edf-c15f8483b531', ['bowling-90']],  // District 73 – nowe miejsce z Google 12.12
  ['446cf725-6933-4dc9-a332-3628f62fa3b1', ['climbing-90']],  // Boulder Zone – nowe miejsce z Google 12.12
  ['98b59410-440c-44e9-9c3b-576364e93a78', ['climbing-91']],  // GoClimb Dubai – nowe miejsce z Google 12.12
  ['e16f6935-43aa-4087-b242-3c4665d97b21', ['climbing-92']],  // Total Ninja Interactive – nowe miejsce z Google 12.12
  ['e3eca934-9908-485c-b09c-f6a8794b2eb4', ['climbing-93']],  // Adrenark Adventure – nowe miejsce z Google 12.12
  ['2ff7bac1-3d7e-4500-8230-cb05a0fcba1e', ['karting-90']],  // Karting Town – nowe miejsce z Google 12.12
  ['9e3abf16-635b-440c-89cf-a8c105feb51c', ['karting_indoor-1']],  // BattleKart Dubai – nowe miejsce z Google 12.12
  ['f6914ccf-2e2a-4e99-8ccd-62c850b04496', ['rally-80']],  // Emirates Motorplex – tor motorsportowy, a dostawał trampoliny (było active-1)
  ['0087c915-48d0-4649-a044-e5fe2a3a523f', ['paintball-90']],  // Sharjah Paintball Park – nowe miejsce z Google 12.12
  ['47032c64-6b28-4e5c-a369-dab7af6a2c4a', ['paintball-90']],  // Al Forsan (paintball-91 ma logo na przeszkodzie) International Sports Resort – nowe miejsce z Google 12.12
  ['ed3a789b-2bb5-486a-a207-916e328f6592', ['golf-50']],  // Sharjah Golf and Shooting Club – nowe miejsce z Google 12.12
  ['7f9e5b7c-43d4-46a8-aea5-1d1d92f21096', ['waterpark-90']],  // Ajman Water Park – nowe miejsce z Google 12.12
  ['01135ccb-5dda-4c3b-b63f-edb23fc5b4eb', ['watersports-2']],  // Extreme Water Sports Fujairah – nowe miejsce z Google 12.12
  ['1f6a31e9-919a-457c-88e8-548fa8b56e42', ['watersports-1']],  // UAQ Marine Club – nowe miejsce z Google 12.12
  ['e9164037-54df-4ad0-a1a2-5d0ab7741b53', ['watersports-2']],  // Fujairah International Marine Club – nowe miejsce z Google 12.12
  ['78f67ea4-3b5b-4266-9d45-68005f4ad1a1', ['diving-90']],  // Barracuda Diving Center – nowe miejsce z Google 12.12
  ['14faf6bf-3a5d-4a50-9bf9-ac001dd179fd', ['trail_mountain-1']],  // Wadi Naqab Trail – 18.12: ogólne zdjęcie szlaku w górach zamiast prawdziwego zdjęcia innego wadi (Wadi Shawka)
  ['49673f79-ee80-4385-8ea2-61ee1c31ecc3', ['trail_mountain-1']],  // Seven Summit Hiking Trail – nowe miejsce z Google 12.12
  ['d06853b3-918c-4ea4-b244-a910f98e1322', ['lm_p_wadi_shawka-1']],  // Hidden Oasis Wadi Shehah – nowe miejsce z Google 12.12
  ['140d60b8-0dcd-4e18-83cf-0616bf273cd1', ['watersports-1']],  // Adventure Sports RAK – nowe miejsce z Google 12.12
  ['399ca660-8212-4945-8d2e-ded124ecb20a', ['petting-80']],  // UAE Pygmy Zoo – nowe miejsce z Google 12.12
  ['4d3b37d3-ac89-4ad0-87ba-cca16e193ba6', ['petting-80']],  // Ras Al Khaimah Zoo – nowe miejsce z Google 12.12
  ['37578abc-41cb-47f2-b5d3-6c310d0d7901', ['tactical-1']],  // UAE SWAT Challenge – zespół taktyczny pokonuje ścianę (Unsplash), bez twarzy i logo
  ['a173db98-98fd-459f-ab20-ab0208f8221c', ['rally-81']],  // Toyota Freestyle Car Show Championship, Liwa – samochód na wydmach o zachodzie (pokazy wieczorne)
  ['ffb2129b-f61c-4224-91c1-caf353821a91', ['lm_yas_marina_circuit-1']],  // Marina Hop 2027, Yas Marina – widok Yas Marina z hotelem nad mariną (strona nie podaje formatu wydarzenia)
  ['a237fb4f-27f4-4b75-b6dd-4f973118c4aa', ['music-2']],  // Poorangalude Pooram 2026, Meydan – duża plenerowa scena festiwalowa o zmierzchu (festiwal kultury Kerali pod gołym niebem)
  // 14.12 kontrola 03:07 (część G): karty bez zdjęcia z audit/photo_missing.txt – obejrzane na arkuszach
  ['a7a9c498-4041-4e70-a96c-c332940af079', ['bjj-1']],  // ACBJJ 24 in Dubai – walka jiu-jitsu w kimonach na macie (Unsplash)
  ['b2f0745b-220d-433e-9634-9e2efcc7c886', ['taekwondo-1']],  // Fujairah Open Taekwondo Championship – walka taekwondo w ochraniaczach (Unsplash)
  ['c181726c-11ee-4207-bad3-e8dbd5233273', ['green_run-60']],  // ADNOC Al Ain Half Marathon – biegacze na drodze wśród palm, bez morza i panoramy Dubaju
  ['f788ced7-c51f-46f7-8388-d62db1fe4362', ['saluki-1']],  // Arabian Saluki Championship – charty saluki w biegu na pustyni
  ['0fc54a16-6261-409b-b3de-25b1bced7d19', ['bowling-1']],  // Sunday Bowling and Happy Hour (Brass Monkey) – kule przy torze do kręgli (Unsplash)
  ['122d9553-c13f-43ce-8697-41cc4696bc48', ['running-50']],  // Speed Interval Session (Zabeel Park, 19:30) – wieczorny bieg w mieście; po poprawce miasta na Dubaj karta została bez zdjęcia
  ['c72326a7-0d21-493e-8490-75f593fe5480', ['fitness-2']],  // HYBRDX (Kite Beach) – trening siłowy na plaży nad morzem zamiast ringu bokserskiego
  ['52675d70-c8e0-4f87-bdc2-58768e006367', ['sport-4']],  // ACBJJ 24 – zawody w hali, a dostawały basen Hamdan Sports Complex (tester A 17.12)
  ['864bd08c-59be-40bf-ae91-e9e47e21e2a7', ['jazz-1']],  // A Musical Christmas Eve (JazzBar) – zespół na żywo, a dostawał scenę teatru (tester A 17.12)
  ['c8507c70-8a7d-4ae4-b90c-e150e13532d2', ['day_pass-40']],  // Secret Ladies Day – basen dla pań, a dostawał zakupy w centrum handlowym (tester B 17.12)
  ['e976f548-ccbb-4d39-8ea1-fb071f4e7436', ['horseriding-1']],  // Crystalline Kids – dzieci i konie, a dostawały jogę kobiet na dachu (tester B 17.12)
  ['f6fb96ee-6f46-4bc3-ad9c-3da3c1096b6b', ['comedy-40']],  // Zikr ft. Amandeep Khayal – opowiadacz z mikrofonem, nie koncert (tester B 17.12)
  ['225c93c8-6a98-49f2-8a40-91e08fd85ab7', ['arabic-1']],  // The Golden Era of Arab Music – muzyka arabska, nie rockowy wokalista (tester B 17.12)
  ['201681bb-fe94-4f0c-b3e3-a83c6d8184c2', ['exhibition-52']],  // A Very Glam Christmas (TODA) – sala projekcji 360°, nie choinka w galerii handlowej (tester B 17.12)
  ['768eac50-c503-426a-ac38-a6949b22d66d', ['food-5']],  // Taste of SLS – elegancka kolacja, nie arabskie meze (tester B 17.12)
  ['8e71585a-7239-4c64-9179-661c05c2bd25', ['brunch-6']],  // Tropical Poolside Brunch – brunch przy basenie, nie sala bankietowa (tester B 17.12)
  ['e120652b-48f9-450f-852e-6402f538c80e', ['day_pass-3']],  // Kyma Beach – klub plażowy z leżakami, nie plaża publiczna z meczetem (tester B 17.12)
  ['51d7ebe3-3cfa-4d51-9ddb-e3c47c865d9a', ['nightlife-1']],  // Champagne Table Towers (The Guild, DIFC) – bar w środku, nie ognisko na plaży (tester B 17.12)
  ['53df6990-176a-4b3a-b540-b05fe87fadb6', ['brunch-6']],  // London Social Garden Brunch – ogród w dzień, nie wieczorna sala (tester B 17.12)
  ['59b0e89e-b4bc-4d64-9fa3-f3043f66a2dc', ['dinner-10']],  // Back at Six (Akira Back) – kuchnia japońska, nie stek z makaronem (tester B 17.12)
  ['5c4f584a-85d2-4309-aaff-be2bb70884b0', ['brunch-6']],  // Saturday Brunch Sheraton Jumeirah Beach – dzień, basen i plaża, nie wieczór (tester B 17.12)
  ['5cbd986d-06e1-41bf-a1b6-af01955c5189', ['dinner-12']],  // 2 For 1 Wednesdays (PizzaExpress) – pizza, nie ognisko na plaży (tester B 17.12)
  ['5d45b2e2-d621-48f7-8f7a-fe6449824ba6', ['brunch-53']],  // Set Business Lunch (Hutong) – dim sum, nie ryba z warzywami (tester B 17.12)
  ['6090b8e1-be35-4167-ab0c-48c144fbf36a', ['italian-2']],  // Brunchissimo (Bussola) – kuchnia włoska, nie pancakes (tester B 17.12)
  ['51d3ff95-9cac-4c63-8004-2fbe57fba381', ['lunch-6']],  // Besh Business Lunch – kuchnia turecka, nie bowl z awokado (tester B 17.12)
  ['54996613-cd1c-4bc7-8d65-3433be237518', ['dinner-13']],  // Saturday Brunch Barbossa – kuchnia meksykańska, nie pancakes (tester B 17.12)
  ['5a555f0e-7ec0-42e0-ae1c-ff406b63bf03', ['dinner-13']],  // Business Lunch Barbossa – kuchnia meksykańska (tester B 17.12)
  ['8c4c2bf0-12fb-47aa-bc84-528a166fca8c', ['xmas-95']],  // Christmas Day at Umm Al Emarat Park – choinka na dworze, nie domek z piernika w lobby (tester B 17.12)
  // 17.12.2026 (kontrola czwartkowa): nowe wycieczki z board-tours – zdjęcia obejrzane przed zatwierdzeniem
  ['5aabc31c-c33e-4671-bf89-8c52f4a0c2aa', ['dhow_dinner-1']],  // Dubai Marina Luxury Dhow Dinner Cruise – dhow ze stolikami na pokładzie w Marinie
  ['dcd760a1-8d20-454c-8dce-575df5660692', ['dhow_night-1']],  // Luxury Canal Dhow Cruise with La Perle – oświetlona łódź wieczorem
  ['cbf55848-15db-404c-958c-0d79476b9117', ['yacht_marina-1']],  // Dubai Marina 1 Hour Yacht Tour – jacht w Marinie
  ['086c9f7c-3316-418e-82e8-ed30d33c816d', ['yacht_night-1']],  // Private Luxury Cruise on 50ft Yacht – jacht wieczorem
  ['165e26c6-60d9-4bc9-b027-3c67fe1b6483', ['yellow_boat-1']],  // 99 Minutes Boat Tour + Dubai Frame – żółta łódź na turkusowej wodzie
  ['e72531a7-829d-4a27-8dbf-ecc8b35006d7', ['speedboat-1']],  // 99 Minutes Boat Tour + Madame Tussauds – żółta łódź (inne niż karta z Dubai Frame)
  ['24ccbd19-81b3-4d21-8020-57758e9c4fb3', ['lm_burj_khalifa-16']],  // Dubai Full Day with Burj Khalifa – Burj Khalifa za dnia (inne niż -33 i -34 przy podobnych)
  ['0f69be57-b80b-4f38-affc-4e218ce5c331', ['lm_grand_mosque-17']],  // Abu Dhabi Grand Mosque & Ferrari World – dziedziniec Wielkiego Meczetu
  ['559f9387-ef79-4067-9fd7-d1651c643942', ['quad_bike-1']],  // Desert Safari + Quad Biking – quad na wydmach
  ['f7c35b72-6ba4-43ec-8292-3f312797555d', ['lm_jebel_jais-6']],  // Jebel Jais Sightseeing Tour – serpentyny drogi na Jebel Jais
  // 17.12.2026 (kontrola czwartkowa): nowe miejsca z Google – zdjęcia obejrzane przed zatwierdzeniem
  ['ff569a1c-f52d-48a4-8785-778c85ae3e44', ['heritage-51']],  // Sakamkam Fort and Village – kamienny fort i wioska
  ['c16b22f9-1946-44d1-92f4-663d5516f532', ['beaches-7']],  // Murbah Beach – ogólna plaża wschodniego wybrzeża z górami; lm_p_aqah-3 to prawdziwe zdjęcie INNEJ plaży (Al Aqah) – zmienione 23.12
  ['f20ccae5-6bc6-4815-baab-e77899402f84', ['al_jahili_park-1']],  // Al Jahili Park – park przy forcie Al Jahili (Al Ain)
  ['e28b07ef-24b1-48b4-9418-b86d663d019b', ['palm_park-1']],  // Towayya Park – palmy na trawniku
  ['5178a2f0-f43f-4d42-b0ce-2a18510951d8', ['parks-61']],  // Al Manakh Park – alejka z palmami
  ['0b6a5edd-63b5-451a-ac5f-0d51a1a80fe4', ['green_run-60']],  // Ajman Sports Park – bieganie alejką w parku
  ['317c70b9-0004-493c-a40c-4e8ea143b382', ['abu_dhabi_park-1']],  // Rabdan Park – park w Abu Zabi
  ['1a0a191c-169a-4c81-a0f2-538bbbc5aeaa', ['parks-60']],  // Al Wathba Park – trawnik i palmy
  ['ba2f866c-46ff-46bc-8401-e71fbbf7011f', ['bay_park-1']],  // Bay Avenue Park – park między wieżowcami (Downtown / Business Bay)
  ['3171b310-216b-4031-94c3-d94e7ce6bad4', ['softplay_room-1']],  // Gen Z Alpha Kids Entertainment – sala zabaw bez ludzi
  ['ffd64392-81f3-4cce-a4da-99f50aa5b86c', ['kids_slides-1']],  // Cheeky Monkeys Arabian Ranches 2 – kolorowe zjeżdżalnie
  ['fef3afc2-3a13-4e08-8e5b-ae4e17e2a75c', ['climbing-90']],  // Total Ninja Silicon Central – ścianka wspinaczkowa
  ['35b8a1a7-7339-4706-ba99-6b9baa0ad871', ['softplay-91']],  // Fabyland Rahmania Mall – zjeżdżalnia w sali zabaw
  ['c7d85525-329f-45f7-a5d2-191b2760fed6', ['bowling-1']],  // H Bowling Center – kule przy torze (inne niż -90, -91, -92 przy kręgielniach w Dubaju)
  ['81a28419-1300-4312-ac4a-7b3cec625083', ['bowling-90']],  // Super Bowling Ras Al Khaimah – tory do kręgli
  ['5c23f8be-0b4b-40cd-bcbf-ebcde77e547b', ['escape_lock-1']],  // GAME OVER Escape Rooms Dubai Festival City – otwarta kłódka
  ['16f552ee-88f8-45ca-91c4-ca7a43bd4286', ['parasail-1']],  // Fun Beach Water Sports – parasailing nad morzem
  ['d8195316-2ed6-4671-97a8-99c240aefbea', ['jetski-1']],  // Sea Life Water Sports Dubai – skuter wodny na morzu
  ['223f1b27-5ddd-4f63-b935-2a6fa870f273', ['camel_face-1']],  // The Camel Farm – wielbłąd z bliska
  ['51393055-df0e-4cb9-b475-38c7c4e93e36', ['heritage-50']],  // Dubai Heritage and Culture Village – stara wioska z wieżą wiatrową
  ['a1c997c0-7880-42a1-b3e1-0cb96c753106', ['sharjah_corniche-1']],  // Sharjah Corniche – dhow i wieżowce Szardży nad wodą
  ['f69683b4-8321-432a-a7b3-df56d8312f23', ['gallery_space-1']],  // Hamriyah Studios – jasna przestrzeń wystawowa
  ['6050a6f2-f970-43b0-9244-f9f6de654351', ['classic_car-1']],  // Sharjah Classic Cars Museum – klasyczne auto
  ['07233364-9097-4d63-abe4-e109facd4bbd', ['lm_qasr_al_watan-13']],  // Afternoon Tour of Qasr Al Watan and the Grand Mosque – wnętrze pałacu
  ['0c0cbc07-1bf2-47cb-b6cb-ad439378d164', ['dhow_dinner-1']],  // Luxury Dinner Cruise on Dubai Canal – dhow z gośćmi
  ['2e352c24-f69b-4af4-9782-80043361078f', ['lm_p_yas_waterworld-1']],  // Yas Island Multi-Park Pass – zjeżdżalnie Yas Waterworld
  ['9acf26f9-4fd1-4f9a-85f1-62926875ad0e', ['lm_p_etihad_towers-20']],  // Private Half-Day Abu Dhabi City Tour – Etihad Towers i fontanny
  ['f2027ae9-74af-4f70-80c2-957a15c4c59d', ['lm_p_mleiha_national_park-1']],  // Platinumlist 24.12
  ['9f8fc616-8df3-4bfb-99b3-47b0bf5af37e', ['desert-51']],  // Platinumlist 24.12
  ['7eb0dfdf-681d-4c7d-a9b0-a794d42f478e', ['lm_p_mleiha_national_park-2']],  // Platinumlist 24.12
  ['e72a3486-0cd7-437e-8a44-cc863269e488', ['moon_kayak-40']],  // Platinumlist 24.12
  ['13cf08f2-e02e-43f6-861a-69d06a26f819', ['lm_museum_future-11']],  // Platinumlist 24.12
  ['c4785501-8088-482b-af0c-b85520ccc2bc', ['parrot_show-40']],  // Platinumlist 24.12
  ['7886a325-a13f-410b-8027-c8e39405b9cc', ['lm_p_baps_mandir-1']],  // Platinumlist 24.12
  ['fd9c0f0f-f7d4-4241-ad31-2428ead2cf8f', ['horse_stable-1']],  // Platinumlist 24.12
  ['eb16f061-bc07-49ea-baf0-6031c2a86bac', ['pony-40']],  // Platinumlist 24.12
  ['78b9e36c-ae86-4563-87f6-45b5f9288398', ['lm_p_jumeirah_mosque-3']],  // Platinumlist 24.12
  ['b3f4a4db-1c7c-46a1-9be5-86c8989ec9f8', ['illusion_room-40']],  // Platinumlist 24.12
  ['1e0dee4f-54af-43e2-beb4-21a67994264d', ['ray_feeding-40']],  // Platinumlist 24.12
  ['7c7b3b28-cc74-42e4-84ac-4b06ad3bb469', ['crocodile-1']],  // Platinumlist 24.12
  ['8100aadc-67c6-4c29-9019-80ae3d2449e9', ['lm_p_dubai_aquarium_underwater_zo-3']],  // Platinumlist 24.12
  ['ed8e7cd7-32dc-4936-8703-26dad2ea939e', ['penguin_pool-40']],  // Platinumlist 24.12
  ['e01b9bd0-2f60-44ec-b6f7-a54e4c8e0cfb', ['lm_p_zayed_national_museum-1']],  // Platinumlist 24.12
  ['3f5a4807-427f-470a-ada7-e15908a269f7', ['diving-91']],  // Platinumlist 24.12
  ['6f81797f-03c9-4e1b-8e79-f62b4394efed', ['sunken_city-40']],  // Platinumlist 24.12
  ['6516fccb-60a5-4eb3-9738-daf78fd77983', ['lm_marina-7']],  // Platinumlist 24.12
  ['8c229552-391a-42a5-8d86-5557d9b22595', ['yacht_marina-1']],  // Platinumlist 24.12
  ['db1048d2-4958-41be-88d1-8177f0bd3fa6', ['bathhouse-40']],  // Platinumlist 24.12
  ['0e01ee42-c3b3-48ed-9d73-fb4aa829a0d7', ['afternoon_tea-50']],  // Platinumlist 24.12
  ['0b75cb2d-9047-4120-9fba-a25c82067e8f', ['breakfast-1']],  // Platinumlist 24.12
  ['0e406798-b2de-4be5-bc1b-fa50a63ece99', ['helicopter-40']],  // GYG/Viator 24.12
  ['188bc7f8-43da-4411-8564-b3cb37ed20ce', ['sailboat-40']],  // GYG/Viator 24.12
  ['33862801-8a6f-44d7-aff5-421197a97151', ['street_snacks-40']],  // GYG/Viator 24.12
  ['3dd2a88d-1f4f-4511-bc49-8eb7856ea395', ['party_bus-40']],  // GYG/Viator 24.12
  ['aeb996c1-82f1-4fe4-a7f0-53e8c65a2a30', ['ebike-40']],  // GYG/Viator 24.12
  ['b6ac999e-be50-44c6-bc6e-9f5f4029881f', ['lm_p_motiongate_dubai-2']],  // GYG/Viator 24.12
  ['2dd0c005-b1b6-4b35-abe5-6f27897ae748', ['pool_dive-40']],  // First Scuba Dive in Dubai for Beginners – 25.12, obejrzane
  ['5a21cf14-89da-4931-a8bf-a1a8d71f99b8', ['banana_boat-40']],  // Banana Boat Ride on Al Marjan Island – 25.12, obejrzane
  ['664fd9f6-f024-4db7-b796-ca492df0a1ff', ['scuba-1']],  // PADI Open Water Diving Course on Palm Jumeirah – 25.12, obejrzane
  ['6f66970d-9500-4859-8272-dd940de2c3eb', ['escooter-40']],  // Guided E-Scooter Tour of Dubai Marina – 25.12, obejrzane
  ['82b8bffb-565d-4c77-9554-7cfc151aecd0', ['jetpack-40']],  // Jetpack Flight at Palm Jumeirah – 25.12, obejrzane
  ['9a33e95b-e24c-449a-ba78-d94fcde22b2d', ['diving-90']],  // Two Dives for Certified Divers in Fujairah, from Dubai – 25.12, obejrzane
  ['a78c1f7c-697a-4e61-95ab-3e00e5a8f5ba', ['convertible-40']],  // Private Convertible City Tour in Dubai – 25.12, obejrzane
  ['b35200cc-4ecf-4995-9311-5361fdab735a', ['lm_p_abra_creek-31']],  // Al Fahidi Walk with Photographer and Abra Ride – 25.12, obejrzane
  ['b7c43a32-15ef-488a-ba8e-688092391b91', ['diving-80']],  // First Scuba Dive from the Shore in Fujairah – 25.12, obejrzane
  ['b836cc81-01b1-4b4e-9468-f7f5fdab858e', ['daytrips-1']],  // Six Emirates in One Day: Private Tour from Dubai – 25.12, obejrzane
  ['c712000e-81c3-4e42-a372-34910e4ade06', ['mini_boat-40']],  // Self-Drive Boat Tour past JBR, Atlantis and Burj Al Arab – 25.12, obejrzane
  ['c94fb9e6-1080-4aae-8bd4-921d7ed62f7a', ['emirati_meal-40']],  // Emirati Meal and Cultural Talk in Al Fahidi – 25.12, obejrzane
  ['d247e23d-5ce4-4e15-916a-9100f08d7f40', ['flyboard-1']],  // Flyboarding on Al Marjan Island – 25.12, obejrzane
  ['da47cb63-7ff6-4165-b131-4c5718ebe11e', ['donut_ride-40']],  // Donut Ride in Ras Al Khaimah – 25.12, obejrzane
  ['e4137e78-d6c0-4f7c-ba0d-4492dce226af', ['star_camp-40']],  // Overnight Stargazing Camp at Al Quaa – 25.12, obejrzane
  ['ec821f45-5ed5-41df-a8af-82d8b2663a41', ['wakeboard-40']],  // Wakeboarding, Water Skiing or Kneeboarding in Ras Al Khaimah – 25.12, obejrzane
  ['f436040d-880a-4f03-9c27-0fa376b9f1c6', ['desert_motorbike-40']],  // Desert Motorbike Tour in Al Lisaili – 25.12, obejrzane
  ['bb31fc36-0f72-48c2-b5a2-18a39acff371', ['lm_burj_khalifa-34']],  // Burj Khalifa Level 148 – 25.12, obejrzane
  ['bc83ceb5-6ba5-40b0-9771-f992a1fb0f0b', ['yas_dhow-40']],  // Yas Marina Dhow Cruise – 25.12, obejrzane
  ['bca6116d-e151-4cc7-a4fa-d0343061c3b3', ['lm_burj_khalifa-35']],  // Burj Khalifa The Lounge – 25.12, obejrzane
  ['1ebed2a4-63f7-420d-b131-e7021e773949', ['paraglide-40']],  // Tandem Paragliding in Sharjah – 26.12, obejrzane
  ['25459daf-a56f-45cd-872b-191ea2433135', ['sea_scooter-40']],  // Underwater Sea Scooter – 26.12, obejrzane
  ['3e961148-e154-434e-bbe2-df1b11b02e0b', ['pool_dive-40']],  // Indoor Scuba Try-Out – 26.12, obejrzane
  ['e199f28f-f6e5-4b0f-8dcc-9b92989c5bea', ['vr_play-40']],  // Play DXB – 26.12, obejrzane
  ['cb33f95d-2fb8-4c07-aaa2-b49794cd7c24', ['crazy_golf-40']],  // Crazy Golf and Craft Beer – 26.12, obejrzane
  ['b68c4946-b30e-45c7-8e33-a80bfa31b3fd', ['track_car-40']],  // Caterham Seven Yas – 26.12, obejrzane
  ['7738ef59-8857-4125-a863-fe0017eed339', ['puzzle_room-40']],  // CUBE Challenges – 26.12, obejrzane
  ['12575051-fbd0-405e-bb08-e3df255a3f67', ['city_game-40']],  // Murder Mystery JBR – 26.12, obejrzane
  ['748de401-0d81-4810-b5eb-3d3d15bf8a67', ['soap_craft-40']],  // Soap workshop Black Bunny – 26.12, obejrzane
  ['e7401ae4-dedf-44b5-8ec1-2404c630c4d3', ['candlelight-4']],  // Candlelight MJ 2.01 – 26.12, obejrzane
  ['fa767b21-e9f7-45f4-9564-4d14c056f4d8', ['candlelight-1']],  // Candlelight Sheeran Coldplay 23.01 – 26.12, obejrzane
  ['56b89bb9-1a81-465a-83cf-8d77cf498705', ['candlelight-2']],  // Candlelight MJ 21.02 – 26.12, obejrzane
  ['5ff1c22f-b701-4e84-83b4-7fc844a9b3b3', ['candlelight-5']],  // Candlelight Zimmer 21.02 – 26.12, obejrzane
  ['e30615ad-5730-433b-9bd9-0418893d9141', ['theatre-3']],  // NYE Crazy Horse – 26.12, obejrzane
  ['f6d0fb38-737f-4d3d-a2ae-ff3ed6da1344', ['play_court-40']],  // Play Area Souq Al Mina – 26.12, obejrzane
  ['b4c7ad9d-0c7c-40da-a57d-39cd1485c1d5', ['nye-4']],  // NYE Yellow Boats – fajerwerki nad zatoką – 26.12, obejrzane
  ['795c6b1c-f11a-4cc3-83ee-a81d0f871231', ['nye-51']],  // NYE Lotus Royale – fajerwerki nad morzem, goście – 26.12, obejrzane
  ['ac27dfdf-fa17-4936-ad98-78363c6bbd3e', ['food-51']],  // BrewDog – 26.12, obejrzane
  ['b307b09a-e2d0-4ced-a2cf-3184a04c00d9', ['dinner-50']],  // RIVA – stolik przy plaży – 26.12, obejrzane
  ['04e99c0b-3477-47f3-bd64-c5dfd02f20e8', ['lm_p_arte_museum-1']],  // ARTE Museum Dubai – zdjęcie od partnera, TYLKO do tej karty (zgoda 27.12.2026; Garden „Life of UAE”, bez twarzy, obejrzane)
  ['02e55977-223e-4659-8c1e-c5adb1b7c57f', ['desert-32']],  // Private Desert Sunrise and Wildlife (Al Qudra) – oryks na wydmach, bez twarzy (kontrola 24.12)
  ['93fb08d5-ae8a-45b1-ba47-b52365442ba1', ['jetski-1']],  // Dubai Jet Ski 1-Hour Burj Al Arab & Atlantis – skuter wodny na morzu (wycieczka po wybrzeżu)
  ['ab43538a-2985-49d2-a7f4-d614fa3d1e93', ['quad_bike-2']],  // Yamaha 350 CC Quad Bike (Lahbab) – samotny quad na wydmach z daleka (Unsplash 4oLgMhbnUOA), inne niż karta 90 CC tego samego obozu
  ['5c35be01-e4f9-464d-a164-5e6958b5c70c', ['parks-50']],  // Al Mankhool Park – alejka i trawniki z palmami (miejsce z Google 24.12)
  ['d4196b86-38ed-43f9-b2b6-798b0811c517', ['parks-63']],  // Al Khazan Park – ścieżka spacerowa wśród palm
  ['b070541c-ae01-467d-8638-1a731ef9a74b', ['parks-64']],  // Blossoms Park Nad Al Sheba – trawnik z palmami i zadaszeniem
  ['e150e352-5963-4d5b-8334-2df11c7f9786', ['trampoline-1']],  // BOUNCE Sharjah – hala trampolin
  ['e9a11145-198d-400d-bc63-2d5dbef1fd55', ['parks-61']],  // Al Ghafia Park (Szardża) – alejka z bugenwillą i minaretem, skromne stroje
  ['f142d53e-7c0e-48b4-aa31-280d96170a15', ['palm_park-1']],  // Al Bataeh Public Park – trawnik w gaju palmowym
  ['b773be6c-9f27-46d1-b821-7fe003267156', ['parks-62']],  // Al Aini Park (Al Ain) – piknik na trawie pod palmami, z daleka
  ['6b58efc1-76b3-4ff4-bca6-12c851feb380', ['parks-63']],  // Al Aamerah North Public Park (Al Ain) – ścieżka wśród palm (inne miasto niż Al Khazan)
  ['c9479a1c-02f8-40da-894e-51aa74fd7e81', ['parks-50']],  // Khuzam Family Park (RAK) – alejka i trawniki, bez ludzi z bliska (inne miasto niż Mankhool)
  ['f1513d21-3602-4619-bff4-df231b67d5ad', ['parks-50']],  // Saadiyat Cooled Walkway (Bartosz 26.12) – zacieniona alejka wśród drzew, nie plaża Saadiyat
  ['dcd2db5b-3045-4344-80d3-7ebd87e076a4', ['softplay-92']],  // Kidz Factory Galleria – basen z piłkami, bez dzieci (inne niż Al Jimi i Al Hamra)
  ['1907a535-e17f-47f9-bb92-68ee9539f86d', ['horseshow-70']],  // 30.12 środa: Furusiyya (ADREA) – jeźdźcy na koniach arabskich, było: galeria (GPT 28.12, obejrzane)
  ['04d1808c-07a5-44dd-bd33-b70e1a5cf71f', ['winter_camp-70']],  // 30.12 środa: Terra Winter Camp – dzieci od tyłu na ścieżce przyrodniczej (GPT 28.12, obejrzane)
  ['19eb6d49-649c-42f5-a7d2-714268a3b1b3', ['wadi_camp-70']],  // 30.12 środa: Wadi Al Hayl – wędrówka w wadi i biwak (GPT 28.12, obejrzane)
  ['23833923-f949-4465-8ac0-011b38fd7bb8', ['moon_beach-70']],  // 30.12 środa: Moonrise at Marsana – księżyc nad plażą wieczorem, było: wydmy (GPT 28.12, obejrzane)
  ['2623c687-37b8-4657-854f-638db12a7fd9', ['fencing-70']],  // 30.12 środa: Junior Foil Fencing – szermierka w hali, było: stadion (GPT 28.12, obejrzane)
  ['323afbd0-206f-4ce3-8ba9-c2c169cdf058', ['winter_fest-70']],  // 30.12 środa: Winter Funfest (Dalma Mall) – zimowe gry w galerii (GPT 28.12, obejrzane)
  ['a48b1075-cdf3-4e3f-8f98-f980e4c13558', ['winter_fest-70']],  // 30.12 środa: Season of Joy Winter Shows (Barari Outlet Mall) – zimowe atrakcje w galerii, było: promenada nad morzem
  ['366d6249-c482-48e5-a012-a496bb476429', ['kids_market-70']],  // 30.12 środa: Little Merchant Kids Market – stoiska dzieci w galerii (GPT 28.12, obejrzane)
  ['49cc4b0e-c483-4a29-9bf8-3a4a6f228d0b', ['science_show-70']],  // 30.12 środa: Tesla Science Show (TODA) – cewka Tesli w kopule, było: promenada (GPT 28.12, obejrzane)
  ['375d82a7-217a-4deb-8256-dbb49985d6f4', ['hike_rocks-40']],  // 30.12 środa: Kebdah Canyon Bouldering Sunset Hike – szlak w górach, było: ścianka w hali
  ['f9597937-5ea6-4f8f-b214-3185523e10d1', ['snow-1', 'snow-80']],  // 30.12 środa: Race Programme (Ski Dubai) – stok, było: promenada nad morzem
  ['6ff3cb45-248f-4acb-b092-8a160f83c1a7', ['expo-1']],  // 30.12 środa: Abu Dhabi Autonomous Week – hala targowa, było: arabski festiwal z fajerwerkami
  ['b309643e-9030-43e1-99b4-8280800a4fa7', ['comiccon-1']],  // 30.12 środa: Animenia – konwent z cosplayerami, było: scena EDM
  ['bd9dbf55-c1b3-4fed-9e94-b56460b3291b', ['bee_garden-80']],  // 30.12 środa: Hatta Honey Festival – pszczelarz z plastrem miodu, było: scena EDM
  ['fc048c77-235d-4a8d-9287-887de668ed1a', ['festivals-1']],  // 30.12 środa: Hatta Winter Festivals – festiwal w stylu arabskim, było: scena EDM
  ['f9f796b5-9aac-409f-8b33-8a51ad8f02d8', ['happy_hour-5']],  // 30.12 środa: Draught Beer All Day – piwo z nalewaka, było: koktajl z shakera
  ['a4710c98-e951-4350-b0a9-aecd46ad2b35', ['music-3']],  // 30.12 środa: Hussain Al Jassmi – koncert, scena z laserami (lm_khorfakkan_amph-2 wyłączone – AI), było: plac w dzień
  ['7328af86-4258-4663-a3e7-263448919333', ['yacht_night-1']],  // 30.12 środa: Evening 4 Hour Yacht Cruise – jacht wieczorem, było: Marina w dzień
  ['d6ae84ea-5c3c-40c6-b7ca-dda9a74dbdd7', ['desert_nye-1']],  // 30.12 środa: NYE Fireworks at the Hatta Sign – fajerwerki nad górami, było: napis w dzień
  ['6de79aa1-80e4-4789-a9cb-342e0dd79590', ['beaches-51']],  // 30.12 środa: Marsana Sunset Waves – plaża o zachodzie, było: wydmy
  ['e1153a83-71bb-41ad-ac74-97ff19b72d68', ['nye-2']],  // 30.12 środa: NYE Welcome Dinner at Links Restaurant – stół sylwestrowy, było: tłum na plaży
  ['fe4af716-770a-48f3-a357-86ba4177e3e8', ['nye-2']],  // 30.12 środa: NYE at Tong Thai – kolacja sylwestrowa, było: tłum na plaży
  ['97d5a3df-d242-4105-93e6-ca3222caf2a9', ['stars_desert-1']],  // 30.12 środa: Al Sadeem Observatory – Droga Mleczna nad wydmami, było: namioty tipi
  ['591a377d-7475-4525-bc92-650c207a072e', ['stars_desert-1']],  // 30.12 środa: Dubai Night Desert Safari with Stargazing – niebo nocą, było: wydmy w dzień
  ['2a3538a9-f408-41a0-b03e-7665a7eb0e71', ['jetski-1']],  // 30.12 środa: Jet Ski in the Desert – skuter wodny, było: pusta pustynia
  ['6ce18520-d0b2-4e68-9e39-e775d8b89628', ['winter_fest-70']],  // 30.12 środa (przegląd Home): Winter Wonderland 2027 (Hili Mall) – zimowe atrakcje w galerii, było: scena EDM
  ['630ef8a3-564e-4c7c-9c38-974186f114c6', ['nye-51']],  // 30.12 środa (przegląd Home): A Gala Under the Stars (Hampton Marjan) – fajerwerki nad morzem, było: scena EDM
  ['24703bcd-8470-48e8-a26d-4d67de09a445', ['improv-70']],  // 30.12 środa (przegląd Home): Free Trial Class for Kids (Courtyard Playhouse) – zajęcia teatralne, było: latawiec w parku
  ['15aa4902-9279-441c-8bd8-4ef50bae8815', ['desert_tent-1']],  // 30.12 środa (przegląd Home): Overnight Desert Glamping at Mleiha – namiot nocą, było: pusta wydma
  ['69226ee5-b83a-4514-93fa-a2581518f4bb', ['xmas_kids_party-60']],  // 30.12 środa (przegląd Home): Season of Joy: Santa at Lulu Mall Fujairah – Mikołaj z dziećmi, było: choinka na plaży nocą
  ['fe035bc7-3abe-4c67-a76b-c494bf8a8895', ['fitness-1']],  // 30.12 środa (przegląd Home): Wellness at Al Qana – trening grupowy (yoga-51: odkryte plecy na pierwszym planie)
  ['0a9f1b5e-8cfd-4f1c-803a-c7a947ac6f4b', ['brunch-4']],  // 30.12 środa (przegląd Home): Festive Buffet Dinner at LEGOLAND Hotel – bufet bez alkoholu (rodzinny hotel)
  ['b490daf6-078e-418a-8ed8-8fe544c169f6', ['parks-64']],  // 31.12 czwartek: Al Karama Park – trawnik, palmy, zadaszenia nad placem zabaw (osiedlowy park)
  ['00fb5000-acd9-4602-8005-03bce35afd8d', ['parks-62']],  // 31.12 czwartek: Al Muteena Park – rodziny na trawie o zmierzchu (park osiedlowy w Deira)
  ['b5d4e97a-6621-4360-8398-bc350cfdecb4', ['parks-63']],  // 31.12 czwartek: Mirdif Park – ścieżka, ławka, palmy (spokojny park osiedlowy)
  ['8ad3ac5e-9407-4bbd-9885-409861463591', ['parks-61']],  // 31.12 czwartek: Abu Shagara Park (Szardża) – aleja z palmami i meczetem w tle, spacerowicze w skromnych strojach
  ['5b3a0bbb-e297-424a-8be7-6f85eb3b9b68', ['softplay_room-1']],  // 31.12 czwartek: Fun Block 06 Mall – sala zabaw dla dzieci, bez ludzi
  ['f047a9b1-f9dd-4d2a-a065-f5efab5cb88e', ['softplay-90']],  // 31.12 czwartek: Jump World Sharjah – zjeżdżalnie i basen z kulkami, bez ludzi (inne zdjęcie niż Fun Block obok)
]);

const FALLBACK_TYPE: [RegExp, RegExp, string[]][] = [
  [/seed \d vs seed|loser of q1|winner of q1/i, /^event:sport$/, ['cricket']],
  [/abu dhabi championship/i, /^event:sport$/, ['golf']],
  [/run series|race run|road run/i, /^event:sport$/, ['running']],
  [/arabian horse/i, /^event:sport$/, ['horse-80']],
  [/women'?s cycling/i, /^event:sport$/, ['cycling-1']],
  [/aloha under the stars/i, /^event:/, ['nightlife-3']],
  [/barrio fiesta|samaa festival|paddy'?s fest/i, /^event:/, ['festivals-4', 'festivals-3']],
  [/dates and honey/i, /^event:/, ['market-3']],
  [/basketball/i, /^event:sport$/, ['sport-2']],
  [/\bcamp\b|young travellers/i, /^event:(family|classes|culture)$/, ['kids-3']],
  [/national day.*buffet|festive national day/i, /^(event:food|deal:dinner)$/, ['dinner-5']],
  [/bbq|barbecue/i, /^(event:food|deal:dinner)$/, ['dinner-5']],
  [/buffet|feast/i, /^(event:food|deal:dinner)$/, ['dinner-5']],
  [/entrec[oô]te|wagyu|steak/i, /^deal:(dinner|night_out|lunch)$/, ['dinner-4', 'dinner-1']],
  [/shanghai|chinese|asian/i, /^(deal|event):/, ['dinner-11']],
  [/\btaco/i, /^deal:/, ['dinner-13']],
  [/pool day|pool access|pool pass/i, /^deal:day_pass$/, ['day_pass-1', 'day_pass-4']],
  [/getaway|escape|fall in love|staycation|bed (&|and) breakfast/i, /^deal:staycation$/, ['day_pass-7']],
];

// 3.12 (Bartosz): na ekranie głównym żadne zdjęcie nie może się powtórzyć – bierze pierwsze wolne z puli karty,
// a gdy cała pula zajęta, wolne zdjęcie z puli jej kategorii. Ten sam wpis w dwóch sekcjach ma to samo zdjęcie.
// 3.12 (Bartosz): kafelki kategorii na ekranie głównym – stałe, wybrane ręcznie zdjęcia (nie zdjęcie przypadkowego wydarzenia)
const TILE_PHOTO: Record<string, string> = {
  sport: 'running-3', festivals: 'festivals-1', music: 'concert-6', culture: 'culture-2', food: 'food-1', nightlife: 'nightlife-3',
  family: 'family-1', kids: 'family-1',  // 4.12 Bartosz: family-3 i festivals-2 wyglądały jak Europa (dęby, kurtki)
  classes: 'workshop-80', community: 'community-3', markets: 'market-2', market: 'market-2',  // 5.12: wcześniej były w komentarzu (nie działały)
};
// 7.12 Bartosz: kafelki kategorii w Places – prawdziwe zdjęcia miejsc z danego miasta (przejrzane ręcznie).
const CITY_TILE: Record<string, Record<string, string>> = {
  Dubai: { top: 'lm_downtown-1',  /* 20.12 Bartosz: burj_khalifa-14 w szerokim kafelku = ucięty środek wieży + logo EMAAR */ attractions: 'lm_dubai_frame-30', beaches: 'lm_p_kite_beach_dubai-2', museums: 'lm_museum_future-1',
    parks: 'lm_miracle_garden-2', kids: 'lm_p_dubai_safari-2', active: 'lm_p_skydive-3', markets: 'lm_p_gold_souk-30', daytrips: 'lm_p_hatta-1' },
  'Abu Dhabi': { top: 'lm_grand_mosque-14', attractions: 'lm_p_ferrari_world_abu_dhabi-1', beaches: 'lm_corniche-30', museums: 'lm_louvre-8',
    parks: 'lm_p_khalifa_park-2', kids: 'lm_p_seaworld_yas_island-2', markets: 'lm_p_mina_market-2', daytrips: 'lm_p_al_wathba_fossil_dunes-1' },
  // 21.12 (Bartosz 19.12: „Parks” w RAK = nabrzeże z ulicą i samochodami; Day Trips = czerwona pinezka z napisem) – przegląd kafelków wszystkich miast
  'Ras Al Khaimah': { parks: 'parks-62', daytrips: 'lm_jebel_jais-3' },
};
// 7.12: kafelki w Deals – zdjęcia bez ludzi i bez panoramy konkretnego miasta (pasują do każdego emiratu)
// 14.12: stałe zdjęcia kafelków (wcześniej brunch brał zdjęcie karty – wieżowce)
const DEAL_TILE: Record<string, string> = { ladies_night: 'ladies_night-2', happy_hour: 'happy_hour-2', brunch: 'brunch-1', day_pass: 'day_pass-4', night_out: 'night_out-2', quiz: 'quiz-1', breakfast: 'breakfast-1', lunch: 'lunch-4', dinner: 'dinner-1', staycation: 'staycation-1' };
export function dealTilePhoto(key: string): number | null {
  const nm = DEAL_TILE[key];
  return nm ? typeFiles(nm)[0] ?? null : null;
}
export function cityTilePhoto(city: string, key: string): number | null {
  const nm = CITY_TILE[city]?.[key];
  return nm ? typeFiles(nm)[0] ?? null : null;
}

export function tilePhoto(catKey: string, taken: Set<number>): number | null {
  const nm = TILE_PHOTO[catKey];
  const f = nm ? typeFiles(nm)[0] : undefined;
  if (f === undefined) return null;
  taken.add(f);
  return f;
}

// pule, w których każde zdjęcie pasuje do każdego wpisu kategorii (galeria, koncert, jedzenie, nocne życie, festyn)
const SAFE_POOLS: Record<string, string[]> = {
  culture: ['culture', 'artfair'], music: ['concert'], food: ['food', 'dinner'], nightlife: ['nightlife'], festivals: ['festivals'],
};

export function photoForUnique(item: Item, used: Map<string, number>, taken: Set<number>): number | null {
  const had = used.get(item.key);
  if (had !== undefined) return had;
  const p = photoPoolFor(item);
  if (!p.length) return item.kind === 'place' ? null : cityNet(item)[0] ?? null;
  const start = hash(item.key) % p.length;
  let pick: number | null = null;
  for (let k = 0; k < p.length && pick === null; k++) if (!taken.has(p[(start + k) % p.length])) pick = p[(start + k) % p.length];
  if (pick === null) {
    // 3.12: NIE sięgać po całą pulę kategorii (np. „community” = sprzątanie plaży przy święcie narodowym).
    // Tylko bezpieczne zamienniki tematu; inaczej zostaje własne zdjęcie (lepiej powtórka niż złe zdjęcie).
    const t = `${item.title} ${(item as any).rawTitle ?? ''}`;
    // 3.12 (Julka): dwa takie same zdjęcia obok siebie nie mogą być – bezpieczne ogólne pule dla kategorii,
    // w których każde zdjęcie z puli pasuje (galeria, koncert, jedzenie, nocne życie, festyn). Inne kategorie – bez zamienników.
    const SAFE = SAFE_POOLS;
    const alt = /eid al etihad|national day|union day|\b55\b/i.test(t) ? ['festivals-1', 'festivals-2', 'festivals-3', 'fireworks-1'] : [];
    const fam = (SAFE[String((item as any).catKey ?? '')] ?? []).flatMap((k) => [...(PHOTO_FILES[k] ?? [])]);
    const more = [...alt.flatMap((nm) => typeFiles(nm)), ...fam].filter((x) => !taken.has(x));
    pick = more.length ? more[0] : p[start];
  }
  used.set(item.key, pick);
  taken.add(pick);
  return pick;
}

export function photoFor(item: Item, avoid?: number | null): number | null {
  const p = photoPoolFor(item);
  if (!p.length) return item.kind === 'place' ? null : cityNet(item)[0] ?? null;
  let i = hash(item.key) % p.length;
  if (p.length > 1 && p[i] === avoid) i = (i + 1) % p.length;
  if (p[i] === avoid && avoid != null) {
    // 3.12 (Bartosz): na listach dwa takie same zdjęcia pod sobą – zamiennik z bezpiecznej puli kategorii
    const fam = (SAFE_POOLS[String((item as any).catKey ?? '')] ?? []).flatMap((k) => [...(PHOTO_FILES[k] ?? [])]).filter((x) => x !== avoid && !DISABLED.has(PHOTO_NAMES.get(x) ?? ''));
    if (fam.length) return fam[hash(item.key) % fam.length];
  }
  return p[i];
}
