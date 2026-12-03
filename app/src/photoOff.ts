// Karty, które mają pokazywać samą ikonkę, bo żadne z dostępnych zdjęć do nich nie pasuje
// (zasada właściciela: złe zdjęcie → tylko ikonka). Dopisuje nocna kontrola jakości:
// jedna linia = 'id pozycji', // tytuł – dlaczego
// Gdy powstanie pasujące zdjęcie albo reguła w photos.ts, linię można usunąć.
export const PHOTO_OFF = new Set<string>([
  '69cd86d5-c5fc-4195-9da8-c9d1c8176047', // Guggenheim Abu Dhabi: Art That Connects People and Cultures – sztuka w muzeum, a dostawała tancerzy ludowych na dziedzińcu (tester A 3.12)
  '38f91abf-65c2-417a-ad93-33712cb12a69', // Spartan Kids at Tomorrow Run & Ride – bieg dla dzieci, a dostawał dorosłych na przeszkodach (porządna kontrola 29.11)
  '2f8edaef-3b8b-4cf6-9ab6-4072c081cc56', // Shisha With Mezzeh and Mocktail – sziszę i mocktaile, a dostawało pub z piwem i zespół rockowy (porządna kontrola 29.11)
  '89cff76e-b686-4737-97fd-7576a22ad3a5', // Mama After Dark - Night Swim – nocne pływanie w basenie, a dostawało klub i pub (porządna kontrola 29.11)
  'a2c0488f-a8ee-4042-aa65-a1b1fa84f67a', // Mushrif Mountain Bike Trail – trasa rowerowa MTB, a dostawała bieg górski (kontrola 29.11)
  '8d0dc0a1-e975-42c2-991b-2959a468c0f0', // Adventure Pass – rafting / park linowy, a dostawał basen z leżakami (kontrola 29.11)
  'b0b05d58-0931-42e6-9e1f-fb2ac0419d99', // Adult Adventure Pass – rafting / park linowy, a dostawał basen z leżakami (kontrola 29.11)
  '8f9d6d1c-82fb-434e-8665-291eefc4bec3', // Al Ain Adventure – park raftingu, a dostawał widok góry
  '35eb6532-27ab-47ad-abe4-edd5957234bd', // Storytelling Tours – oprowadzanie po muzeum, a dostawało scenę teatru
  'ca1bd774-a10b-4dd9-aac9-6388120a8873', // Book an Easel – rysowanie przy sztaludze w muzeum, a dostawało książkę w bibliotece
  'cab8c08c-03fe-4513-9ace-536f0efdae54', // XCAT World Championship: Fujairah Grand Prix – wyścig łodzi motorowych, a dostawał bolid F1
  '7f4f1304-e035-400c-a3c0-dc6e91d36c76', // UAE National Day Celebrations – kilka miejsc w Szardży, a dostawało plażę Chorfakkan (tester 26.11)
  '0c4f5222-9e11-44fa-a2cf-18404a6123fd', // Abu Dhabi Festival 2026 – festiwal muzyki klasycznej i sztuki (cała jesień), a dostawał scenę z laserami (tester 26.11)
  '7553c09d-bbe3-4ca9-8d90-ee4506ca5cb0', // Sharjah Desert Theatre Festival – teatr pod gołym niebem na pustyni, a dostawał salę teatru z czerwoną kurtyną
  '6c398092-e8f7-42b2-b59a-f597626c3f14', // Al Fursan Eid Al Etihad Airshow at Kite Beach – pokaz odrzutowców nad plażą, a dostawał awionetkę nad pustynią
  '02c64c07-4c73-444d-bd42-32d016ce370b', // New Year's Eve Celebrations (Mleiha National Park) – sylwester na pustyni pod gołym niebem, a dostawał stół sylwestrowy w sali (QC 28.11)
  'fbc3ed68-a33d-43d9-9f1d-6087cf1f74a9', // Indo Warehouse – New Year's Eve at the Penthouse Club – noc z DJ-em w klubie, a dostawał stół sylwestrowy ze świecami (QC 28.11)
  '64850fad-1cb5-4587-acfc-43f4a425ff36', // Bohemia Presents Mita Gami – DJ w beach clubie, a dostawał zespół rockowy (QC 28.11)
  '84876f6a-256e-4bd2-bb41-e80ffccb4a92', // Run for Everyone by Emirates Bodybuilding & Fitness Federation – bieg na wyspie Hudayriyat, a dostawał biegaczy wśród wydm (QC 28.11)
  'ac6dc233-20b2-46c3-8dad-85bc101ebc15', // Sharjah Architecture Triennial: Architecture Otherwise – wydarzenie w kilku miejscach, a dostawało zdjęcie jednego muzeum (QC 28.11)
  '96e65fb1-6ec8-406e-870a-0d68bd842f72', // Ajman Saray NYE Party with Live Band, DJ & Dancers – sylwester z zespołem i DJ-em, a dostawał parę tańczącą salsę (QC 29.11)
  'bb5b678d-be21-4838-aa94-5d3cbe9ba8cf', // Junior Fun At Skyfall – kryta sala zabaw dla dzieci, a dostawała plażę z leżakami (QC 29.11)
  '8d4dafb7-f791-41a4-8ddc-d2e3fc6745e2', // Private Sailboat Experience – rejs żaglówką, a dostawał brodzik z kabanami (QC 29.11)
  'edb8fcfe-0f34-4708-b12c-8a8f35b0ba2e', // Eid Al Etihad Lunch Buffet Offer at Salt & Pepper – bufet lunchowy w dzień, a dostawał nocny stolik ze świecami (QC 29.11)
  '3fb592c6-6302-4b8f-bfb2-5c9a81b40c02', // Chinese New Year – rodzinny Chiński Nowy Rok w parku, a dostawał scenę festiwalu EDM (QC 29.11)
  'fb451528-75ed-4312-98d6-058dee9af117', // Christmas Day at Jumeirah Golf Estates – świąteczny dzień w kawiarni, a dostawał golfistę na polu (QC 29.11)
  'dc92c33b-22f7-4792-9ac4-7662d09eece6', // Fujairah International Arabian Horse Championship – pokaz koni arabskich, a dostawał wyścig konny z dżokejami (QC 29.11)
  '96ca965a-d0fd-446b-8bdb-e2488c61363d', // Salsa Social – wieczór salsy, a dostawał znajomych przy koktajlach w barze (QC 29.11)
  'd1383628-d71d-4cb8-858d-c4c9b3a4d589', // Arcade Card Top-Up Bonus – doładowanie karty do automatów (arcade), a dostawało zespół grający w pubie (QC 29.11)
  '854b43dc-4779-4b74-b3bc-a8ffae3da5e6', // Al Khor Kayak (Al Rafisah Dam) – kajaki na górskiej zaporze, a dostawały namorzyny (QC 29.11)
  '97b4e2a8-0f79-4318-b9b3-47665581f3b6', // Festive Market at Reform – jarmark świąteczny, a dostawał stół z indykiem (QC 29.11)
  'a02e6a7f-a3ac-4e82-9f2e-3d61c5a890ff', // Winter Camp 2026 (Al Ain Adventure) – obóz z raftingiem i kajakami, a dostawał krytą salę zabaw (tester B 29.11)
  'd327966d-07fb-46c6-9f2c-e852a4dcc64d', // Nature Tots at Terra Garden – zajęcia przyrodnicze dla maluchów w ogrodzie, a dostawały kopułę Al Wasl (tester B 29.11)
  'c5ebfc86-5c0e-4e6e-bff6-f7a645c15af0', // The Ripe Market at Abu Dhabi Grand Prix – stragany z rękodziełem, a dostawał bolid F1 na torze (tester B 29.11)
  '8b62547c-9901-4a2a-b7e5-03c3f4e43843', // Sound Bath & Manifestation Bonfire – wieczór przy ognisku w stajni, a dostawał jogę na plaży o wschodzie (tester B 29.11)
  'e1ef4108-d4ce-4a86-aadc-5df16bb3e96e', // Hala Mohanlal – The Complete Lalettan Show – dostawał harbiyę (folklor emiracki)
  '10fbc772-0bb4-4c0c-83ad-1cbc795d5727', // Family Sundays at the Jameel: Artist Rooms and Worlds – AI 2026-11-29: Science lab experiment doesn't fit a family art session at an arts centre. (było kids-3)
  '5ddebc7d-0e91-4c7a-94e4-08c2843c6e0b', // Tulip Installation for Eid Al Etihad – AI 2026-11-29: Night scene for a late-afternoon tulip installation; no tulips or daytime setting. (było festivals-1)
  '8bdf228a-77ea-4b0a-b9be-a0318b43b137', // SOPM Winter Music Camp – AI 2026-11-29: Science experiment photo for a music camp; wrong kind of activity. (było kids-3)
  '6e59028c-fcb7-4638-9b76-717e02cc9506', // UAE Flower Farm – AI 2026-11-29: Shows a vegetable crop farm in desert, not a mountain flower farm with blooms. (było cropfarm-1)
  '70f9ea87-dde6-4bfa-a7eb-3561bfa77457', // Co Chocolat Factory & Cafe – AI 2026-11-29: Pasta-making class, not chocolate factory; wrong kind of thing. (było cooking-1)
  '6a28e660-b89a-4d0a-8b09-4efa4203d979', // Lunch Set Menu – AI 2026-11-29: Shows Levantine mezze and a seaside town, not modern Asian dishes or Burj Khalifa views. (było lunch-6)
  '81b8af65-8340-4a26-a8a2-efc817cf4e81', // Sundown at Turtle Bay – AI 2026-11-29: Shows nachos, but the deal is for sushi rolls, so the cuisine is wrong. (było happy_hour-9)
  'd1033c8e-ee94-4e12-8097-08827a46c465', // December Ladies' Happy Hours – free shisha for ladies – AI 2026-11-29: Ladies-only shisha deal shows a man and sushi dining, not shisha. (było ladies_night-8)
  'fc0bb7f1-ef8c-4f68-9190-693bf2483e79', // Papas Ladies' Night – AI 2026-11-29: Ladies-only Italian night, but photo shows a man and sushi. (było ladies_night-8)
  '468be126-c222-4408-a4f6-cad6214f330e', // La Fontaine's Fables holiday camp – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  '9c097fec-dbe9-4ded-b6d5-710d58d5aabb', // Disney's The Lion King Live in Concert – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  'a0240b60-9103-4c39-a83f-9611b91a33a8', // Disney's Frozen Live in Concert – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  'e827091b-e278-460f-be7f-181c71426e90', // Winter Splash Camp – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  '10c67c12-82d6-4cf1-aa64-6f05ebc3c992', // Mirzam Chocolate Makers – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  '3dd16c36-0fd1-45a2-9f37-51a6e4ffb6bd', // Bella's Friday Late Brunch – From Aperitivo to After Dark – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  '8cf75e32-13fc-47aa-b6fb-257113df429a', // Business Lunch at Vera Versilia – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  'a7d8db20-f4d0-46bc-9a35-58d3daaa4c15', // Skyline Pool Escape at Level 47 – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  'fa3053fc-4598-431a-878c-87b4857e2d44', // Kanpai Hours – kontrola AI całej bazy 29.11, potwierdzone ręcznie
  'b645768d-cc7d-4118-a870-6efcd0f88b54', // Archaeology of the UAE Conference 2026 – konferencja w sali muzeum, a dostawała uliczkę starej wioski (nocna kontrola 30.11)
  '386f4e3c-509c-49e2-86e4-4b7e8f860f6b', // DYSTINCT1 New Year's Eve Concert at MOTN Festival – koncert na festiwalu, a dostawał stół sylwestrowy (nocna kontrola 30.11)
  '58e25761-3e1c-4460-97f8-c9939c6d9468', // Christmas Festive Celebration at 261 Lawn & Terrace – AI 2026-11-30: Beach and sea backdrop for an inland golf-club lawn venue (było xmas-34)
  'd69315f1-a896-429d-9cbb-25f1d718501b', // Christmas Tree Lighting Celebration at Swissôtel Al Ghurair at Swissot – AI 2026-11-30: Shows a beach and sea, but the venue is an inland city-centre hotel in Deira. (było xmas-34)
  '0038f5ea-505a-4dd4-bc93-969c96609560', // Disney's Encanto Live in Concert – AI 2026-11-30: A cinema screen room, not a live concert at an arena. (było cinema_indoor-2)
  '18eedfd2-442c-4824-a7db-5f9916b651da', // Festive Cabaret Edition White Party – AI 2026-11-30: Indoor festive decor doesn't match a nightlife white party at a beach venue. (było xmas-35)
  '3b3b2703-038d-49dd-9e19-97e59dd020a8', // Nabil Shuail, Al Dhuwaihi & Ali Abdullah in a Kuwaiti Musica – AI 2026-11-30: Shows a waterfall, not an outdoor amphitheatre or music venue in Khorfakkan (było lm_khorfakkan_amph-31)
  'ce8a4558-f03b-48bd-9be2-3c9c2f3fd931', // Expo City Dubai Winter Camp – AI 2026-11-30: Soft-play hall doesn't match a Terra (Expo City) winter camp, which is a discovery and education ven (było kids-2)
  'de4fac33-ae83-493e-9338-b01bd310557b', // Naughty Noodles Brunch Christmas Special at Maiden Shanghai – AI 2026-11-30: Italian panettone doesn't fit a Chinese noodle brunch at Maiden Shanghai. (było xmas-31)
  '1477e1db-b0fa-48dd-a453-0d0f9b6f58d7', // Bee Garden – Beekeepers Foundation – AI 2026-11-30: Shows a vegetable farm with no bees, hives or flowers, not a bee garden. (było cropfarm-1)
  '1deb9a6f-5119-4edf-bc18-3699a545cea6', // Bla Bla Dubai – AI 2026-11-30: Shows a marina skyline rather than the beach or pool a beach club card needs (było lm_marina-32)
  '2d58a344-44f7-421f-b594-ac8f8081cdff', // Musical Road – AI 2026-11-30: Shows a rural mountain wadi road, not the urban Fujairah street with rumble strips (było daytrips-1)
  'c1f87478-2500-47a7-9cd6-a2a1ea26f1ef', // Dolphin Park – AI 2026-11-30: Card is a park with lawns, barbecue spots and playgrounds, not a dolphin pool. (było dolphin-2)
  'cc900674-70b0-471f-a795-16487ce64709', // Sharjah Safari – AI 2026-11-30: Skyline resembles Dubai, but the card is a Sharjah safari park in Al Dhaid (było zoo-1)
  'd1014fc1-12fc-4f5b-96bb-6820697ce23d', // Kefi Books, Board Games & Coffee – AI 2026-11-30: Subjects' faces are rendered as blank white shapes, obviously distorted (było boardgames-2)
  '2d60f48f-ac8b-440a-aea1-38b5a84a671a', // Weekend Brunch - Afternoon Session – AI 2026-11-30: Pub happy-hour snacks and beer, not a weekend brunch spread; the file was made for happy hour. (było happy_hour-7)
  '5806d720-e595-490a-8be4-617cb82e2995', // Pool & Beach Day Pass – Delano Dubai – AI 2026-11-30: Right city and area, but it shows the marina rather than the pool or beach the pass is for. (było lm_marina-33)
  '6c3ab9ad-d348-409e-851b-6fb9e22d3713', // Foxy Hours – AI 2026-11-30: Beach and sea picture for Crafty Fox at Yas Links, a golf-course venue, not a beach (było happy_hour-9)
  '87f78776-fa49-4b1e-88b4-3b486c4d16a1', // Pool & Beach Pass with Breakfast – Taj Exotica The Palm – AI 2026-11-30: Right area, but shows towers and marina at dusk, not a beach or pool day pass (było lm_palm-30)
  'e1b75605-8cf2-4166-9d78-ef2901283dc8', // Happy Hour – AI 2026-11-30: Beachfront scene for a business-park venue in Dubai Hills, which is clearly inland (było happy_hour-9)
  'f3841500-4037-4957-a8e8-d9479ca3db49', // Sunset Dinner on the Beach – AI 2026-11-30: Card promises a sunset beach dinner; photo is clearly night on a terrace, with no beach or sunset. (było dinner-1)
  'f3c58035-304d-4c73-80cd-9a17dd27c1db', // Ladies Night at Claw BBQ RAK – AI 2026-11-30: Shows a beach rather than the BBQ restaurant or its ladies night setting. (było lm_v_hampton_marjan-30)
  'a054b132-f28d-48ac-a5a0-61bcf009cd0f', // Dubai Investments Green Run 2027 - 3KM and 5KM – AI 2026-11-30: Seafront setting doesn't fit an inland business park venue like DIP (było running-1)
  '0d699ba4-f756-4c34-aa39-5b469006b364', // Aatmanaad – ragi i medytacja w ToDA, a zdjęcie festiwalu z laserami (tester A 1.12, było concert-1)
  '86f70f93-17af-412b-9583-904dc8d828f8', // Stephen Speaks Live w Miracle Garden – koncert, a zdjęcie alejki z kwiatów (tester A 1.12, było lm_miracle_garden-31)
  '1b054777-a3d2-41fd-9eb5-463dae5f6935', // Al Ain Equestrian, Shooting & Golf Club Men's Amateur Open – AI 2026-12-01: Horse riding in the desert doesn't match a men's amateur golf open. (było horse-2)
  '3a65fc80-0f31-47e7-a0ce-87ca5ad9b807', // Al Ain Equestrian, Shooting & Golf Club Junior Open – AI 2026-12-01: Horse racing photo for a junior golf tournament, a different kind of event. (było horse-1)
  '4b1094c4-f8be-440c-8d73-a490e752b201', // Arabian Ranches Golf Club Ladies Open – AI 2026-12-01: Shows a man on a ladies-only golf tournament card. (było golf-1)
  '5d508b20-bade-4c09-b06a-00a3c17a967b', // MASFOUT X Rowing Powered by Infinity Gym – AI 2026-12-01: Sunset scene for an 08:00 indoor rowing event; no rowing machines visible. (było fitness-1)
  '6590967c-744b-4824-9994-149e117cc06b', // The Language of Love – A Vendamour Production – AI 2026-12-01: Daytime outdoor terrace, but the event is an 8pm indoor theatre show. (było lm_madinat-32)
  '67b52fb5-62f8-4de4-87dc-ceae1f076a48', // Al Ain Equestrian, Shooting & Golf Club Ladies Amateur Open – AI 2026-12-01: Horse racing photo for a ladies' golf open; wrong activity and men shown on a ladies-only event. (było horse-1)
  '7bf067ce-c82d-4358-9276-d46627b1a2df', // Christmas Tree Lighting at Sofitel Dubai Downtown – AI 2026-12-01: Card is an indoor hotel lobby tree lighting, but the photo shows a beach setting. (było xmas-9)
  'a80b55d4-3a1f-421c-b961-03f06cf0b5c4', // Bella's Big Emotion Playdate – poranny spektakl dla małych dzieci, a dostawał uliczkę Alserkal Avenue (tester A 2.12)
  'ab02b3d6-f335-4ed6-839e-f9b2b3219208', // UAE National Day Workshop – AI 2026-12-02: Looks like an office meeting, not a family art workshop at an art foundation. (było workshop-2)
  'bcec95a1-fb24-4862-97ea-10cbf0c83798', // Ladies Basketball Social Game – AI 2026-12-02: Shows football, not basketball; the card is a basketball event. (było sport_ladies-1)
  'c8f1d210-3c15-4cb4-bd82-737000ea25dd', // Winter Camp 3 Days – AI 2026-12-02: Soft-play centre, not a cultural campus camp at Alliance Française. (było kids-4)
  'e42eae0e-7797-4d47-b935-ac096bc6454c', // New Year Miracles – Children's Musical – AI 2026-12-02: Nightclub-style adult cabaret, not a daytime children's New Year musical (było theatre-3)
  'ede06b5c-531a-4f73-b8cb-7884e2ee8568', // Fujairah Kids Fun Run 2026 – AI 2026-12-02: Background skyline with a Burj Khalifa-like tower suggests Dubai, not Fujairah (było kidsrun-1)
  '40e0eb9f-2ad7-46cf-af57-ed8d9539030c', // Afternoon Lounge – AI 2026-12-02: Afternoon lounge at 16:00 shown as a late-night club scene (było dj-1)
  '0f45d4b8-80be-44b1-a634-f107258a9f01', // Creek Sightseeing Cruise with Unlimited Pizza – AI 2026-12-03: Card promises unlimited pizza on a Creek cruise; photo shows a non-Italian mezze spread, not pizza or a cruise (było food-1)
  '13e0e753-a5a4-4100-8a6c-7c10080ce379', // UAE National Day Traditional Emirati Handcrafting Celebration – AI 2026-12-03: Corporate meeting room, not a traditional handcrafting showcase with artisans (było workshop-2)
  '4bedc8f4-a3a8-4e8d-ae88-c94b644dbc60', // Zuma Ras Al Khaimah Desert Pop-up Lunch – AI 2026-12-03: Desert pop-up lunch shown with a sea view, which doesn't fit a desert venue. (było lunch-6)
  'bfc73174-6a1f-4eb4-8dfe-a33ef463fb57', // F1 Weekend House Music at Stardeck – AI 2026-12-03: Motorsport track shown for a nightclub house music event at Stardeck (było motorsport-2)
  'db99e9cf-1277-4d25-bdf7-9c2b514eed64', // Christmas Eve & Christmas Day Dinner at Shang Palace – AI 2026-12-03: Italian panettone does not match a Chinese cuisine Christmas dinner at Shang Palace. (było xmas-31)
  '396c8a4e-3e8f-47f2-b957-bb49f0b1ed5a', // Souk Madinat Jumeirah – AI 2026-12-03: Looks like a themed fantasy-park alley, not Souk Madinat Jumeirah's canal-side souk (było lm_madinat-30)
  '683badee-78fd-4857-8958-007a665cc113', // True Gamers Yas Mall – AI 2026-12-03: Outdoor amusement ride shown for an indoor esports and gaming club (było attractions-2)
  'e74526fc-ae5c-4906-9166-486ce528d0eb', // Central Yas Bay – AI 2026-12-03: Shows an outdoor ride, but the venue is an indoor bowling, arcade and dining spot. (było attractions-2)
  '64006c7f-e77d-4da1-9d9d-9947728da72a', // Thirsty Thursday – AI 2026-12-03: Burj Khalifa skyline on a card for an Abu Dhabi venue (było night_out-7)
  '803f80e6-e496-466a-81de-8f1ed34b61d0', // Women's Day Friday Entry – AI 2026-12-03: Beach and sea suggest a coastal resort, but this is an inland Al Warqa waterpark. (było day_pass-6)
]);
