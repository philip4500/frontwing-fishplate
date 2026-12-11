# merge.py base.glb new.glb out.glb "OLD=NEWNAME:SRCNAME,..."  -- replace meshes in base with meshes from new
import os, sys, json, struct, numpy as np
def read(p):
    f=open(p,'rb').read(); jl=struct.unpack('<I',f[12:16])[0]; g=json.loads(f[20:20+jl]); b=f[20+jl+8:]
    out={}
    for m in g['meshes']:
        pr=m['primitives'][0]
        def acc(i,dt,w):
            a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; return np.frombuffer(b[v['byteOffset']:v['byteOffset']+v['byteLength']],dt).reshape(-1,w)
        out[m['name']]=(acc(pr['attributes']['POSITION'],np.float32,3),acc(pr['attributes']['NORMAL'],np.float32,3),acc(pr['indices'],np.uint32,3))
    return out
base=read(sys.argv[1]); new=read(sys.argv[2])
meshes=dict(base)
for spec in sys.argv[4].split(','):
    old, rest = spec.split('='); newname, src = rest.split(':')
    P,N,I=new[src]
    if os.environ.get('RIGHTONLY'):          # keep only the +y (right) instance
        I=I[P[I].mean(1)[:,1]>0]; u,inv=np.unique(I,return_inverse=True); P,N,I=P[u],N[u],inv.reshape(-1,3).astype(np.uint32)
    meshes.pop(old, None); meshes[newname]=(P,N,I)
bin_=bytearray(); bvs=[]; accs=[]; gm=[]; nodes=[]
def view(bb,t):
    while len(bin_)%4: bin_.append(0)
    o=len(bin_); bin_.extend(bb); bvs.append(dict(buffer=0,byteOffset=o,byteLength=len(bb),target=t)); return len(bvs)-1
for nm,(P,N,I) in meshes.items():
    accs.append(dict(bufferView=view(P.tobytes(),34962),componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist()))
    accs.append(dict(bufferView=view(N.tobytes(),34962),componentType=5126,count=len(N),type='VEC3'))
    accs.append(dict(bufferView=view(I.tobytes(),34963),componentType=5125,count=I.size,type='SCALAR'))
    k=len(accs); gm.append(dict(name=nm,primitives=[dict(attributes=dict(POSITION=k-3,NORMAL=k-2),indices=k-1)])); nodes.append(dict(name=nm,mesh=len(gm)-1))
while len(bin_)%4: bin_.append(0)
gl=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=gm,accessors=accs,bufferViews=bvs,buffers=[dict(byteLength=len(bin_))])
js=json.dumps(gl).encode()
while len(js)%4: js+=b' '
with open(sys.argv[3],'wb') as f:
    f.write(struct.pack('<III',0x46546C67,2,28+len(js)+len(bin_))); f.write(struct.pack('<II',len(js),0x4E4F534A)); f.write(js)
    f.write(struct.pack('<II',len(bin_),0x004E4942)); f.write(bin_)
print(sorted(meshes))
