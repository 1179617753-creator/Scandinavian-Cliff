"""Build original USD fixtures and validate the actual core composition engine.
Run in a clean env with Pixar usd-core==26.11; no renderer or UE required.
The temporary directory is destroyed afterwards. No project assets are touched.
"""
from pathlib import Path
import hashlib
import math
import tempfile
import shutil
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdUtils, Kind

def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("PASS", label)

def stage(path, unit, default=None):
    s = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(s, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(s, unit)
    if default:
        root = UsdGeom.Xform.Define(s, default).GetPrim()
        s.SetDefaultPrim(root)
    return s

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def material(s, path, rough):
    m = UsdShade.Material.Define(s, path)
    shader = UsdShade.Shader.Define(s, path + "/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.35,.22,.11))
    m.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return m

def run(d):
    geo_path, asset_path = d/"geo.usda", d/"asset.usda"
    layout_path, edits_path, root_path = (d/x for x in ("layout.usda","review.usda","root.usda"))
    g = stage(geo_path, 1.0, "/Geometry")
    UsdGeom.Cube.Define(g,"/Geometry/Body").CreateSizeAttr(2)
    g.GetRootLayer().Save()
    a = stage(asset_path,1.0,"/Asset")
    root = a.GetDefaultPrim()
    Usd.ModelAPI(root).SetKind(Kind.Tokens.component)
    gp = UsdGeom.Xform.Define(a,"/Asset/Geom").GetPrim()
    gp.GetPayloads().AddPayload("./geo.usda", "/Geometry")
    dry = material(a,"/Asset/Looks/Dry",.7)
    wet = material(a,"/Asset/Looks/Wet",.2)
    vs = root.GetVariantSets().AddVariantSet("finish")
    for name,mat in (("dry",dry),("wet",wet)):
        vs.AddVariant(name)
        vs.SetVariantSelection(name)
        with vs.GetVariantEditContext():
            UsdShade.MaterialBindingAPI.Apply(gp).Bind(mat)
    vs.SetVariantSelection("dry")
    a.GetRootLayer().Save()
    orig = {p:sha(p) for p in (geo_path,asset_path)}
    layout = stage(layout_path,.01,"/World")
    for ident, x in (("A",0),("B",300)):
        wrap = UsdGeom.Xform.Define(layout,"/World/"+ident)
        wrap.AddTranslateOp().Set(Gf.Vec3d(x,0,0))
        wrap.AddScaleOp().Set(Gf.Vec3f(100))
        wrap.GetPrim().SetCustomDataByKey("instanceId","prop-"+ident)
        ref = UsdGeom.Xform.Define(layout,"/World/"+ident+"/Asset")
        ref.GetPrim().GetReferences().AddReference("./asset.usda","/Asset")
    layout.GetRootLayer().Save()
    orig[layout_path] = sha(layout_path)
    edits = Sdf.Layer.CreateNew(str(edits_path)); edits.Save()
    s = stage(root_path,.01)
    s.GetRootLayer().subLayerPaths = ["./review.usda","./layout.usda"]
    s.GetRootLayer().defaultPrim = "World"
    s.GetRootLayer().Save()
    s = Usd.Stage.Open(str(root_path),load=Usd.Stage.LoadNone)
    check("authored cm/Z stage metrics", UsdGeom.GetStageMetersPerUnit(s)==.01 and UsdGeom.GetStageUpAxis(s)=="Z")
    check("deferred payload unloaded", not s.GetPrimAtPath("/World/A/Asset/Geom/Body"))
    s.Load("/World/A")
    check("A payload loaded independently", s.GetPrimAtPath("/World/A/Asset/Geom/Body").IsValid() and not s.GetPrimAtPath("/World/B/Asset/Geom/Body"))
    s.Load("/World/B")
    def bounds(id):
        p = s.GetPrimAtPath("/World/"+id+"/Asset/Geom/Body")
        b = UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_]).ComputeWorldBound(p).ComputeAlignedRange()
        return b
    check("meters-to-cm explicit correction: cube = 200cm", math.isclose(bounds("A").GetSize()[0],200))
    check("B center is 300cm",math.isclose(bounds("B").GetMidpoint()[0],300))
    def rough(id):
        p = s.GetPrimAtPath("/World/"+id+"/Asset/Geom/Body")
        m,_ = UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()
        shader = UsdShade.Shader(m.GetPrim().GetChild("Surface"))
        return shader.GetInput("roughness").Get()
    check("shared dry variant on A and B",all(math.isclose(rough(i),.7,abs_tol=1e-6) for i in "AB"))
    with Usd.EditContext(s,s.GetEditTargetForLocalLayer(edits)):
        p = s.GetPrimAtPath("/World/A/Asset")
        p.GetVariantSets().GetVariantSet("finish").SetVariantSelection("wet")
        op = UsdGeom.Xformable(s.GetPrimAtPath("/World/A")).GetOrderedXformOps()[0]
        op.Set(Gf.Vec3d(50,0,0))
    edits.Save()
    check("review layer isolates variant",math.isclose(rough("A"),.2,abs_tol=1e-6) and math.isclose(rough("B"),.7,abs_tol=1e-6))
    check("review layer isolates transforms",bounds("A").GetMidpoint()[0]==50 and bounds("B").GetMidpoint()[0]==300)
    check("authoring retains stable identifiers",s.GetPrimAtPath("/World/A").GetCustomDataByKey("instanceId")=="prop-A")
    check("read-only originals unchanged",all(sha(p)==h for p,h in orig.items()))
    s.MuteLayer(edits.identifier)
    check("mute review layer reverses edits",bounds("A").GetMidpoint()[0]==0 and math.isclose(rough("A"),.7,abs_tol=1e-6))
    s.UnmuteLayer(edits.identifier)
    check("review layer restored",bounds("A").GetMidpoint()[0]==50 and math.isclose(rough("A"),.2,abs_tol=1e-6))
    layers, assets, missing = UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(root_path)))
    check("all dependency layers present",not missing and all(any(Path(l.realPath).name==name for l in layers) for name in ("geo.usda","asset.usda","layout.usda","review.usda")))
    # Reopen a physically relocated copy, not the same cached Sdf layer.
    relocated=d/"relocated"; relocated.mkdir()
    for p in (geo_path,asset_path,layout_path,edits_path,root_path):
        shutil.copy2(p,relocated/p.name)
    moved=Usd.Stage.Open(str(relocated/"root.usda"))
    check("relocated stage resolves and preserves review variant",moved.GetPrimAtPath("/World/A/Asset/Geom/Body").IsValid() and moved.GetPrimAtPath("/World/A/Asset").GetVariantSets().GetVariantSet("finish").GetVariantSelection()=="wet")
    moved_layers, _, moved_missing=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(str(relocated/"root.usda")))
    check("relocated dependency paths stay inside package",not moved_missing and all(Path(layer.realPath).resolve().is_relative_to(relocated.resolve()) for layer in moved_layers))
    flat = s.Flatten()
    snapshot_path=d/"snapshot.usda"; flat.Export(str(snapshot_path))
    snapshot=Usd.Stage.Open(str(snapshot_path))
    pp=snapshot.GetPrimAtPath("/World/A/Asset/Geom/Body")
    check("flattened snapshot independently composes",pp.IsValid() and not snapshot.GetPrimAtPath("/World/A/Asset").HasAuthoredReferences())
    check("flattened snapshot still not authoring source",sha(asset_path)==orig[asset_path])
    print("OpenUSD runtime",Usd.GetVersion())

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="usd-fixture-") as tmp:
        run(Path(tmp))
