# SnowCar → Unreal Engine 5.9

Brauzer oyununun modellərini, materiallarını və məntiqini Unreal layihəsinə köçürən alətlər.
Layihənin özü `D:\SnowCarUE` qovluğundadır və bu repoda deyil: içində Epic-in Vehicle şablonunun faylları var, onları açıq repoya qoymaq olmaz.

## Layihəni sıfırdan qurmaq

1. Vehicle (Blueprint) şablonundan `D:\SnowCarUE\SnowCar.uproject` yarat. Qoşmalar: ChaosVehiclesPlugin.
2. Modelləri çıxar: `node unreal/export.mjs D:\SnowCarUE\Import car`, sonra eyni əmri `driver`, `world`, `clouds`, `map`, `test`, `snow` və `menu` ilə. Niva-nın salon kartı: `node unreal/driver/card.mjs niva`. Səslər: `node unreal/sounds.mjs D:\SnowCarUE\Import\snd`.
3. İdxal: `powershell -File unreal/run.ps1 import_assets.py`
4. Gizli redaktoru aç (ayrıca pəncərədə): `powershell -File unreal/server.ps1 -Rhi`
5. Git Bash-də ardıcıl: `unreal/ue.sh materials.py 300`, `clouds.py`, `fixes_mat.py`, `meshes.py`, `car.py`, `cabin.py`, `sounds.py`, `lamps.py`, `car_spray.py`, `car_sound.py`, `car_drive.py`, `car_snow.py`, `driver.py`, `cabin_life.py`, `car_logic.py`, `shots.py`, `level.py`, `weather_logic.py`, `testground.py`, `options.py` (əvvəl `node unreal/font.mjs`), `atlas.py`, `ui.py`, `menu.py`, `controller.py`. Son dördü həmişə bu sıra ilə: atlas oyunun idarəedicisini silir, controller onu yenidən yaradır

Ağır addımlar (`cabin.py`, `driver.py`) üçün `unreal/fresh.sh cabin.py:import,surfaces driver.py:logic` hər dəfə redaktoru təmiz yaddaşla açır; iki nöqtədən sonra yalnız lazım olan hissələr yazılır.

Layihənin öz ayarları: `Config/DefaultGame.ini` (`MapsToCook`: `SnowValley` və `TestGround`), `Config/DefaultScalability.ini` (aşağı keyfiyyətdə də sadə kölgə, yüksəkdə süzgəcli kölgə) və `Config/DefaultEditorSettings.ini` (redaktorda dayandırmaq Shift+Esc, çünki Esc oyunun menyusudur).

`run.ps1` və `server.ps1` yaddaş bitmək üzrə olanda yalnız öz proseslərini dayandırır. Gizli redaktorun ayrıca, yüngül qrafika ayarı var (`Saved/hidden/GameUserSettings.ini`), ona görə testlər oyunçunun seçimlərinə toxunmur.

Test yığımında `ke * BenchMap` uçuşu ölçmək, `ke * ShotMap 0` (0 arxa, 1 qabaq, 2 salon) onu şəkillərə çəkmək üçündür. Salonu `ke * ShotCabin`, `ke * ShotAround` (şəkil) və `ke * BenchCabin` (ölçü) yoxlayır.

Gizli redaktorda oyun 9 GB yaddaş tutur, ona görə salon və əllər yığılmış test oyununda yoxlanır: `package.ps1 -Config Development`, sonra `shots.sh`, `acts.sh`, `passes.sh`.

## Başqa maşın üçün sürücü

1. `unreal/cars/niva.js` faylını köçür, yeni salonun ölçülərini yaz (metr, dərəcə). `cars/test_van.js` sağ sükanlı, avtomat nümunədir, oyunda yoxdur.
2. `node unreal/driver/card.mjs <ad>`: tutuş cədvəlini hesablayır, qolların toxunmadığını yoxlayır, `card_<ad>.json` yazır.
3. `node unreal/export.mjs D:\SnowCarUE\Import driver_<ad>`: bu oturacaqda oturan bədən.
4. `unreal/fresh.sh driver.py:import,materials,card`: `Cards/DA_<Ad>` yaranır.
5. Maşının öz Blueprint-i `cabin_life.py`-dəki kimi `BP_Driver`-i yaradır, kartı və sükan, qol, əyləc, kamera hissələrini verir, hər kadr `Move` çağırır, basılan düyməni `Done`-dan oxuyur.

Heç nəyi dəyişməməli olan işdən əvvəl və sonra: `drive.sh qovluq`, sonra `node unreal/same.mjs qovluq1 qovluq2`. Test oyununda həqiqi düymə: `Input.+key J`, `Input.-key J`. `MAP=TestGround bash acts.sh ...` test meydanında oynayır.

## Fayllar

| Fayl | İş |
|---|---|
| `export.js`, `export.mjs` | oyunun öz kodu ilə modelləri qurub GLB, PNG və JSON kimi yazır |
| `py/materials.py`, `py/mat.py`, `py/clouds.py`, `py/fixes_mat.py` | oyunun GLSL shader-lərinin Unreal qarşılığı |
| `py/meshes.py`, `py/reimport.py` | Nanite, toqquşma, material təyini, seçilmiş modeli yeniləmək |
| `driver/` | sürücü: `hand.js` (əlcəyin forması və sümükləri), `grip.js` (sükanı hər bucaqda tutmaq, dirsək), `poses.js` (ötürücü, əyləc, düymə), `arm.js`, `body.js`, `belt.js` (bədənin üstündə gərilmiş kəmər, dil), `glove-bake.js` (dəri və tikiş şəkilləri), `export.js`; `look.mjs` əlin şəklini redaktorsuz çəkir, `check.mjs` barmaqla sükanın məsafəsini, `steer.mjs` bütün sükan bucaqlarında iki qolun arasındakı boşluğu ölçür, `card.mjs` karta görə hamısını hesablayır; `steer.mjs` barmaqları əsl sükan forması ilə də tutuşdurur, `head.mjs` başın ekranda neçə faiz yelləndiyini oyunun jurnalından oxuyur |
| `items.js` | telefon, stəkan, kağızlar, düymə işarələri, radio ekranı, fırlanan dəstək |
| `py/cabin.py`, `py/bring.py` | salonun materialları, ekranlar, güzgü şəkilləri; seçilmiş modelləri idxal etmək |
| `cars/` | salon kartları: bir maşının sürücü üçün lazım olan bütün ölçüləri |
| `py/driver.py` | `BP_Driver` və `BP_CabinCard`: döndərmə, sürət atma, düymə növbəsi, kəmər, qollar, ayaq, başın yayı, siçanla baxmaq; hər şeyi kartdan oxuyur |
| `py/cabin_life.py` | Niva-nın öz tərəfi: sürücünü oturtmaq, hər düymənin işi və adı, dəstəklər, radio, qızdırıcı, güzgülər, ekranlar, buz, asılqan və kağızlar |
| `py/car.py`, `py/car_logic.py` | `BP_Niva`: fizika, hissələr, işıqlar, pəncərələr, qar izləri |
| `testground.js`, `py/testground.py` | test meydanı: bütün ölçülər `LAYOUT`-dadır (yoxuşlar, qar zolaqları, çala-çuxur yolu, qaranlıq zal); ayrıca səviyyə və maşını ölçən `BP_TestGround` |
| `snowparts.js`, `py/car_snow.py` | maşının daşıdığı və itələdiyi qar: bamperin qabağındakı topa, iz kənarındakı kəsəklər, uçan topalar, dam, kapot, güzgü və faraların qarı |
| `py/snow_mat.py`, `py/tracks_mat.py` | qarın materialı (buz, parıltı, küləyin sürüdüyü qar); izlərin iki şəkli: maşının ətrafı (4,7 sm) və bütün yer (18 sm) |
| `climb.mjs`, `snow.mjs`, `play.mjs` | test oyununda ölçü: yoxuşlar və əl əyləci; 0–60, dayanma yolu, izin buza dönməsi, ilişib çıxmaq |
| `radio.mjs` | radionun üç musiqisi, notla yazılıb (başqasının mahnısı deyil) |
| `press.mjs` | test oyununda hər düyməyə baxır, klikləyir, işin görüldüyünü yoxlayır |
| `sounds.mjs`, `py/sounds.py`, `py/car_sound.py` | mühərrik, külək, qar, sürüşmə, düymə və rele səsləri |
| `py/car_drive.py`, `py/car_spray.py` | brauzerdəki sürüş hissi: əyləc, sürüşmə, drift, dayanma; təkər altından qar tozu |
| `options.json`, `py/options.py`, `py/optlist.py` | bütün ayarlar, düymələr və sözlər (az, en) bir yerdə; Unreal-da `DA_Options`. Yeni ayar siyahının sonuna bir sətirdir, işi isə `py/menu_logic.py`-də `DO`-ya yazılır |
| `menuart.js` | menyunun arxa fonu: alaqaranlıqda təkər izləri, brauzerdə bir dəfə çəkilir |
| `py/menu.py`, `py/menu_logic.py` | menyunun görünüşü və işi: başlanğıc, pauza, hazırlıq ekranı, səhifələr, düymə tutmaq |
| `py/check.py` | qrafların mətnində mötərizələri redaktorsuz yoxlayır |
| `flow.mjs` | başlanğıcdan sürüşə və Esc-ə qədər hər kadrın vaxtı |
| `crash.mjs` | toqquşma və sürtünmə səsləri |
| `py/controller.py` | klaviatura və geympad, sükan və pedalların sürəti, ayarların yadda saxlanması |
| `py/ui.py`, `py/wbp.py` | sürət göstəricisi və mini xəritə; widget-ləri mətndən quran köməkçi |
| `font.mjs` | Barlow Condensed (OFL) şriftini woff2-dən ttf-ə açır |
| `brake.mjs` | əyləc: dayanma yolu, kilidli təkər, sükan, əl əyləci |
| `py/feel.py`, `sway.mjs`, `hit.mjs`, `look.mjs` | kuzovun forması və yayları; yellənmə, toqquşma və siçanın istiqaməti üçün sınaqlar |
| `ultra.mjs` | Ultranın mühərrikin öz Ultrası ilə müqayisəsi |
| `fps.mjs` | planın cədvəlindəki halların FPS-i bir sürüşdə (başqa oyun açıq olmamalıdır) |
| `menu.mjs`, `settings.mjs`, `cost.mjs` | test oyununda menyunun şəkilləri və düymələri; hər ayarın yerinə çatması; qrafika ayarlarının neçə millisaniyə apardığı (`costs.json`) |
| `py/atlas.py` | M: kameranın göyə uçuşu, zum, sürükləmə, hədəf, yolun və cığırların xətləri |
| `py/keys.py`, `py/mouse.py`, `py/way.py`, `py/flight.py` | uçuşu gizli redaktorda yoxlamaq: vaxtlı düymələr və kameranın izi, əsl siçan hadisələri, 24 yerdə yolun təmizliyi, uçuşun seçilmiş anlarının şəkli |
| `py/lamps.py` | arxa lampanın dörd hissəsi (gabarit, stop, dönmə, geri), lampaların parıltısı, qarın üstünə düşən işıq |
| `py/level.py`, `py/weather_logic.py` | vadi, səma, boran, gecə |
| `cam.sh`, `pic.sh`, `sheet.ps1`, `lamps.sh`, `sky.sh`, `py/play.py`, `py/free.py` | gizli redaktorda oyunu açmaq, lampaları və səmanı şəkildə yoxlamaq |
| `later.sh` | redaktor və oyun bağlanandan sonra oyunu yığmaq |
| `package.ps1` | redaktorsuz işləyən `SnowCar.exe` (avtomobil fizikası üçün Microsoft C++ kompilyatoru lazımdır) |
| `drive.sh`, `same.mjs` | eyni sürüşü iki dəfə yazıb rəqəm-rəqəm tutuşdurmaq |
| `py/shots.py`, `shots.sh`, `acts.sh`, `crop.ps1` | yığılmış oyunda şəkil çəkmək, seçilmiş kadrda əmr vermək, dəyişənləri oxumaq, şəkildən eyni yeri kəsmək |
| `passes.sh`, `passes.mjs` | bir kadrın vaxtı videokartda hara gedir |
| `fresh.sh`, `start.sh`, `quit.sh` | gizli redaktoru təmiz yaddaşla açmaq və bağlamaq |
| `game.ps1`, `gpu.mjs`, `cmp.mjs`, `hitch.mjs`, `vary.sh`, `trial.sh` | FPS-i, uzun kadrları və sürüşü ölçmək |
| `turn.ps1` | başqa Unreal prosesləri ilə növbə |
| `hear.mjs`, `tape.mjs` | səslər rəqəmlə: hər faylın gücü və tezliyi; oyunun həqiqi səsini yazıb hər halı ölçmək |
| `mute.ps1`, `py/record.py` | oyunu redaktorsuz yoxlamaq, səsi kolonkaya buraxmadan yazmaq |
