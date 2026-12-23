import os,sys,win32security as w,win32process as p,win32api as a,win32con as c,win32event as e,win32job as j,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
D=R/'Gakumas_Mod'
H=D/'src/Actor'
import win32service as svc
def desktop():
 name='Actor'+os.urandom(6).hex()
 sa=w.SECURITY_ATTRIBUTES()
 sa.SECURITY_DESCRIPTOR.SetSecurityDescriptorDacl(1,None,0)
 old=svc.GetProcessWindowStation()
 ds=svc.CreateDesktop(name,0,0xf01ff,sa)
 si=p.STARTUPINFO();si.lpDesktop=name
 return old,ds,si
def run(script):
 tok=w.OpenProcessToken(a.GetCurrentProcess(),0xf01ff)
 sid=w.ConvertStringSidToSid(os.environ['CELPORT_WORKER_SID'])
 t=w.CreateRestrictedToken(tok,9,[],[],[(sid,0),(w.ConvertStringSidToSid("S-1-1-0"),0)]+[(x,0) for x,y in w.GetTokenInformation(tok,2) if str(x).startswith("PySID:S-1-5-5-")])
 acl=w.GetTokenInformation(t,6)
 acl.AddAccessAllowedAce(2,0x10000000,sid)
 w.SetTokenInformation(t,6,acl)
 job=j.CreateJobObject(None,"actor"+os.urandom(8).hex())
 info=j.QueryInformationJobObject(job,j.JobObjectExtendedLimitInformation)
 info['BasicLimitInformation']['LimitFlags']=8192
 j.SetInformationJobObject(job,j.JobObjectExtendedLimitInformation,info)
 env={k:v for k,v in os.environ.items() if k.upper() in ['SYSTEMROOT','PATH','WINDIR','COMSPEC','PATHEXT','SYSTEMDRIVE','NUMBER_OF_PROCESSORS']}
 for k in 'TEMP TMP HOME USERPROFILE LOCALAPPDATA APPDATA TMPDIR XDG_CACHE_HOME'.split():env[k]=str(D)
 env.update(PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
 cmd=subprocess.list2cmdline([sys.executable,'-I','-B',str(R/'worker.py'),script])
 exe=sys.executable
 if script.startswith('bpy:'):
  exe=os.environ['CELPORT_BLENDER']
  for v in ['BLENDER_USER_CONFIG','BLENDER_USER_SCRIPTS','BLENDER_USER_DATAFILES','BLENDER_USER_EXTENSIONS','BLENDER_USER_RESOURCES','BLENDER_USER_CACHE','CUDA_CACHE_PATH','OCIO_CACHE_DIR']:env[v]=str(D/v)
  cmd=subprocess.list2cmdline([exe,'--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','--python',str(R/'worker.py'),'--',script[4:]])
 ws,ds,si=desktop()
 proc,th,*_=p.CreateProcessAsUser(t,exe,cmd,None,None,False,0x08000004,env,str(D),si)
 j.AssignProcessToJobObject(job,proc);p.ResumeThread(th)
 if e.WaitForSingleObject(proc,300000):j.TerminateJobObject(job,1)
 rc=p.GetExitCodeProcess(proc);job.Close()
 return rc,(D/'worker.log').read_text('utf8',errors='replace') if (D/'worker.log').exists() else ''
if __name__=='__main__':print(run(sys.argv[1]))
