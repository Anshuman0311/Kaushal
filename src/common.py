import hashlib,json,os,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
meta=Path('data/metadata')
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p): return json.loads(Path(p).read_text(encoding='utf8'))
def save(p,x):
    p=Path(p)
    p.parent.mkdir(exist_ok=True,parents=True)
    t=p.with_suffix('.tmp')
    t.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    read(t)
    t.replace(p)
def digest(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def hashstr(s): return hashlib.sha256(s.encode()).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def approved():
    licenses=read(meta/'licenses.json')
    tables=read('config/approved_tables.json')
    require({x['kind'] for x in tables}=={'resume','job'},'Missing mappings')
    for t in tables:
        p=Path(t['file'])
        require(p.resolve().is_relative_to((Path('data/raw')/t['source']).resolve()) and licenses[t['source']]['decision']=='local aggregate only' and digest(p)==t['sha256'],'Unapproved or changed input')
    return tables
