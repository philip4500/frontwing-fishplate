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
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_REVERSED
from OCP.BRep import BRep_Tool
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
src, out = sys.argv[1], sys.argv[2]
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(src); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
def name(l):
    a = TDataStd_Name()
    return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else '?'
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
info={}
meshes=[]
for nm, sh in parts:
    BRepMesh_IncrementalMesh(sh, 0.08, False, 0.25, True)
    solids=[]; ex=TopExp_Explorer(sh, TopAbs_SOLID)
    while ex.More():
        so=ex.Current(); g=GProp_GProps(); BRepGProp.VolumeProperties_s(so,g); c=g.CentreOfMass()
        solids.append(dict(vol=round(g.Mass(),1), c=[round(c.X(),1),round(c.Y(),1),round(c.Z(),1)]))
        ex.Next()
    cyl=[]; P=[]; N=[]; I=[]; off=0
    ex=TopExp_Explorer(sh, TopAbs_FACE)
    while ex.More():
        f=TopoDS.Face(ex.Current())
        ad=BRepAdaptor_Surface(f)
        if ad.GetType()==GeomAbs_Cylinder:
            c=ad.Cylinder(); a=c.Axis(); d=a.Direction(); p=a.Location()
            cyl.append([round(c.Radius(),3), round(p.X(),3),round(p.Y(),3),round(p.Z(),3), round(d.X(),4),round(d.Y(),4),round(d.Z(),4)])
        loc=TopLoc_Location(); tri=BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr=loc.Transformation(); n=tri.NbNodes()
            if not tri.HasNormals():
                from OCP.BRepLib import BRepLib_ToolTriangulatedShape
                BRepLib_ToolTriangulatedShape.ComputeNormals_s(f, tri)
            rev = f.Orientation()==TopAbs_REVERSED
            for k in range(1,n+1):
                p=tri.Node(k).Transformed(tr); P.append((p.X(),p.Y(),p.Z()))
                nn=tri.Normal(k); 
                from OCP.gp import gp_Vec
                v=gp_Vec(nn.X(),nn.Y(),nn.Z()).Transformed(tr)
                s_=-1 if rev else 1; N.append((s_*v.X(),s_*v.Y(),s_*v.Z()))
            for k in range(1,tri.NbTriangles()+1):
                a,b,c_=tri.Triangle(k).Get()
                if rev: b,c_=c_,b
                I.append((off+a-1,off+b-1,off+c_-1))
            off+=n
        ex.Next()
    if not P: ex=None; continue
    P=np.array(P,np.float32); N=np.array(N,np.float32); I=np.array(I,np.uint32)
    meshes.append((nm,P,N,I))
    info[nm]=dict(solids=solids, ntri=len(I), bbmin=P.min(0).round(1).tolist(), bbmax=P.max(0).round(1).tolist(), cyl=cyl)
    print(nm, len(solids), 'solids', len(I),'tris', file=sys.stderr)
json.dump(info, open(out+'/info.json','w'), indent=0)
# GLB
bin_=bytearray(); bvs=[]; accs=[]; gmeshes=[]; nodes=[]
def addview(b, target):
    while len(bin_)%4: bin_.append(0)
    o=len(bin_); bin_.extend(b); bvs.append(dict(buffer=0,byteOffset=o,byteLength=len(b),target=target)); return len(bvs)-1
for nm,P,N,I in meshes:
    bp=addview(P.tobytes(),34962); accs.append(dict(bufferView=bp,componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist()))
    bn=addview(N.tobytes(),34962); accs.append(dict(bufferView=bn,componentType=5126,count=len(N),type='VEC3'))
    bi=addview(I.tobytes(),34963); accs.append(dict(bufferView=bi,componentType=5125,count=I.size,type='SCALAR'))
    k=len(accs); gmeshes.append(dict(name=nm,primitives=[dict(attributes=dict(POSITION=k-3,NORMAL=k-2),indices=k-1)]))
    nodes.append(dict(name=nm,mesh=len(gmeshes)-1))
while len(bin_)%4: bin_.append(0)
gl=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=gmeshes,accessors=accs,bufferViews=bvs,buffers=[dict(byteLength=len(bin_))])
js=json.dumps(gl).encode();
while len(js)%4: js+=b' '
with open(out+'/wing.glb','wb') as f:
    f.write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(bin_)))
    f.write(struct.pack('<II',len(js),0x4E4F534A)); f.write(js)
    f.write(struct.pack('<II',len(bin_),0x004E4942)); f.write(bin_)
