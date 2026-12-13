from .semantic import *
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score,adjusted_rand_score
from threadpoolctl import threadpool_limits

def metrics(order,truth):
    ranks=np.array([list(row).index(y)+1 for row,y in zip(order,truth,strict=True)])
    return dict(n=len(ranks),precision5=np.mean(ranks<=5)/5,recall5=np.mean(ranks<=5),mrr=np.mean(1/ranks),ndcg5=np.mean((ranks<=5)/np.log2(1+ranks)),top1=np.mean(ranks==1))

def evaluate(out,seed=42):
    target=out/'semantic'
    manifest=read(target/'manifest.json')
    rows=list(documents(read(out/'records.json'),out.name!='v1'))
    require(manifest['ids']==[r['id'] for r in corpus(out)] and manifest['records']==digest(out/'records.json') and digest(target/'vectors.npz')==manifest['sha256'],'Stale index')
    idx=[i for i,r in enumerate(rows) if r['kind']=='resume']
    index={uid:i for i,uid in enumerate(manifest['ids'])}
    x=np.load(target/'vectors.npz')['docs'][[index[rows[i]['id']] for i in idx]]
    data=[rows[i] for i in idx]
    labels=np.array([r['role'] for r in data])
    names,y=np.unique(labels,return_inverse=True)
    split=np.array([int(r['text_hash'][:8],16)%100 for r in data])
    train=split<80
    save(out/'split.json',{r['id']:('train' if s<80 else 'dev' if s<90 else 'test') for r,s in zip(data,split)})
    text=np.array([' '.join(s.replace(' ','_') for s in r['skills']) for r in data])
    tf=TfidfVectorizer(ngram_range=(1,2)).fit(text[train])
    vocab=sorted(set(s for r,b in zip(data,train) if b for s in r['skills']))
    binary=np.array([[int(s in r['skills']) for s in vocab] for r in data])
    scores={}
    result={'task':'Resume category retrieval, single source label proxy only','splits':{},'clusters':[]}
    with threadpool_limits(3):
        for method,matrix in [('skills',binary),('tfidf',tf.transform(text).toarray()),('MiniLM',x)]:
            centers=np.stack([matrix[train & (y==i)].mean(0) for i in range(len(names))])
            scores[method]=normalize(matrix)@normalize(centers).T
        scores['hybrid']=.5*scores['skills']+.5*scores['MiniLM']
        for part,mask in [('dev',(split>=80)&(split<90)),('test',split>=90)]:
            result['splits'][part]={key:metrics(np.argsort(-a[mask],axis=1),y[mask]) for key,a in scores.items()}
        for k in [8,16,24]:
            a,b=[KMeans(k,n_init=5,random_state=s).fit_predict(x) for s in [seed,seed+1]]
            result['clusters'].append(dict(k=k,silhouette=float(silhouette_score(x,a,metric='cosine')),stability=adjusted_rand_score(a,b),category_ari=adjusted_rand_score(y,a),groups=[dict(n=int(sum(a==i)),skills=collections.Counter(s for j in np.where(a==i)[0] for s in data[j]['skills']).most_common(5)) for i in range(k)]))
    save(out/'metrics.json',result)
    print(result['splits']['test'])


