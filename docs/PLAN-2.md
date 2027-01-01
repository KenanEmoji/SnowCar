# SnowCar: ikinci plan, "Qar yaxşı olsun"

1 yanvar 2027. Birinci planın 9 mərhələsindən sonra sənin baxışına əsasən.

**Vəziyyət:** mərhələ 1 və 2 hazırdır, qalanı plandır. Palçıq sistemi dayandırılıb.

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

### Mərhələ 3. Zərbə
- **Toqquşma:** ağaca, divara, daşa dəyəndə gücünə görə 3 səviyyə səs: yüngül toxunma, əzilmə, sərt zərbə. Sürtünmənin ayrı səsi.
- **Hündürdən düşmə:** yaylar sonuna qədər sıxılır, maşın bir dəfə qalxıb oturur.
- **Hissiyat:** baş irəli atılır, kamera silkələnir, salonda əşyalar tullanır, damdan və ağacdan qar tökülür, geympad titrəyir.
- **Qutu hissi:** kuzov indi bir bərk qutu kimi dəyir. Forması maşına yaxınlaşdırılır, sıçrama azaldılır ki, zərbə udulsun.

Kuzovun əzilməsi bu mərhələyə daxil deyil, ayrıca böyük işdir.

### Mərhələ 4. Videodakı sürüş hissi
Videonu əvvəl ölçmüşdüm. Hədəf bu rəqəmlərdir:

| | Video | Bizdə indi |
|---|---|---|
| Yuxarı-aşağı | 2,3 % | 2,2 % |
| Sağa-sola | 1,1 % | 1,2 % |
| Bir yellənmə | 0,40 s | 0,63 s |

Yellənmənin böyüklüyü düzdür, **ritmi** yavaşdır. Ona görə fərq hiss olunur.

- Yaylar qısalır və sərtləşir, yolun xırda nahamarlığı artır.
- Əyləcdə burun enir, qazda qalxır, döngədə kuzov yatır.
- Sükanın ağırlığı, mühərrikin titrəməsi, asılan fiqurun və kağızın tərpənməsi eyni ritmə gətirilir.
- Başlamazdan əvvəl videoya yenidən, bu dəfə kuzovun hərəkətinə görə baxıram.

**Yoxlama:** eyni yolda eyni ölçü, videonun və bizim kadrlar yan-yana.

### Mərhələ 5. Qarın görünüşü
Bu hissə sənin sonrakı rəyindən asılıdır: izlər, boran, dərin qar, maşının üstündəki qar.

Hər mərhələnin sonunda: köhnə sınaqlar, FPS, yeni `OYNA.bat`. FPS həddi: salon ən azı 90, xarici kamera 100.

---

## 3. Qabaqdakı qarın alternativi

Yığın silinir. Yerinə sınamaq istədiyim: dərin qarda sürəndə bamperin altından iki yana açılan **yumşaq qar dalğası**. Maşına yapışmır, dayananda dərhal yox olur. Əvvəl şəklini göstərirəm, bəyənməsən, qoymuram.

---

## 4. Səndən gözlədiyim

- Qar haqqında rəy: izlər, boran, dərin qarda ilişmək.
- Əllər, xəritə, test meydanı, menyu və səslər haqqında rəy.
