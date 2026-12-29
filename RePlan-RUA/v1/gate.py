"""The only signals for the gate are consecutive executed goto feedback records."""
from pathlib import Path
import json,hashlib
from types import SimpleNamespace
from policies import adjust
def read(p):return json.loads(Path(p).read_text())
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def xyz(pos):return tuple(format(float(x),'.3f') for x in pos)
def match(a,b):
    return bool(a and a['blocked'] and b['blocked'] and xyz(a['target'])==xyz(b['target']))
def repair(b):
    return adjust('blocked',SimpleNamespace(target=b['target']))
def first(moves):
    return next((i for i in range(1,len(moves)) if match(moves[i-1],moves[i])),None)
