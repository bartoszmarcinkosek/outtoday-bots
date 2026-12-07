// Ciemny motyw: granatowe tło, karty w przygaszonych kolorach kategorii.
// 7.12 Bartosz: podobne kategorie mają ten sam kolor we wszystkich zakładkach (jedzenie terakota, rodzina złoty,
//   natura szałwia, sport morski, sztuka śliwkowy, kreatywne lawenda, wieczór indygo, zakupy bursztyn, atrakcje róż, woda ocean).
// 7.12 Bartosz: nowa stonowana paleta (ocean, teal, złoto, terakota, lawenda, szałwia, róż, bursztyn, indygo, mięta),
//   + 11. kolor śliwkowy #9A4E9C (Classes w Events – Events ma 11 kategorii); złoto i mięta przyciemnione; każdy kolor karty ma kontrast ≥4.6 z białym tytułem. Bez fal/wzorów na kartach.
// 4.12 Bartosz: w każdej zakładce kategorie mają wyraźnie różne kolory (odstęp odcienia ≥ ~25°)
// 5.12 Bartosz: Gelasio w tytułach – apka, strona i kampania (jedna czcionka marki)
export const fonts = { head: 'Gelasio-SemiBold', headRegular: 'Gelasio-Regular' };

export const colors = {
  bg: '#112141',
  surface: '#192E53',
  chip: '#1F3961',
  primary: '#8FB4FF',  // 5.12 Bartosz: bez pomarańczowych akcentów (See all, For you, ramki)
  outline: '#8FB4FF',  // 5.12 Bartosz: obramówki nie pomarańczowe – jasnoniebieskie jak fale w logo
  text: '#EAF1FF',
  muted: '#AFC2E2',
  border: '#2E4972',
  free: '#7CF0C0',
  errorBg: '#5A1A1D',
  errorText: '#FFD0D2',
};

export type CategoryStyle = {
  label: string;
  card: string; // tło karty
  title: string; // tytuł na karcie
  sub: string; // tekst pomocniczy na karcie
  accent: string; // etykieta, filtr, przycisk
};

// Każda kategoria ma własny kolor. Żeby go zmienić, popraw wartości w jednej linii.
export const categories: Record<string, CategoryStyle> = {
  // Events
  music: { label: 'Music & Shows', card: '#8466B3', title: '#F7F5FA', sub: '#D9CFE7', accent: '#C8BBDD' },
  culture: { label: 'Art', card: '#9A4E9C', title: '#FAF5FA', sub: '#E7CFE7', accent: '#DCBBDD' },
  sport: { label: 'Sport', card: '#347F7D', title: '#F4FBFA', sub: '#CCEAE9', accent: '#B7E1E0' },
  food: { label: 'Food', card: '#B9583D', title: '#FBF5F3', sub: '#EDD1C9', accent: '#E6BDB2' },
  festivals: { label: 'Festivals', card: '#BE4D7B', title: '#FBF4F7', sub: '#ECCBD8', accent: '#E4B4C8' },
  nightlife: { label: 'Nightlife', card: '#5967B8', title: '#F4F5FA', sub: '#CDD1EA', accent: '#B8BEE0' },
  classes: { label: 'Classes', card: '#3E7A9D', title: '#F4F8FB', sub: '#CCDFEB', accent: '#B6D2E2' },
  nature: { label: 'Outdoors', card: '#4E7F68', title: '#F6F9F7', sub: '#D3E4DC', accent: '#C0D8CD' },
  community: { label: 'Community', card: '#427E72', title: '#F5FAF9', sub: '#D0E6E2', accent: '#BCDCD6' },
  // Places
  beaches: { label: 'Beaches', card: '#3E7A9D', title: '#F4F8FB', sub: '#CCDFEB', accent: '#B6D2E2' },
  parks: { label: 'Parks', card: '#4E7F68', title: '#F6F9F7', sub: '#D3E4DC', accent: '#C0D8CD' },
  museums: { label: 'Museums', card: '#9A4E9C', title: '#FAF5FA', sub: '#E7CFE7', accent: '#DCBBDD' },
  attractions: { label: 'Attractions', card: '#BE4D7B', title: '#FBF4F7', sub: '#ECCBD8', accent: '#E4B4C8' },
  active: { label: 'Active', card: '#347F7D', title: '#F4FBFA', sub: '#CCEAE9', accent: '#B7E1E0' },
  kids: { label: 'Family & Kids', card: '#8B7131', title: '#FBF9F4', sub: '#ECE3CA', accent: '#E4D6B4' },  // 5.12 Bartosz: jednolicie – Family & Kids wszędzie
  markets: { label: 'Shopping', card: '#AE6025', title: '#FCF7F2', sub: '#F2D8C4', accent: '#EDC7AB' },
  studios: { label: 'Studios', card: '#8466B3', title: '#F7F5FA', sub: '#D9CFE7', accent: '#C8BBDD' },
  daytrips: { label: 'Day Trips', card: '#427E72', title: '#F5FAF9', sub: '#D0E6E2', accent: '#BCDCD6' },
  // Stare klucze: zostają, żeby apka działała także przed uruchomieniem 05_categories.sql.
  family: { label: 'Family & Kids', card: '#8B7131', title: '#FBF9F4', sub: '#ECE3CA', accent: '#E4D6B4' },
  festival: { label: 'Festivals', card: '#BE4D7B', title: '#FBF4F7', sub: '#ECCBD8', accent: '#E4B4C8' },
  market: { label: 'Markets', card: '#AE6025', title: '#FCF7F2', sub: '#F2D8C4', accent: '#EDC7AB' },
  business: { label: 'Business', card: '#3E7A9D', title: '#F4F8FB', sub: '#CCDFEB', accent: '#B6D2E2' },
};

// Typy promocji w zakładce Deals. Kolory dobrane tak, żeby różniły się od siebie.
export const dealTypes: Record<string, CategoryStyle> = {
  day_pass: { label: 'Day pass', card: '#3E7A9D', title: '#F4F8FB', sub: '#CCDFEB', accent: '#B6D2E2' },
  ladies_night: { label: "Ladies' night", card: '#BE4D7B', title: '#FBF4F7', sub: '#ECCBD8', accent: '#E4B4C8' },
  brunch: { label: 'Brunch', card: '#8B7131', title: '#FBF9F4', sub: '#ECE3CA', accent: '#E4D6B4' },
  happy_hour: { label: 'Happy hour', card: '#AE6025', title: '#FCF7F2', sub: '#F2D8C4', accent: '#EDC7AB' },
  night_out: { label: 'Night out', card: '#5967B8', title: '#F4F5FA', sub: '#CDD1EA', accent: '#B8BEE0' },
  lunch: { label: 'Lunch', card: '#4E7F68', title: '#F6F9F7', sub: '#D3E4DC', accent: '#C0D8CD' },
  dinner: { label: 'Dinner', card: '#B9583D', title: '#FBF5F3', sub: '#EDD1C9', accent: '#E6BDB2' },
  quiz: { label: 'Quiz night', card: '#8466B3', title: '#F7F5FA', sub: '#D9CFE7', accent: '#C8BBDD' },
  breakfast: { label: 'Breakfast', card: '#427E72', title: '#F5FAF9', sub: '#D0E6E2', accent: '#BCDCD6' },
  staycation: { label: 'Staycation', card: '#347F7D', title: '#F4FBFA', sub: '#CCEAE9', accent: '#B7E1E0' },
};
export const DEAL_TYPE_ORDER = ['day_pass', 'brunch', 'ladies_night', 'happy_hour', 'night_out', 'quiz', 'breakfast', 'lunch', 'dinner', 'staycation'];

export function dealStyle(key: string | null | undefined): CategoryStyle {
  return dealTypes[key ?? ''] ?? { ...fallback, label: 'Other deal' };
}

const fallback: CategoryStyle = { label: 'Other', card: '#3F5478', title: '#EDF2F9', sub: '#C2CEDF', accent: '#B3C1D6' };

export function cat(key: string | null | undefined): CategoryStyle {
  const found = categories[key ?? ''];
  return found ?? { ...fallback, label: key ?? 'Other' };
}
