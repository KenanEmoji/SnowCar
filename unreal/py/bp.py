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
