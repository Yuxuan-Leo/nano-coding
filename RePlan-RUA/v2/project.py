"""Offline labels only. Project the visual handle geoms; never imported in policy."""
import numpy as np, json, sys
from rua_harness.benches.libero.sim import LiberoSim,task_of
from rua_harness.benches.libero.profiles import resolve_profile

def project(sim):
    camera=sim.camera('agentview')
    m=sim.model
    out=[]
    for level in ('top','middle','bottom'):
        ids=[i for i in range(m.ngeom) if m.body(m.geom_bodyid[i]).name.endswith('_cabinet_'+level) and m.geom_group[i]==1]
        assert len(ids)==2,ids
        i=min(ids,key=lambda i:np.prod(m.geom_size[i]))
        v=sim.to_start@np.r_[sim.data.geom_xpos[i],1.]
        x,y,z,_=np.linalg.inv(camera['pose'])@v
        f=camera['focal']
        out.append([round(float(256-f*x/z),3),round(float(256+f*y/z),3)])
    return out
if __name__=='__main__':
    task=int(sys.argv[1])
    name='libero_goal_t'+str(task)
    s=LiberoSim(name,**resolve_profile('libero',name,0))
    try:
        for i in range(int(sys.argv[2]),int(sys.argv[3])):
            s.reset(i)
            print('LABEL',json.dumps([task,i,project(s)]),flush=True)
    finally:s.close()
