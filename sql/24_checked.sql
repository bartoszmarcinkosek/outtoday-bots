-- 1.12.2026 (decyzja Bartosza): drugi znaczek „Checked by OutToday · <miesiąc>” dla kart bez organizatora/oficjalnej strony
-- (wadi, tamy, plaże, suki), sprawdzonych przez tester kart: istnieją, pinezka, opis i zdjęcie pasują, nie są zamknięte.
alter table places add column if not exists checked_at timestamptz;
