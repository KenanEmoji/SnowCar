"""Imports the game's sounds and gives BP_Niva its players. Run before car_sound.py."""
from common import *
SND = json.load(open(f'{IMPORT}/snd/sounds.json')); tasks = []
for n in SND:
    t = unreal.AssetImportTask()
    for k, v in dict(filename=f'{IMPORT}/snd/{n}.wav', destination_path=f'{ROOT}/Sounds', destination_name=n, automated=True, replace_existing=True, save=False).items(): t.set_editor_property(k, v)
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for n, i in SND.items():
    s = EAL.load_asset(f'{ROOT}/Sounds/{n}'); s.set_editor_property('looping', i['loop'])
    if i['loop']: s.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
    EAL.save_loaded_asset(s, False); print(n, round(s.get_editor_property('duration'), 3), s.get_editor_property('looping'))
niva = EAL.load_asset(f'{ROOT}/Blueprints/BP_Niva'); ss, F = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
def parts(): return {str(F.get_variable_name(F.get_data(h))): (h, F.get_associated_object(F.get_data(h))) for h in ss.k2_gather_subobject_data_for_blueprint(niva)}
P = parts()
for name, snd in dict(EngineIdle='S_EngineIdle', EngineLoad='S_EngineLoad', WindSound='S_Wind', SnowSound='S_Snow', SkidSound='S_Skid', WindowSound='S_WindowMotor', RadioSound='S_Radio0', FanSound='S_Fan', DeepSound='S_SnowDeep', ThinSound='S_SnowThin', IceSound='S_IceRoll', RoadSound='S_Tarmac', LeatherSound='S_Leather', ScrapeSound='S_Scrape').items():
    if name not in P:
        a = unreal.AddNewSubobjectParams(); a.set_editor_property('parent_handle', P['Mesh'][0]); a.set_editor_property('new_class', unreal.AudioComponent); a.set_editor_property('blueprint_context', niva)
        h, why = ss.add_new_subobject(a); ss.rename_subobject(h, unreal.Text(name)); P = parts()
    for k, v in dict(sound=EAL.load_asset(f'{ROOT}/Sounds/{snd}'), auto_activate=True, allow_spatialization=False, volume_multiplier=0.0, enable_low_pass_filter=name not in ('RadioSound', 'FanSound', 'LeatherSound', 'WindowSound'), low_pass_filter_frequency=20000.0).items(): P[name][1].set_editor_property(k, v)
unreal.BlueprintEditorLibrary.compile_blueprint(niva); EAL.save_loaded_asset(niva, False); print('players', sorted(n for n in P if 'Sound' in n or 'Engine' in n))
