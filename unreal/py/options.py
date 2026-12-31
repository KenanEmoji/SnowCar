"""options.json in Unreal: the typeface F_Barlow (font.mjs must have run) and DA_Options, one asset with every setting, key and word. Run before ui.py. Parts: fonts, table."""
STEPS = globals().get('STEPS', ('fonts', 'table'))
from bp import *
import optlist as O
UI, tools = f'{ROOT}/UI', unreal.AssetToolsHelpers.get_asset_tools()
if 'fonts' in STEPS:
    FACES = {'Regular': 500, 'Bold': 600, 'Black': 800}; tasks = []
    for w in FACES.values():
        t = unreal.AssetImportTask()
        for k, v in dict(filename=f'{IMPORT}/font/BarlowCondensed-{w}.ttf', destination_path=UI, destination_name=f'FF_Barlow{w}', automated=True, replace_existing=True, save=False, factory=unreal.FontFileImportFactory()).items(): t.set_editor_property(k, v)
        tasks.append(t)
    tools.import_asset_tasks(tasks); face = {}
    for w in FACES.values():
        a = [p for p in EAL.list_assets(UI, False) if f'Barlow{w}' in p]; f = next(o for o in (EAL.load_asset(p) for p in a) if isinstance(o, unreal.FontFace)); face[w] = f.get_path_name(); EAL.save_loaded_asset(f, False)
    if EAL.does_asset_exist(f'{UI}/F_Barlow'): EAL.delete_asset(f'{UI}/F_Barlow')
    font = EAL.duplicate_asset('/Engine/EngineFonts/Roboto', f'{UI}/F_Barlow'); c = unreal.CompositeFont()
    c.import_text('(DefaultTypeface=(Fonts=(' + ','.join(f"(Name=\"{n}\",Font=(FontFaceAsset=\"/Script/Engine.FontFace'{face[w]}'\"))" for n, w in FACES.items()) + ')))')
    font.set_editor_property('composite_font', c); EAL.save_loaded_asset(font, False); print('font', font.get_editor_property('composite_font').export_text()[:200])
if 'table' in STEPS:
    kinds = {'Array of String': ('SetAz', 'SetEn', 'SetTextAz', 'SetTextEn', 'SetSuffix', 'NameAz', 'NameEn', 'SecAz', 'SecEn', 'ActAz', 'ActEn', 'KeyAz', 'KeyEn', 'WordAz', 'WordEn'), 'Array of Integer': ('SetSec', 'SetLo', 'SetHi', 'SetStep', 'SetDef', 'SetFirst', 'SetCount', 'SetCost', 'ActKey', 'ActPad', 'RowSec', 'RowKind', 'RowRef'), 'Array of Float': ('Costs',), 'Array of Boolean': ('KeyPad',), 'Array of Key Structure': ('KeyIs',)}
    blueprint('BP_Options', unreal.PrimaryDataAsset); b = Bp('BP_Options')
    for k, l in kinds.items(): b.var(k, *l)
    b.finish(); p = f'{UI}/DA_Options'
    if not EAL.does_asset_exist(p): f = unreal.DataAssetFactory(); f.set_editor_property('data_asset_class', unreal.load_object(None, f'{ROOT}/Blueprints/BP_Options.BP_Options_C')); tools.create_asset('DA_Options', UI, None, f)
    a = EAL.load_asset(p); T = O.table()
    def key(n): k = unreal.Key(); k.set_editor_property('key_name', n or 'None'); return k
    T['KeyIs'] = [key(n) for n in T['KeyIs']]
    for l in kinds.values():
        for n in l: a.set_editor_property(n, T[n])
    EAL.save_loaded_asset(a, False); print('settings', len(T['SetAz']), 'rows', len(T['RowRef']), 'keys', len(T['KeyIs']), 'names', len(T['NameAz']), 'first key', a.get_editor_property('KeyIs')[1].export_text())
print('OK')
