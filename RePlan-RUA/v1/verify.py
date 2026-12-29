"""Verify paired simulations from results, logs and hashes. Works offline as well."""
from gate import *
def cells(p):return list(map(json.loads,(p/'cells.jsonl').read_text().splitlines()))
def hist(p,t):
    return [(u['turn'],u['cell'],u['code'],u['step_before'],u['step_after'],[(v['name'],v['args']) for v in u['calls']]) for u in cells(p) if u['turn']<=t]
def physical(p):
    f=p/'observer.jsonl'
    return (f if f.exists() else p.parent/'observer.jsonl').read_bytes().splitlines(keepends=True)
def inspect_one(p,arm,seed):
    r=read(p/'result.json');e=read(p/'trial.json')
    assert r['seed']==r['init_state']==seed and 5<=seed<=24 and r['task']=='libero_goal_t0'
    assert r['settings']['model']=='fast-rua-4b-sft' and not r['errors'] and r['embodiment']=='panda'
    assert r['settings']['max_turns']==60 and 0<r['turns']<=60 and 0<=r['step']<=r['step_limit']==300
    assert r['settings']['budget_s']==1800 and r['settings']['depth'] and r['end'] in ('episode_over','finish','turn_limit','no_tool_call')
    obs=physical(p)
    assert len(obs)==r['step']+2
    assert all(json.loads(s)[0]==i for i,s in enumerate(obs[1:]))
    h=json.loads(obs[0]);j=h['joints'].index('wooden_cabinet_1_middle_level')
    m=e['moves'];q=e['requests'];d=e['decision'];i=first(m)
    assert e['arm']==arm and e['first']==i and len(q)==r['turns']
    assert [x['turn'] for x in q]==list(range(1,r['turns']+1))
    assert all(x['blocked']==x['line'].startswith('Move: BLOCKED') for x in m)
    assert bool(d)==(i is not None and m[i]['turn']<r['turns'])
    if d:
        assert d['turn']==m[i]['turn'] and d['code']==repair(m[i]) and q[d['turn']]['digest']==d['request']
        assert d['physics']==hashlib.sha256(b''.join(obs[:d['step']+2])).hexdigest()
    modes=[x['mode'] for x in q];n=r['turns']
    if arm=='A':assert modes==['live']*n
    elif d:
        assert modes==['replay']*d['turn']+['repair']+['live']*(n-d['turn']-1)
        fix=next(u for u in cells(p) if u['turn']==d['turn']+1)
        assert fix['code'].strip()==d['code'].strip()
        assert not fix['error'] or fix['error'].startswith('EpisodeOver'),fix['error']
    else:assert modes==['replay']*n
    return dict(seed=seed,arm=arm,success=int(r['success']),step=r['step'],turns=n,
     blocked=sum(x['blocked'] for x in m),eligible=int(bool(d)),split=d['step'] if d else None,
     split_turn=d['turn'] if d else None,live=modes.count('live'),replay=modes.count('replay'),end=r['end'],
     opening_mm=max(0,round(-1000*json.loads(obs[-1])[2][j])))
def pair(p,b,seed):
    x=inspect_one(p,'A',seed);y=inspect_one(b,'B',seed)
    a,c=[read(v/'trial.json') for v in (p,b)]
    assert a['decision']==c['decision']
    d=a['decision'];t=d['turn'] if d else x['turns'];s=d['step'] if d else x['step']
    assert hist(p,t)==hist(b,t)
    assert [z['digest'] for z in a['requests'][:t+int(bool(d))]]==[z['digest'] for z in c['requests'][:t+int(bool(d))]]
    assert physical(p)[:s+2]==physical(b)[:s+2]
    if not d:
        assert x['success']==y['success'] and x['turns']==y['turns'] and physical(p)==physical(b)
    return x,y
