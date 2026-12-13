import time,statistics,psutil
from application.backend.main import *
p=Profile(skills='SQL, Excel, Statistics, Python',projects='SQL reporting')
engine.rank(p)
times=[]
for _ in range(30):
    start=time.perf_counter()
    engine.rank(p)
    times.append((time.perf_counter()-start)*1000)
result=dict(n=len(times),median_ms=statistics.median(times),max_ms=max(times),rss_bytes=psutil.Process().memory_info().rss,version=out.name)
save('reports/performance.json',result)
print(result)
save(meta/'manifest.json',dict(utc=utc(),version=out.name,artifacts={p.relative_to(out).as_posix():digest(p) for p in out.rglob('*') if p.is_file()}))
