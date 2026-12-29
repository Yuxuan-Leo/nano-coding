"""Run with the simulator Python after sourcing run.env. No VLM required."""
import sys,os
import numpy as np
from rua_harness.benches.libero.sim import LiberoSim,task_of,SETTLE_ACTION
if os.environ.get('MUJOCO_GL')=='egl':
    from rua_harness.benches.egl import pin
    pin(os.environ['SAM_GPU'])
for i in range(10):
    task, states, path=task_of('libero_object',i)
    if not os.path.isfile(path) or len(states)<5:
        raise ValueError((path,len(states)))
    print(i,len(states),task.language)
from rua_harness.benches.libero.profiles import resolve_profile
sim=LiberoSim('libero_object_t0',**resolve_profile('libero','libero_object_t0',0))
try:
    sim.reset(0)
    obs=sim.observe()
    for camera in ('agentview','wrist'):
        rgb,depth=obs['images'][camera],obs['depth'][camera]
        assert depth.shape==(512,512) and rgb.shape==(*depth.shape,3) and np.ptp(rgb)>0 and np.isfinite(depth).all()
        print(camera, rgb.shape,float(depth.min()),float(depth.max()))
    sim.step(np.asarray(SETTLE_ACTION))
    print('SIM_OK',sim.status())
finally:
    sim.close()
