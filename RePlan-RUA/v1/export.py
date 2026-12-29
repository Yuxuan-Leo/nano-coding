"""Export only the artifacts needed for paired scoring. The simulator itself stays on the A800."""
from verify import *
import tarfile,io,subprocess,sys
def add(f,name):zipper.add(f,arcname='evidence/'+name,recursive=False)
def pointer(seed,arm):
    d=Path('runs')/f's{seed:02}'/arm
    return d/read(d/'active.json')['path']
def obj(name,val):
    buf=json.dumps(val,ensure_ascii=False,indent=2).encode()
    n=tarfile.TarInfo('evidence/'+name);n.size=len(buf)
    zipper.addfile(n,io.BytesIO(buf))
def export(partial):
    global zipper
    p=read('protocol.json')
    assert p['seeds']==list(range(5,25))
    index={}
    if not partial:
        assert read('runs/complete.json')['n']==40
        subprocess.run(['sha256sum','-c','runner.sha256'],check=True)
        assert len(Path('logs/checksum.log').read_text().splitlines())==len(Path('baseline.sha256').read_text().splitlines())
        assert all(l.endswith(': OK') for l in Path('logs/checksum.log').read_text().splitlines())
    name='interim.tgz' if partial else 'final.tgz'
    with tarfile.open(name,'w:gz',compresslevel=3) as zipper:
        for seed in p['seeds']:
            k=f's{seed:02}'
            if partial and not Path('runs',k,'B','active.json').exists():continue
            a,b=pointer(seed,'A'),pointer(seed,'B')
            x,y=pair(a,b,seed)
            index[k]=dict(A=x,B=y)
            history=read(a/'prefix.json')
            assert [i['request_id'] for i in history]==[i['digest'] for i in read(a/'trial.json')['requests']]
            obj(k+'/prefix_hashes.json',[dict(request_id=i['request_id'],reply_hash=digest(i['reply'])) for i in history])
            print(k,x['success'],y['success'],x['step'],y['step'],x['blocked'],y['blocked'],x['split'],y['opening_mm'])
            for arm,path in [('A',a),('B',b)]:
                base=k+'/'+arm+'/'
                for f in ['result.json','trial.json','cells.jsonl']:add(path/f,base+f)
                add(path.parent/'observer.jsonl',base+'observer.jsonl')
                add(path.parent/'command.json',base+'command.json')
                add(Path('runs',k,arm,'active.json'),base+'active.json')
                if not partial:
                    for f in sorted((path/'frames').glob('*_agentview.jpg')):add(f,base+f.name)
        obj('index.json',index)
        for f in ['runner.sha256','protocol.json','logs/checksum.log','start.time','launch.time']:add(f,Path(f).name)
        if not partial:
            for f in ['runs/complete.json','end.time']:add(f,Path(f).name)
    print(name,len(index),hashlib.sha256(Path(name).read_bytes()).hexdigest())
if __name__=='__main__':export('--partial' in sys.argv)
