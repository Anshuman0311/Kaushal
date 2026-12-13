from .common import *
from collections import Counter,defaultdict
from itertools import combinations

def eda(out):
    rows=read(out/'records.json')
    report={'flow':read(out/'quality.json'),'groups':{},'markets':{},'categories':{},'mapped':{}}
    frequencies={}
    for kind in ('resume','job'):
        group=[r for r in rows if r['kind']==kind]
        n=len(group)
        require(n>0,'Empty partition')
        freq=Counter(s for r in group for s in r['skills'])
        pairs=Counter(' / '.join(pair) for r in group for pair in combinations(r['skills'],2))
        frequencies[kind]={k:v/n for k,v in freq.items()}
        report['groups'][kind]=dict(n=n,skills=dict(freq.most_common()),pairs=dict(pairs.most_common(30)),median_chars=sorted(r['length'] for r in group)[n//2])
        if kind=='resume':
            report['categories']=dict(Counter(r['role'] for r in group))
        else:
            report['markets']=dict(Counter(r['market'] for r in group))
            report['mapped']=dict(Counter(r['role'] or 'Unmapped' for r in group).most_common())
            report['year']=dict(Counter(r['date'][:4] or 'unknown' for r in group))
            report['salary_observed']=sum(bool(r['pay']) for r in group)
    report['gaps_pp']={k:round(100*(v-frequencies['resume'].get(k,0)),2) for k,v in frequencies['job'].items()}
    save(out/'eda.json',report)
    print(report['mapped'])
    print(report['year'],report['markets'])
