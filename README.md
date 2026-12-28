# SnowCar

Niva Bronto ilə qarlı vadidə sərbəst sür və ya 2,7 km ralli yolunda rekordunu yenilə. Üç donmuş göl, meşə keçidləri və 12 qrafik effekt var. Three.js səhnəsi kodla qurulur. Mühərrik üçün yaradılmış iki səs nümunəsi dövrə və yükə görə qarışdırılır.

**Qar vadisi** 1,5 × 1,5 km ərazini əhatə edir. Qarlı keçidlər kəndi, gölləri və ralli yolunu birləşdirir. Meşədən və buzdan keçərək öz marşrutunu seçə bilərsən.

**M** düyməsi kameranı yuxarı qaldırır və sürüşü dayandırır. Xəritədə bir nöqtəyə kliklə və ya toxun. Təkərlə və ya +/− düymələri ilə miqyası dəyiş, sürükləyərək xəritəni gəz. Yenidən M basanda əvvəlki kameraya qayıdırsan. Ox seçdiyin nöqtənin istiqamətini göstərir, məsafə düz xətt üzrə hesablanır.

**V** ilə salona keç. Sükan, qollar və cihazlar sürüşə uyğun hərəkət edir. Arxa və yan güzgülər bir arxa kameranın fərqli hissələrini göstərir. Salondan ətrafa baxmaq üçün sürüklə.

**E → Qar fırtınası** ilə çovğunu açıb gücünü 20–100% aralığında seç. Külək, görünüş məsafəsi, şüşədəki qar və avtomatik şüşəsilənlər hava ilə dəyişir.

![Niva Bronto sürücü yerindən](docs/screens/driver.jpg)

[Qar kəndi](docs/screens/village.jpg) · [3D xəritə](docs/screens/aerial.jpg)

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
| `src/weather.js`, `src/settlement.js` | külək, qar fırtınası və kənd detalları |
| `src/cockpit.js`, `src/mirrors.js` | sürücü yeri, şüşəsilənlər və güzgülər |
| `src/navigation.js` | xəritə, hədəf və mini xəritə |
| `src/main.js`, `src/audio.js` | oyun dövrəsi, HUD, səs |
| `car.html` | maşına ayrıca baxmaq üçün (yalnız `npm run dev` ilə) |

## Təhlükəsizlik

Oyunun serveri, hesabı və API key-i yoxdur. Rekord, səs və fırtına seçimləri yalnız brauzerdə saxlanır. Gizli açarları brauzer koduna və ya repoya əlavə etmə.
