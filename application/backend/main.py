import subprocess,sys,time,uuid,os
from collections import deque
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import FileResponse,JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.concurrency import run_in_threadpool
from src.recommendation import *

out=Path('data/processed')/os.environ.get('CATALOG_VERSION','v3')
engine=Engine(out)
app=FastAPI(title='Kaushal',version='1.0')
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
requests=deque()
frontend=Path('application/frontend')
summary=read(out/'summary.json')
def envelope(**data):
    return dict(schema_version=1,catalog=out.name,timestamp=utc(),scoring_model='combined coverage v3',dataset=dict(records=engine.corpus_size,resumes=engine.stats.total,postings=engine.corpus_size-engine.stats.total,catalog_postings=summary['postings']),**data)

@app.middleware('http')
async def controls(request:Request,call_next):
    if request.method=='POST':
        now=time.monotonic()
        while requests and now-requests[0]>60: requests.popleft()
        if len(requests)>=90: return JSONResponse({'detail':'Try again in one minute'},429)
        requests.append(now)
        if request.headers.get('origin') not in (None,str(request.base_url).rstrip('/')): return JSONResponse({},403)
        size=request.headers.get('content-length','')
        if not size.isdigit() or int(size)>(4000000 if request.url.path=='/profiles/parse' else 64000):
            return JSONResponse({'detail':'Request exceeds size limit'},413)
    response=await call_next(request)
    response.headers.update({'Cache-Control':'no-store','X-Request-ID':uuid.uuid4().hex,'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'})
    if request.url.path=='/': response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self' http://localhost:* http://127.0.0.1:*; object-src 'none'"
    return response

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    return JSONResponse({'detail':'Check field lengths and market selection.'},422)

@app.get('/')
def index(): return FileResponse(frontend/'index.html')
@app.get('/app.js')
def js(): return FileResponse(frontend/'app.js',media_type='text/javascript')
@app.get('/style.css')
def css(): return FileResponse(frontend/'style.css',media_type='text/css')
@app.get('/health')
def health(): return envelope(ok=True)
@app.get('/research/summary')
def research(): return envelope(**summary)
@app.get('/catalog/roles')
def roles(): return envelope(roles=[c for c,j in engine.filtered().values()])
@app.get('/catalog/roles/{title}')
def detail(title:str):
    if title not in engine.filtered(): raise HTTPException(404,'Unknown role')
    return envelope(role=engine.filtered()[title][0])

@app.post('/profiles/parse')
async def parse(request:Request):
    raw=await request.body()
    mime=request.headers.get('content-type','')
    if not ((mime=='application/pdf' and raw.startswith(b'%PDF-')) or (mime=='application/vnd.openxmlformats-officedocument.wordprocessingml.document' and raw.startswith(b'PK'))):
        raise HTTPException(400,'Choose a PDF or DOCX file.')
    try:
        proc=await run_in_threadpool(subprocess.run,[sys.executable,'-m','application.backend.parser'],input=raw,capture_output=True,timeout=10,check=True)
        return envelope(skills=json.loads(proc.stdout))
    except (subprocess.SubprocessError,ValueError):
        raise HTTPException(422,'Could not read this file. Try manual entry or a text-based document.')

@app.post('/recommendations')
@app.post('/simulate')
@app.post('/roadmap')
def recommend(p:Profile)->dict:
    return envelope(**engine.rank(p))
@app.post('/benchmark')
def compare(p:Profile)->dict:
    ranked=engine.rank(p)
    return envelope(**benchmark(None),reference=ranked['reference'],roles=[dict(title=c['title'],reference=c['reference']) for c in ranked['roles']])




