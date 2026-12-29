import statistics as st, json, math, itertools, csv
from pathlib import Path
from rank import features,predict,geometry

def unique(det,uv):
    return all(sum(math.dist(p[:2],q)<=12 for p in det)==1 for q in uv)
def oracle(det,uv):
    def cost(ix):
        return sum(math.dist(det[i][:2],p)**2 for i,p in zip(ix,uv))
    ix=min(itertools.permutations(range(len(det)),3),key=cost)
    err=[math.dist(det[i][:2],p) for i,p in zip(ix,uv)]
    return list(ix),max(err)
if __name__=='__main__':
    x=json.loads(Path('dev.json').read_text())
    y=json.loads(Path('labels.json').read_text())
    assert [(t,i) for t,i,_ in y]==[(0,i) for i in range(25)]
    records=[]
    for t,i,uv in y:
        d=x[str(i)]
        ids,err=oracle(d,uv)
        assert err<=12,(i,err)
        if not unique(d,uv): continue
        records.append((i,d,ids,err))
    cols=list(zip(*(features(d,ids) for i,d,ids,err in records if i<15)))
    model=dict(train=[i for i,d,ids,err in records if i<15],mean=list(map(st.mean,cols)),std=[max(.08,st.stdev(c)) for c in cols])
    Path('model.json').write_text(json.dumps(model,indent=2))
    with open('offline.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['seed','set','n','label_mid_index','projection_max_px','native_second_ok','geometry_mid_ok','learned_mid_ok','full_order_ok','loss'])
        for i,d,ids,err in records:
            ix,loss=predict(d,model)
            g=geometry(d)
            w.writerow([i,'fit' if i<15 else 'dev',len(d),ids[1],round(err,2),int(ids[1]==1),int(g[1]==ids[1]) if g else '',int(ix[1]==ids[1]) if ix else '',int(ix[:3]==ids) if ix else '',round(loss,3)])
