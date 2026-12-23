import sys,os
from pathlib import Path
R=Path.cwd()
def guard(e,a):
 paths=[]
 if e=='open' and a[2]& (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):paths=a[:1]
 if e in ('os.remove','os.mkdir','os.rmdir','os.chmod','os.utime','os.truncate'):paths=a[:1]
 if e in ('os.rename','os.link','os.symlink'):paths=a[:2]
 for p in paths:
  if isinstance(p,int) or str(p).lower()=='nul':continue
  if not Path(os.fsdecode(p)).resolve().is_relative_to(R):raise PermissionError(p)
 if e in ('os.system','socket.connect'):raise PermissionError(e)
 if e=='subprocess.Popen':
  if Path(a[0] or a[1].split(chr(34))[1] if not a[0] and a[1].startswith(chr(34)) else (a[0] or a[1].split()[0])).name.lower() not in ('python.exe','pwsh','texconv.exe','lscpu') or not Path(a[2] or '.').resolve().is_relative_to(R):raise PermissionError(a[0])
sys.addaudithook(guard)
