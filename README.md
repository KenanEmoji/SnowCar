# SnowCar

Niva Bronto ilə qarlı vadidə sərbəst sür və ya 2,7 km ralli yolunda rekordunu yenilə. Üç donmuş göl, meşə keçidləri və 12 qrafik effekt var. Three.js səhnəsi kodla qurulur. Mühərrik üçün yaradılmış iki səs nümunəsi dövrə və yükə görə qarışdırılır.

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
| E | effektlərin siyahısı |
| C | geniş, arxa, yaxın və kapot kameraları |
| Siçan və ya toxunuş | sürükləyərək ətrafa bax, təkərlə və ya iki barmaqla məsafəni dəyiş |
| İki klik | kameranı mərkəzləşdir |
| R | sərbəst sürüşdə başlanğıca, rallidə yola qayıtmaq |
| M | səs |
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
| `src/main.js`, `src/audio.js` | oyun dövrəsi, HUD, səs |
| `car.html` | maşına ayrıca baxmaq üçün (yalnız `npm run dev` ilə) |

## Təhlükəsizlik

Oyunun serveri, hesabı və API key-i yoxdur. Rekord yalnız oyunçunun brauzerində saxlanır. Gələcəkdə sirr lazım olsa, yalnız `.env` faylında qalmalıdır; o, git-ə düşmür.
