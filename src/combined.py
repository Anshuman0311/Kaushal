"""Concatenate the three aligned raw tables, then clean the single frame."""
import csv, itertools, re, zlib, json, hashlib
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from array import array
from .common import approved, require, save, hashstr, digest
from .features import entry, skills, normalize, aliases, match_skill, salary, naukri_salary, role
from .clean import listed_date

COLUMNS='source kind key title body level company location date pay'.split()+['remote']

def aligned(t,limit):
    """Schema alignment only. Compression is lossless and keeps the raw text in memory."""
    with open(t['file'],encoding='utf-8-sig',newline='') as f:
        for r in itertools.islice(csv.DictReader(f),limit):
            yield (t['source'],t['kind'],r[t['key']],r[t['title']],zlib.compress(r[t['text']].encode(),1),
                   r.get('experience','') if t['source']=='naukri_jobs' else r.get('formatted_experience_level',''),
                   r.get('company',r.get('company_name','')),r.get('joblocation_address',r.get('location','')),
                   r.get('postdate',r.get('original_listed_time','')),
                   r.get('payrate','') if t['source']=='naukri_jobs' else (r.get('min_salary'),r.get('max_salary'),r.get('pay_period'),r.get('currency')),
                   r.get('remote_allowed',''))

def unpack(body):return zlib.decompress(body).decode()

def transform(rec):
    source,kind,key,title,body,level,company,loc,date,pay,remote=rec
    raw=unpack(body)
    cv=kind=='resume'
    active=cv or entry(title,level,raw)
    if not key:return source,active,'invalid_key'
    if len(raw.strip())<50 or not title.strip():return source,active,'short_or_missing'
    text=normalize(raw)
    terms=skills(text)
    if not terms:return source,active,'no_features'
    if re.search(r'@|https?://|\d{7}|[<>]',company) or len(company)>95:company=''
    base=normalize(company)+' '+('' if cv else normalize(title))
    words=text.split()
    signature=hashstr(base+' '+' '.join(words))
    blocks=tuple(hashstr(base+'|'+w)[:20] for w in sorted(set(words),key=lambda w:(-len(w),w))[:4])
    shingles=array('I',set(zlib.crc32(' '.join(words[i:i+5]).encode()) for i in range(len(words)-4))).tobytes()
    item=dict(id=hashstr(source+':'+key),source=source,kind=kind,skills=terms,role=title if cv else role(title),
              length=len(text),text_hash=signature)
    if cv:
        sections=defaultdict(set)
        parts=re.split(r'\b(experience|education|skills|projects|summary|certifications)\b',text)
        for section,content in zip(['other']+parts[1::2],parts[::2]):
            sections[section].update(skills(content))
        item['sections']={k:sorted(v) for k,v in sections.items() if v}
    else:
        if source=='naukri_jobs':
            date=date[:10]
            market='India' if re.search(r'\b(delhi|mumbai|bangalore|bengaluru|gurgaon|pune|noida|chennai|hyderabad|kolkata|india|gurugram|ahmedabad|kochi|jaipur|chandigarh)\b',loc,re.I) else 'Other / unspecified'
            pay=naukri_salary(pay)
        else:
            date=listed_date(date)
            market='US' if re.search(r', [A-Z]{2}$|United States$',loc) else 'Other / unspecified'
            pay=salary(*pay)
        context={}
        for m in match_skill.finditer(text):
            k=aliases[m.group()]
            window=text[max(0,m.start()-65):m.end()+25]
            flag='preferred' if 'prefer' in window else 'required' if 'requir' in window or 'must' in window else 'mentioned'
            if k not in context or flag=='required':context[k]=flag
        item.update(company=company.strip(),date=date,market=market,pay=pay,requirements=context,
                    remote=remote in ('1','1.0'),level=level)
    return source,active,(item,blocks,shingles)

def clean(out,limit=None):
    import pandas as pd
    tables=approved()
    require({t['source'] for t in tables}=={'kaggle_resume','linkedin_jobs','naukri_jobs'},'Missing primary source')
    csv.field_size_limit(5000000)
    frame=pd.concat([pd.DataFrame.from_records(aligned(t,limit),columns=COLUMNS) for t in tables],ignore_index=True)
    print('Concatenated',len(frame),'rows',flush=True)
    require(not frame.duplicated(['source','key']).any(),'Duplicate raw source key')
    out.mkdir(parents=True,exist_ok=True)
    stats={t['source']:Counter() for t in tables}
    total=Counter(input=len(frame))
    # Two views of the same rows. Process entry candidates first to retain the
    # eligible representative when duplicate ads span several seniority labels.
    pool=[]
    with ProcessPoolExecutor(max_workers=4) as workers:
        it=frame.itertuples(index=False,name=None)
        while batch:=list(itertools.islice(it,2500)):
            for source,active,result in workers.map(transform,batch,chunksize=50):
                stats[source]['input']+=1
                if not active:stats[source]['outside_entry_filter']+=1
                if isinstance(result,str):
                    total[result]+=1
                    if active:stats[source][result]+=1
                else:pool.append((active,*result))
            if sum(v['input'] for v in stats.values())%25000==0:print('Processed',sum(v['input'] for v in stats.values()),flush=True)
    del frame
    pool.sort(key=lambda row:not row[0])
    exact={}
    buckets=defaultdict(list)
    lineage={}
    active_lineage={}
    active_rows=[]
    retained={}
    crossed=0
    with (out/'combined.jsonl').open('w',encoding='utf8') as f:
        for active,item,blocks,packed in pool:
            uid=item['id']
            source=item['source']
            signature=item['text_hash']
            prior=exact.get(signature)
            reason='exact'
            if not prior:
                reason='near'
                shingles=None
                checked=set()
                for block in blocks:
                    for other,blob in buckets[block][-30:]:
                        if other in checked or min(len(blob),len(packed))<.9*max(len(blob),len(packed)):continue
                        checked.add(other)
                        if shingles is None:shingles=set(array('I',packed))
                        match=set(array('I',blob))
                        if shingles and len(shingles&match)>=.9*len(shingles|match):
                            prior=other
                            break
                    if prior:break
            exact[signature]=prior or uid
            if prior:
                crossed+=int(retained[prior]!=source)
                lineage[uid]=prior
                total[reason]+=1
                if active:
                    active_lineage[uid]=prior
                    stats[source][reason]+=1
                continue
            for block in blocks:buckets[block].append((uid,packed))
            retained[uid]=source
            total['retained']+=1
            f.write(json.dumps(dict(item,career_sample=active),ensure_ascii=False,separators=(',',':'))+'\n')
            if active:
                stats[source]['retained']+=1
                active_rows.append(item)
    for counts in [total,*stats.values()]:
        require(counts['input']==sum(counts.values())-counts['input'],'Reconciliation failed')
    require(len(retained)==total['retained'] and set(lineage.values())<=retained.keys(),'Lineage error')
    save(out/'combined_flow.json',dict(counts=total,across_sources=crossed,sha256=digest(out/'combined.jsonl')))
    save(out/'combined_lineage.json',lineage)
    save(out/'records.json',active_rows)
    save(out/'lineage.json',active_lineage)
    save(out/'quality.json',stats)
    save(out/'inputs.json',tables)
    print(total,stats,flush=True)


