"""Supervised structured ranking of drawer-handle detections. No simulation dependencies."""
import math, itertools, json
from pathlib import Path
def encode(masks):
    return [[round(float(m.centroid[0])),round(float(m.centroid[1])),
        int(m.box[2]-m.box[0]+1),int(m.box[3]-m.box[1]+1),int(m.area),round(float(m.score),2)] for m in masks]

def features(det, ids):
    a,b,c=(det[k] for k in ids)
    h=(a[3]+b[3]+c[3])/3
    return [(p[j]-q[j])/h for p,q in [(b,a),(c,b)] for j in (0,1)] + [
        math.log(p[j]/q[j]) for p,q in [(b,a),(c,b)] for j in (2,3,4)]

def predict(det,model):
    if not 3<=len(det)<=8: return None,None
    def cost(ix):
        f=features(det,ix)
        return sum(((v-m)/s)**2 for v,m,s in zip(f,model['mean'],model['std']))/len(f)
    scored=sorted((cost(ix),ix) for ix in itertools.permutations(range(len(det)),3))
    (loss,ix),(second,_)=scored[:2]
    if loss>9 or second-loss<1: return None,loss
    return list(ix)+[j for j in range(len(det)) if j not in ix],loss

def geometry(d):
    if len(d)==3 and len(set(p[1] for p in d))==3:
        return sorted(range(3),key=lambda i:d[i][1])
    return None

def load():
    return json.loads(Path(__file__).with_name('model.json').read_text())

def top3(raw):
    return sorted(range(min(len(raw),3)),key=lambda i:raw[i][1])+list(range(3,len(raw)))
