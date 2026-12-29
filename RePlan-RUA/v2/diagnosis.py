"""Post-hoc diagnostics from actual measurement strings and simulator records."""
import csv,json,re
from pathlib import Path
from verify import cells,physical,read
ROOT=Path(__file__).resolve().parent
def measure(p):
    for c in cells(p):
        found=re.search(r"Thing#\d+ 'drawer handle'\s+center \(([-0-9.]+), ([-0-9.]+), ([-0-9.]+)\)",c['output'])
        if found:
            idx=re.search(r"measure\(\w+\[(\d+)\]",c["code"])
            return c['turn'],None if not idx else int(idx[1]),round(float(found[3])*1000)
    return None,None,None
def review(p):
    obs=list(map(json.loads,physical(p)));header=obs.pop(0)
    z=header['bodies'].index('akita_black_bowl_1_main')
    height=[int(round(1000*(r[1][z][2]-obs[0][1][z][2]))) for r in obs]
    it=header['joints'].index('wooden_cabinet_1_top_level')
    top=[max(0,round(-1000*r[2][it])) for r in obs]
    first=next((i for i,x in enumerate(top) if x>=100),None)
    moved=next((i for i,x in enumerate(height) if x>=50),None)
    turn,index,h=measure(p)
    row=read(p/'active.json')
    return dict(task=row['task'],seed=row['seed'],arm=row['arm'],success=row['success'],
        measured_turn=turn,measured_index=index,measured_z_mm=h,
        step=row['step'],top_max_mm=max(top),top_final_mm=top[-1],middle_max_mm=row['middle'],bottom_max_mm=row['bottom'],
        top_first_100mm=first,steps_budget_after_100mm=None if first is None else 300-first,
        bowl_rise_max_mm=max(height),bowl_rise_final_mm=height[-1],bowl_first_rise50=moved,
        repair_step=row['repair_step'],blocked=row['blocked'])
def diagnose(base):
    rows=[review(p.parent) for p in sorted((base/'evidence').glob('t*s*/*/active.json'))]
    with (base/'report/diagnosis.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for task in sorted({r['task'] for r in rows}):
        for arm in 'AB':
            q=[r for r in rows if r['arm']==arm and r['task']==task]
            print(base.name,task,arm,'z/mm',[r['measured_z_mm'] for r in q],'index',[r['measured_index'] for r in q])
            if task.endswith('t3'):
                print('top 100',sum(r['top_first_100mm']!=None for r in q),'bowl rise 50',sum(r['bowl_first_rise50']!=None for r in q))
    return rows
if __name__=='__main__':
    diagnose(ROOT)
    if (ROOT/'diagnostic54/evidence').is_dir():diagnose(ROOT/'diagnostic54')
