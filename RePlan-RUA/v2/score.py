"""Run locally after extraction. Python 3.11+, no external packages."""
import csv,math,json,sys,hashlib,subprocess
from pathlib import Path
import verify as v
from gate import read
ROOT=Path(__file__).resolve().parent
E=ROOT/'evidence'
O=ROOT/'report'
O.mkdir(exist_ok=True)
diag=(ROOT/'shared.sh').exists()
def table(name,rows):
    with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def exact(x,y):
    n=x+y
    return min(1.,2*sum(math.comb(n,k) for k in range(min(x,y)+1))/(2**n))
def check_files():
    for f in ['runner.sha256','protocol.json']:
        assert (ROOT/f).read_bytes()==(E/f).read_bytes()
    for row in (E/'runner.sha256').read_text().splitlines():
        h,f=row.split()
        assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h,f
    checks=(E/'checksum.log').read_text().splitlines()
    assert len(checks)==len((ROOT/'baseline.sha256').read_text().splitlines()) and all(x.endswith(': OK') for x in checks)
def compare(items,arm='B',ref='A'):
    saved=[r['seed'] for r in items if r[ref]<r[arm]]
    harmed=[r['seed'] for r in items if r[ref]>r[arm]]
    return dict(n=len(items),control=sum(i[ref] for i in items),success=sum(i[arm] for i in items),saved=saved,
        harmed=harmed,delta_pp=round(100*(len(saved)-len(harmed))/len(items),3),p=exact(len(saved),len(harmed)))
def process(partial=False):
    check_files()
    P=read(E/'protocol.json')
    summary={}
    runs=[];pairs=[]
    if diag:
        uv={('0',r['seed']):r['uv'] for r in map(json.loads,(ROOT.parent/'evidence/views.jsonl').read_text().splitlines()) if r['scale']==1.2}
    else:
        uv={(str(t),s):g for t,s,g in map(json.loads,(E/'testlabels.jsonl').read_text().splitlines())}
    for t,seeds in P['groups'].items():
        for s in seeds:
            key=f't{t}s{s}'
            base=E/key
            if partial and not base.exists():continue
            control=None if diag else read(base/'control.json')['from_arm']
            row=dict(task=int(t),seed=s,A=None,B=None)
            if not diag:row.update(C=None,C_source=control)
            for arm in ('ABC' if control=='C' else 'AB'):
                p=base/arm
                r=v.inspect_one(p,arm,s,'libero_goal_t'+t)
                cmd=read(p/'command.json')
                assert cmd[cmd.index('--task')+1]==r['task'] and int(cmd[cmd.index('--seed')+1])==s
                assert all(read(p/'active.json')[k]==m for k,m in r.items())
                e=read(p/'trial.json')
                if arm!='A':v.verify_prefix(base/'A',p)
                if control==arm:assert v.same_as(e,'C')
                event=next(iter(e['events']),None)
                order=event['order'] if event else []
                matched=None
                if event and len(order)>=3:
                    matched=int(all(math.dist(event['raw'][k][:2],q)<=12 for k,q in zip(order,uv[(t,s)])))
                r.update(count=len(order),order=' '.join(str(i+1) for i in order),ordered=matched,
                    wrong_top=int(r['top']>=100 and r['middle']<10) if t=='0' else None)
                runs.append(r)
                row[arm]=r['success']
                for k in ['step','turns','first_z','top','middle','bottom','blocked','repair_step','changed','wrong_top','count','ordered']:
                    row[arm+'_'+k]=r[k]
            if control:row['C']=row[control]
            if not partial:
                assert [row[k] for k in ('AB' if diag else 'ABC')]==read(E/'complete.json')[key]
            row['delta']=row['B']-row['A']
            row['delta_steps']=row['B_step']-row['A_step']
            pairs.append(row)
        subset=[r for r in pairs if r['task']==int(t)]
        if not subset:continue
        stats=compare(subset)
        if not diag:
            stats.update(vs_geometry=compare(subset,'B','C'),geometry_vs_A=compare(subset,'C','A'),
                c_source={k:sum(i['C_source']==k for i in subset) for k in 'ABC'})
        for arm in 'AB':
            group=[r for r in runs if r['arm']==arm and r['task']=='libero_goal_t'+t]
            stats[arm]={k:sum(r[k] or 0 for r in group) for k in ('step','turns','blocked','ordered','wrong_top')}
            stats[arm].update(repairs=sum(r['repair_step']!=None for r in group),
                changed=sum(r['changed']!=None for r in group),count_with_find=sum(bool(r['count']) for r in group),
                top100=sum(r['top']>=100 for r in group),mid100=sum(r['middle']>=100 for r in group))
        summary[t]=stats
    if pairs:
        table('pairs.csv',pairs);table('runs.csv',runs)
    if not diag:
        from stress import evaluate
        rows,by=evaluate(E/'views.jsonl')
        table('perception.csv',rows)
        (O/'perception.json').write_text(json.dumps(by,indent=2))
    (O/'summary.json').write_text(json.dumps(summary,indent=2))
    print('Checked',len(runs),'executions,',len(pairs),'pairs,',len(list((E/'excluded').glob('*.json'))),'excluded attempts')
    for t,vv in summary.items():print(t,vv)
if __name__=='__main__':
    assert __debug__
    process('--partial' in sys.argv)
    if not diag and '--partial' not in sys.argv and (ROOT/'diagnostic54/evidence').is_dir():
        subprocess.run([sys.executable,'-B',str(ROOT/'diagnostic54/score.py')],check=True)
