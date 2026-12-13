"""Minimized, flat, private local export of the complete analytical population."""
import csv,json
from pathlib import Path
from collections import Counter
from src.common import read,digest,require
from src.features import aliases
def export(out):
    f=read(out/'combined_flow.json')
    require(digest(out/'combined.jsonl')==f['sha256'],'Combined input changed')
    allowed=set(aliases.values())
    seen=set()
    counts=Counter()
    subset={r['id'] for r in read(out/'records.json')}
    tmp=out/'combined.csv.tmp'
    with (out/'combined.jsonl').open(encoding='utf8') as src,tmp.open('w',encoding='utf-8-sig',newline='') as dst:
        writer=csv.writer(dst)
        writer.writerow(['record_id','document_type','source','career_sample','resume_category','mapped_job_role',
            'posting_date','market','normalized_characters','skill_count','skills','required_context','preferred_context',
            'pay_currency','pay_unit','advertised_midpoint'])
        for line in src:
            r=json.loads(line)
            require(r['id'] not in seen and set(r['skills'])<=allowed and (r['id'] in subset)==r['career_sample'],'Invalid row')
            seen.add(r['id'])
            counts[r['kind']]+=1
            cv=r['kind']=='resume'
            writer.writerow([r['id'],r['kind'],r['source'],int(r['career_sample']),r['role'] if cv else '',None if cv else r['role'],
                 r.get('date'),r.get('market'),r['length'],len(r['skills']),' | '.join(r['skills']),
                 *[' | '.join(s for s,v in r.get('requirements',{}).items() if v==k) for k in ['required','preferred']],
                 *(r.get('pay') or [None]*3)])
    lineage=read(out/'combined_lineage.json')
    require(set(lineage.values())<=seen and seen.isdisjoint(lineage) and subset<=seen,'Broken lineage')
    require(len(seen)==f['counts']['retained'] and len(lineage)==f['counts']['near']+f['counts']['exact'],'Missing rows')
    with tmp.open(encoding='utf-8-sig',newline='') as stream:
        require(sum(1 for row in csv.DictReader(stream) if len(row)==16)==len(seen),'Export size mismatch')
    tmp.replace(out/'combined.csv')
    print(counts,len(seen),'verified')
if __name__=='__main__':export(Path('data/processed/v3'))

