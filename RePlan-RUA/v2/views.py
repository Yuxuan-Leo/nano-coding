"""Post-freeze, perception-only stress evaluation. Does not change the running benchmark."""
from pathlib import Path
import numpy as np, json, os, sys
import rank
from fit import unique,oracle
root=Path('views')
def simulate():
    from project import LiberoSim, resolve_profile, project
    root.mkdir(exist_ok=True)
    name='libero_goal_t0'
    s=LiberoSim(name,**resolve_profile('libero',name,0))
    try:
        for seed in range(25,45):
            s.reset(seed)
            cam=s.cam_ids['agentview']
            base=float(s.model.cam_fovy[cam])
            for scale in [1.,.8,1.2]:
                s.model.cam_fovy[cam]=base*scale
                rgb=np.ascontiguousarray(s.picture('agentview')[::-1])
                np.savez(root/f'{seed}_{scale}.npz',rgb=rgb,uv=project(s),fov=base*scale)
            s.model.cam_fovy[cam]=base
    finally:s.close()

def run():
    from rua_harness.vision.sam3_client import Sam3Client
    from rua_harness.vision.matching import MIN_PIXELS,iou
    client=Sam3Client('http://127.0.0.1:29301')
    with open('views.jsonl','w') as f:
        for p in sorted(root.glob('*.npz')):
            key,scale=p.stem.split('_')
            img=np.load(p)
            uv=img['uv'].tolist()
            for phrase in (['drawer handle','handle'] if scale=='1.0' else ['drawer handle']):
                kept=[]; det=[]
                for m in sorted(client.segment(img['rgb'],text=phrase),key=lambda z:-z.score):
                    if m.score<.25 or m.area<MIN_PIXELS or any(iou(m.mask,k.mask)>.85 for k in kept):continue
                    kept.append(m)
                    y,x=np.nonzero(m.mask)
                    det.append([round(round(float(x.mean()),1)),round(round(float(y.mean()),1)),
                        int(x.max()-x.min()+1),int(y.max()-y.min()+1),int(m.area),round(round(float(m.score),3),2)])
                print(json.dumps(dict(seed=int(key),scale=float(scale),fov=float(img['fov']),phrase=phrase,
                    uv=uv,raw=det)),file=f,flush=True)
                print(key,scale,phrase,len(det),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='render':simulate()
    elif sys.argv[1]=='detect':run()
