"""Small layer over the widget tools: build a UMG widget from text and a few calls."""
from mat import *
from bp import *
UMG, UI = 'UMGEditor.WidgetBlueprintEditorSubsystem', f'{ROOT}/UI'
ARROW = 'float arrow(float2 a){ float w = (1.0 - a.y) * 0.42; float t = w - abs(a.x); float notch = a.y + 1.0 - 0.55 * (1.0 - abs(a.x) / 0.84); return min(t, notch); }'
def ui_mat(name, text, **more):
    m = Mat(name, material_domain=unreal.MaterialDomain.MD_UI, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT)
    k = m.code('struct AR { ' + ARROW + ' }; AR R;\n' + text, 3, dict(UV0=m.uv(0), Car=m.world('Car'), Goal=m.world('Goal'), Time=m.node('Time'), **{a: m.tex(b) for a, b in more.items()}), dict(Alpha=1)); m.set(MP.MP_EMISSIVE_COLOR, k, 'return'); m.set(MP.MP_OPACITY, k, 'Alpha'); m.done()
WHITE, DIM, ORANGE, INK = (1, 1, 1, 1), (0.62, 0.70, 0.80, 1), (1.0, 0.20, 0.035, 1), (0.008, 0.013, 0.024, 0.86)
col = lambda c: unreal.LinearColor(*c); slate = lambda c: unreal.SlateColor(specified_color=col(c))
FONT = EAL.load_asset(f'{UI}/F_Barlow') # Regular, Bold, Black: options.py. It is narrow, so older sizes grow by a seventh
hx = lambda c, a=1.0: tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (a,)
def round_brush(fill, radius=6, edge=None, width=0.0):
    x = unreal.SlateBrush(); x.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX); x.set_editor_property('tint_color', slate(fill)); o = unreal.SlateBrushOutlineSettings(); o.set_editor_property('corner_radii', unreal.Vector4(radius, radius, radius, radius)); o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
    if edge: o.set_editor_property('color', slate(edge)); o.set_editor_property('width', width)
    x.set_editor_property('outline_settings', o); return x
class Wbp:
    def __init__(self, name):
        self.path = f'{UI}/{name}.{name}'; self.ref = {'refPath': self.path}; self.made = {}
        tool(UMG, 'CreateWidgetBlueprint', folderPath=UI, assetName=name, parentClass={'refPath': '/Script/UMG.UserWidget'})
    def found(self, name): return self.made[name]
    def add(self, kind, name, parent=None, var=False, **k):
        r = tool(UMG, 'CreateAndAddWidget', widgetBlueprint=self.ref, widgetClass={'refPath': f'/Script/UMG.{kind}'}, widgetDisplayName=name, childIndex=-1, **({'parentWidget': {'refPath': parent.get_path_name()}} if parent else {}))
        o = self.made[name] = unreal.load_object(None, r['returnValue']['widget']['refPath'])
        if var: tool(UMG, 'ToggleWidgetAsVariable', widgetBlueprint=self.ref, widget={'refPath': o.get_path_name()}, bIsVariable=True, bMarkBlueprintModified=True)
        for a, v in k.items(): o.set_editor_property(a, v)
        return o
    def text(self, name, parent, s, size, c=WHITE, face='Bold', var=False, exact=False, **k):
        f = unreal.SlateFontInfo(); f.set_editor_property('font_object', FONT); f.set_editor_property('typeface_font_name', face); f.set_editor_property('size', size if exact else round(size * 1.14))
        return self.add('TextBlock', name, parent, var, text=unreal.Text(s), font=f, color_and_opacity=slate(c), **k)
    def button(self, name, parent, s, size, fill=(1, 1, 1, 0.0), hover=ORANGE, align='LEFT', pad=(22, 9, 22, 9), var=True):
        def brush(c): x = unreal.SlateBrush(); x.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX); x.set_editor_property('tint_color', slate(c)); o = unreal.SlateBrushOutlineSettings(); o.set_editor_property('corner_radii', unreal.Vector4(6, 6, 6, 6)); o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS); x.set_editor_property('outline_settings', o); return x
        st = unreal.ButtonStyle()
        for a, c in dict(normal=fill, hovered=hover, pressed=(hover[0] * 0.6, hover[1] * 0.6, hover[2] * 0.6, 1)).items(): st.set_editor_property(a, brush(c))
        w = self.add('Button', name, parent, var, widget_style=st); t = self.text(name + 'Text', w, s, size, var=True)
        t.slot.set_editor_property('horizontal_alignment', getattr(unreal.HorizontalAlignment, f'H_ALIGN_{align}')); t.slot.set_editor_property('padding', unreal.Margin(*pad)); return w
    def place(self, w, anchor, pos_, size=None, pivot=None, auto=False):
        s = w.slot; s.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(*anchor[:2]), maximum=unreal.Vector2D(*anchor[-2:]))); s.set_alignment(unreal.Vector2D(*(pivot or anchor[:2])))
        if len(anchor) == 4: s.set_offsets(unreal.Margin(*pos_))
        else: s.set_position(unreal.Vector2D(*pos_)); s.set_size(unreal.Vector2D(*(size or (100, 40)))); s.set_auto_size(auto)
        return w
    def write(self, text):
        r = tool(D, 'Write', AssetPath=self.path, Dsl=text); r = r.get('returnValue', r)
        for x in r.get('warnings') or []:
            if 'it was kept' not in str(x): print('  warn', str(x)[:400])
    def done(self): print(self.path.split('.')[-1], 'compile', str(tool(UMG, 'CompileWidgetBlueprint', widgetBlueprint=self.ref))[:400]); EAL.save_loaded_asset(EAL.load_asset(self.path), False)
def bpcall(w, f, **k): return tool(B, f, blueprint=w.ref, **k)
def brush_of(material, size): x = unreal.SlateBrush(); x.set_editor_property('resource_object', EAL.load_asset(f'{ROOT}/Materials/{material}')); x.set_editor_property('image_size', unreal.DeprecateSlateVector2D(*size) if hasattr(unreal, 'DeprecateSlateVector2D') else unreal.Vector2D(*size)); return x
COLLAPSED, SHOWN = unreal.SlateVisibility.COLLAPSED, unreal.SlateVisibility.HIT_TEST_INVISIBLE

