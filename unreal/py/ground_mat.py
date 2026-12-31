"""Rebuilds only the ground materials after a change in the shared snow code."""
import re
text = open('D:/SnowCar/unreal/py/materials.py', encoding='utf8').read()
head = text[:text.index('# shared state')]; ground = text[text.index('# ---- snow: land'):text.index('# ---- houses')]
exec(compile(head + "import tracks_mat\nRT, MEMORY = tracks_mat.RT, tracks_mat.MEMORY\n" + ground, 'ground', 'exec'), globals())
if EAL.does_asset_exist(f'{ROOT}/Materials/M_TestSnow'): snow('M_TestSnow', False, test=True)
for n, p in (('M_Land', 'PM_Snow'), ('M_Road', 'PM_Road'), ('M_Ice', 'PM_Ice'), ('M_TestSnow', 'PM_Snow')): o = EAL.load_asset(f'{ROOT}/Materials/{n}'); o.set_editor_property('phys_material', EAL.load_asset(f'{ROOT}/Materials/{p}')); EAL.save_loaded_asset(o, False)
