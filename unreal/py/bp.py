"""Blueprint text helpers."""
from common import *
B, D = 'BlueprintToolsets.BlueprintToolset', 'BlueprintToolsets.BlueprintDslToolset'
def ref(p): return {'refPath': p}
class Bp:
    def __init__(self, name): self.path = f'{ROOT}/Blueprints/{name}.{name}'; self.have = {v['name'] if isinstance(v, dict) else v for v in self.call('ListVariables')['returnValue']}; self.graphs = str(self.call('ListGraphs'))
    def call(self, f, **k): return tool(B, f, blueprint=ref(self.path), **k)
    def var(self, kind, *names):
        for n in names:
            if n not in self.have: self.call('AddVariable', variableName=n, typeName=kind)
            self.call('SetVariableInstanceEditable', variableName=n, bInstanceEditable=True)
    def fn(self, *names):
        for n in names:
            if f'.{n}"' not in self.graphs and f":{n}'" not in self.graphs and f':{n}"' not in self.graphs:
                try: self.call('AddFunctionGraph', graphName=n)
                except RuntimeError as e:
                    if 'exist' not in str(e): raise
    def write(self, text):
        r = tool(D, 'Write', AssetPath=self.path, Dsl=text); r = r.get('returnValue', r); w = r.get('warnings') or []
        for x in [x for x in w if 'it was kept' not in str(x)]: print('  warn', str(x)[:400])
        return r
    def finish(self, **defaults):
        print('compile', self.call('CompileBlueprint')); c = unreal.get_default_object(unreal.load_object(None, self.path + '_C'))
        for k, v in defaults.items(): c.set_editor_property(k, v)
        a = EAL.load_asset(self.path); EAL.save_loaded_asset(a, False)
# ---- short words for the graphs of driver.py and cabin_life.py
sf = lambda a, c, k: f'(`KismetMathLibrary.SelectFloat` {a} {c} {k})'; clamp = lambda v, lo, hi: f'(`KismetMathLibrary.FClamp` {v} {lo} {hi})'; ab = lambda v: f'(`KismetMathLibrary.Abs` {v})'; I = lambda n: f'(`KismetMathLibrary.Conv_IntToDouble` {n})'
soft = lambda lo, hi, x: f'(`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 {clamp(f"(/ (- {x} {lo}) {hi - lo:.4f})", "0.0", "1.0")} 2.0)'; rotm = lambda r, p, y: f'(`KismetMathLibrary.MakeRotator` {r} {p} {y})'; vec = lambda *a: f'(`KismetMathLibrary.MakeVector` {" ".join(str(x) for x in a)})'
def snd(n): return f'(`GameplayStatics.PlaySound2D` "{ROOT}/Sounds/{n}.{n}" (* (`self.Level`) {1 / json.load(open(f"{IMPORT}/snd/sounds.json"))[n]["gain"]:.5f}))'
def blueprint(name, parent):
    p = f'{ROOT}/Blueprints/{name}'
    if EAL.does_asset_exist(p): return EAL.load_asset(p)
    f = unreal.BlueprintFactory(); f.set_editor_property('parent_class', parent); return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, f'{ROOT}/Blueprints', unreal.Blueprint, f)
class Parts:
    """The components of a Blueprint: add('Name', class, parent, property=value) makes or changes one."""
    def __init__(self, bp, root): self.bp, self.root, self.ss, self.F = bp, root, unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary; self.look()
    def look(self): self.all = {str(self.F.get_variable_name(self.F.get_data(h))): (h, self.F.get_associated_object(self.F.get_data(h))) for h in self.ss.k2_gather_subobject_data_for_blueprint(self.bp)}
    def add(self, name, klass, parent=None, still=True, **props):
        if name not in self.all:
            a = unreal.AddNewSubobjectParams(); a.set_editor_property('parent_handle', self.all[parent or self.root][0]); a.set_editor_property('new_class', klass); a.set_editor_property('blueprint_context', self.bp); h, why = self.ss.add_new_subobject(a)
            if not self.F.is_handle_valid(h): raise RuntimeError(f'{name}: {why}')
            self.ss.rename_subobject(h, unreal.Text(name)); self.look()
        o = self.all[name][1]
        for a, b in props.items(): o.set_editor_property(a, b)
        if still and isinstance(o, unreal.PrimitiveComponent): o.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); o.set_editor_property('generate_overlap_events', False)
        return o
    def save(self): unreal.BlueprintEditorLibrary.compile_blueprint(self.bp); EAL.save_loaded_asset(self.bp, False)
