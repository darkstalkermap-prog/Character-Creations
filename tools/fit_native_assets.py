"""Apply the restored shoulder surface to native Godot meshes and nearby clothing."""
from pathlib import Path
import json,struct,sys,os
import numpy as np
from scipy.spatial import cKDTree
root=Path(__file__).resolve().parents[1]
source=root/'characters/giantborn-wanderer/source'
sys.path.insert(0,str(source/'tools/giant/kit'))
import giant_body as gb, mh_data as mh
if os.name=='nt':
    mh.MPFB_DIR='\\\\?\\'+str((source/'tools/giant/mpfb2').resolve())
    mh.target_path=lambda rel:os.path.normpath(os.path.join(mh.MPFB_DIR,mh.target_rel(rel)))
old=gb.BodyData()
new=gb.BodyData(proportions={**gb.PROPORTIONS,'deltoids':.04})
def points(body):
    p=body.verts[:mh.N_BODY_VERTS][:,[0,2,1]].copy()
    p[:,2]*=-1
    return p*gb.STAGE1_HEIGHT_M/old.height
rest=points(old);delta=points(new)-rest;tree=cKDTree(rest)
for path in (source/'assets/giant').rglob('*.glb'):
    if 'clips' in path.name:continue
    b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n]);binary=bytearray(b[28+n:])
    ids={p['attributes']['POSITION'] for m in d['meshes'] for p in m['primitives']}
    for i in ids:
        a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
        p=np.ndarray((a['count'],3),'<f4',binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',12),4))
        dist,idx=tree.query(p,k=4);weights=1/np.maximum(dist,.00001)**2
        p[:]+=np.einsum('ij,ijk->ik',weights,delta[idx])/weights.sum(axis=1)[:,None]
        a['min']=p.min(axis=0).tolist();a['max']=p.max(axis=0).tolist()
    j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    target=root/'testing-ground'/path.relative_to(source)
    target.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(binary),len(j),0x4e4f534a)+j+struct.pack('<II',len(binary),0x004e4942)+binary)
