import sys,os,runpy,traceback,ctypes
from pathlib import Path
D=Path(__file__).resolve().parent/'Gakumas_Mod'
if '--' in sys.argv:sys.argv=['blender',sys.argv[-1]]
sys.stdout=sys.stderr=open(D/'worker.log','w',encoding='utf8',buffering=1)
exec((D.parent/'guard.py').read_text())
H=D/'src/Actor'
sys.path.append(str(H))
try:
 if sys.argv[1]=='test':
  for path in [D,D.parent,D.parent.parent]:
   print(path,ctypes.windll.kernel32.CreateFileW(str(path),2,7,None,3,0x02000000,None))
  import numpy,scipy
 else:runpy.run_path(str(H/sys.argv[1]),run_name='__main__')
except BaseException:traceback.print_exc();sys.exit(1)
