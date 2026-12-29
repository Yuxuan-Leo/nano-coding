from phase1 import save,check
from verify import *
import os,sys,time,queue,subprocess,threading,json,hashlib,traceback,fcntl
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=HERE/'runs'
P=read(HERE/'protocol.json')
def folder(key,a):return OUT/key/a
def active(key,a):
    d=folder(key,a)
    return d/read(d/'active.json')['path']
def launch(key,a,gpu):
    task,seed=jobs[key]
    root=folder(key,a)
    dest=root/str(time.time_ns())
    dest.mkdir(parents=True)
    src=active(key,'A') if a!='A' else None
    env={k:v for k,v in os.environ.items() if not k.startswith('RUA_HARNESS_') and k!='HEXA_EGL_DEVICE'}
    env.update(REPLAN_MODE='off',API_BASE=f'http://127.0.0.1:{29711+gpu}/v1',OBSERVE_LOG=str(dest/'observer.jsonl'),SOURCE=str(src),ARM=a)
    cmd=[sys.executable,str(HERE/'live.py'),'--bench','libero','--task',task,'--seed',str(seed),'--profile','libero',
         '--out',str(dest),'--python',str(HERE/'sim.sh'),'--env-file',env['SIM_ENV']]
    for opt in ['api=openai','api_key_file=','api_base='+env['API_BASE'],'model='+env['MODEL'],'sam3_url='+env['SAM3_URL'],
        'responses=false','stream=false','reasoning_effort=','depth=true','max_turns=60','budget_s=1800','images_max=20','images_low=14']:
        cmd+=['--set',opt]
    save(dest/'command.json',cmd)
    try:
        with open(dest/'run.log','w') as f:subprocess.run(cmd,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        p,=[q.parent for q in dest.glob('*/result.json')]
        check(p,task,seed,'off')
        v=inspect_one(p,a,seed,task)
        if src:verify_prefix(src,p)
        save(root/'active.json',dict(path=str(p.relative_to(root)),gpu=gpu,**v))
        print(time.strftime('%T'),key,a,v['success'],v['step'],v['turns'],v['changed'],flush=True)
    except Exception:
        save(dest/'invalid.json',dict(reason=traceback.format_exc()[-1300:]))
        print('INVALID',seed,a,traceback.format_exc()[-650:],flush=True)
        raise
jobs={f't{t}s{s}':('libero_goal_t'+t,s) for t,seeds in P['groups'].items() for s in seeds}
lock=threading.Lock()
def done(key):return (OUT/key/'control.json').exists()
def worker(gpu):
    while len(list(OUT.glob('*/*/*/invalid.json')))<4:
        try:key=q.get_nowait()
        except queue.Empty:return
        try:
            for a in 'AB':
                if not (folder(key,a)/'active.json').exists():launch(key,a,gpu)
            control=next((a for a in 'AB' if same_as(read(active(key,a)/'trial.json'),'C')),None)
            if not control:
                if not (folder(key,'C')/'active.json').exists():launch(key,'C',gpu)
                control='C'
            save(OUT/key/'control.json',dict(from_arm=control))
            with lock:
                rows={k:[read(folder(k,a)/'active.json')['success'] for a in ['A','B',read(OUT/k/'control.json')['from_arm']]] for k in jobs if done(k)}
                save(OUT/'progress.json',rows)
                print('progress',len(rows),key,rows[key],control,flush=True)
        except Exception:print('retry pending',key,traceback.format_exc()[-700:],flush=True)
if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    lockfile=open(OUT/'lock','a');fcntl.flock(lockfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert os.environ['RENDER']=='osmesa'
    workers=list(map(int,os.environ['REPLICA_IDS'].split()))*2
    for rnd in range(2):
        q=queue.Queue()
        for k in jobs:
            if not done(k):q.put(k)
        if q.empty():break
        with ThreadPoolExecutor(max_workers=len(workers)) as pool:
            fs=[pool.submit(worker,g) for g in workers]
            for f in fs:f.result()
    assert all(done(k) for k in jobs)
    subprocess.run(['sha256sum','-c','runner.sha256'],check=True)
    save(OUT/'complete.json',read(OUT/'progress.json'))
