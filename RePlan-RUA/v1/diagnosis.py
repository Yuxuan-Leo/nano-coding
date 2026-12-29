"""Per-episode diagnostic signals. These do not affect the frozen policy."""
from analyze import *
def diag(p):
    v=read(p/'trial.json'); seq=cells(p);m=v['moves']
    obs=[json.loads(b) for b in physical(p)]
    positions={name.split('_')[-2]:[max(0,round(-1000*w[2][j])) for w in obs[1:]] for j,name in enumerate(obs[0]['joints']) if name.endswith('_level')}
    return dict(blocked=sum(q['blocked'] for q in m),short=sum('short of target' in q['line'] for q in m),
     empty=sum(u['output'].count('Grip: closed fully (empty') for u in seq),
     holds=sum(u['output'].count('(holding)') for u in seq),
     max_middle=max(positions['middle']),max_other=max(max(a) for name,a in positions.items() if name!='middle'),
     max_top=max(positions['top']),max_bottom=max(positions['bottom']),
     final_top=positions['top'][-1],final_bottom=positions['bottom'][-1],
     consecutive_blocked=sum(a['blocked'] and b['blocked'] for a,b in zip(m,m[1:])),
     top_repeats=max(Counter(x['code'].strip() for x in seq).values(),default=0))
def diagnosis(rows):
    evidence=[]
    for r in rows:
        seed=r['seed']
        for arm in 'AB':
            info=diag(D/f's{seed:02}'/arm)
            evidence.append(dict(seed=seed,arm=arm,outcome=r['outcome'],**info))
    table('Goal0-Diagnostic.csv',evidence)
    return {(r['seed'],r['arm']):r for r in evidence}
if __name__=='__main__':
    rows,arms,s=calculate()
    print(s)
    data=diagnosis(rows)
    for r in rows:
        if r['triggered'] or not r['A_success']:
            a=data[r['seed'],'A'];b=data[r['seed'],'B']
            print(r['seed'],r['outcome'],r['split_step'],'b/s/e/h',a['blocked'],a['short'],a['empty'],a['holds'],'max',[a['max_top'],a['max_middle'],a['max_bottom']], 'peakB',[b['max_top'],b['max_middle'],b['max_bottom']],'fix',r.get('target_xyz'),r.get('approach_err_mm'),r.get('close'),r.get('fix_end'))
