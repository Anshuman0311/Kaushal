"""Recompute pooled totals directly from the CSV, then verify all public aggregate exports."""
import base64, csv, io, itertools, json, zipfile
from collections import Counter
from pathlib import Path
from pypdf import PdfReader
from src.common import read,require,digest

out=Path('data/processed/v3')
stats=read(out/'joint.json')
record=stats['corpus'][0]
words=Counter()
pairs=Counter()
kinds=Counter()
years=Counter()
with (out/'combined.csv').open(encoding='utf-8-sig',newline='') as f:
    for row in csv.DictReader(f):
        terms=sorted(set(row['skills'].split(' | ')))
        words.update(terms)
        pairs.update(itertools.combinations(terms,2))
        kinds[row['document_type']]+=1
        years[row['posting_date'][:4] or 'Unknown']+=1
require(kinds==dict(job=record['jobs'],resume=record['resumes']),'Document count drift')
require(dict(words)=={r['skill']:r['count'] for r in stats['combined_skills']},'Skill count drift')
require(dict(years)=={r['year']:r['n'] for r in stats['combined_years']},'Date count drift')
require({k:v for k,v in pairs.items() if v>=5}=={(r['first'],r['second']):r['count'] for r in stats['combined_pairs']},'Pair count drift')
pdf=Path('output/pdf/career_discovery_analysis.pdf')
bundle=Path('output/pdf/aggregate_tables.zip')
payload=json.loads(Path('application/frontend/study.ts').read_text(encoding='utf8').split('export default ',1)[1])
require(payload['combined']==digest(out/'combined.jsonl'),'Stale report')
for k,v in stats.items():
    require(payload['tables'][k]==v,'Stale dashboard table')
for k,v in [('pdf',pdf),('zip',bundle)]:
    require(base64.b64decode(payload['downloads'][k])==v.read_bytes(),'Download drift')
with zipfile.ZipFile(bundle) as z:
    require(len(z.infolist())==len(payload['tables'])==23 and z.testzip() is None,'Archive error')
    for k,rows in payload['tables'].items():
        exported=list(csv.DictReader(io.StringIO(z.read(k+'.csv').decode('utf-8-sig'))))
        require(exported==[{key:str(value) for key,value in row.items()} for row in rows],'CSV mismatch: '+k)
reader=PdfReader(pdf)
require(len(reader.pages)==17 and '123,481' in reader.pages[0].extract_text(),'PDF failed')
print('Validated',record['retained'],'rows,',len(words),'skills,',len(stats['combined_pairs']),'pairs, 23 CSV tables, dashboard payload and 17 PDF pages')

