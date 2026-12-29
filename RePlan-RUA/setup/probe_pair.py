"""Optional plumbing check outside formal results. Reuses a completed record A."""
import json,os
from pathlib import Path
from phase1 import cases,active,check,execute,save
from utility import paired

root=Path("runs")/os.environ.get("RUN_ID","object50")
for t,s in cases():
    a=active(root,'record',t,s)
    if a and (a/'decision.json').exists(): break
else: raise SystemExit('No eligible completed A yet')
r,d=check(a,t,s,'record')
dest=Path('diagnostics')/root.name/d['prefix_id']
print("Probe only",a,dest,flush=True)
out=dict(task=t,seed=s,A=r['success'],point=d['point'],prefix_id=d['prefix_id'])
for mode in ('repeat','branch'):
    p=execute(dest,mode,t,s,a)
    if not p: raise SystemExit(f'Invalid {mode}. Inspect {dest}')
    br,_=check(p,t,s,mode,a)
    out[mode]=dict(success=br['success'],step=br['step'],turns=br['turns'])
    if mode=='branch':
        out['delta']=paired(a,p)['delta']
save(dest/'comparison.json',out)
print(json.dumps(out,indent=2))
