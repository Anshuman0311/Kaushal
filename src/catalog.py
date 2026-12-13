import sqlite3,statistics
from collections import Counter,defaultdict
from .common import *
cfg=read('config/scoring.yaml')
generic={'Communication','Microsoft Office','Problem solving','Teamwork','Leadership','Documentation','Training','Scheduling','Design','Research','Writing','Reporting','PowerPoint'}
def card(title,rows):
    frequency=Counter()
    demand=Counter()
    groups=defaultdict(list)
    for r in rows:
        groups[r['source'],r['market']].append(r)
        for s in r['skills']:
            frequency[s]+=1
            demand[s]+={'required':1.5,'preferred':1.2}.get(r['requirements'].get(s),1)*(.35 if s in generic else 1)
    selected=[k for k,v in demand.most_common() if frequency[k]>=2][:10]
    evidence=[]
    for (source,market),jobs in groups.items():
        periods=sorted(r['date'] for r in jobs if r['date'])
        companies=Counter(r['company'] for r in jobs if r['company'])
        pay=defaultdict(list)
        for r in jobs:
            if r['pay']:
                currency,period,value=r['pay']
                pay[currency,period].append(value)
        salaries=[]
        for (currency,period),values in pay.items():
            if len(values)>=cfg['min_salary']:
                salaries.append(dict(currency=currency,unit=period,n=len(values),quartiles=[round(x,2) for x in statistics.quantiles(values,n=4,method='inclusive')]))
        evidence.append(dict(source=source,market=market,period=[periods[0],periods[-1]] if periods else [],n=len(jobs),employers=companies.most_common(4),salary=salaries,missing=sum(not j['pay'] for j in jobs)))
    return dict(title=title,n=len(rows),weights={s:round(demand[s],3) for s in selected},counts={s:frequency[s] for s in selected},sources=evidence)

def catalog(out):
    require(read(out/'inputs.json')==approved(),'Mapping changed')
    rows=read(out/'records.json')
    grouped=defaultdict(list)
    for r in rows:
        if r['kind']=='job' and r['role'] and r['date'] and r['market'] in ('US','India'):
            grouped[r['role']].append(r)
    tmp=out/'catalog.tmp'
    db=sqlite3.connect(tmp)
    db.executescript('PRAGMA foreign_keys=ON; CREATE TABLE roles(title TEXT PRIMARY KEY,card TEXT NOT NULL); CREATE TABLE jobs(id TEXT PRIMARY KEY,title TEXT REFERENCES roles(title),payload TEXT NOT NULL); CREATE TABLE metadata(version TEXT PRIMARY KEY, checksum TEXT);')
    db.execute('INSERT INTO metadata VALUES (?,?)',(out.name,digest(out/'records.json')))
    cards=[]
    for title,jobs in sorted(grouped.items()):
        c=card(title,jobs)
        if len(jobs)<3 or len(c['weights'])<2: continue
        cards.append(c)
        db.execute('INSERT INTO roles VALUES (?,?)',(title,json.dumps(c)))
        db.executemany('INSERT INTO jobs VALUES (?,?,?)',[(j['id'],title,json.dumps(j)) for j in jobs])
    require(cards and not db.execute('PRAGMA foreign_key_check').fetchall(),'Catalog integrity')
    db.commit()
    db.close()
    tmp.replace(out/'catalog.db')
    save(out/'roles.json',cards)
    print(len(cards),sum(c['n'] for c in cards))

