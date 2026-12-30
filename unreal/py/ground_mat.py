"""Rebuilds only the ground materials after a change in the shared snow code."""
import re
text = open('D:/SnowCar/unreal/py/materials.py', encoding='utf8').read()
head = text[:text.index('# shared state')]; ground = text[text.index('# ---- snow: land'):text.index('# ---- houses')]
exec(compile(head + "RT = f'{ROOT}/Materials/RT_Tracks'\n" + ground, 'ground', 'exec'), globals())
for n, p in (('M_Land', 'PM_Snow'), ('M_Road', 'PM_Road'), ('M_Ice', 'PM_Ice')): o = EAL.load_asset(f'{ROOT}/Materials/{n}'); o.set_editor_property('phys_material', EAL.load_asset(f'{ROOT}/Materials/{p}')); EAL.save_loaded_asset(o, False)
