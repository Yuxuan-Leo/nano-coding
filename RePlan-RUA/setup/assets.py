"""Fetch only files in upstream MD5 manifest, resumable. No tokens sent to mirrors."""
import concurrent.futures,hashlib,os,subprocess,time
from pathlib import Path
from urllib.parse import quote
revision='e4b10c9adc5735c9c8776917527178e693ef10b3'
root=Path('data/libero-pro')
target=root/'assets'
source=Path('Fast-RUA/harness/scripts/setup/libero-pro-assets.md5')
base=os.environ.get('ASSETS_ENDPOINT','https://hf-mirror.com').rstrip('/')
def ok(f,expected):
    return f.exists() and hashlib.md5(f.read_bytes()).hexdigest()==expected
def get(row):
    md5,name=row.split(None,1)
    name=name.strip().removeprefix('./') if hasattr(str,'removeprefix') else name.strip()[2:]
    if name.startswith('/') or '..' in Path(name).parts: raise ValueError(name)
    path=target/name
    if ok(path,md5):return True
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_name(path.name+'.part')
    for attempt in range(3):
        url=base+'/datasets/RLinf/LIBERO-PRO-assets/resolve/'+revision+'/'+quote(name)
        r=subprocess.run(['curl','-fsSL','--connect-timeout','12','--max-time','180','-o',str(tmp),url],stderr=subprocess.PIPE)
        if r.returncode==0 and ok(tmp,md5):
            tmp.replace(path)
            return True
        time.sleep(2+attempt)
    print('failed',name,r.stderr.decode()[:120],flush=True)
    return False
rows=source.read_text().splitlines()
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    results=[]
    for i,v in enumerate(pool.map(get,rows),1):
        results.append(v)
        if i%25==0: print('MD5 passed',sum(results),'of',i,'total',len(rows),flush=True)
if not all(results): raise SystemExit('Incomplete assets. Retry python assets.py')
(root/'.assets-complete').write_text('RLinf/LIBERO-PRO-assets@'+revision+'\n')
print(len(results),'assets verified')
