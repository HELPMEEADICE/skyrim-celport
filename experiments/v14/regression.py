from box import *
for n in sys.argv[1:]:
 rc,out=run(n+'.py')
 print(n,rc,out[:160],out[-530:] if rc else '',flush=True)
 if rc:sys.exit(rc)
