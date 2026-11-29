// Karty, które mają pokazywać samą ikonkę, bo żadne z dostępnych zdjęć do nich nie pasuje
// (zasada właściciela: złe zdjęcie → tylko ikonka). Dopisuje nocna kontrola jakości:
// jedna linia = 'id pozycji', // tytuł – dlaczego
// Gdy powstanie pasujące zdjęcie albo reguła w photos.ts, linię można usunąć.
export const PHOTO_OFF = new Set<string>([
  '38f91abf-65c2-417a-ad93-33712cb12a69', // Spartan Kids at Tomorrow Run & Ride – bieg dla dzieci, a dostawał dorosłych na przeszkodach (porządna kontrola 29.11)
  '2f8edaef-3b8b-4cf6-9ab6-4072c081cc56', // Shisha With Mezzeh and Mocktail – sziszę i mocktaile, a dostawało pub z piwem i zespół rockowy (porządna kontrola 29.11)
  '89cff76e-b686-4737-97fd-7576a22ad3a5', // Mama After Dark - Night Swim – nocne pływanie w basenie, a dostawało klub i pub (porządna kontrola 29.11)
  'a2c0488f-a8ee-4042-aa65-a1b1fa84f67a', // Mushrif Mountain Bike Trail – trasa rowerowa MTB, a dostawała bieg górski (kontrola 29.11)
  '8d0dc0a1-e975-42c2-991b-2959a468c0f0', // Adventure Pass – rafting / park linowy, a dostawał basen z leżakami (kontrola 29.11)
  'b0b05d58-0931-42e6-9e1f-fb2ac0419d99', // Adult Adventure Pass – rafting / park linowy, a dostawał basen z leżakami (kontrola 29.11)
  'e4c3816a-f278-4aad-915c-a5bb0ff762b7', // Orange Wheels – sala zabaw, a dostawała zdjęcie tańca (przegląd 26.11)
  '8f9d6d1c-82fb-434e-8665-291eefc4bec3', // Al Ain Adventure – park raftingu, a dostawał widok góry
  '35eb6532-27ab-47ad-abe4-edd5957234bd', // Storytelling Tours – oprowadzanie po muzeum, a dostawało scenę teatru
  'ca1bd774-a10b-4dd9-aac9-6388120a8873', // Book an Easel – rysowanie przy sztaludze w muzeum, a dostawało książkę w bibliotece
  'cab8c08c-03fe-4513-9ace-536f0efdae54', // XCAT World Championship: Fujairah Grand Prix – wyścig łodzi motorowych, a dostawał bolid F1
  '7f4f1304-e035-400c-a3c0-dc6e91d36c76', // UAE National Day Celebrations – kilka miejsc w Szardży, a dostawało plażę Chorfakkan (tester 26.11)
  '6cbc99d5-6655-431b-9376-124826d5528e', // Kalba Corniche – nadmorska promenada, a dostawała miejski park z fontanną i wieżowcami (tester 26.11)
  'b5b65fe1-65e2-49fe-af56-f0abe095650e', // Al Hefaiyah Lake – jezioro w górach, a dostawało miejski park z fontanną (tester 26.11)
  '0c4f5222-9e11-44fa-a2cf-18404a6123fd', // Abu Dhabi Festival 2026 – festiwal muzyki klasycznej i sztuki (cała jesień), a dostawał scenę z laserami (tester 26.11)
  '04e99c0b-3477-47f3-bd64-c5dfd02f20e8', // ARTE Museum Dubai – cyfrowe projekcje (immersive), a dostawało salę z amforą (tester 27.11)
  '7553c09d-bbe3-4ca9-8d90-ee4506ca5cb0', // Sharjah Desert Theatre Festival – teatr pod gołym niebem na pustyni, a dostawał salę teatru z czerwoną kurtyną
  '6c398092-e8f7-42b2-b59a-f597626c3f14', // Al Fursan Eid Al Etihad Airshow at Kite Beach – pokaz odrzutowców nad plażą, a dostawał awionetkę nad pustynią
  '2b136d6b-ca50-4fb5-aea3-e9bd258356db', // Pool Day Access, Millennium Plaza (hotel przy Sheikh Zayed Rd) – dostawał plażę z Burj Al Arab (tester A 28.11)
  '02c64c07-4c73-444d-bd42-32d016ce370b', // New Year's Eve Celebrations (Mleiha National Park) – sylwester na pustyni pod gołym niebem, a dostawał stół sylwestrowy w sali (QC 28.11)
  'fbc3ed68-a33d-43d9-9f1d-6087cf1f74a9', // Indo Warehouse – New Year's Eve at the Penthouse Club – noc z DJ-em w klubie, a dostawał stół sylwestrowy ze świecami (QC 28.11)
  '64850fad-1cb5-4587-acfc-43f4a425ff36', // Bohemia Presents Mita Gami – DJ w beach clubie, a dostawał zespół rockowy (QC 28.11)
  '84876f6a-256e-4bd2-bb41-e80ffccb4a92', // Run for Everyone by Emirates Bodybuilding & Fitness Federation – bieg na wyspie Hudayriyat, a dostawał biegaczy wśród wydm (QC 28.11)
  'cfe4be7b-6abe-46a1-860e-0f371e1308ab', // Wild Winter Camp – obóz w Dubai Safari Park (zwierzęta), a dostawał krytą salę zabaw z kulkami (QC 28.11)
  'ac6dc233-20b2-46c3-8dad-85bc101ebc15', // Sharjah Architecture Triennial: Architecture Otherwise – wydarzenie w kilku miejscach, a dostawało zdjęcie jednego muzeum (QC 28.11)
  '96e65fb1-6ec8-406e-870a-0d68bd842f72', // Ajman Saray NYE Party with Live Band, DJ & Dancers – sylwester z zespołem i DJ-em, a dostawał parę tańczącą salsę (QC 29.11)
  'bb5b678d-be21-4838-aa94-5d3cbe9ba8cf', // Junior Fun At Skyfall – kryta sala zabaw dla dzieci, a dostawała plażę z leżakami (QC 29.11)
  '8d4dafb7-f791-41a4-8ddc-d2e3fc6745e2', // Private Sailboat Experience – rejs żaglówką, a dostawał brodzik z kabanami (QC 29.11)
  '0bf8de25-2411-4941-af57-a5caf5e9d25f', // Lost in Shanghai – kuchnia chińska (Hakkasan), a dostawała stek z makaronem (QC 29.11)
  'dd22361a-0264-4eef-b649-a21d08d413a6', // Taco Tuesday – taco, a dostawało stek z makaronem i winem (QC 29.11)
  'edb8fcfe-0f34-4708-b12c-8a8f35b0ba2e', // Eid Al Etihad Lunch Buffet Offer at Salt & Pepper – bufet lunchowy w dzień, a dostawał nocny stolik ze świecami (QC 29.11)
  '3fb592c6-6302-4b8f-bfb2-5c9a81b40c02', // Chinese New Year – rodzinny Chiński Nowy Rok w parku, a dostawał scenę festiwalu EDM (QC 29.11)
  'fb451528-75ed-4312-98d6-058dee9af117', // Christmas Day at Jumeirah Golf Estates – świąteczny dzień w kawiarni, a dostawał golfistę na polu (QC 29.11)
  'dc92c33b-22f7-4792-9ac4-7662d09eece6', // Fujairah International Arabian Horse Championship – pokaz koni arabskich, a dostawał wyścig konny z dżokejami (QC 29.11)
  '94452f84-3d5b-47a5-b147-80c01ee7cec4', // Etihad Museum Winter Camp (Week 2) – zimowy obóz w muzeum, a dostawał salę zabaw ze zjeżdżalniami (QC 29.11)
  '6483a98e-924e-4719-b3af-8651474c4e53', // The Young Travellers' Trail: From Desert to Oasis (Winter Camp, Week 2 – zimowy obóz w muzeum, a dostawał basen z kulkami (QC 29.11)
  '94558efc-fca6-4e01-aa21-d03e9f88b8c3', // Wagyu & Fries Tuesdays – wieczór ze stekiem wagyu, a dostawał znajomych przy koktajlach w barze (QC 29.11)
  '96ca965a-d0fd-446b-8bdb-e2488c61363d', // Salsa Social – wieczór salsy, a dostawał znajomych przy koktajlach w barze (QC 29.11)
  'd1383628-d71d-4cb8-858d-c4c9b3a4d589', // Arcade Card Top-Up Bonus – doładowanie karty do automatów (arcade), a dostawało zespół grający w pubie (QC 29.11)
  '854b43dc-4779-4b74-b3bc-a8ffae3da5e6', // Al Khor Kayak (Al Rafisah Dam) – kajaki na górskiej zaporze, a dostawały namorzyny (QC 29.11)
  '97b4e2a8-0f79-4318-b9b3-47665581f3b6', // Festive Market at Reform – jarmark świąteczny, a dostawał stół z indykiem (QC 29.11)
  'a02e6a7f-a3ac-4e82-9f2e-3d61c5a890ff', // Winter Camp 2026 (Al Ain Adventure) – obóz z raftingiem i kajakami, a dostawał krytą salę zabaw (tester B 29.11)
  'd327966d-07fb-46c6-9f2c-e852a4dcc64d', // Nature Tots at Terra Garden – zajęcia przyrodnicze dla maluchów w ogrodzie, a dostawały kopułę Al Wasl (tester B 29.11)
  'c5ebfc86-5c0e-4e6e-bff6-f7a645c15af0', // The Ripe Market at Abu Dhabi Grand Prix – stragany z rękodziełem, a dostawał bolid F1 na torze (tester B 29.11)
  '8b62547c-9901-4a2a-b7e5-03c3f4e43843', // Sound Bath & Manifestation Bonfire – wieczór przy ognisku w stajni, a dostawał jogę na plaży o wschodzie (tester B 29.11)
]);
