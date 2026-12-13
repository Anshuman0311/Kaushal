"""Extend market.ts using archived national OEWS tables. Requires pandas, xlrd, openpyxl."""
import json,re,io
from pathlib import Path
import pandas as pd
import requests
ROOT=Path(__file__).resolve().parents[1]
F=ROOT/'application/frontend'
archive='https://raw.githubusercontent.com/chapmjs/scm_ols_oews_nat_data_import/40a0e9585681fa510afbb88c8f15cb8431377153/bls_oews_data/'
legacy=dict(zip('132011 436014 131111 413091 172051 152031 439021 131161 172071 271024 131071 151232 172141 292052 172112 291141 252021'.split(),
                '21114 55108 21905 43017 22121 25302 56017 27102 22126 34038 21511 25104 22135 32519 22128 32502 31305'.split()))
aliases={'152051':['152098'],'131082':['131198'],'151253':['151256'],'413091':['413099'],'151243':['151245','151141','151061'],'131161':['193021'],
         '132051':['132098'],'131071':['131078','131071'],'151232':['151150','151151','151041'],
         '151244':['151142','151071'],'291141':['291111'],'151212':['151122','151179'],
         '151252':['151256','151132','151031'],'151254':['151257','151134','151179']}
def table(y):
    prefix='' if y<2003 else 'may' if y<2007 else 'May' if y==2007 else '_M' if y==2008 else 'M'
    suffix='xls' if y<2014 else 'xlsx'
    name=f'national_{prefix}{y}_dl.{suffix}'
    path=ROOT/f'data/interim/us{y}.{suffix}'
    if path.exists(): data=path.read_bytes()
    else:
        r=requests.get(archive+name,timeout=60)
        r.raise_for_status()
        data=r.content
    df=pd.read_excel(io.BytesIO(data),header={1997:37,1998:37,1999:39,2000:38}.get(y,0))
    df.columns=[str(c).lower().strip() for c in df.columns]
    return {str(row.occ_code).replace('.0','').replace('-','').strip():row for row in df.itertuples()},name

def build():
    market=json.loads((F/'market.ts').read_text().split(' = ',1)[1])
    wages=market['wages']
    files={}
    for y in range(1997,2021):
        rows,files[y]=table(y)
        for code,d in wages.items():
            options=[legacy.get(code)] if y<1999 else [code]+aliases.get(code,[])
            for k in options:
                if k not in rows: continue
                row=rows[k]
                try: pay,jobs=int(float(row.a_median)),int(float(row.tot_emp))
                except (ValueError,TypeError): continue
                title=str(getattr(row,'occ_title',getattr(row,'occ_titl',''))).strip()
                d['pay'][str(y)]=pay
                d['jobs'][str(y)]=jobs
                if k!=code: d.setdefault('prior',{})[str(y)]=title
                break
    refs=json.loads((ROOT/'scripts/us_titles.json').read_text(encoding='utf-8-sig'))
    codes=dict(re.findall(r"^'([^']+)':\['([0-9]+)'",(F/'guides.ts').read_text(encoding='utf8'),re.M))
    assert len(refs)==34 and set(codes)==set(refs)
    for title,ref in refs.items():
        series=wages[codes[title]]['pay']
        ref['history']={year:round(ref['pay']*value/series['2025']/100)*100 for year,value in series.items()}
        print(title,min(series),len(series),set(wages[codes[title]].get('prior',{}).values()))
    (F/'us.ts').write_text('export const us = '+json.dumps(dict(roles=refs,wages=wages,archive=archive,files=files),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':build()

