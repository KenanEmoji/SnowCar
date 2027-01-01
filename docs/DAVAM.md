# SnowCar: yeni söhbət üçün davam planı

1 yanvar 2027-də yazılıb. Yeni söhbət **bu fayldan** başlayır. Köhnə planlar: [PLAN.md](PLAN.md) (9 mərhələ, hazır), [PLAN-2.md](PLAN-2.md) (4 mərhələ, hazır).

**İndiki vəziyyət:** son kod GitHub-dadır, `D:\SnowCarUE\OYNA.bat` onunla eynidir. Mərhələ 5 hazırdır, istifadəçinin rəyi gözlənilir.

---

## 1. Oyun nədir

Qarlı sürüş oyunu, istifadəçinin öz Lada Niva Bronto-su (nömrə **77-CU-234**), Unreal Engine 5.9.

| Nə | Harada |
|---|---|
| Alətlər, kod, sənədlər (açıq repo) | `D:\SnowCar`, əsasən `unreal/` |
| Unreal layihəsi | `D:\SnowCarUE`. **Repoya qoyulmur**, içində Epic-in şablon faylları var |
| Oyun | `D:\SnowCarUE\OYNA.bat` |
| Sınaq versiyası | `D:\SnowCarUE\Build\Test\Windows` |
| Oyunçu üçün təlimat | `D:\SnowCarUE\OXU-MENI.md` |
| Skriptlərin izahı | [unreal/README.md](../unreal/README.md) |

**Hazır olanlar:** vadi və test meydanı; sürücünün əlləri, əlcək, kəmər; salonda 17 düymə; radio; qar izləri, buz, dərin qarda ilişmək; boran və gecə; xəritə (M); ayarlar (62 ayar, düymələr, az və ingilis); səslər; kilidlənən əyləc və ABS; zoom; toqquşma; 2K Ultra.

---

## 2. Mərhələ 5: hazırdır (1 yanvar 2027)

- **Zərbə səsləri** (`unreal/crash.mjs`): zərbə, metal, qatlanma, plastik və şüşə ayrıca modelləşir. Üç güc, hərəsi üç variant, hər dəfə bir az fərqli tonda. Bəyənilməsə, qalan yol həqiqi CC0 yazıdır (endirməzdən əvvəl icazə al).
- **Menyu**: maşın və 3D yoxdur. Arxa fon hazır şəkildir (`unreal/menuart.js`, `node export.mjs D:\SnowCarUE\Import menu`), üstündən qar yağır. Açıq olanda dünya çəkilmir (`Rest`), FPS həddi 120-dir, videokart 8 ms əvəzinə 0,3 ms işləyir.
- **Dörd hal** (`Mode`, `py/menu_logic.py`): 0 pauza, 1 başlanğıc, 2 hazırlıq, 3 bağlanma. Bağlananda dünya əvvəl menyunun arxasında çəkilir, sonra menyu əriyir.
- **Hazırlıq ekranı** (`MovePrep`): hər kamera, boran, gecə və lampalar bir dəfə göstərilir, sonra kadrlar 1 saniyə bərabər gələnə qədər gözləyir. Təxminən 3 saniyə çəkir, həddi 12 saniyədir.
- **Xəritə necə açılır**: `?go` birbaşa sükan arxası (sınaqlar), `?prep` hazırlıq ekranı, heç nə yoxdursa başlanğıc ekranı.
- **Seçim**: yer, vaxt, hava. Ayarlarla birlikdə saxlanılır (`options.json`, `sec: start`).
- Keyfiyyət kartlarındakı FPS son sürüşün FPS-indən hesablanır. Heç sürülməyibsə, rəqəm yazılmır.

Ölçü (`flow.mjs`, 2560 × 1440): "Başlat"dan sonrakı 10 saniyədə ən uzun kadr 10–11 ms, menyu bağlananda 23–24 ms, maşın eyni sürətdə davam edir.

---

## 3. Ondan sonra

- **Ultra, salon:** orta 81 FPS, ən yavaş anlarda 67–70. İstifadəçi sabit 80–90 istəyir. Yol: Ultrada güzgüləri seyrək yeniləmək, lazım olsa render dəqiqliyi 75 → 70 %.
- Qar dalğası (`BowWave`) yazılıb, görünmür, söndürülüdür. Geympadın titrəməsi yoxdur.
- **Saxlanılıb, istifadəçi demədən başlama:** palçıq, mühərriki açarla işə salmaq, maşından düşmək, aşağı ötürmə, yanacaq, yolda maşınlar.

**Boş kompüterdə son ölçü (2560 × 1440, sürərkən):** Ultra xaric 94, salon 81, boran 94. Yüksək xaric 108, salon 95, boran 107. Aşağı 169.

---

## 4. İstifadəçi necə işləməyi istəyir

- **Azərbaycanca**, qısa və sadə cavab. Axırda ən çoxu bir sual.
- Az mərhələ istəyir. "Nöbəti mərhələ" və ya "başla" yazanda birbaşa başla.
- Hər mərhələdən sonra: sınaq, commit, push, yeni `OYNA.bat`.
- Parol və açar koda düşməməlidir, hər push-dan əvvəl yoxla. Səs və şəkil yalnız öz və ya azad olanlar.
- Əllər ona ən vacib şeydir: qollar çarpazlaşmamalı, barmaqlar sükandan keçməməlidir.
- Onun proqramlarını (Unreal, Unity, oyunlar) özbaşına bağlama, kartla soruş. Unreal redaktoru açıqdırsa, fayllar kilidlənir.

---

## 5. Necə işləmək

```bash
cd /d/SnowCar/unreal
bash build.sh "menu.py controller.py" "node menu.mjs keys"   # addımlar, yığma, sınaq
```

- Ağır addımları `|` ilə ayır: `build.sh "cabin.py:faces|menu.py controller.py"`. Redaktora ən azı 10 GB boş yaddaş lazımdır.
- `menu.py` işlədilibsə, arxasınca həmişə `controller.py`. Yeni ayar və ya düymə varsa, əvvəl `options.py:table`. Yeni ayar `options.json` siyahısının **sonuna** yazılır.
- Səslər: `node sounds.mjs 'D:\SnowCarUE\Import\snd'`, sonra `sounds.py car_sound.py`, sonra `car_logic.py`.
- Son versiya: `powershell -File package.ps1 -Config Shipping -NoCook`, sonra iki `SnowCar-Windows.ucas` faylını `cmp` ilə müqayisə et və oyunu gizli aç.

| Sınaq | Nəyi yoxlayır |
|---|---|
| `flow.mjs`, `flow.mjs night` | oyunçunun yolu: başlanğıc, hazırlıq, sürüş, Esc, davam; hər kadrın vaxtı |
| `menu.mjs keys` / `pictures`, `settings.mjs` | menyunun düymələri, şəkilləri, ayarların təsiri |
| `press.mjs`, `look.mjs` | salon düymələri, siçanın istiqaməti |
| `brake.mjs`, `hit.mjs`, `sway.mjs`, `snow.mjs`, `climb.mjs` | əyləc, toqquşma, sallantı, qar, yoxuş |
| `fps.mjs`, `fps.mjs ultra`, `ultra.mjs`, `hitch.mjs` | FPS və donma |
| `tape.mjs`, `hear.mjs` | oyunun həqiqi səsi, rəqəmlə |
| `plate.ps1`, `sheet.ps1`, `crop.ps1` | şəkilləri yan-yana qoymaq və kəsmək |

**Dərslər**
- Yığmazdan əvvəl `py/check.py menu.py controller.py` işlət (Unreal-ın Python-u ilə, 1 saniyə): mötərizə səhvini redaktorsuz tapır.
- `SpeedWas` yalnız salonda yenilənir, sürəti `HitSpeed` ilə ölç.
- Həqiqi düymə ilə sına (`Input.+key`), birbaşa əmrlə yox. Əl əyləci bir neçə mərhələ işləməyib, sınaqlar görməyib.
- Dəyişən adı əlavə etməzdən əvvəl `grep` et: `Near` iki dəfə işlənmişdi, kamera tərsinə dönürdü.
- Blueprint mətnində `bind` hər dəfə yenidən hesablanır. Dəyişəndən sonra lazımdırsa, `set` ilə saxla.
- FPS ölçməzdən əvvəl `tasklist` və `nvidia-smi` bax. Chrome, Discord yayımı və oyunlar rəqəmi 30 % salır. Şübhə varsa, iki variantı eyni sürüşdə ölç.
- Faylı dəyişən skriptin səhvsiz bitdiyini yoxla, yoxsa köhnə faylı yığırsan.
