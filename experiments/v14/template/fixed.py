import sys,shutil
from pathlib import Path
S=Path(__file__).resolve().parent.parent;W=S.parents[1].parent/'blind';P=W/'PoppinParty_Mod/src';deps=P/'all5/deps'
sys.path[:0]=list(map(str,[W/'workspace_analysis/scripts',deps,deps/'io_scene_nifly',W/'AijoKaren_Mod/src']))
for name in [(S.parent/'actor.txt').read_text().strip()]:
 exec((P/'base.py').read_text('utf8').split('def skin():')[0].replace("S=Path(__file__).resolve().parent","S=Path(__file__).resolve().parent.parent").replace("W=S.parents[1];","W=S.parents[1].parent/'blind';").replace("ID='ToyamaKasumi'",f"ID='{name}'").replace("OUT=S/'qa'","OUT=S/ID/'fixed'"))
 GOLD='HinoshitaKaho';ref=W/'Hasunosora_Mod/src/backups/pre_pure_body'/GOLD;live=W/'Hasunosora_Mod/build'/GOLD
 shutil.copyfile(live/'Meshes'/GOLD/'skeleton_female.nif',M/'skeleton_female.nif')
 for f in (ref/'Textures'/GOLD/'body').glob('*dds'):shutil.copyfile(f,T/'body'/f.name)
 for f in (ref/'Meshes'/GOLD/'body').glob('*.nif'):
  project(Doc(f),M/'body'/f.name)
  for a in decode(0,f,f.name)['shapes']:
   for p in a['textures']:
    if p and not (B/p.replace(GOLD,ID)).exists():
     dest=B/p.replace(GOLD,ID);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(live/p,dest)
 print(name,[a['name'] for a in decode(0,M/'body/femalebody_1.nif','body')['shapes']])
