# Dump all wires (outer + holes/slots) of each part's largest y-normal planar face, in (x,z).
import sys, json, math
sys.path.insert(0, sys.argv[3]) if len(sys.argv) > 3 else None
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_Label
from OCP.collections import Sequence_TDF_Label as Seq
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_WIRE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_CompCurve
from OCP.GeomAbs import GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.BRepTools import BRepTools
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(sys.argv[1]); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    a = TDataStd_Name(); return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else '?'
parts={}
def walk(l, loc):
    if st.IsReference_s(l):
        ref=TDF_Label(); st.GetReferredShape_s(l, ref); loc=loc.Multiplied(st.GetLocation_s(l)); l=ref
    if st.IsAssembly_s(l):
        s=Seq(); st.GetComponents_s(l, s)
        for i in range(1, s.Length()+1): walk(s.Value(i), loc)
    else: parts[name(l)]=st.GetShape_s(l).Moved(loc)
s=Seq(); st.GetFreeShapes(s)
for i in range(1, s.Length()+1): walk(s.Value(i), TopLoc_Location())
out={}
for nm, sh in parts.items():
    best=None; ex=TopExp_Explorer(sh, TopAbs_FACE)
    while ex.More():
        f=TopoDS.Face(ex.Current()); ad=BRepAdaptor_Surface(f)
        if ad.GetType()==GeomAbs_Plane and abs(ad.Plane().Axis().Direction().Y())>0.99:
            g=GProp_GProps(); BRepGProp.SurfaceProperties_s(f,g)
            # keep the largest face; for 2-solid parts keep the +y one
            if g.CentreOfMass().Y()>0 and (best is None or g.Mass()>best[0]): best=(g.Mass(),f,ad.Plane().Location().Y())
        ex.Next()
    if best is None: continue
    outer=BRepTools.OuterWire_s(best[1]); wires=[]
    wx=TopExp_Explorer(best[1], TopAbs_WIRE)
    while wx.More():
        w=TopoDS.Wire(wx.Current()); cc=BRepAdaptor_CompCurve(w); d=GCPnts_QuasiUniformDeflection(cc, 0.03)
        pts=[(round(d.Value(i).X(),3),round(d.Value(i).Z(),3)) for i in range(1,d.NbPoints()+1)]
        wires.append(dict(outer=w.IsSame(outer), pts=pts)); wx.Next()
    out[nm]=dict(y=best[2], wires=wires)
    print(nm, 'y', round(best[2],2), 'wires', len(wires), file=sys.stderr)
json.dump(out, open(sys.argv[2],'w'))
