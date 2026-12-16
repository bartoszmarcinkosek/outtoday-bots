-- 16.12.2026 (decyzja Bartosza): wydarzenia cotygodniowe (np. „co sobotę”) dostają zapisane dni tygodnia (0 = niedziela … 6 = sobota),
-- a apka pokazuje je tylko w te dni – tak jak oferty. Puste = wydarzenie trwa codziennie między datą startu i końca (jak dotąd).
alter table events add column if not exists days_of_week smallint[];
