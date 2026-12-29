"""Produce a bounded audit export, never including API messages or service logs."""
from pathlib import Path
import json,tarfile,sys,hashlib
from verify import read,inspect_one,verify_prefix,same_as
def main():
    partial='--partial' in sys.argv
    jobs=read('protocol.json')['groups']
    index={}
    name='interim.tgz' if partial else 'evidence.tgz'
    with tarfile.open(name,'w:gz',compresslevel=2) as z:
        def add(p,rel):
            z.add(p,arcname='evidence/'+rel,recursive=False)
        for n in ('runner.sha256','protocol.json','start.time','launch.time','testlabels.jsonl','views.jsonl','logs/checksum.log'):
            if Path(n).is_file():add(n,Path(n).name)
        if not partial:
            assert len(read('runs/complete.json'))==sum(map(len,jobs.values()))
            add('runs/complete.json','complete.json')
            add('end.time','end.time')
        for task,seeds in jobs.items():
            for seed in seeds:
                key=f't{task}s{seed}'
                base=Path('runs')/key
                if partial and not (base/'control.json').exists():continue
                add(base/'control.json',key+'/control.json')
                source=read(base/'control.json')['from_arm']
                group={}
                for arm in ('ABC' if source=='C' else 'AB'):
                    ref=base/arm/'active.json'
                    receipt=read(ref)
                    path=ref.parent/receipt['path']
                    row=inspect_one(path,arm,seed,'libero_goal_t'+task)
                    assert all(receipt[k]==v for k,v in row.items())
                    if arm=='A':orig=path
                    else:verify_prefix(orig,path)
                    if arm==source:assert same_as(read(path/'trial.json'),'C')
                    prefix=key+'/'+arm+'/'
                    add(ref,prefix+'active.json')
                    for f in ('result.json','trial.json','cells.jsonl'):add(path/f,prefix+f)
                    for f in ('observer.jsonl','command.json'):add(path.parent/f,prefix+f)
                    pics=sorted((path/'frames').glob('*_agentview.jpg'))
                    if pics:add(pics[-1],prefix+'last.jpg')
                    group[arm]=row['success']
                index[key]=group
        for i,p in enumerate(sorted(Path('runs').glob('*/*/*/invalid.json'))):
            add(p,'excluded/'+str(i)+'_'+p.parts[1]+'_'+p.parts[2]+'.json')
    print(name,len(index),Path(name).stat().st_size)
if __name__=='__main__':main()
