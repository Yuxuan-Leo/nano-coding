"""Observer runs only in the server. No simulator data returned to the agent."""
import sys,os,runpy,json
assert sys.argv[1:3]==['-m','rua_harness.benches.libero.server']
sys.argv=sys.argv[2:]
from rua_harness.benches.libero.sim import LiberoSim,ROBOT_PREFIXES
reset=LiberoSim.reset
def reset54(sim,seed):
    facts=reset(sim,seed)
    k=sim.cam_ids['agentview']
    sim.model.cam_fovy[k]=54.
    facts['study_agentview_fovy']=float(sim.model.cam_fovy[k])
    return facts
LiberoSim.reset=reset54
step=LiberoSim.step
stream=open(os.environ['OBSERVE_LOG'],'w',buffering=1)
def write(x):
    stream.write(json.dumps(x,separators=(',',':'))+'\n')
def observe(sim,action):
    m=sim.model
    if sim.steps==0:
        sim.track=[i for i in range(1,m.nbody) if m.body(i).name and not m.body(i).name.startswith(ROBOT_PREFIXES)]
        sim.adr=[int(m.jnt_qposadr[i]) for i in range(m.njnt) if not m.joint(i).name.startswith(ROBOT_PREFIXES)]
        write(dict(bodies=[m.body(i).name for i in sim.track],joints=[m.joint(i).name for i in range(m.njnt) if not m.joint(i).name.startswith(ROBOT_PREFIXES)],goals=getattr(sim.rs,'parsed_problem',{}).get('goal_state',[])))
        snap(sim)
    val=step(sim,action)
    snap(sim)
    return val
def snap(sim):
    write([sim.steps,sim.data.xpos[sim.track].round(5).tolist(),sim.data.qpos[sim.adr].round(6).tolist(),sim.data.site_xpos[sim.site_id].round(5).tolist(),round(float(sim.finger_width()),5)])
LiberoSim.step=observe
runpy.run_module(sys.argv[0],run_name='__main__',alter_sys=True)
