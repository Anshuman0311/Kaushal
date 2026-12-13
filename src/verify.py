from .common import *
import csv,platform,sys,time
def verify():
    import psutil
    start=time.monotonic()
    save(meta/'environment.json',dict(root=str(ROOT),python=sys.version,cpu=platform.processor(),threads=os.cpu_count(),ram=psutil.virtual_memory().total,free=psutil.disk_usage('.').free,device='cpu',utc=utc()))
    inventory=read(meta/'inventory.json')
    files=[f for s in inventory for f in s.get('inventory',[])]
    for f in files:
        p=Path(f['path'])
        require(p.stat().st_size==f['bytes']>0 and digest(p)==f['sha256'],'Inventory mismatch')
    require(len(files)==sum(p.is_file() for p in Path('data/raw').rglob('*')),'Unexpected files')
    csv.field_size_limit(5000000)
    counts={}
    for s in read(meta/'schemas.json'):
        with open(s['file'],encoding='utf-8-sig',newline='') as f:
            rows=csv.reader(f,strict=True)
            require(next(rows)==s['columns'],'Schema drift')
            n=0
            for row in rows:
                require(len(row)==len(s['columns']),'Malformed record')
                n+=1
            require(n==s['rows'],'Count drift')
            counts[Path(s['file']).name]=n
    result=dict(verified_files=len(files),rows=counts,seconds=time.monotonic()-start,utc=utc())
    save(meta/'verification.json',result)
    print(result)
if __name__=='__main__': verify()
