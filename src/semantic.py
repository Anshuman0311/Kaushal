from .common import *
import time,collections
import numpy as np
cfg=read('config/evaluation.yaml')
revision=Path('config/revision.txt').read_text().strip()

def windows(tokens,width,overlap):
    require(width>overlap>=0,'Invalid model limit')
    for i in range(0,len(tokens),width-overlap):
        yield i,tokens[i:i+width]
        if i+width>=len(tokens): break

def documents(rows,all_rows=True):
    # Profile fragments contain only taxonomy values. Roles and category labels are withheld.
    for r in rows:
        if all_rows or r['kind']=='resume' or r['role']:
            yield r

def corpus(out):
    path=out/'combined.jsonl'
    if not path.exists():
        yield from documents(read(out/'records.json'),out.name!='v1')
        return
    require(digest(path)==read(out/'combined_flow.json')['sha256'],'Combined file changed')
    with path.open(encoding='utf8') as stream:
        for line in stream:
            row=json.loads(line)
            yield {k:row[k] for k in ('id','kind','source','skills','sections') if k in row}

def embed(out,limit=None,resume=False):
    import torch
    from sentence_transformers import SentenceTransformer
    start=time.monotonic()
    torch.set_num_threads(5)
    path=Path('models')/revision
    model=SentenceTransformer(str(path.resolve()),device='cpu',local_files_only=True)
    tokenizer=model.tokenizer
    width=min(model.max_seq_length-tokenizer.num_special_tokens_to_add(False),cfg['window'])
    records=list(corpus(out))
    if limit:
        # Round-robin pilot avoids selecting only the first source.
        from itertools import zip_longest
        groups_by_source=collections.defaultdict(list)
        for r in records: groups_by_source[r['source']].append(r)
        records=[r for group in zip_longest(*groups_by_source.values()) for r in group if r][:limit]
    require(records,'No records')
    chunks=[]
    unique={}
    for row in records:
        sections=row.get('sections',{'skills':row['skills']})
        covered=set(s for v in sections.values() for s in v)
        if missing:=sorted(set(row['skills'])-covered): sections['additional']=missing
        for name,terms in sections.items():
            ids=tokenizer.encode(', '.join(terms),add_special_tokens=False)
            for offset,window in windows(ids,width,cfg['overlap']):
                key=hashstr(revision+'-v1-'+str(window))
                unique[key]=window
                chunks.append(dict(id=row['id'],section=name,start=offset,length=len(window),key=key))
    cache=Path('models/cache')/revision
    cache.mkdir(exist_ok=True,parents=True)
    vectors={}
    keys=list(unique)
    print('Unique chunks',len(keys),flush=True)
    for i in range(0,len(keys),64):
        if i%6400==0: print(i,'of',len(keys),flush=True)
        batch=keys[i:i+64]
        p=cache/(hashstr(''.join(batch))+'.npy')
        if resume and p.exists(): matrix=np.load(p)
        else:
            # Some fast tokenizers expose no post-processor through this helper.
            sequences=[[tokenizer.cls_token_id]+unique[k]+[tokenizer.sep_token_id] for k in batch]
            padded=tokenizer.pad({'input_ids':sequences},return_tensors='pt')
            require(padded['input_ids'].shape[1]<=model.max_seq_length,'Truncation')
            with torch.inference_mode():
                vec=model(dict(padded))['sentence_embedding']
                matrix=torch.nn.functional.normalize(vec,dim=1).cpu().numpy()
            with p.with_suffix('.tmp').open('wb') as f: np.save(f,matrix)
            p.with_suffix('.tmp').replace(p)
        require(matrix.shape==(len(batch),384) and np.isfinite(matrix).all() and np.allclose(np.linalg.norm(matrix,axis=1),1,atol=.001),'Invalid embeddings')
        vectors.update(zip(batch,matrix))
    groups=collections.defaultdict(list)
    for j,c in enumerate(chunks):
        c['row']=j
        groups[c['id']].append(vectors[c['key']])
    require(list(groups)==[r['id'] for r in records],'ID alignment')
    pooled=np.stack([np.mean(v,axis=0) for v in groups.values()])
    pooled/=np.linalg.norm(pooled,axis=1,keepdims=True)
    require(np.isfinite(pooled).all(),'Nonfinite pooling')
    target=out/('pilot' if limit else 'semantic')
    target.mkdir(exist_ok=True,parents=True)
    with (target/'vectors.tmp').open('wb') as f:
        np.savez(f,docs=pooled,chunks=np.stack([vectors[c['key']] for c in chunks]))
    (target/'vectors.tmp').replace(target/'vectors.npz')
    save(target/'chunks.json',chunks)
    manifest=dict(combined=digest(out/'combined.jsonl') if (out/'combined.jsonl').exists() else None,by_source=dict(collections.Counter(r['source'] for r in records)),ids=list(groups),revision=revision,weights=digest(path/'model.safetensors'),seconds=round(time.monotonic()-start,2),limit=model.max_seq_length,window=width,n=len(groups),chunks=len(chunks),sha256=digest(target/'vectors.npz'),records=digest(out/'records.json'))
    save(target/'manifest.json',manifest)
    print({k:v for k,v in manifest.items() if k!='ids'})


