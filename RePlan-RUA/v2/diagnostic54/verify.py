from gate import *
import rank
MODEL=rank.load()
def cells(p):return list(map(json.loads,(p/'cells.jsonl').read_text().splitlines()))
def physical(p):
    f=p/'observer.jsonl'
    return (f if f.exists() else p.parent/'observer.jsonl').read_bytes().splitlines(keepends=True)
def same_as(e,arm):
    return all(ev['order']==({'A':rank.top3(ev['raw']),'B':ev['learned'],'C':ev['geometry']}[arm] or list(range(len(ev['raw'])))) for ev in e['events'])
def inspect_one(p,arm,seed,task):
    r=read(p/'result.json');e=read(p/'trial.json')
    assert r['seed']==r['init_state']==seed and r['task']==task
    assert r['settings']['model']=='fast-rua-4b-sft' and not r['errors'] and r['embodiment']=='panda'
    assert r['settings']['max_turns']==60 and 0<r['turns']<=60 and 0<r['step']<=r['step_limit']==300
    assert r['settings']['budget_s']==1800 and r['settings']['depth'] and r['end'] in ('episode_over','finish','turn_limit','no_tool_call')
    obs=physical(p)
    assert len(obs)==r['step']+2 and all(json.loads(s)[0]==i for i,s in enumerate(obs[1:]))
    h=json.loads(obs[0]);m=e['moves'];q=e['requests'];d=e['decision'];i=first(m)
    assert e['arm']==arm and e['first']==i and len(q)==r['turns']
    assert all(x['blocked']==x['line'].startswith('Move: BLOCKED') for x in m)
    assert bool(d)==(i is not None and m[i]['turn']<r['turns'])
    assert same_as(e,arm)
    for ev in e['events']:
        assert ev['step']==0 and rank.predict(ev['raw'],MODEL)[0]==ev['learned'] and rank.geometry(ev['raw'])==ev['geometry']
    changed=next((ev['turn'] for ev in e['events'] if ev['order']!=rank.top3(ev['raw'])),None)
    assert changed==e['changed']
    if d:
        assert d['turn']==m[i]['turn'] and d['code']==repair(m[i]) and q[d['turn']]['digest']==d['request']
        fix=next(u for u in cells(p) if u['turn']==d['turn']+1)
        assert fix['code'].strip()==d['code'].strip()
    for k,v in enumerate(q):
        mode='repair' if d and k==d['turn'] else 'replay' if arm!='A' and (changed is None or k<changed) else 'live'
        assert v['mode']==mode and v['turn']==k+1
    joints=[json.loads(z)[2] for z in obs[1:]]
    def opened(layer):
        j=h['joints'].index('wooden_cabinet_1_'+layer+'_level')
        return max(0,round(-1000*min(v[j] for v in joints)))
    return dict(task=task,seed=seed,arm=arm,success=int(r['success']),step=r['step'],turns=r['turns'],
        changed=changed,repair_step=None if not d else d['step'],top=opened('top'),middle=opened('middle'),bottom=opened('bottom'),
        blocked=sum(x['blocked'] for x in m),events=len(e['events']),end=r['end'],first_z=round(m[0]['target'][2]*1000) if m else None)
def verify_prefix(src,p):
    a,b=[read(x/'trial.json') for x in (src,p)]
    n=b['changed'] or len(b['requests'])
    assert [i['digest'] for i in a['requests'][:n]]==[i['digest'] for i in b['requests'][:n]]
    def programs(path):
        return [(c['turn'],c['code']) for c in cells(path) if c['turn']<=n]
    assert programs(src)==programs(p)
    assert physical(src)[:2]==physical(p)[:2]
    for i,ev in enumerate(b['events']):
        if not b['changed'] or ev['turn']<=n:
            assert ev['raw']==a['events'][i]['raw']
            if ev['turn']==b['changed']:break
    if not b['changed']:
        assert physical(src)==physical(p) and read(src/'result.json')['success']==read(p/'result.json')['success']
