from src.clean import *
from src.analysis import eda
out=Path('data/processed/v1')
rows=read(out/'records.json')
byid={r['id']:r for r in rows if r['source']=='linkedin_jobs'}
t=next(t for t in approved() if t['source']=='linkedin_jobs')
with open(t['file'],encoding='utf8',newline='') as f:
    for r in csv.DictReader(f):
        uid=hashstr(t['source']+':'+r['job_id'])
        if uid in byid:
            byid[uid].update(date=listed_date(r['original_listed_time']),remote=r['remote_allowed'] in ('1','1.0'))
require(all(r['date'] for r in byid.values()),'Missing date')
save(out/'records.json',rows)
eda(out)
