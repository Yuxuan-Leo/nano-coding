"""Post-hoc view diagnostics. Hit = all 3 designated centers inside radius."""
import json,math,csv
from pathlib import Path
from collections import Counter
import rank
model=rank.load()
def diagnose(r):
    raw=r['raw'];gt=r['uv']
    order,loss=rank.predict(raw,model)
    base=rank.geometry(raw)
    three=sorted(range(3),key=lambda i:raw[i][1]) if len(raw)>=3 else None
    def close(config,j):
        return bool(config and len(config)>j and math.dist(raw[config[j]][:2],gt[j])<=12)
    def hit(k):
        return int(all(close(k,j) for j in range(3)))
    a=list(range(len(raw)))
    return dict(seed=r['seed'],condition='handle' if r['phrase']=='handle' else str(r['scale']),
            n=len(raw),native=hit(a),simple=hit(base or a),top3=hit(three or a),learned=hit(order or a),
            possible=int(all(any(math.dist(p[:2],q)<=12 for p in raw) for q in gt)),
            simple_used=int(bool(base)),learned_used=int(bool(order)),
            native_mid=int(close(a,1)),simple_mid=int(close(base or a,1)),
            top3_mid=int(close(three or a,1)),learned_mid=int(close(order or a,1)),
            loss=None if loss is None else round(loss,3))
def evaluate(file):
    rows=[diagnose(json.loads(l)) for l in Path(file).read_text().splitlines()]
    assert len(rows)==80 and len({(r['condition'],r['seed']) for r in rows})==80
    by={}
    for cond in ['1.0','0.8','1.2','handle']:
        sub=[r for r in rows if r['condition']==cond]
        assert sorted(r['seed'] for r in sub)==list(range(25,45))
        by[cond]={k:sum(r[k] for r in sub) for k in list(sub[0])[3:-1]}
    return rows,by
if __name__=='__main__':
    import sys
    rows,by=evaluate(sys.argv[1])
    for k,v in by.items():print(k,v)
