"""One record-weighted study of all documents, with no source-specific fitting."""
import json
from collections import Counter
from itertools import combinations
import numpy as np
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score
from threadpoolctl import threadpool_limits
from .common import read, save, require, digest, hashstr

def toplist(counts,n,threshold=1):
    return [dict(skill=s,count=v,percent=round(v*100/n,4)) for s,v in counts.most_common() if v>=threshold]

def joint(out,seed=42):
    flow=read(out/'combined_flow.json')
    manifest=read(out/'semantic/manifest.json')
    require(flow['sha256']==manifest['combined']==digest(out/'combined.jsonl'),'Dataset drift')
    require(digest(out/'semantic/vectors.npz')==manifest['sha256'],'Vector drift')
    counts=Counter()
    pairs=Counter()
    kinds=Counter()
    years=Counter()
    terms=[]
    ids=[]
    lengths=[]
    widths=[]
    for line in (out/'combined.jsonl').open(encoding='utf8'):
        row=json.loads(line)
        ids.append(row['id'])
        words=tuple(sorted(set(row['skills'])))
        require(words,'Blank terms')
        terms.append(words)
        counts.update(words)
        pairs.update(combinations(words,2))
        kinds[row['kind']]+=1
        years[row.get('date','')[:4] or 'Unknown']+=1
        lengths.append(row['length'])
        widths.append(len(words))
    n=len(ids)
    require(n==len(set(ids))==flow['counts']['retained'] and ids==manifest['ids'],'Combined alignment')
    x=np.load(out/'semantic/vectors.npz')['docs']
    require(x.shape==(n,384) and np.allclose(np.linalg.norm(x,axis=1),1,atol=.001),'Invalid vectors')
    summary=dict(**flow['counts'],resumes=kinds['resume'],jobs=kinds['job'],across_sources=flow['across_sources'],
        vocabulary=len(counts),median_chars=float(np.median(lengths)),median_skills=float(np.median(widths)),
        p25=float(np.percentile(widths,25)),p75=float(np.percentile(widths,75)),seed=seed,
        career_sample=sum(v['retained'] for v in read(out/'quality.json').values()))
    cooccurrence=[dict(first=a,second=b,count=c,percent=round(c*100/n,4),
        lift=round(c*n/(counts[a]*counts[b]),4),conditional=round(c*100/counts[a],4))
        for (a,b),c in pairs.most_common() if c>=5]
    dist=Counter(min(w,15) for w in widths)
    tables=dict(corpus=[summary],combined_skills=toplist(counts,n),combined_pairs=cooccurrence,
                combined_years=[dict(year=k,n=v) for k,v in sorted(years.items())],
                skill_counts=[dict(terms=k,n=dist[k]) for k in range(1,16)])
    # Generalization check: hide one skill, keeping identical skill sets on one side of the split.
    # Predefine the minimum input length and hash seed, without using label, source or job type.
    marginal=Counter()
    adjacent=Counter()
    tests=[]
    training=0
    for words,uid in zip(terms,ids):
        if int(hashstr('|'.join(words))[:8],16)%10<2:
            if len(words)>=3:
                target=words[int(hashstr(str(seed)+uid)[:8],16)%len(words)]
                tests.append((target,tuple(w for w in words if w!=target)))
        else:
            marginal.update(words)
            adjacent.update(combinations(words,2))
            training+=1
    require(tests and training,'No eligible evaluation records')
    vocab=sorted(marginal)
    pos={v:i for i,v in enumerate(vocab)}
    freq=np.array([marginal[s] for s in vocab],dtype=float)
    matrix=np.zeros((len(vocab)+1,len(vocab)))
    for (a,b),c in adjacent.items():
        matrix[pos[a],pos[b]]=c/marginal[a]
        matrix[pos[b],pos[a]]=c/marginal[b]
    ranks=[[],[]]
    cache={}
    for answer,given in tests:
        if given not in cache:
            ix=[pos[w] for w in given if w in pos]
            scores=matrix[ix].sum(axis=0) if ix else freq.copy()
            order=[]
            for a in (freq.copy(),scores):
                a[ix]=-1
                order.append(np.argsort(-a,kind='stable')[:5].tolist())
            cache[given]=order
        key=pos.get(answer,-1)
        for a,order in zip(ranks,cache[given]):
            a.append(order.index(key)+1 if key in order else 0)
    tables['masked_test']=[dict(method=label,training=training,held_out=n-training,eligible=len(tests),
         hits=sum(r>0 for r in ranks_),top1=round(100*ranks_.count(1)/len(tests),3),
         top5=round(100*sum(r>0 for r in ranks_)/len(tests),3))
         for ranks_,label in zip(ranks,['Frequency','Co-occurrence'])]
    # Every record has weight one. A common sample is used only for the silhouette diagnostic.
    sample=np.random.default_rng(seed).choice(n,min(n,3000),replace=False)
    trials=[]
    clusters=[]
    with threadpool_limits(4):
        for k in (8,16,24):
            a,b=[MiniBatchKMeans(k,random_state=r,n_init=3,batch_size=2048,max_iter=60).fit_predict(x) for r in (seed,seed+1)]
            trials.append(dict(k=k,diagnostic_n=len(sample),silhouette=round(float(silhouette_score(x[sample],a[sample],metric='cosine')),4),
                stability=round(float(adjusted_rand_score(a,b)),4)))
            for i in range(k):
                ix=np.flatnonzero(a==i)
                top=Counter(s for j in ix for s in terms[j]).most_common(4)
                clusters.append(dict(k=k,cluster=i+1,n=len(ix),terms=', '.join(f'{s} ({c})' for s,c in top)))
            print(trials[-1],flush=True)
    tables.update(pooled_trials=trials,pooled_clusters=clusters)
    save(out/'joint.json',tables)
    print(summary,tables['masked_test'],flush=True)

