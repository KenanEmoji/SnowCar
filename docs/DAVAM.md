# SnowCar: yeni söhbət üçün davam planı

2 yanvar 2027 üçün yazılıb. Yeni söhbət **bu fayldan** başlayır. Köhnə planlar: [PLAN.md](PLAN.md) (9 mərhələ, hazır), [PLAN-2.md](PLAN-2.md) (4 mərhələ, hazır).

**İndiki vəziyyət:** son kod GitHub-dadır, `D:\SnowCarUE\OYNA.bat` onunla eynidir. Mərhələ 5 istənilib, amma **oyunda hələ heç nə dəyişdirilməyib**.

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

## 2. Mərhələ 5: istifadəçinin son istədikləri

İstifadəçi bu siyahını deyib və "planı başlat" yazıb, yəni razılıq var.

### 2.1 Zərbə səsləri realistik olsun
- İndiki səslər (`S_Hit0`, `S_Hit1`, `S_Hit2`, `S_Scrape`) `unreal/sounds.mjs` faylında səs-küydən düzəldilib, süni çıxır. Bəyənilməyib.
- Mühərriklə gələn hazır toqquşma səsi tapılmadı. İki yol: ya həqiqi **CC0** yazı (endirməzdən əvvəl faylın adını, mənbəyini, ölçüsünü deyib icazə almaq lazımdır), ya da metalın, şüşənin və plastikin ayrıca modelləşdirilməsi.
- Məntiq hazırdır: `unreal/py/cabin_life.py`, `MoveHits`. Dəyişən yalnız səs faylları və gücləridir. Sınaq: `hit.mjs`.

### 2.2 Menyu: maşınsız, ayrı tema, donmasız
- Esc basanda oyun tam dayanır (pauza).
- Menyuda **maşın və 3D səhnə olmasın**: baq yaradır, kasır, FPS yeyir. Tam fərqli tema olsun.
- Arada donmalar və baqlar var, getməlidir.
- **Texniki yol:** menyu açılanda `GameplayStatics.SetEnableWorldRendering(false)`, bağlananda `true`. Onda videokart demək olar işləmir. Arxa fon hazır şəkil və ya sadə hərəkətli material olur.
- `py/menu_logic.py` faylından çıxır: `Studio`, `Aim`, `MoveEye`, `FindSide`, `PlaceMark`, `MoveMarks`, `Compare` (ağ xətt), `py/menu.py` faylından `SPOTS`, `Cut`, `Split`. `py/studio.py` lazımsız olur.
- `FpsNow` menyunun yox, menyu açılmazdan əvvəlki oyunun FPS-i olmalıdır, yoxsa keyfiyyət kartlarındakı təxminlər səhv çıxar.
- Qalır: bütün ayarlar, düymə dəyişmək və xəbərdarlıq, geympad, R ilə ilkin hal, iki dil.

### 2.3 Başlanğıc menyusu və hazırlıq ekranı
- İndi oyun birbaşa vadidən başlayır, ilk saniyələrdə kasır, sonra düzəlir.
- İstənilən: oyun **menyudan** açılır. "Başlat" deyəndə hazırlıq ekranı gəlir, xəritə özünə gələndən sonra oyun açılır.
- **Təklif etdiyim yol:** eyni xəritə açılır, üstündə qeyri-şəffaf başlanğıc ekranı durur. Arxada dünya isinir: salon, kapot, boran və gecə bir dəfə göstərilir. "Başlat"dan sonra kadrlar təxminən 1 saniyə sabit qalana qədər gözləyir (ən azı 1,5, ən çoxu 12 saniyə), sonra yumşaq açılır.
- Hazırda qara başlanğıc və isinmə: `py/controller.py` (`StartCameraFade`), `py/weather_logic.py` (`WARM`).

### 2.4 Mənim əlavə etdiklərim ("bir neçə şey də əlavə elə" deyib)
- Başlatmazdan əvvəl seçim: **yer** (Qar vadisi, Test meydanı), **vaxt** (gündüz, gecə), **hava** (sakit, boran).
- Hazırlıq ekranında qısa məsləhətlər.
- Başlanğıc ekranında yüngül yağan qar.

### 2.5 Mərhələ bitmiş sayılır, əgər
- menyu açılıb-bağlananda 30 ms-dən uzun kadr yoxdur, maşın eyni yerdə və sürətdə davam edir;
- menyuda videokart demək olar boşdur;
- "Başlat"dan sonra ilk 10 saniyədə donma yoxdur (`hitch.mjs`);
- köhnə sınaqlar keçir, GitHub-a göndərilib, yeni `OYNA.bat` yığılıb.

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
| `menu.mjs keys` / `pictures`, `settings.mjs` | menyunun düymələri, şəkilləri, ayarların təsiri |
| `press.mjs`, `look.mjs` | salon düymələri, siçanın istiqaməti |
| `brake.mjs`, `hit.mjs`, `sway.mjs`, `snow.mjs`, `climb.mjs` | əyləc, toqquşma, sallantı, qar, yoxuş |
| `fps.mjs`, `fps.mjs ultra`, `ultra.mjs`, `hitch.mjs` | FPS və donma |
| `tape.mjs`, `hear.mjs` | oyunun həqiqi səsi, rəqəmlə |
| `plate.ps1`, `sheet.ps1`, `crop.ps1` | şəkilləri yan-yana qoymaq və kəsmək |

**Dərslər**
- Həqiqi düymə ilə sına (`Input.+key`), birbaşa əmrlə yox. Əl əyləci bir neçə mərhələ işləməyib, sınaqlar görməyib.
- Dəyişən adı əlavə etməzdən əvvəl `grep` et: `Near` iki dəfə işlənmişdi, kamera tərsinə dönürdü.
- Blueprint mətnində `bind` hər dəfə yenidən hesablanır. Dəyişəndən sonra lazımdırsa, `set` ilə saxla.
- FPS ölçməzdən əvvəl `tasklist` və `nvidia-smi` bax. Chrome, Discord yayımı və oyunlar rəqəmi 30 % salır. Şübhə varsa, iki variantı eyni sürüşdə ölç.
- Faylı dəyişən skriptin səhvsiz bitdiyini yoxla, yoxsa köhnə faylı yığırsan.
