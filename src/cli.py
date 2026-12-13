import argparse,time,re,subprocess,sys
from .common import *
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['verify','clean','eda','embed','evaluate','catalog','joint','test'])
    parser.add_argument('--run-id',default='v3')
    parser.add_argument('--limit',type=int)
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--source')
    parser.add_argument('--force',action='store_true')
    a=parser.parse_args()
    require(re.fullmatch('[A-Za-z0-9_-]+',a.run_id),'Invalid version')
    out=Path('data/processed')/a.run_id
    stage=a.stage
    if a.limit is not None: require(stage in ['clean','embed'] and a.limit>0,'Invalid limit')
    if a.source:
        require(stage=='verify','Source applies to verification only')
        require(a.source in [t['source'] for t in approved()],'Source unapproved')
    if a.dry_run:
        print(stage,out,[t['source'] for t in approved()])
        return
    start=time.monotonic()
    log=dict(command=vars(a),root=str(ROOT),utc=utc(),exit=1)
    try:
        if stage=='verify':
            from .verify import verify
            verify()
            approved()
        elif stage=='test':
            subprocess.run([sys.executable,'-m','pytest','-q'],check=True)
        elif stage=='clean':
            from .combined import clean
            require(not out.exists(),'Choose a new run ID')
            temp=Path('data/interim')/('clean-'+a.run_id)
            require(not temp.exists(),'Existing partial run')
            clean(temp,a.limit)
            out.parent.mkdir(exist_ok=True,parents=True)
            temp.replace(out)
        else:
            require(read(out/'inputs.json')==approved(),'Input drift')
            marker={'eda':'eda.json','embed':'pilot/manifest.json' if a.limit else 'semantic/manifest.json','evaluate':'metrics.json','catalog':'catalog.db','joint':'joint.json'}[stage]
            require(not (out/marker).exists() or a.force,'Existing result. Choose a new run or explicitly force regeneration')
            if stage=='eda':
                from .analysis import eda
                eda(out)
            elif stage=='embed':
                from .semantic import embed
                embed(out,a.limit,a.resume)
            elif stage=='joint':
                from .joint import joint
                joint(out,a.seed)
            elif stage=='evaluate':
                from .evaluation import evaluate
                evaluate(out,a.seed)
            else:
                from .catalog import catalog
                catalog(out)
        log['exit']=0
    except Exception as exc:
        log['error']=type(exc).__name__
        raise
    finally:
        log['seconds']=round(time.monotonic()-start,3)
        with (meta/'commands.jsonl').open('a',encoding='utf8') as f:print(json.dumps(log),file=f)
if __name__=='__main__':main()


