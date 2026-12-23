from pathlib import Path
import json,hashlib
rows=[]
for i,line in enumerate(Path('usage.jsonl').read_text().splitlines(),1):
 model,u,s=json.loads(line)
 rows.append(dict(request=i,model=model,**{k:u.get(k,0) for k in ['credit','prompt_tokens','completion_tokens','total_tokens','completion_thinking_tokens']}))
 p=Path(str(i))
 if p.exists():rows[-1]['frame']=hashlib.sha256((p/'result.jpg').read_bytes()).hexdigest()
sums={k:round(sum(x[k] for x in rows),5) for k in list(rows[0])[2:]}
print(sums,len(rows))
Path('cost.json').write_text(json.dumps(dict(totals=sums,requests=rows),indent=2))
