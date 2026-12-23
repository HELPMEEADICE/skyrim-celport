from pathlib import Path
import shutil,subprocess,os,sys,zipfile
R=Path(__file__).resolve().parent/'qa'
def package(actor,cn):
 assert actor.isalpha()
 subprocess.run([sys.executable,'-B',str(R.parent/'shoulder_check.py')],cwd=R.parent,check=True)
 from box import run as run_check
 rc,out=run_check('testneck.py')
 (R/'neck.log').write_text(out,'utf8')
 if rc:raise ValueError(out)
 rc,out=run_check('gate.py')
 if rc:raise ValueError(out)
 (R/'skin.log').write_text(out,'utf8')
 root=R.parent/'Gakumas_Mod'
 check=subprocess.run([sys.executable,'-B',str(R.parent/'inspect_nif.py')],cwd=R.parent,capture_output=True,encoding='utf8')
 (R/(actor+'.geometry.log')).write_text(check.stdout+check.stderr,'utf8')
 if check.returncode:raise ValueError(check.stdout+check.stderr)
 env=os.environ.copy()
 for k in 'TEMP TMP TMPDIR HOME USERPROFILE APPDATA LOCALAPPDATA XDG_CACHE_HOME PYTHONPATH TESTROOT DOTNET_CLI_HOME'.split():env[k]=str(R)
 env.update(PYTHONDONTWRITEBYTECODE='1',POWERSHELL_TELEMETRY_OPTOUT='1',PSModuleAnalysisCachePath=str(R/'pscache'))
 s=R/'Gakumas_Mod/src';s.mkdir(exist_ok=True,parents=True)
 shutil.copyfile(R/'keep.json',s/'keep.json')
 shutil.copyfile(R/'package.py',s/'package.py')
 for sub,types in [('build/'+actor,['.dds','.tri','.nif']),('src/extracted_vrm/'+actor,['.npz'])]:
  for f in (root/sub).rglob('*'):
   if f.is_file() and f.suffix.lower() in types:
    assert f.resolve().is_relative_to(root/sub)
    dst=s.parent/f.relative_to(root);dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(f,dst)
 with open(R/(actor+'.log'),'w',encoding='utf8') as log:
  result=subprocess.run([sys.executable,'-B',str(s/'package.py'),actor,cn],cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT)
 if result.returncode:raise RuntimeError((R/(actor+'.log')).read_text('utf8',errors='replace')[-1800:])
 b=s.parent/'build'/actor
 assert (b/(actor+'.esp')).stat().st_size>0
 z=shutil.make_archive(str(R.parent/(actor+'_v14')),'zip',b)
 with zipfile.ZipFile(z) as f:
  assert not f.testzip()
  return 'CRC OK files '+str(sum(not x.is_dir() for x in f.infolist()))
if __name__=='__main__':print(package(*sys.argv[1:]))
