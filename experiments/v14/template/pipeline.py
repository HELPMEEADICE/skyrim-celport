"""Read only golden Hikari code and release. Write only the active character."""
import sys, os, ast, shutil, subprocess, json, hashlib, struct
from pathlib import Path
sys.dont_write_bytecode=True
os.environ['OPENBLAS_NUM_THREADS']='1'
HERE=Path(__file__).resolve().parent
W=HERE.parents[2].parent/'blind'
K=W/'AijoKaren_Mod/src'
HS=W/'KaguraHikari_Mod/src'
HB=HS.parent/'build/KaguraHikari'
ID=(HERE.parents[1]/'actor.txt').read_text().strip();assert ID.isalpha()
B=HERE.parents[1]/'build'/ID
M=B/'Meshes'/ID
T=B/'Textures'/ID
F=T/'head'
X=HERE/'work'/ID
FGB=Path('Actors/Character/FaceGenData')
FG=B/'Meshes'/FGB/'FaceGeom'/(ID+'.esp')/'00000850.nif'
FT=B/'Textures'/FGB/'FaceTint'/(ID+'.esp')/'00000850.dds'
deps=W/'PoppinParty_Mod/src/all5/deps';sys.path[:0]=[str(deps),str(deps/'io_scene_nifly')];sys.path[:0]=list(map(str,(K,K/'body',K/'stretch',W/'workspace_analysis/scripts')))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import cv2
from pmx20 import PMX
from rigmath import Pose, decode, hierarchy, blocks, influences, blend, apply, palette, node
from links_nif import Doc, arr, string, pack, refptr, setrange
from nif_sse import HEAD, SPINE, xp_path, xf, create, PynBufferTypes, SkyPartition
from pack_sse import finish, quantize
from scipy.spatial import cKDTree
import nif_sse
kr=Pose.__new__(Pose)
kr.root=HB
kr.mesh=HB/'Meshes/KaguraHikari'
kr.rig,kr.parent=hierarchy(kr.mesh/'skeleton_female.nif')
rig=kr.rig
xp=hierarchy(xp_path)[0]
assert len(rig)==len(xp)==649
nif_sse.posed=lambda:rig
pri=lambda x:x.replace('KaguraHikari',ID)
R=kr.mesh/'head'
TX=HB/'Textures/KaguraHikari'

def check(p):
    p=p.resolve()
    assert M in p.parents or T in p.parents or p in (FG,FT)

    p.parent.mkdir(parents=True,exist_ok=True)
    return p

def reuse(file,*names):
    code=ast.parse(file.read_text('utf8'),filename=str(file))
    if names:
        code.body=[n for n in code.body if isinstance(n,ast.FunctionDef) and n.name in names]
        assert len(code.body)==len(names)
    else:
        code.body=[n for n in code.body if not (isinstance(n,ast.ImportFrom) and n.module=='common')]
    exec(compile(code,str(file),'exec'),globals())

# Reuse the actual Hikari emit/pack/inverse bind implementation with local paths.
reuse(HS/'common.py','copy','tx','dds','unit','smooth')
key=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
reuse(HS/'skinned.py')
reuse(HS/'face.py','connect','protect')


# Sources may be reset by fixed.py, head atlas protection or previous skin passes.
# The old PNG hash alone cannot certify the current output DDS.
_dds=dds
def dds(im,dst):
 marker=X/(hashlib.md5(str(dst).encode()).hexdigest()+'.hash')
 if marker.exists():marker.unlink()
 return _dds(im,dst)
