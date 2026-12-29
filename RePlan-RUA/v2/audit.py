"""Offline checks on V2. No third-party dependencies."""
import itertools,math,hashlib,json,subprocess,sys,tempfile,shutil
from pathlib import Path
from rank import predict,load,geometry
from stress import evaluate
root=Path(__file__).resolve().parent
def read(name):return json.loads((root/name).read_text())
if __name__=='__main__':
    assert __debug__ and sys.version_info>=(3,11)
    with tempfile.TemporaryDirectory() as tmp:
        for f in ('dev.json','labels.json','fit.py','rank.py'):
            shutil.copy(root/f,tmp)
        subprocess.run([sys.executable,'-B','fit.py'],cwd=tmp,check=True)
        new=json.loads((Path(tmp)/'model.json').read_text())
        ref=load()
        assert len(new['train'])==14 and new['train']==ref['train']
        assert all(math.isclose(a,b,abs_tol=1e-12) for k in ['mean','std'] for a,b in zip(new[k],ref[k]))
        print('PASS  Refit 14 training scenes from scratch')
    data=read('dev.json')
    n=0
    for k,det in data.items():
        ix,loss=predict(det,ref)
        for perm in itertools.permutations(range(len(det))):
            trial=[det[i] for i in perm]
            pred,_=predict(trial,ref)
            assert [trial[i] for i in pred[:3]]==[det[i] for i in ix[:3]]
            n+=1
        scaled=[[p[0]*2+10,p[1]*2-20,p[2]*2,p[3]*2,p[4]*4,0.] for p in det]
        assert predict(scaled,ref)[0]==ix
    for empty in [[],det[:2],[det[0]]*3,det*3]:
        assert predict(empty,ref)[0] is None
    print('PASS ',n,'permutations, isotropic rescaling, translation, score removal, abstention')
    subprocess.run([sys.executable,'-B','score.py'],cwd=root,check=True)
    subprocess.run([sys.executable,'-B','diagnosis.py'],cwd=root,check=True)
    frames=[json.loads(l) for l in (root/'evidence/views.jsonl').read_text().splitlines()]
    assert sorted(d['seed'] for d in frames if d['scale']==1.2)==list(range(25,45))
    rows,_=evaluate(root/'evidence/views.jsonl')
    assert [d['seed'] for d in rows if d['condition']=='1.2' and not d['top3']]==read('diagnostic54/protocol.json')['groups']['0']
    assert read('diagnostic54/model.json')==ref
    for d in (root,root/'diagnostic54'):
        for key in read(d/'evidence/complete.json'):
            path=d/'evidence'/key
            x=read(path/'A/trial.json')
            y=read(path/'B/trial.json')
            assert x['requests'][0]['digest']==y['requests'][0]['digest']
            if x['events'] and y['events']:
                assert x['events'][0]['raw']==y['events'][0]['raw']
            if d!=root:
                target=next(r for r in frames if r['scale']==1.2 and r['seed']==int(key.split('s')[1]))
                assert target['fov']==54 and x['events'][0]['raw']==target['raw']
                assert 'cam_fovy[k]=54.' in (d/'observe.py').read_text()
    print('PASS  Initial prompts, available first detections, diagnostic selection and camera settings')
