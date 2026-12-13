import csv,re,collections,itertools
from .common import *
from .features import *
from difflib import SequenceMatcher
from datetime import datetime,timezone

def clean(out,limit=None):
    tables=approved()
    csv.field_size_limit(5000000)
    rows=[]
    counts={}
    lineage={}
    for t in tables:
        source=t['source']
        cv=t['kind']=='resume'
        india=source=='naukri_jobs'
        stats=collections.Counter()
        counts[source]=stats
        seen={}
        keys=set()
        buckets=collections.defaultdict(list)
        with open(t['file'],encoding='utf-8-sig',newline='') as f:
            for n,r in enumerate(itertools.islice(csv.DictReader(f),limit)):
                stats['input']+=1
                key=r[t['key']]
                if not key or key in keys:
                    stats['invalid_key']+=1
                    continue
                keys.add(key)
                uid=hashstr(source+':'+key)
                body=r[t['text']]
                title=r[t['title']]
                if len(body.strip())<50 or not title.strip():
                    stats['short_or_missing']+=1
                    continue
                if not cv:
                    level=r['experience' if india else 'formatted_experience_level']
                    if not entry(title,level,body):
                        stats['outside_entry_filter']+=1
                        continue
                text=normalize(body)
                company='' if cv else r['company' if india else 'company_name'].strip()
                if re.search(r'@|https?://|\d{7}|[<>]',company) or len(company)>95: company=''
                features=skills(text)
                if not features:
                    stats['no_features']+=1
                    continue
                base=normalize(company)+' '+('' if cv else normalize(title))
                signature=hashstr(base+' '+' '.join(text.split()))
                if signature in seen:
                    lineage[uid]=seen[signature]
                    stats['exact']+=1
                    continue
                words=text.split()
                shingles={hash(' '.join(words[i:i+5])) for i in range(len(words)-4)}
                # Deterministic blocking by rare long words, exact Jaccard check
                blocks=[(base,w) for w in sorted(set(words),key=lambda w:(-len(w),w))[:4]]
                group=None
                for block in blocks:
                    for prior,other in buckets[block][-30:]:
                        if len(shingles&other)>=.9*len(shingles|other):
                            group=prior
                            break
                    if group: break
                seen[signature]=group or uid
                if group:
                    lineage[uid]=group
                    stats['near']+=1
                    continue
                for block in blocks: buckets[block].append((uid,shingles))
                item=dict(id=uid,source=source,kind=t['kind'],skills=features,role=title if cv else role(title),length=len(text),text_hash=signature)
                if cv:
                    sections={}
                    parts=re.split(r'\b(experience|education|skills|projects|summary|certifications)\b',text)
                    for section,content in zip(['other']+parts[1::2],parts[::2]):
                        sections.setdefault(section,set()).update(skills(content))
                    item['sections']={k:sorted(v) for k,v in sections.items() if v}
                else:
                    if india:
                        date=r['postdate'][:10]
                        loc=r['joblocation_address']
                        market='India' if re.search(r'\b(delhi|mumbai|bangalore|bengaluru|gurgaon|pune|noida|chennai|hyderabad|kolkata|india|gurugram|ahmedabad|kochi|jaipur|chandigarh)\b',loc,re.I) else 'Other / unspecified'
                        pay=naukri_salary(r['payrate'])
                    else:
                        date=listed_date(r['original_listed_time'])
                        loc=r['location']
                        market='US' if re.search(r', [A-Z]{2}$|United States$',loc) else 'Other / unspecified'
                        pay=salary(r['min_salary'],r['max_salary'],r['pay_period'],r['currency'])
                    item['requirements']={}
                    for m in match_skill.finditer(text):
                        k=aliases[m.group()]
                        context=text[max(0,m.start()-65):m.end()+25]
                        kind='preferred' if 'prefer' in context else 'required' if 'requir' in context or 'must' in context else 'mentioned'
                        if k not in item['requirements'] or kind=='required':
                            item['requirements'][k]=kind
                    item.update(company=company,market=market,date=date,pay=pay,remote=not india and r['remote_allowed'] in ('1','1.0'),level=level)
                rows.append(item)
                stats['retained']+=1
        require(stats['input']==sum(stats.values())-stats['input'],'Accounting failure')
        print(source,dict(stats),flush=True)
    require(len({r['id'] for r in rows})==len(rows),'Duplicate IDs')
    save(out/'records.json',rows)
    save(out/'lineage.json',lineage)
    save(out/'quality.json',counts)
    save(out/'inputs.json',tables)


def listed_date(value):
    return datetime.fromtimestamp(float(value)/1000,timezone.utc).date().isoformat() if value else ''
