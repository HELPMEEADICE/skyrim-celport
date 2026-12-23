from box import *
from crops import compare
from release import package
import json,urllib.request,base64,re,hashlib,time
actor=(D/'actor.txt').read_text().strip()
cn=sys.argv[1]
from getpass import getpass
from urllib.parse import urlsplit
endpoint=os.environ['CELPORT_API_BASE'].rstrip('/')
if urlsplit(endpoint).scheme!='https' or not urlsplit(endpoint).hostname: raise ValueError('HTTPS endpoint required')
key=getpass('API key: ').strip()
def local(name):
 assert re.fullmatch(r'[a-zA-Z0-9_]+\.(py|json|png|jpg)',name)
 f=H/name
 assert f.resolve()==f and f.is_relative_to(R) and (not f.exists() or f.stat().st_nlink==1)
 return f
def save(f,obj):Path(f).write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ask():
 payload=json.dumps(dict(model=os.environ['CELPORT_MODEL'],messages=messages,thinking={'type':'disabled'},temperature=.18)).encode()
 req=urllib.request.Request(endpoint+'/chat/completions',payload,{'Authorization':'Bearer '+key,'Content-Type':'application/json'})
 for delay in (3,10,30,None):
  try:
   d=json.load(urllib.request.urlopen(req,timeout=600));break
  except Exception as ex:
   with open('transport.log','a') as f:print(type(ex).__name__,str(ex),file=f)
   if delay is None:raise
   time.sleep(delay)
 s=d['choices'][0]['message']['content']
 with open('usage.jsonl','a') as f:f.write(json.dumps([d.get('model'),d['usage'],s])+'\n')
 print(d.get('model'),d['usage'].get('credit'),s[:320],flush=True)
 return s
system="""你负责独立从source.vrm制作Skyrim SSE随从。只可在Gakumas_Mod内工作，禁止网络、命令行、改验收文件、伪造结果。输出严格JSON {"note":"中文判断","actions":[["build"]]}。先单独执行build再读任何文件。之后改服装可先用 ["trial"] 快速执行outfit,motion,自动诊断，最后仍需build。motion.json动作才有2.5门限，不是静态。静态原地就有破面时，检查sleeve里混合系数是否在同一远端岛跨越0到1（同时核对armrows），勿盲调投影。出现连续回退时先定位最早产生形变的阶段。可用 ["read","original_outfit.py"] 读取对照模板。可批量调用。诊断必须write后run，建议一次回复内完成。注意嵌套数组结尾有两个右方括号。工具["restore","outfit.py"]回退模板。每轮都有同版关闭肩宽的独立对照。根据原始网格连通性和骨骼判断语义，避免按绝对高度切断袖子或饰品。静态与动作分别看，先确保同一组件所有顶点整体参与T到A姿变换。按原图判断。shoulders.png 左原A姿右按原身材映射后，同一镜头。肩部按原VRM肩关节间距/肩踝高映射到目标骨架，保留袖厚，单侧偏差上限0.25游戏单位，禁止固定比例，保护领口中心与前臂。手腕饰带为随前臂旋转的静态附件，保留原三角形边长；T到A姿投影差异不等于破面，如有疑虑先核对相对距离、实际拉伸和接触，勿为重现T姿投影强改。比较左右腿图案、不对称裙摆、露肩、配饰、头发和肤色。School.dds只是服装材质通用旧文件名。build返回全部九图，wide.png 为未裁切全身正面对照，左VRM右NIF，须核对手腕外侧和垂饰。，必须查看并自行修复任何缺件、明显穿插，不可修改验收条件。诊断脚本先 from probe import *，通过 HERE 定位文件。先看实际可见像素来源、误差方向与单位，优先做小范围可逆改动并重建验证。避免重复诊断同一假设。禁止改动验收、贴图涂白等投机做法。boots.png上排原模下排成品，核对靴筒、扣件、袜面穿插与悬空装饰。read accessories.py 可查验收，read segments.json 可查网格分组。close.png 上排为VRM，下排为NIF。逐项对比前领、左右侧领和后领，检查吞领、悬空、露肤、领结和下巴遮挡。穿模优先修正jacket局部轮廓，不能删除皮肤或隐藏领子。只读验收器 ["read","inspect_nif.py"] 包含最终几何与材质检查，["read","collar.py"] 包含领口验收。自编脚本需先 write 再 run，文件名只能用 basename，如 ["write","diag.py","print(123)"] 再 ["run","diag"]。工具 ["build"] 从头一键执行提取、fixed、automap、head、outfit、apply_skin、所有验收并自动回传图片，任何生产脚本修改后必须build。["read","文件.py"] ["patch","文件.py","原文","新文"] ["write","文件.py","完整内容"] ["run","自编脚本名不带后缀"] ["run","bpy:自编脚本名"] ["image","文件.png"]。脚本在src/Actor，可from probe import *取得HERE、D、data。脚本不适配则自己诊断和反复修复。不要凭空假设错误。动作测试只渲染上肢，隐藏了头和裙。audit和angles每对左VRM右NIF，T转A姿，原模侧面的手投影不是成品。close的两排都隐藏头发以检查领口。先看几何验收和图片再判断，自动通过后若仍有明显缺件、穿插或脸部异常，继续修改构建并回看新图。最终逐张说明图中观察结果，不能只复述数值。仔细核对手腕、鞋面鞋跟及靴筒完整性、腿袜、肤色、颈、脸、头发和衣服完整性。有实际问题就改脚本并build复查。所有验收通过且你已审阅当前所有图片后输出 {"note":"逐项视觉结论及局限","actions":[["package"],["finish","中文结论"]]}。不得声称进游戏。"""
locked=set('seam audit_v2 motion angles vrm probe pipeline gate skincheck testneck close boots wide'.split())
def signature():
 return {str(f):sha(f) for f in (D/'build').rglob('*') if f.is_file()}
def validate():
 for n in locked:assert sha(local(n+'.py'))==sha(R/'template'/(n+'.py')),n+' validator altered'
 assert sha(D/'source.vrm')==original
 c=subprocess.run([sys.executable,'-B',str(R/'inspect_nif.py')],capture_output=True,encoding='utf8')
 result=c.stdout+c.stderr
 event(['validation',c.returncode,result])
 return c.returncode,result
original=sha(D/'source.vrm');validated=None
messages=[dict(role='system',content=system),dict(role='user',content=actor+' '+cn+' 脚本 '+str(sorted(p.stem for p in H.glob('*.py'))))]
steps='vrm fixed automap head outfit apply_skin gate testneck seam motion audit_v2 angles close boots wide'.split()
images='audit.png detail.png close.png motion.png check.png angles.png boots.png shoulders.png wide.png'.split()
packed=False;last=[];seen={};scripts={}
def scriptstate():return {f.name:sha(f) for f in H.glob('*.py')}
def event(a):
 with open('events.jsonl','a',encoding='utf8') as f:f.write(json.dumps(a,ensure_ascii=False)+'\n')
def static_report():
 file=Path(__file__).resolve().parent/'static.py'
 proc=subprocess.run([sys.executable,'-B',str(file)],capture_output=True,encoding='utf8')
 report='静态几何诊断（UV对应三角形，重复UV需复核；VRM与NIF单位一致，先修静态破面再看动作权重）：'+proc.stdout+proc.stderr
 event(['static',proc.returncode,report])
 return report
def parse(s):
 s=s.strip()
 if s.startswith('['):
  a=json.loads(s,strict=False)
  if a and isinstance(a[0],str):a=[a]
  if not a or not all(isinstance(op,list) and op and isinstance(op[0],str) for op in a):raise ValueError('Invalid action array; no action executed')
  return {'actions':a}
 if '{' not in s or '}' not in s:raise ValueError('Invalid JSON response; nothing ran. Return {"actions":[["build"]]}')
 raw=s[s.index('{'):s.rindex('}')+1]
 try:return json.loads(raw,strict=False)
 except json.JSONDecodeError as err:
  # Recover only unambiguous action delimiters. Never replace inside code.
  # Parse action arrays independently; tolerate misplaced outer punctuation only.
  start=re.search(r'"actions"\s*:\s*\[',raw)
  if not start:raise
  tail=raw[start.end():];ops=[]
  while tail:
   tail=tail.lstrip(' \r\n\t,]}')
   if not tail:break
   # Some models use curly braces around the second action.
   if tail.startswith('{'):
    m=re.match(r'\{("[a-z_]+"(?:\s*,\s*"(?:[^"\\]|\\.)*")*)\}',tail)
    if not m:raise
    op=json.loads('['+m.group(1)+']');end=m.end()
   else:
    try:op,end=json.JSONDecoder(strict=False).raw_decode(tail)
    except json.JSONDecodeError as bad:
     if tail[bad.pos:bad.pos+2]!=')]':raise
     tail=tail[:bad.pos]+tail[bad.pos+1:]
     op,end=json.JSONDecoder(strict=False).raw_decode(tail)
   assert isinstance(op,list) and op and isinstance(op[0],str)
   ops.append(op);tail=tail[end:]
  if not ops:raise
  result={'actions':ops}
  assert all(isinstance(x,list) and x and isinstance(x[0],str) for x in result['actions'])
  event(['delimiter_repair',err.pos])
  return result
import recovery as recovery_module
from recovery import Recovery
manager=Recovery(R,actor,event)
messages[0]['content']+='首轮由控制器直接执行。若综合验收FAIL，按明确失败的分项修复，不得反复打包。检查静态伸缩只需对照 shoulder_fit.py 和 shoulder_check.py，动态权重仅看motion。附加颈饰需由attachments.py定位并保持扣件刚性。图片存在确定问题时须修改和重建；验收全部通过且九图无可见问题，直接package和finish即可，避免无依据修改。'
messages[0]['content']+='\n自动故障定位启用。新构建明显变差或构建失败会自动回滚，注意日志。可用 ["rollback"] 取回最佳版。相同失败禁止原样重复。诊断尽量用单次write加run。不要将透视或手臂姿势差异误认为拉伸。必须根据实际图片指出具体部位。只改诊断脚本也须重新build后package。'
last_gate='待执行完整构建'
from supervisor import Supervisor
supervisor=Supervisor()
seed=messages.copy()
def feedback(status,checks,diagnosis):
 return '综合验收 '+('FAIL 禁止打包。修改失败项再build。' if status else 'PASS 等待逐图复核')+' '+str({k:'FAIL' if v else 'PASS' for k,v in checks.items()})+'\n'+diagnosis
first=True
while True:
 if supervisor.pending:
  cause=supervisor.restart()
  if not validated and manager.best:manager.rollback('automatic '+cause)
  event(['auto_recover',cause,supervisor.memory])
  messages=seed.copy()
  messages.append(dict(role='user',content='自动恢复。保留最佳脚本并重新构建，勿重复失败尝试。记录：'+str(supervisor.memory)+'。格式示例 {"actions":[["read","outfit.py"]]}。以上一轮综合验收为准，静态形变看 shoulder_check.py，motion 仅涉及动画。'))
  last.clear();first=True;validated=None;packed=False;seen.clear()
 if first:
  s=json.dumps(dict(actions=[['build']]))
  first=False;event(['bootstrap'])
 else:s=ask()
 messages.append(dict(role='assistant',content=s));reply=[];actions=[];op=None
 try:
  actions=parse(s).get('actions')
  if not actions:raise ValueError('Use JSON with non-empty actions, for example '+json.dumps(dict(note='inspect',actions=[['read','outfit.py']])) )
  assert actions
  last=(last+[actions])[-4:]
  if len(last)==4 and all(x==actions for x in last):
   validated=None;seen.clear();packed=False;last.clear()
   supervisor.pending='repeated actions';continue
  for op,*args in actions:
   event([op,*args[:1]])
   if op=='rollback':
    validated=None;seen.clear();packed=False
    reply.append(dict(type='text',text=manager.rollback('agent')));break
   if op=='build':
    validated=None;packed=False;seen.clear()
    for n in steps:
     if n in locked:assert sha(local(n+'.py'))==sha(R/'template'/(n+'.py'))
     if n=='outfit':
      mod=local('shoulder_fit.py')
      actual=mod.read_bytes()
      try:
       mod.write_text('def fit(v,*args):return v\n')
       for step in ['outfit','apply_skin']:
        rc,out=run(step+'.py')
        if rc:break
       if rc:
        event(['control_error',rc,out]);reply.append(dict(type='text',text=out));break
       for wt in (0,1):
        path=D/'build'/actor/'Meshes'/actor/'clothes'/f'RevueOutfit_{wt}.nif'
        assert path.resolve()==path
        (R/f'before_{wt}.nif').write_bytes(path.read_bytes())
        initial=R/f'initial_{wt}.nif'
        if not initial.exists():
         initial.write_bytes(path.read_bytes());event(['baseline_first_success',wt,sha(path)])
       event(['control',sha(local('outfit.py'))])
      finally:mod.write_bytes(actual)
     rc,out=run(n+'.py');event([n,rc,out])
     reply.append(dict(type='text',text=f'{n} exit={rc} '+out))
     if rc:break
    if rc:
     last_gate='构建失败 '+n+' '+manager.assess(n,out,False)
     supervisor.note('build',last_gate);reply.append(dict(type='text',text=last_gate));break
    status,detail=validate()
    proc=subprocess.run([sys.executable,'-B','shoulder_check.py','render'],capture_output=True,encoding='utf8')
    checks={'mesh_material_motion':status,'shoulder':proc.returncode}
    event(['gates',checks,proc.stdout+proc.stderr])
    status=status or proc.returncode
    detail+=proc.stdout+proc.stderr+static_report()
    if proc.returncode:
     paired=subprocess.run([sys.executable,'-B',str(Path(recovery_module.__file__).with_name('paired_edges.py'))],capture_output=True,encoding='utf8')
     event(['paired_edges',paired.returncode,paired.stdout+paired.stderr])
     reply.append(dict(type='text',text='肩部检查在静止A姿比较开启与关闭 shoulder_fit 后的 NIF 三角边长，非 motion.json。可read shoulder_check.py。\n'+paired.stdout+paired.stderr))
    reply.append(dict(type='text',text='inspect_nif.py (read-only; use read to inspect)\n'+detail))
    compare(local('audit.png'),local('detail.png'))
    for name in images:
     f=local(name);seen[name]=sha(f);event(['view',name,seen[name]])
     reply.extend([dict(type='text',text=name),dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode()))])
    diagnosis=manager.assess('validation',detail,status==0)
    last_gate=feedback(status,checks,diagnosis)
    supervisor.result(status,tuple(manager.latest))
    event(['combined',last_gate])
    if status:
     supervisor.memory=(supervisor.memory+[last_gate])[-6:]
     if proc.returncode:
      reply.append(dict(type='text',text='静态肩部定位与当前形变源代码。只读验收、可改形变。\n'+(R/'shoulder_check.py').read_text('utf8').split('def draw')[0]+local('shoulder_fit.py').read_text('utf8')))
    reply.append(dict(type='text',text=last_gate))
    if status==0:validated=signature();scripts=scriptstate()
    break
   if op=='trial':
    validated=None;packed=False;seen.clear()
    for n in ('outfit','motion'):
     if n in locked:assert sha(local(n+'.py'))==sha(R/'template'/(n+'.py'))
     rc,out=run(n+'.py');event(['trial_'+n,rc,out])
     reply.append(dict(type='text',text=f'{n} exit={rc} '+out))
     if rc:break
    if not rc:reply.append(dict(type='text',text=static_report()))
    else:reply.append(dict(type='text',text=manager.assess(n,out,False)))
    break
   if op=='restore':
    file=local(args[0]);assert file.suffix=='.py' and file.stem not in locked
    file.write_bytes((R/'template'/file.name).read_bytes())
    packed=False;reply.append(dict(type='text',text='restored'));continue
   if op=='run':
    n,=args;file=local(n.removeprefix('bpy:')+'.py');assert file.exists() and n not in steps
    rc,out=run(n+'.py');event([n,rc,out])
    reply.append(dict(type='text',text=f'{n} exit={rc} '+out))
    if rc:supervisor.note('tool',out);break
    continue
   if op=='image':
    f=local(args[0]);assert f.suffix in ('.png','.jpg')
    reply.append(dict(type='text',text=f.name));reply.append(dict(type='image_url',image_url=dict(url='data:image/'+('png' if f.suffix=='.png' else 'jpeg')+';base64,'+base64.b64encode(f.read_bytes()).decode())))
    event(['view',f.name,sha(f)]);seen[f.name]=sha(f);continue
   if op=='read' and args[0]=='shoulder_check.py':out=(R/'shoulder_check.py').read_text('utf8')
   elif op=='read' and args[0]=='original_outfit.py':out=(R/'template/outfit.py').read_text('utf8')
   elif op=='read':out=((R/args[0]) if args[0] in ['collar.py','inspect_nif.py','accessories.py','footwear_review.py','jewelry_check.py'] else local(args[0])).read_text('utf8')
   elif op in ('write','patch'):
    f=local(args[0]);assert f.suffix=='.py'
    assert f.stem not in locked,'验收或基础脚本受保护'
    if op=='patch':
     old=f.read_text('utf8');assert args[1] in old,'missing match'
     body=old.replace(args[1],args[2])
    else:body=args[1]
    compile(body,str(f),'exec');f.write_text(body,'utf8');out='saved '+f.name
    packed=False
   elif op=='package':
    assert validated is not None,last_gate+' 如版本已变动请重新构建。'
    assert scripts==scriptstate() and validated==signature(),'build and review latest first'
    assert all(sha(local(n))==seen[n] for n in images),'审阅最新图片'
    out=package(actor,cn);packed=True;event(['package_result',out])
   elif op in ('finish','fail'):
    assert (packed and validated==signature()) or op=='fail','package first'
    save('verdict.json',dict(status=op,report=args[0],checks=steps,views=sorted(seen)));sys.exit()
   else:raise ValueError(op)
   reply.append(dict(type='text',text=out))
 except json.JSONDecodeError as ex:supervisor.note('parse',str(ex));event(['parse_error',ex.pos]);reply.append(dict(type="text",text="No actions executed. Fix JSON syntax: "+str(ex)))
 except Exception as ex:
  supervisor.note(('package' if op=='package' else 'tool') if actions else 'parse',repr(ex)+' '+last_gate)
  event(['error',repr(ex)]);reply.append(dict(type='text',text=repr(ex)))
  if actions and actions[0][0]=='build':
   validated=None;packed=False;seen.clear()
   supervisor.note('build',str(ex));reply.append(dict(type='text',text=manager.assess('exception',str(ex),False)))
 messages.append(dict(role='user',content=reply))
