"""Offline paired analysis. No network, GPU or model dependencies."""
from verify import *
import csv,math,statistics as st,sys
from collections import Counter
D=Path('archive/evidence')
O=Path('report')
def table(name,rows):
    assert rows
    with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        out.writeheader();out.writerows(rows)
def fmt_target(m):return ', '.join(xyz(m['target']))
def evaluate(seed):
    k=f's{seed:02}'
    a,b=[D/k/arm for arm in 'AB']
    x,y=pair(a,b,seed)
    for p,r in [(a,x),(b,y)]:
        receipt=read(p/'active.json')
        assert all(receipt[key]==v for key,v in r.items())
        cmd=read(p/'command.json')
        assert cmd[cmd.index('--task')+1]=='libero_goal_t0' and int(cmd[cmd.index('--seed')+1])==seed
    av,bv=read(a/'trial.json'),read(b/'trial.json')
    assert [i['request_id'] for i in read(D/k/'prefix_hashes.json')]==[i['digest'] for i in av['requests']]
    trigger=av['decision'];fire=int(trigger is not None)
    outcome={ (0,1):'救回',(1,0):'误伤',(1,1):'均成功',(0,0):'均失败'}[x['success'],y['success']]
    info=dict(seed=seed,outcome=outcome,triggered=fire,A_success=x['success'],B_success=y['success'],split_step=x['split'],
      split_turn=x['split_turn'],A_steps=x['step'],B_steps=y['step'],delta_steps=y['step']-x['step'],
      A_blocked=x['blocked'],B_blocked=y['blocked'],delta_blocked=y['blocked']-x['blocked'],
      A_open_mm=x['opening_mm'],B_open_mm=y['opening_mm'],A_turns=x['turns'],B_turns=y['turns'],A_end=x['end'],B_end=y['end'])
    if trigger:
        i=av['first'];p,q=av['moves'][i-1:i+1];t=x['split_turn']
        fix=next(u for u in cells(b) if u['turn']==t+1)
        m=[z for z in bv['moves'] if z['turn']==t+1]
        info.update(target_xyz=fmt_target(q),prev_err_mm=p['err_mm'],err_mm=q['err_mm'],via_err_mm=m[0]['err_mm'] if m else None,
         approach_err_mm=m[1]['err_mm'] if len(m)>1 else None,close=int(any(z['name']=='gripper' for z in fix['calls'])),
         fix_steps=fix['step_after']-fix['step_before'],steps_left=300-x['split'],fix_end=fix['step_after'],
         A_after_blocked=sum(v['blocked'] for v in av['moves'] if v['turn']>t),B_after_blocked=sum(v['blocked'] for v in bv['moves'] if v['turn']>t))
        if len(m)==2 and not fix['error']:assert info['close']==int(m[1]['err_mm']<=15)
    return info,x,y
def summarize(rows):
    def ids(label):return [r['seed'] for r in rows if r['outcome']==label]
    w=ids('救回');h=ids('误伤');n=len(w)+len(h)
    stats=dict(pairs=len(rows),rescued=w,harmed=h,both_ok=ids('均成功'),both_fail=ids('均失败'),
     triggered=[r['seed'] for r in rows if r['triggered']],failed_triggered=[r['seed'] for r in rows if r['triggered'] and not r['A_success']],
     net=len(w)-len(h),p_exact_mcnemar=min(1.,2*sum(math.comb(n,i) for i in range(min(len(w),len(h))+1))/2**n))
    for a in 'AB':
        for k in ['success','steps','blocked','turns']:
            stats[a+'_'+k]=sum(x[a+'_'+k] for x in rows)
    assert stats['A_success']+stats['net']==stats['B_success']
    return stats
def calculate(partial=False):
    global O,D
    if partial:D=Path('progress/evidence');O=Path('interim')
    assert read(D/'protocol.json')==read('protocol.json')
    assert (D/'runner.sha256').read_bytes()==Path('runner.sha256').read_bytes()
    for line in (D/'runner.sha256').read_text().splitlines():
        expected,path=line.split('  ')
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==expected,path
    checks=(D/'checksum.log').read_text().splitlines()
    assert len(checks)==len(Path('baseline.sha256').read_text().splitlines()) and all(x.endswith(': OK') for x in checks)
    O.mkdir(exist_ok=True)
    idx=read(D/'index.json');rows=[];arms=[]
    for k,v in idx.items():
        info,a,b=evaluate(int(k[1:]))
        assert v==dict(A=a,B=b)
        rows.append(info);arms.extend([a,b])
    if not partial:
        assert [r['seed'] for r in rows]==list(range(5,25)) and len(arms)==40
    s=summarize(rows)
    if not partial:
        stamp=read(D/'complete.json')
        assert stamp['n']==40 and stamp['paired']==20 and stamp['fired']==s['triggered'] and stamp['saved']==s['rescued'] and stamp['harmed']==s['harmed']
        for a in 'AB':assert stamp[a]==[s[a+'_success'],20]
    table('Goal0-Pairs20.csv',rows);table('Goal0-Runs40.csv',arms)
    (O/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2))
    return rows,arms,s
if __name__=='__main__':
    rows,arms,s=calculate('--partial' in sys.argv)
    print(s)
    for row in rows:
        if row['triggered']:print(row['seed'],row['outcome'],row['split_step'],row['A_steps'],row['B_steps'],row['err_mm'],row['approach_err_mm'],row['close'],row['B_open_mm'])
