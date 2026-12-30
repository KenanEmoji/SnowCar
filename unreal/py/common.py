import json, os, unreal
IMPORT = 'D:/SnowCarUE/Import'
ROOT = '/Game/SnowCar'
EAL = unreal.EditorAssetLibrary
def layout(part):
    with open(f'{IMPORT}/layout_{part}.json', encoding='utf8') as f: return json.load(f)
def pos(v):  # game metres, y up -> Unreal centimetres, z up
    return unreal.Vector(v[0] * 100, v[2] * 100, v[1] * 100)
def rot(q):  # the axis swap mirrors the rotation
    return unreal.Quat(-q[0], -q[2], -q[1], q[3])
def say(*a): unreal.log('SC ' + ' '.join(str(x) for x in a))
def tool(toolset, name, **args):
    """Calls one of the engine's agent tools and waits for its answer."""
    r = unreal.ToolsetRegistry.execute_tool(toolset, name, json.dumps(args), None)
    if r.get_editor_property('error'): raise RuntimeError(f'{name}: {r.get_editor_property("error")}')
    v = r.get_editor_property('value')
    try: return json.loads(v)
    except (TypeError, ValueError): return v
