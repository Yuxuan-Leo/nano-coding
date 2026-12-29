"""Single-machine paired feasibility study. Execute from the package root after sourcing env.sh."""
import argparse,csv,json,os,subprocess,sys,time,statistics,fcntl,hashlib
from pathlib import Path
from utility import read,paired
from replan_hook import digest

def cases():
    # Interleave tasks to avoid a prefix consisting of a single task.
    return [('libero_object_t'+str(i),s) for s in range(5) for i in range(10)]

def save(file,data):
    file.parent.mkdir(exist_ok=True,parents=True)
    tmp=file.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    tmp.replace(file)

def check(path,task,seed,mode,src=None):
    r=read(path/'result.json')
    if r.get('task')!=task or r.get('seed')!=seed or not isinstance(r.get('success'),bool):
        raise ValueError('Task, seed or verdict missing')
    if r.get('errors') or r.get('end') not in ('episode_over','finish','turn_limit','no_tool_call') or r.get('step') is None or not r.get('turns'):
        raise ValueError(str((r.get('end'),r.get('errors')))[:400])
    if r.get('init_state',seed)!=seed:
        raise ValueError('Unexpected initial state')
    d=read(path/'decision.json') if (path/'decision.json').exists() else None
    if d and (d['mode']!=mode or d['pause']!=(mode=='branch') or (d['point']['task'],d['point']['seed'])!=(task,seed)):
        raise ValueError('Incorrect mode or decision')
    if mode=='record' and d and digest(read(path/'prefix.json'))!=d['prefix_id']:
        raise ValueError('Incomplete prefix')
    if src is not None:
        a=read(src/'decision.json')
        if not d or d['point']!=a['point'] or d['prefix_id']!=a['prefix_id']:
            raise ValueError('Unmatched replay')
        if mode=='branch' and r['turns']<=d['point']['turn']:
            raise ValueError('No subsequent model call')
    return r,d

def active(root,mode,t,s):
    pointer=root/mode/(t+'-s'+str(s))/'active.json'
    if not pointer.is_file():return None
    return pointer.parent/read(pointer)['path']

def execute(root,mode,t,s,src=None):
    folder=root/mode/(t+'-s'+str(s))
    folder.mkdir(exist_ok=True,parents=True)
    p=active(root,mode,t,s)
    if p:
        try:
            check(p,t,s,mode,src)
            return p
        except (ValueError,FileNotFoundError,KeyError):
            pass
    dest=folder/('try-'+str(time.time_ns()))
    dest.mkdir()
    env=dict(os.environ,REPLAN_MODE=mode)
    for key in list(env):
        if key.startswith('RUA_HARNESS_') or key=='HEXA_EGL_DEVICE':
            env.pop(key)
    if src: env['REPLAN_SOURCE']=str(src.resolve())
    cmd=[sys.executable,'-m','rua_harness.benches.run'] if mode=='off' else [sys.executable,'run_libero.py']
    cmd+=['--bench','libero','--task',t,'--seed',str(s),'--profile','libero',
          '--out',str(dest),'--python',env['SIM_PY'],'--env-file',env['SIM_ENV']]
    if env['RENDER']=='egl': cmd+=['--egl',env['SAM_GPU']]
    for val in ['api=openai','api_key_file=','api_base='+env['API_BASE'],'model='+env['MODEL'],
                'sam3_url='+env['SAM3_URL'],'responses=false','stream=false','reasoning_effort=',
                'depth=true','max_turns=60','budget_s=1800','images_max=20','images_low=14']:
        cmd+=['--set',val]
    print(mode,t,s,'->',dest,flush=True)
    save(dest/'command.json',cmd)
    with (dest/'run.log').open('w') as log:
        proc=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
    records=list(dest.glob('*/result.json'))
    try:
        if proc.returncode or len(records)!=1: raise ValueError('process failure, inspect run.log')
        p=records[0].parent
        r,d=check(p,t,s,mode,src)
    except (ValueError,FileNotFoundError,KeyError) as exc:
        save(dest/'invalid.json',{'reason':str(exc)})
        print('INVALID',dest,exc,flush=True)
        return None
    save(folder/'active.json',{'path':str(p.relative_to(folder))})
    print('OK',r['success'],r['step'],r['turns'],bool(d),flush=True)
    return p

def summarize(root):
    rows=[]; pairs=[]; missing=[]; tasks={}; review=[]
    for t,s in cases():
        row=dict(task=t,seed=s)
        a=active(root,'record',t,s)
        if not a:
            missing.append([t,s]);rows.append(row);continue
        r,d=check(a,t,s,'record')
        row.update(success=int(r['success']),init_state=r.get('init_state'),instruction=r.get('instruction'),turns=r['turns'],step=r['step'],seconds=r.get('seconds'),
                   end=r['end'],eligible=int(bool(d)),path_A=str(a))
        tasks.setdefault(t,[]).append(int(r['success']))
        if d:
            x=d['point']['x']
            row.update(holding='unknown' if x[1] else str(bool(x[0])),gap_mm=x[2],
                       vertical_lift=x[6],cell=d['point']['cell'],point_step=d['point']['step'])
            for mode in ('repeat','branch'):
                p=active(root,mode,t,s)
                if not p: continue
                br,_=check(p,t,s,mode,a)
                row[mode]=int(br['success'])
                row['path_'+mode]=str(p)
                if mode=='branch':
                    change=paired(a,p)['delta']
                    row.update(dY=change[0],dN=change[1],dS=change[2])
                    pairs.append([str(a.resolve()),str(p.resolve())])
            if not r['success'] or row.get('dY')==-1:
                review.append(dict(task=t,seed=s,cell=row['cell'],path=str(a),branch=row.get('path_branch',''),
                                   cause_to_review='',evidence=''))
        rows.append(row)
    def table(name,values):
        fields=list(dict.fromkeys(k for v in values for k in v)) or ['task','seed']
        with (root/name).open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(values)
    table('episodes.csv',rows)
    table('review_template.csv',review)
    save(root/'pairs.json',pairs)
    valid=[v for v in rows if 'success' in v]
    e=[v for v in valid if v['eligible']]
    paired_rows=[v for v in e if 'dY' in v]
    aa=[v for v in e if 'repeat' in v]
    n=len(valid); lost=sum(v['dY']==-1 for v in paired_rows)
    saved=sum(v['dY']==1 for v in paired_rows)
    eligible_fail=sum(1-v['success'] for v in e)
    success=sum(v['success'] for v in valid)
    count=len(paired_rows)
    complete=n==50 and count==len(e)
    invalid=list(root.glob('*/*/try-*/invalid.json'))
    mean=lambda vs,k:round(statistics.mean(v[k] for v in vs),4) if vs else None
    report=dict(planned=50,valid_A=n,missing_A=missing,A_successes=success,
        A_success_rate=mean(valid,'success'),mean_turns=mean(valid,'turns'),mean_steps=mean(valid,'step'),
        eligible=len(e),coverage=mean(valid,'eligible'),eligible_failures=eligible_fail,
        ceiling_pp=round(100*eligible_fail/n,3) if n else None,
        AA_n=len(aa),AA_flips=sum(v['success']!=v['repeat'] for v in aa),
        AB_n=count,missing_B=len(e)-count,rescues=saved,harms=lost,
        both_success=sum(v['success']==v['branch']==1 for v in paired_rows),
        both_fail=sum(v['success']==v['branch']==0 for v in paired_rows),
        mean_paired_delta_turns=mean(paired_rows,'dN'),mean_paired_delta_steps=mean(paired_rows,'dS'),
        full_forced_rate=(success+saved-lost)/50 if complete else None,
        full_gain_pp=2*(saved-lost) if complete else None,
        invalid_attempts=len(invalid),by_task={t:[sum(a),len(a)] for t,a in tasks.items()})
    save(root/'summary.json',report)
    return report

def run(action,root):
    root.mkdir(parents=True,exist_ok=True)
    with (root/'study.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            if action!='report': raise
            last=root/'summary.json'
            print(last.read_text() if last.exists() else 'Waiting for first complete episode')
            return
        if action=='report':
            print(json.dumps(summarize(root),ensure_ascii=False,indent=2)); return
        plan=dict(tasks=cases(),model=os.environ['MODEL'],renderer=os.environ['RENDER'],
                  commit=os.environ['FR_VERSION'],max_turns=60,wall_time=1800,
                  hashes={p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
                  for p in ['replan_hook.py','utility.py','phase1.py','run_libero.py','env.sh','services.sh']})
        file=root/'plan.json'
        if file.exists() and read(file)!=json.loads(json.dumps(plan)):raise ValueError('Study changed. Select a fresh RUN_ID')
        save(file,plan)
        if action in ('smoke','all'):
            p=execute(root,'off',*cases()[0])
            if not p:raise SystemExit('Native smoke failed')
            rs=read(p/'result.json')
            if not rs.get('robot_calls'):raise SystemExit('No robot calls in smoke test. Inspect the gateway')
        if action in ('base','all'):
            for t,s in cases():
                if not execute(root,'record',t,s):
                    summarize(root);raise SystemExit('Incomplete baseline, retry after diagnosis')
                summarize(root)
        if action in ('aa','ab','all'):
            if summarize(root)['valid_A']!=50:raise SystemExit('Complete the 50 baseline runs first')
            points=[(t,s,active(root,'record',t,s)) for t,s in cases()]
            points=[v for v in points if (v[-1]/'decision.json').is_file()]
            if action in ('aa','all'):
                for t,s,a in points[:5]:
                    execute(root,'repeat',t,s,a);summarize(root)
            if action in ('ab','all'):
                for t,s,a in points:
                    execute(root,'branch',t,s,a);summarize(root)
        report=summarize(root)
        print(json.dumps(report,indent=2))
        if action in ('aa','ab','all') and (report['AA_n']<min(5,report['eligible']) or
             (action!='aa' and report['missing_B'])):raise SystemExit('Inspect incomplete pairs')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['smoke','base','aa','ab','report','all'])
    p.add_argument('--root',type=Path,default=Path('runs')/os.environ.get('RUN_ID','object50'))
    a=p.parse_args()
    run(a.action,a.root)
