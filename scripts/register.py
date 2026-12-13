from src.common import *
sources=read('config/sources.json')
inventory=read(meta/'inventory.json')
rights={}
tables=[]
for s,(license,v,origin) in zip(sources,[
 ('CC0','1','LiveCareer resume collection'),('unknown',None,'403 forbidden'),('CC BY 4.0','1','Mendeley workbook blocked by browser challenge'),('other',None,'derived labels'),('MIT metadata',None,'upstream unclear'),('CC BY-SA 4.0','13','LinkedIn historical postings'),('CC BY-NC-SA 4.0','1','Naukri historical listings')],strict=True):
    key=s['id']
    url={'kaggle':'https://www.kaggle.com/datasets/','hf':'https://huggingface.co/datasets/','manual':''}[s['kind']]+s['ref']
    mapping={'kaggle_resume':('Resume.csv','ID','Resume_str','Category'),'linkedin_jobs':('postings.csv','job_id','description','title'),'naukri_jobs':('naukri_com-job_sample.csv','uniq_id','jobdescription','jobtitle')}.get(key)
    rights[key]=dict(url=url,publisher=s['ref'].split('/')[0] if s['kind']!='manual' else 'Mendeley Data',license=license,provider_version=v,origin=origin,reviewer='Codex metadata review',checked=utc(),decision='local aggregate only' if mapping else 'excluded',limitations='No raw redistribution. Local noncommercial academic analysis only. Upstream rights not independently certified. Original retrieval time unknown.')
    if mapping:
        name,pk,body,title=mapping
        f,=[f for item in inventory if item['id']==key for f in item['inventory'] if Path(f['path']).name==name]
        tables.append(dict(source=key,kind='resume' if key=='kaggle_resume' else 'job',file=Path(f['path']).as_posix(),key=pk,text=body,title=title,sha256=f['sha256']))
save(meta/'licenses.json',rights)
save('config/approved_tables.json',tables)
approved()
