"""Download the published 4B-SFT and SAM3 files with resume and SHA-256."""
import concurrent.futures as futures
import hashlib, json, subprocess, sys
from pathlib import Path
HOST='https://www.modelscope.cn'
MODELS=[
 ('haodong123/Fast-RUA-4B-SFT','4b','model.safetensors','9df2b14eab3608b60ad6dbdf07471ec4c2b64304561edd988aeeeb713123aab2'),
 ('facebook/sam3','sam3','sam3.pt','9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e')]
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda:f.read(2**23),b''): h.update(part)
    return h.hexdigest()

def fetch(spec):
    repo,folder,weight,checksum=spec
    dest=Path('data')/folder
    dest.mkdir(exist_ok=True,parents=True)
    names=([weight] if folder=='sam3' else ['config.json','chat_template.jinja','generation_config.json',
            'processor_config.json','tokenizer.json','tokenizer_config.json',weight])
    curl=['curl','-fLsS','--connect-timeout','20','--retry','3','--speed-limit','1024','--speed-time','90']
    manifest=json.loads(subprocess.check_output(curl+[HOST+'/api/v1/models/'+repo+'/repo/files?Recursive=true']))
    files={i['Path']:i for i in manifest['Data']['Files']}
    if files[weight]['Sha256']!=checksum: raise RuntimeError('checkpoint revision changed')
    for name in names:
        item=files[name]
        path=dest/name
        if not path.is_file() or sha(path)!=item['Sha256']:
            tmp=path.with_suffix(path.suffix+'.part')
            if tmp.exists() and tmp.stat().st_size>=item['Size']:
                if sha(tmp)==item['Sha256']: tmp.replace(path); continue
                raise RuntimeError('Bad partial file: '+str(tmp))
            print('downloading',path,flush=True)
            subprocess.run(curl+['--max-time','7200','-C','-','-o',str(tmp),HOST+'/models/'+repo+'/resolve/master/'+name],check=True)
            if tmp.stat().st_size!=item['Size'] or sha(tmp)!=item['Sha256']:
                raise ValueError('Checksum mismatch '+str(tmp))
            tmp.replace(path)
        print('verified',path,flush=True)
    (dest/'files.lock.json').write_text(json.dumps({k:files[k] for k in names},indent=2))
if __name__=='__main__':
    with futures.ThreadPoolExecutor(2) as pool: list(pool.map(fetch,MODELS))
