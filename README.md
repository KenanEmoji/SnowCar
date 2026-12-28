# SnowCar

Brauzerdə işləyən qarlı ralli oyunu. Lada Niva Bronto, 2,7 km meşə yolu, donmuş göl və sürərkən açılıb-bağlanan 12 qrafik effekt. Three.js ilə yazılıb; maşın, meşə, səma, teksturalar və səs tamamilə kodla yaradılır, hazır model və ya şəkil yoxdur.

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
| C | kamera |
| R | yola qayıtmaq |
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
