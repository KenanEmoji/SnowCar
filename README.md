# SnowCar

Niva Bronto ilə qarlı vadidə sərbəst sür və ya 2,7 km ralli yolunda rekordunu yenilə. Üç donmuş göl, meşə keçidləri və 12 qrafik effekt var. Three.js səhnəsi kodla qurulur. Mühərrik üçün yaradılmış iki səs nümunəsi dövrə və yükə görə qarışdırılır.

**Qar vadisi** 1,5 × 1,5 km ərazini əhatə edir. Qarlı keçidlər kəndi, gölləri və ralli yolunu birləşdirir. Meşədən və buzdan keçərək öz marşrutunu seçə bilərsən.

**M** düyməsi kameranı yuxarı qaldırır və sürüşü dayandırır. Xəritədə bir nöqtəyə kliklə və ya toxun. Təkərlə və ya +/− düymələri ilə miqyası dəyiş, sürükləyərək xəritəni gəz. Yenidən M basanda əvvəlki kameraya qayıdırsan. Ox seçdiyin nöqtənin istiqamətini göstərir, məsafə düz xətt üzrə hesablanır.

**V** ilə salona keç. Salon real Bronto-nun fotolarına görə qurulub: dörd dəstəkli sükan, cihazlar, radio, kondisioner düymələri və naxışlı oturacaqlar. Əlcəkli əllər sükanı barmaqları ilə tutur, sürət dəyişəndə sağ əl dəstəyə keçir. Üç güzgünün hər biri sürücünün gözünə görə ayrıca hesablanır, günəş salona yalnız pəncərələrdən düşür. Ətrafa baxmaq üçün sürüklə.

**Ötürücü** 1-dən 5-ə qədər özü keçir. **Shift** və **F** ilə əl ilə də dəyişmək olar, **G** avtomata qaytarır.

**Qar** yağdıqca yerə yığılır (tam gücdə təxminən dəqiqə yarıma 24 sm). Təkərlər onu əzir, kənarlara qalaq atır, sürüşəndə iz enlənir. İzlər uzaqlaşıb qayıdanda da yerində qalır, yeni qar isə onları yavaş-yavaş basdırır. Dərin qar maşını ləngidir, öz izinlə getmək asandır.

**J** və **K** sol və sağ pəncərəni açır. Sol pəncərə açılanda sürücü qolunu ora söykəyir, kəskin dönəndə əlini sükana qaytarır. **B** bunu söndürür.

**Kənddə** altı növ ev var: ağac koma, boyalı bağ evi, şale, şüşəbəndli daş ev, üçbucaq ev və anbar. Hər birinin rəngi və detalları fərqlidir.

**T** gecəni açır. Yaxın və uzaq işığın fərqi ən yaxşı gecə görünür.

**E → Qar fırtınası** ilə çovğunu açıb gücünü 20–100% aralığında seç. Külək, görünüş məsafəsi, şüşədəki qar və avtomatik şüşəsilənlər hava ilə dəyişir.

![Niva Bronto sürücü yerindən](docs/screens/driver.jpg)

[Gecə, uzaq işıq](docs/screens/night.jpg) · [Əzilən qar](docs/screens/snow.jpg) · [Kənd evi](docs/screens/village.jpg) · [3D xəritə](docs/screens/aerial.jpg)

## İşə salmaq

Node.js 22.12 və ya daha yeni versiya lazımdır.

```
npm install
npm run dev
```

Terminalın göstərdiyi ünvanı aç. `npm run build` hazır versiyanı `dist/` qovluğuna yığır, `npm test` fizikanı və trası yoxlayır.

## İdarə

| Düymə | Nə edir |
|---|---|
| W A S D və ya oxlar | sürmək |
| Boşluq | əl əyləci (drift) |
| 1–9, 0, -, = | effektləri bir-bir açıb-bağlamaq |
| Tab | 0/12 ↔ 12/12 |
| E | hava, səs, idarəetmə və qrafika ayarları |
| C | geniş, arxa, yaxın, kapot və salon kameraları |
| V | sürücü yeri və əvvəlki kameraya dönüş |
| Siçan və ya toxunuş | sürükləyərək ətrafa bax, təkərlə və ya iki barmaqla məsafəni dəyiş |
| İki klik | kameranı mərkəzləşdir |
| Z | dönmə işığı: sol, sağ, sönülü (dönəndən sonra özü sönür) |
| X | qəza işığı |
| L | yaxın işıq, uzaq işıq, sönülü |
| Q | uzaq işıqla siqnal, basıb saxlayanda yanılı qalır |
| Shift / F | sürəti artırmaq / azaltmaq (əl ilə) |
| G | avtomat və ya əl ilə ötürücü |
| J / K | sol / sağ pəncərə |
| B | sol qolu pəncərəyə söykəmək |
| T | gecə / axşam |
| R | sərbəst sürüşdə başlanğıca, rallidə yola qayıtmaq |
| M | 3D xəritə və geri dönüş |
| N | səs |
| H | sürərkən göstəriciləri gizlətmək |
| Esc | fasilə |

Gamepad və telefon da işləyir.

## 12 effekt

| Qat | Effektlər |
|---|---|
| Səth | Procedural noise, Normal maps, Roughness map, Ambient occlusion |
| İşıq | HDRI sky, Soft shadows, Planar reflection, Subsurface scattering |
| Hərəkət | Particles, Volumetric light, Motion blur, Color grade |

## Fayllar

| Fayl | Məzmun |
|---|---|
| `src/niva-shell.js`, `src/niva.js` | maşının kuzovu və detalları (nömrə və rəng: `PLATE`, `PAINT`) |
| `src/world.js`, `src/physics.js` | tras, relyef, sürüş fizikası, avtopilot |
| `src/snow.js`, `src/sky.js`, `src/forest.js` | qar və göl, səma və günəş, meşə |
| `src/effects.js`, `src/post.js` | qar dumanı, izlər, faralar, son görüntü emalı |
| `src/tracks.js`, `src/snowcover.js` | yığılan qar və təkər izləri |
| `src/houses.js` | evlər |
| `src/weather.js`, `src/settlement.js` | külək, qar fırtınası və kənd detalları |
| `src/cabin-shapes.js`, `src/cabin.js`, `src/cabin-material.js` | salonun formaları, detalları və materialları |
| `src/cockpit.js`, `src/driver.js`, `src/mirrors.js` | şüşəsilənlər, əllər və qollar, güzgülər |
| `src/lights.js` | dönmə, qəza, yaxın və uzaq işıq |
| `src/navigation.js` | xəritə, hədəf və mini xəritə |
| `src/main.js`, `src/audio.js` | oyun dövrəsi, HUD, səs |
| `car.html` | maşına ayrıca baxmaq üçün (yalnız `npm run dev` ilə) |

## Unreal Engine versiyası

![Niva Unreal Engine 5.9-da](docs/screens/unreal.jpg)

Oyun Unreal Engine 5.9-a da köçürülüb: Lumen işığı, Nanite modellər, təkər altında əzilən həndəsi qar. Köçürmə alətləri və qayda: [`unreal/README.md`](unreal/README.md).

## Təhlükəsizlik

Oyunun serveri, hesabı və API key-i yoxdur. Rekord, səs və fırtına seçimləri yalnız brauzerdə saxlanır. Gizli açarları brauzer koduna və ya repoya əlavə etmə.
