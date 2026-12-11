# STEP surfaces -> skins.glb. Splits the flap-element skins at the fishplate planes.
import sys, json, struct, numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_Label
from OCP.collections import Sequence_TDF_Label as Seq
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.BRep import BRep_Tool, BRep_Builder
from OCP.TopoDS import TopoDS, TopoDS_Compound
from OCP.BRepAlgoAPI import BRepAlgoAPI_Splitter
from OCP.collections import List_TopoDS_Shape as TopTools_ListOfShape
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir, gp_Vec
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
src, out = sys.argv[1], sys.argv[2]
SPLIT = set(sys.argv[3].split(','))          # parts to cut
CUTS = [float(v) for v in sys.argv[4].split(',')]   # |y| of cut planes, e.g. 350,600
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(src); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    a = TDataStd_Name(); return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else '?'
parts=[]
def walk(l, loc):
    if st.IsReference_s(l):
        ref=TDF_Label(); st.GetReferredShape_s(l, ref); loc=loc.Multiplied(st.GetLocation_s(l)); l=ref
    if st.IsAssembly_s(l):
        s=Seq(); st.GetComponents_s(l, s)
        for i in range(1, s.Length()+1): walk(s.Value(i), loc)
    else:
        sh=st.GetShape_s(l)
        if not sh.IsNull(): parts.append((name(l), sh.Moved(loc)))
s=Seq(); st.GetFreeShapes(s)
for i in range(1, s.Length()+1): walk(s.Value(i), TopLoc_Location())

def faces(sh):
    ex=TopExp_Explorer(sh, TopAbs_FACE); L=[]
    while ex.More(): L.append(TopoDS.Face(ex.Current())); ex.Next()
    return L
groups={}   # node name -> list of faces
for nm, sh in parts:
    if nm in SPLIT:
        tools=TopTools_ListOfShape()
        for y in CUTS:
            for sg in (1,-1):
                tools.Append(BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0,sg*y,0), gp_Dir(0,1,0)), -2000, 2000, -2000, 2000).Face())
        args=TopTools_ListOfShape(); args.Append(sh)
        sp=BRepAlgoAPI_Splitter(); sp.SetArguments(args); sp.SetTools(tools); sp.Build()
        assert sp.IsDone()
        for f in faces(sp.Shape()):
            g=GProp_GProps(); BRepGProp.SurfaceProperties_s(f,g); y=g.CentreOfMass().Y()
            tag = 'flapR' if CUTS[0] < y < CUTS[1] else 'flapL' if -CUTS[1] < y < -CUTS[0] else 'fixed'
            groups.setdefault(f'{nm}|{tag}',[]).append(f)
    else:
        groups[f'{nm}|fixed']=faces(sh)
meshes=[]
for key, fl in groups.items():
    b=BRep_Builder(); c=TopoDS_Compound(); b.MakeCompound(c)
    for f in fl: b.Add(c,f)
    BRepMesh_IncrementalMesh(c, 0.15, False, 0.35, True)
    P=[];N=[];I=[];off=0
    for f in fl:
        loc=TopLoc_Location(); tri=BRep_Tool.Triangulation_s(f, loc)
        if tri is None: continue
        if not tri.HasNormals(): BRepLib_ToolTriangulatedShape.ComputeNormals_s(f, tri)
        tr=loc.Transformation(); rev=f.Orientation()==TopAbs_REVERSED; sg=-1 if rev else 1
        for k in range(1,tri.NbNodes()+1):
            p=tri.Node(k).Transformed(tr); P.append((p.X(),p.Y(),p.Z()))
            n=tri.Normal(k); v=gp_Vec(n.X(),n.Y(),n.Z()).Transformed(tr); N.append((sg*v.X(),sg*v.Y(),sg*v.Z()))
        for k in range(1,tri.NbTriangles()+1):
            a,b_,c_=tri.Triangle(k).Get()
            if rev: b_,c_=c_,b_
            I.append((off+a-1,off+b_-1,off+c_-1))
        off+=tri.NbNodes()
    if not I: continue
    P=np.array(P,np.float32); N=np.array(N,np.float32); I=np.array(I,np.uint32)
    meshes.append((key,P,N,I)); print(key, len(fl),'faces', len(I),'tris', P.min(0).round(0), P.max(0).round(0), file=sys.stderr)
bin_=bytearray(); bvs=[]; accs=[]; gm=[]; nodes=[]
def view(bb,t):
    while len(bin_)%4: bin_.append(0)
    o=len(bin_); bin_.extend(bb); bvs.append(dict(buffer=0,byteOffset=o,byteLength=len(bb),target=t)); return len(bvs)-1
for nm,P,N,I in meshes:
    accs.append(dict(bufferView=view(P.tobytes(),34962),componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist()))
    accs.append(dict(bufferView=view(N.tobytes(),34962),componentType=5126,count=len(N),type='VEC3'))
    accs.append(dict(bufferView=view(I.tobytes(),34963),componentType=5125,count=I.size,type='SCALAR'))
    k=len(accs); gm.append(dict(name=nm,primitives=[dict(attributes=dict(POSITION=k-3,NORMAL=k-2),indices=k-1)])); nodes.append(dict(name=nm,mesh=len(gm)-1))
while len(bin_)%4: bin_.append(0)
gl=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=gm,accessors=accs,bufferViews=bvs,buffers=[dict(byteLength=len(bin_))])
js=json.dumps(gl).encode()
while len(js)%4: js+=b' '
with open(out,'wb') as f:
    f.write(struct.pack('<III',0x46546C67,2,28+len(js)+len(bin_))); f.write(struct.pack('<II',len(js),0x4E4F534A)); f.write(js)
    f.write(struct.pack('<II',len(bin_),0x004E4942)); f.write(bin_)
