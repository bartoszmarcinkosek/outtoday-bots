// Ciemny motyw: granatowe tło, karty w przygaszonych kolorach kategorii.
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
  music: { label: 'Music', card: '#7350C8', title: '#F0EBFF', sub: '#CFC2FF', accent: '#C0B0FF' },
  culture: { label: 'Art', card: '#3566C8', title: '#EAF1FF', sub: '#B7CEFF', accent: '#A9C6FF' },
  sport: { label: 'Sport', card: '#176B53', title: '#E6FBF3', sub: '#A8E8D0', accent: '#8FE3C3' },
  food: { label: 'Food', card: '#933135', title: '#FFECEC', sub: '#FFC4C6', accent: '#FFB3B6' },
  festivals: { label: 'Festivals', card: '#B0337A', title: '#FFEAF6', sub: '#FFBFE3', accent: '#FFADDB' },
  nightlife: { label: 'Nightlife', card: '#A03FA8', title: '#FCEBFF', sub: '#EBC0F5', accent: '#E2A8F0' },
  classes: { label: 'Classes', card: '#7F6B06', title: '#FFF8DC', sub: '#F0E2A0', accent: '#E8D47A' },
  nature: { label: 'Outdoors', card: '#487116', title: '#F0FADF', sub: '#CDEBA0', accent: '#BFE38A' },
  community: { label: 'Community', card: '#914915', title: '#FFF0E5', sub: '#FFCFAD', accent: '#FFBE94' },
  // Places
  beaches: { label: 'Beaches', card: '#13727C', title: '#E3FAFC', sub: '#A5E6EC', accent: '#8FDEE6' },
  parks: { label: 'Parks', card: '#487116', title: '#F0FADF', sub: '#CDEBA0', accent: '#BFE38A' },
  museums: { label: 'Museums', card: '#3566C8', title: '#EAF1FF', sub: '#B7CEFF', accent: '#A9C6FF' },
  attractions: { label: 'Attractions', card: '#B0337A', title: '#FFEAF6', sub: '#FFBFE3', accent: '#FFADDB' },
  active: { label: 'Active', card: '#176B53', title: '#E6FBF3', sub: '#A8E8D0', accent: '#8FE3C3' },
  kids: { label: 'Family & Kids', card: '#237EB5', title: '#EDF2F9', sub: '#C2CEDF', accent: '#B3C1D6' },  // 5.12 Bartosz: jednolicie – Family & Kids wszędzie
  markets: { label: 'Shopping', card: '#914915', title: '#FFF0E5', sub: '#FFCFAD', accent: '#FFBE94' },
  studios: { label: 'Studios', card: '#A03FA8', title: '#FCEBFF', sub: '#EBC0F5', accent: '#E2A8F0' },
  daytrips: { label: 'Day Trips', card: '#237EB5', title: '#EDF2F9', sub: '#C2CEDF', accent: '#B3C1D6' },
  // Stare klucze: zostają, żeby apka działała także przed uruchomieniem 05_categories.sql.
  family: { label: 'Family & Kids', card: '#237EB5', title: '#EDF2F9', sub: '#C2CEDF', accent: '#B3C1D6' },
  festival: { label: 'Festivals', card: '#B0337A', title: '#FFEAF6', sub: '#FFBFE3', accent: '#FFADDB' },
  market: { label: 'Markets', card: '#13727C', title: '#E3FAFC', sub: '#A5E6EC', accent: '#8FDEE6' },
  business: { label: 'Business', card: '#237EB5', title: '#EDF2F9', sub: '#C2CEDF', accent: '#B3C1D6' },
};

// Typy promocji w zakładce Deals. Kolory dobrane tak, żeby różniły się od siebie.
export const dealTypes: Record<string, CategoryStyle> = {
  day_pass: { label: 'Day pass', card: '#13727C', title: '#E3FAFC', sub: '#A5E6EC', accent: '#8FDEE6' },
  ladies_night: { label: "Ladies' night", card: '#B0337A', title: '#FFEAF6', sub: '#FFBFE3', accent: '#FFADDB' },
  brunch: { label: 'Brunch', card: '#7F6B06', title: '#FFF8DC', sub: '#F0E2A0', accent: '#E8D47A' },
  happy_hour: { label: 'Happy hour', card: '#914915', title: '#FFF0E5', sub: '#FFCFAD', accent: '#FFBE94' },
  night_out: { label: 'Night out', card: '#A03FA8', title: '#FCEBFF', sub: '#EBC0F5', accent: '#E2A8F0' },
  lunch: { label: 'Lunch', card: '#176B53', title: '#E6FBF3', sub: '#A8E8D0', accent: '#8FE3C3' },
  dinner: { label: 'Dinner', card: '#933135', title: '#FFECEC', sub: '#FFC4C6', accent: '#FFB3B6' },
  quiz: { label: 'Quiz night', card: '#7350C8', title: '#F0EBFF', sub: '#CFC2FF', accent: '#C0B0FF' },
  breakfast: { label: 'Breakfast', card: '#487116', title: '#F0FADF', sub: '#CDEBA0', accent: '#BFE38A' },
  staycation: { label: 'Staycation', card: '#3566C8', title: '#EAF1FF', sub: '#B7CEFF', accent: '#A9C6FF' },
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
