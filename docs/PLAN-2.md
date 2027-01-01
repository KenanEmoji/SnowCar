# SnowCar: ikinci plan, "Qar yaxşı olsun"

1 yanvar 2027. Birinci planın 9 mərhələsindən sonra sənin baxışına əsasən.

**Vəziyyət:** dörd mərhələnin hamısı hazırdır. Palçıq sistemi dayandırılıb.

Səbəblər kodda tapılıb. "Təxmin" yazılanlar oyunda ölçüləndən sonra dəqiqləşəcək.

---

## 1. İradların: səbəbi və həlli

| # | Nə dedin | Səbəb | Həll |
|---|---|---|---|
| 1 | Az qarda topçuqlar yaranır | Kəsək 5 sm qardan başlayır və qarın görünüb-görünmədiyinə baxmır. Yaranandan sonra heç vaxt ərimir | Kəsək yalnız dərin qarda (təxminən 12 sm-dən), az sayda. Qar əriyəndə o da əriyir. Nazik qarda yalnız iz və toz |
| 2 | Kağız paneldən o tərəfə keçir | Kağız yana 14 sm-ə qədər sürüşür, qabağında heç bir maneə yoxdur | Panelin həqiqi kənarları sərhəd olur: kağız ora dirənib dayanır, sərt əyləcdə əyilir |
| 3 | Kofe stəkanı oturacağın içindədir | Yeri səhv seçilib | Stəkan silinir |
| 4 | Telefon bizə baxmır | Bucağın işarəsi tərsdir: 21° sərnişinə tərəf dönüb | Sürücünün gözünə tərəf dönür (təxminən 30°). Basan əlin yeri də uyğunlaşır |
| 5 | Zoom yoxdur | Təkər yalnız xəritədə işləyir | Salonda təkər baxdığın yeri yumşaq yaxınlaşdırır, xaricdə kamera yaxınlaşıb uzaqlaşır. Ayarlarda sürəti və düyməsi olur |
| 6 | Qabaqda yığılan qar pisdir | Bamperin önündə böyüyən bərk bir model var | Silinir. Alternativ 3-cü bölmədədir |
| 7 | Zərbədə səs və hissiyat yoxdur, maşın qutu kimidir | Toqquşma heç yerdə tutulmur. Yalnız asqının zərbə səsi var | Aşağıda, mərhələ 3 |
| 8 | Əyləcdə təkər dayanmır | ABS açıqdır, ona görə təkər heç vaxt kilidlənmir. Əl əyləci yalnız arxanı tutur, qaz verəndə isə dörd təkər maşını çəkməyə davam edir | Aşağıda, mərhələ 2 |
| 9 | Salon çox parlaqdır | Plastikin və dərinin parıltısı yüksəkdir | Panel, plastik və oturacaq matlaşır. Metal, şüşə və ekran parlaq qalır |
| 11 | Salona keçəndə kamera əksinə dönür | Hələ təkrarlanmayıb. Şübhəli yerlər: C-nin 2-ci görünüşündə (kapotdan baxış) siçanın bağlantısı yoxdur; salonda isə baş sürəndə özü yola qayıdır və siçanla çəkişir | Mərhələ 3 |
| 12 | Güzgüdəki qar pisdir | Qar zolağı həqiqi qar deyil, güzgü şəklinin üstünə çəkilir və çox qalındır. Güzgünün üstündə qar çox hündürdür | Mərhələ 4 |
| 13 | Menyuda maşın gecə və boranda pis görünür | Menyu oyunun həmin anını göstərir: gecədirsə qaranlıq, borandırsa dənələr ekranı örtür | Mərhələ 4 |
| 14 | 2K Ultra 80–90 FPS olsun | Əvvəl 53 ölçülüb. Ultra işıq, kölgə və kənar üçün çox ödəyir | Mərhələ 4 |
| 10 | Sallantı və sürüş videodakı kimi olsun | Bizdə bir yellənmə 0,63 s, videoda 0,40 s çəkir. Yaylar çox yumşaq və uzundur | Aşağıda, mərhələ 4 |

---

## 2. Mərhələlər

### Mərhələ 1. Tez düzələnlər (hazırdır)
1, 2, 3, 4, 5, 6 və 9-cu iradlar.

**Yoxlama:** nazik qar, əriyən qar və dərin qar üçün ayrıca şəkil; tam qaz və tam əyləcdə kağızın yeri; telefon sürücünün gözündən; salonun əvvəlki və sonrakı şəkli gündüz və gecə.

**Nəticə:** 6 sm qarda topçuq yaranmır, 24 sm-də az yaranır, qar əriyəndə topçuqlar da itir. Kağız ən çoxu 4 sm sürüşüb dirənir. Siçanın təkəri və ya orta klik yaxınlaşdırır, gücü Ayarlar → Kamera bölməsindədir. FPS başqa oyun açıq olduğu üçün hələ ölçülməyib.

### Mərhələ 2. Əyləc (hazırdır)
- **Ayaq əyləci:** yüngül basanda yumşaq yavaşlayır. Tam basanda təkərlər kilidlənir, maşın sürüşür, kilidli təkər qarda düz iz və səs qoyur.
- **Kilidli ön təkərlə** sükan demək olar dönmür. Əyləci buraxanda idarə qayıdır.
- **Əl əyləci:** arxa təkərlər dərhal dayanır, maşın arxasını atır. Çəkili olanda qaz maşını aparmır.
- **Ayar:** ABS açıq və ya bağlı. Başlanğıc bağlıdır, əsl Nivadakı kimi.

**Yoxlama:** betonda, qarda və buzda 60-dan dayanma yolu, təkərin həqiqətən dayanması.

**Tapılan iki səhv:** Boşluq düyməsi qolu dartırdı, amma əyləc işləmirdi (mərhələ 8-dən bəri). Basılı saxlanan S maşını dayandırıb yarım saniyəyə geri aparırdı.

**Nəticə, 60 km/s-dən dayanma:**

| | Beton | Qar, 10 sm |
|---|---|---|
| Yarım əyləc, təkər fırlanır | 13,6 m | 18,3 m |
| Tam əyləc, təkər kilidli | 17,6 m | 20,8 m |
| Tam əyləc, ABS ilə | 13,3 m | 18,4 m |
| Əl əyləci | 28,4 m | 26,9 m |
| Tam əyləc və sükan: yana | 1,6 m | 2,1 m |
| Eynisi ABS ilə: yana | 15,6 m | 15,4 m |

Buzda 48 km/s-dən 27 m. Əl əyləci çəkili olanda tam qaz maşını 0,0 m tərpədir; dərin qarda təkər yenə yerində fırlanıb çala qazır. Ölçü: `unreal/brake.mjs`.

### Mərhələ 3. Sürüş hissi: kamera, zərbə, sallantı (hazırdır)

**Kamera bugının səbəbi:** zoomun dəyişəni başqa dəyişənlə eyni adda idi, salonda siçan tərsinə və dörd dəfə sürətli işləyirdi. İndi həqiqi siçanla üç görünüşdə, duranda və sürəndə 12/12 düzdür (`unreal/look.mjs`).

**Zərbə:** 7 km/s toqquşma yüngül toxunma, 20 əzilmə, 45 və 80 sərt zərbə səsi verir, maşın geri sıçramır (ən çoxu 1 sm, `unreal/hit.mjs`). Geympadın titrəməsi edilməyib.

**Sallantı:** bir yellənmə 0,74 saniyədən 0,46-ya düşdü (videoda 0,40, `unreal/sway.mjs`).

**Kamera (birinci iş)**
- Bugı həqiqi siçanla üç görünüşdə də təkrarlayıb düzəldirəm: siçan sağa, baxış sağa.
- Baş yola yalnız siçana toxunmayanda və yumşaq qayıdır. Ayarlarda söndürmək olur.
- C-nin hər görünüşündə siçanla baxmaq işləyir.

**Zərbə**
- Ağaca, divara, daşa dəyəndə gücünə görə üç səs: toxunma, əzilmə, sərt zərbə. Sürtünmənin ayrı səsi.
- Kamera silkələnir, baş irəli atılır, əşyalar tullanır, damdan qar tökülür, geympad titrəyir.
- Kuzov qutu kimi sıçramır, zərbəni udur. Hündürdən düşəndə yaylar sona qədər sıxılır, maşın bir dəfə qalxıb oturur.
- Kuzovun əzilməsi daxil deyil.

**Videodakı sallantı**
- Bir yellənmə 0,63 saniyədən videodakı 0,40-a yaxınlaşır, böyüklüyü dəyişmir.
- Əyləcdə burun enir, qazda qalxır, döngədə kuzov yatır. Asılan fiqur və kağız eyni ritmdə tərpənir.

**Yoxlama:** siçanın istiqaməti rəqəmlə, toqquşmanın yazılmış səsi, yellənmənin ölçüsü videonun yanında.

### Mərhələ 4. Görünüş və sürət (hazırdır)

**Ultra, 2560 × 1440, eyni anda ölçülüb** (Chrome və Discord yayımı açıq, maşın durur, `unreal/ultra.mjs`): salon 60 → 74–82 FPS, xarici kamera 66 → 92. Sürəndə və boranda boş kompüterdə hələ ölçülməyib. Şəkildə fərq seçilmir.

**Menyu** studiyadadır, **güzgüdə** qar zolağı yoxdur. Qar dalğası yazılıb, amma şəkildə demək olar görünmədi, ona görə söndürülüdür.

**2K Ultra: 80–90 FPS**
- Əvvəl boş kompüterdə hər hissənin neçə millisaniyə apardığını ölçürəm.
- Gözlə fərqi görünməyən, amma bahalı olan addımlar Ultradan çıxır. Hər birini əvvəl və sonra şəkli ilə göstərirəm.
- Şərt: xarici kamera, salon və boran, üçü də ən azı 80. Təkcə orta rəqəm yox, ən yavaş kadrlar da: donma olmamalıdır.
- Başqa oyun və ya ekran yayımı açıq olanda bu rəqəm düşür, ona söz vermirəm.

**Menyu**
- Maşın **studiyada** dayanır: təmiz fon, sabit yumşaq işıq. Gecə, boran və qar dənələri ora düşmür.
- Canlı qalır: lampalar, əlcək, qar səviyyəsi dəyişəndə maşında görünür.
- Vadi o vaxt çəkilmir, ona görə videokart da dincəlir.
- Yalnız Qrafika səhifəsi həqiqi vadini göstərir, çünki ağ xətt orada müqayisə edir.

**Güzgü**
- Şüşənin içindəki qar zolağı silinir, yerinə kənarda nazik şaxta və bir neçə damcı.
- Güzgünün üstündəki qar nazik və yumşaq olur, sürətlə gedəndə uçur.

**Qar dalğası:** dərin qarda bamperin altından iki yana açılan yumşaq toz. Əvvəl şəkli, bəyənməsən, qoymuram.

Hər iki mərhələnin sonunda: köhnə sınaqlar, FPS, yeni `OYNA.bat`.
