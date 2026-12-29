from phase1 import save,check
from verify import *
import os,sys,time,queue,subprocess,threading,json,hashlib,traceback,fcntl
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=HERE/'runs'
P=read(HERE/'protocol.json')
def folder(seed,a):return OUT/f's{seed:02}'/a
def active(seed,a):
    d=folder(seed,a)
    return d/read(d/'active.json')['path']
def launch(seed,a,gpu):
    root=folder(seed,a)
    dest=root/str(time.time_ns())
    dest.mkdir(parents=True)
    src=active(seed,'A') if a=='B' else None
    env={k:v for k,v in os.environ.items() if not k.startswith('RUA_HARNESS_') and k!='HEXA_EGL_DEVICE'}
    env.update(REPLAN_MODE='off',API_BASE=f'http://127.0.0.1:{29711+gpu}/v1',OBSERVE_LOG=str(dest/'observer.jsonl'),SOURCE=str(src),ARM=a)
    cmd=[sys.executable,str(HERE/'live.py'),'--bench','libero','--task',P['task'],'--seed',str(seed),'--profile','libero',
         '--out',str(dest),'--python',str(HERE/'sim.sh'),'--env-file',env['SIM_ENV']]
    for opt in ['api=openai','api_key_file=','api_base='+env['API_BASE'],'model='+env['MODEL'],'sam3_url='+env['SAM3_URL'],
        'responses=false','stream=false','reasoning_effort=','depth=true','max_turns=60','budget_s=1800','images_max=20','images_low=14']:
        cmd+=['--set',opt]
    save(dest/'command.json',cmd)
    try:
        with open(dest/'run.log','w') as f:subprocess.run(cmd,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        p,=[q.parent for q in dest.glob('*/result.json')]
        check(p,P['task'],seed,'off')
        v=inspect_one(p,a,seed) if a=='A' else pair(src,p,seed)[1]
        save(root/'active.json',dict(path=str(p.relative_to(root)),gpu=gpu,**v))
        print(time.strftime('%T'),seed,a,v['success'],v['step'],v['turns'],v['split'],flush=True)
    except Exception:
        save(dest/'invalid.json',dict(reason=traceback.format_exc()[-1300:]))
        print('INVALID',seed,a,traceback.format_exc()[-650:],flush=True)
        raise
def summary():
    rows=[read(f) for f in sorted(OUT.glob('*/*/active.json'))]
    m={(r['seed'],r['arm']):r['success'] for r in rows}
    paired=[r['seed'] for r in rows if r['arm']=='B']
    v=dict(n=len(rows),invalid=len(list(OUT.glob('*/*/*/invalid.json'))),paired=len(paired),
     fired=[r['seed'] for r in rows if r['arm']=='B' and r['eligible']],
     saved=[s for s in paired if m[s,'A']<m[s,'B']],harmed=[s for s in paired if m[s,'A']>m[s,'B']])
    for a in 'AB':v[a]=[sum(m[s,a] for s in paired),len(paired)]
    save(OUT/'summary.json',v)
    print(v,flush=True)
    return v
lock=threading.Lock()
def worker(gpu):
    while len(list(OUT.glob('*/*/*/invalid.json')))<4:
        try:seed=q.get_nowait()
        except queue.Empty:return
        for a in 'AB':
            if (folder(seed,a)/'active.json').exists():continue
            try:
                print('start',seed,a,gpu,flush=True)
                launch(seed,a,gpu)
                with lock:summary()
            except Exception:break
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    lockfile=open(OUT/'lock','a');fcntl.flock(lockfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert P['seeds']==list(range(5,25)) and os.environ['RENDER']=='osmesa'
    workers=list(map(int,os.environ['REPLICA_IDS'].split()))*2
    for rnd in range(2):
        q=queue.Queue()
        for s in P['seeds']:
            if not (folder(s,'B')/'active.json').exists():q.put(s)
        if q.empty():break
        with ThreadPoolExecutor(max_workers=len(workers)) as pool:
            fs=[pool.submit(worker,g) for g in workers]
            for f in fs:f.result()
    v=summary()
    assert v['n']==40 and v['paired']==20
    for s in P['seeds']:pair(active(s,'A'),active(s,'B'),s)
    subprocess.run(['sha256sum','-c','runner.sha256'],check=True)
    save(OUT/'complete.json',v)
