# SnowCar → Unreal Engine 5.9

Brauzer oyununun modellərini, materiallarını və məntiqini Unreal layihəsinə köçürən alətlər.
Layihənin özü `D:\SnowCarUE` qovluğundadır və bu repoda deyil: içində Epic-in Vehicle şablonunun faylları var, onları açıq repoya qoymaq olmaz.

## Layihəni sıfırdan qurmaq

1. Vehicle (Blueprint) şablonundan `D:\SnowCarUE\SnowCar.uproject` yarat. Qoşmalar: ChaosVehiclesPlugin.
2. Modelləri çıxar: `node unreal/export.mjs D:\SnowCarUE\Import car`, sonra eyni əmri `world` və `clouds` ilə. Səslər: `node unreal/sounds.mjs D:\SnowCarUE\Import\snd`.
3. İdxal: `powershell -File unreal/run.ps1 import_assets.py`
4. Gizli redaktoru aç (ayrıca pəncərədə): `powershell -File unreal/server.ps1 -Rhi`
5. Git Bash-də ardıcıl: `unreal/ue.sh materials.py 300`, `clouds.py`, `meshes.py`, `fixes_mat.py`, `car.py`, `level.py`, `sounds.py`, `car_sound.py`, `car_logic.py`, `weather_logic.py`

`run.ps1` və `server.ps1` yaddaş bitmək üzrə olanda yalnız öz proseslərini dayandırır.

## Fayllar

| Fayl | İş |
|---|---|
| `export.js`, `export.mjs` | oyunun öz kodu ilə modelləri qurub GLB, PNG və JSON kimi yazır |
| `py/materials.py`, `py/mat.py`, `py/clouds.py`, `py/fixes_mat.py` | oyunun GLSL shader-lərinin Unreal qarşılığı |
| `py/meshes.py`, `py/reimport.py` | Nanite, toqquşma, material təyini, seçilmiş modeli yeniləmək |
| `py/car.py`, `py/car_logic.py` | `BP_Niva`: fizika, hissələr, işıqlar, pəncərələr, qar izləri |
| `sounds.mjs`, `py/sounds.py`, `py/car_sound.py` | mühərrik, külək, qar, sürüşmə, düymə və rele səsləri |
| `py/level.py`, `py/weather_logic.py` | vadi, səma, boran, gecə |
| `cam.sh`, `py/play.py`, `py/free.py`, `py/perf.py` | gizli redaktorda oyunu açmaq, şəkil çəkmək, sürəti ölçmək |
| `game.ps1`, `mute.ps1`, `py/record.py` | oyunu redaktorsuz yoxlamaq, səsi kolonkaya buraxmadan yazmaq |
