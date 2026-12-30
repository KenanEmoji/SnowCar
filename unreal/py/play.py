from common import *
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); les.load_level(f'{ROOT}/Maps/SnowValley')
s = unreal.get_default_object(unreal.LevelEditorPlaySettings); s.set_editor_property('new_window_width', 1600); s.set_editor_property('new_window_height', 900)
unreal.SystemLibrary.execute_console_command(None, 't.IdleWhenNotForeground 0'); les.editor_request_begin_play(); print('requested')
