"""Rebuild the local research report using only verified v3 artifacts and v3 scoring."""
import csv, io, zipfile, math, statistics
from html import escape
from collections import Counter
from pathlib import Path
from application.backend.main import engine, Profile, out
from src.common import read, digest, meta
from src.evaluation import TfidfVectorizer, normalize, np, corpus, metrics
from pypdf import PdfReader
from playwright.sync_api import sync_playwright

dest=Path('output/pdf')
dest.mkdir(parents=True,exist_ok=True)
base=dest/'career_discovery_analysis'
for path,sha in read(meta/'manifest.json')['artifacts'].items():
    assert digest(out/path)==sha,path
rows=read(out/'records.json')
cv=[r for r in rows if r['kind']=='resume']
jobs=[r for r in rows if r['kind']=='job']
roles=read(out/'roles.json')
eda=read(out/'eda.json')
q=read(out/'quality.json')
ev=read(out/'metrics.json')
rs=engine.stats
assert len(cv)==rs.total==2476 and len(jobs)==24143 and sum(c['n'] for c in roles)==2999
assert all(v['input']==sum(v.values())-v['input'] for v in q.values())
assert dict(rs.counts)==eda['groups']['resume']['skills']
freq=Counter(s for r in jobs for s in set(r['skills']))
assert freq==eda['groups']['job']['skills']
data={}
def export(name,header,values):
    data[name]=[header.split('|'),*values]
def interval():
    # Reproduce all four methods on exactly the frozen split before resampling.
    m=read(out/'semantic/manifest.json')
    ids=[r['id'] for r in corpus(out)]
    assert ids==m['ids']
    index={uid:i for i,uid in enumerate(ids)}
    vectors=np.load(out/'semantic/vectors.npz')['docs'][[index[r['id']] for r in cv]]
    split=read(out/'split.json')
    partition=np.array([split[r['id']] for r in cv])
    train=partition=='train'
    test=partition=='test'
    names,y=np.unique([r['role'] for r in cv],return_inverse=True)
    text=np.array([' '.join(s.replace(' ','_') for s in r['skills']) for r in cv])
    tf=TfidfVectorizer(ngram_range=(1,2)).fit(text[train])
    vocab=sorted(set(s for r,b in zip(cv,train) if b for s in r['skills']))
    binary=np.array([[int(s in r['skills']) for s in vocab] for r in cv])
    scores={}
    for k,x in [('skills',binary),('tfidf',tf.transform(text).toarray()),('MiniLM',vectors)]:
        centers=np.stack([x[train & (y==i)].mean(0) for i in range(len(names))])
        scores[k]=(normalize(x)@normalize(centers).T)[test]
    scores['hybrid']=.5*scores['skills']+.5*scores['MiniLM']
    hits={}
    for k,x in scores.items():
        order=np.argsort(-x,axis=1)
        for metric,v in metrics(order,y[test]).items():
            assert np.isclose(ev['splits']['test'][k][metric],v)
        hits[k]=(order[:,:5]==y[test,None]).any(1).astype(int)
    dif=hits['hybrid']-hits['tfidf']
    lo,hi=np.quantile(np.random.default_rng(42).choice(dif,(10000,len(dif))).mean(1)*100,[.025,.975])
    return int(sum(dif==1)),int(sum(dif==-1)),round(lo,1),round(hi,1)
win,loss,lo,hi=interval()
print(win,loss,lo,hi)
export('paired_bootstrap','hybrid_only|tfidf_only|lower_pp|upper_pp|draws|seed',[[win,loss,lo,hi,10000,42]])
export('flow','source|input|outside_entry_filter|short_or_missing|no_features|exact|near|retained',[[k]+[v.get(a,0) for a in ['input','outside_entry_filter','short_or_missing','no_features','exact','near','retained']] for k,v in q.items()])
export('skills','skill|resume_n|posting_n|resume_pct|posting_pct|gap_pp',[[s,rs.counts[s],freq[s],100*rs.counts[s]/len(cv),100*freq[s]/len(jobs),100*(freq[s]/len(jobs)-rs.counts[s]/len(cv))] for s in sorted(rs.counts.keys()|freq.keys())])
export('categories','category|records|skill|mentions|share_pct|overall_pct',[[k,n,s,c,100*c/n,100*rs.counts[s]/len(cv)] for k,n in rs.sizes.items() for s,c in rs.by_family[k].most_common()])
export('pairs','first|second|count|lift',[[a,b,v,v*len(cv)/(rs.counts[a]*rs.counts[b])] for (a,b),v in rs.pairs.most_common() if v>=5])
export('catalog','role|total|market|source|records|missing_pay',[[c['title'],c['n'],s['market'],s['source'],s['n'],s['missing']] for c in roles for s in c['sources']])
export('retrieval','partition|method|n|top1|recall5|precision5|mrr|ndcg5',[[p,k]+[v[f] for f in ['n','top1','recall5','precision5','mrr','ndcg5']] for p,a in ev['splits'].items() for k,v in a.items()])
export('clusters','k|silhouette|stability_ari|category_ari',[[a[x] for x in ['k','silhouette','stability','category_ari']] for a in ev['clusters']])

style="""
@page{size:840px 1120px;margin:0}*{box-sizing:border-box}body{margin:0;background:#dfe7e8;color:#163446;font:17px/1.43 'Segoe UI',Arial,sans-serif}
section{width:840px;height:1120px;padding:46px 55px 54px;position:relative;background:#fff;margin:16px auto;break-after:page}
section:last-child{break-after:auto}header,footer,.between{display:flex;align-items:center;justify-content:space-between}
header,footer,.tag{font:bold 12px Arial;letter-spacing:1.6px;text-transform:uppercase;color:#11685f}
header{border-bottom:2px solid #15394b;padding-bottom:15px;margin-bottom:30px}footer{position:absolute;bottom:28px;left:55px;right:55px;border-top:1px solid #b5c8ca;padding-top:12px;font-size:11px}
h1,h2{font:normal 41px/1.09 Georgia;letter-spacing:-1.2px;margin:0 0 15px}h1{font-size:57px}h3{font-size:19px;margin:24px 0 6px}
p{margin:9px 0 14px}.lead{font:21px/1.38 Georgia;color:#375565;margin-bottom:23px}
small,.note{display:block;color:#48616e;font-size:14px;line-height:1.4;margin:6px 0 12px}
figure{margin:16px 0 20px}figcaption{font-weight:650;margin-bottom:8px}
.row{display:grid;align-items:center;grid-template-columns:184px 1fr 126px;gap:10px;font-size:15px;min-height:31px}
.track{height:13px;background:#edf2f3}.ink{height:100%;background:#08766d}
.num{text-align:right;font-variant-numeric:tabular-nums}.twocol{display:grid;grid-template-columns:1fr 1fr;gap:31px}
.twocol .row{grid-template-columns:148px 1fr 45px;gap:5px;font-size:14px}
aside{border-left:4px solid #d48838;padding:13px 18px;background:#faf5e9;margin:19px 0;font-size:16px}b{font-weight:650}
table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.3;font-variant-numeric:tabular-nums}
td,th{padding:8px 6px;border-bottom:1px solid #dee7e7;text-align:right}td:first-child,th:first-child{text-align:left}
th{background:#e8f2f0;color:#114e50;font-size:14px}.tight td{padding:5px 5px}.heat td{border:2px solid white;padding:11px 7px}
.heat th{font-size:13px}.intro{background:#12394a;color:white}.intro header,.intro footer{color:#aee2dc;border-color:#73a09d}
.intro .lead,.intro small{color:#cfe3e4}.intro h1{margin-top:46px}.intro .tag{color:#f7ba72}
.metrics{display:flex;justify-content:space-between;margin:34px 0;padding:24px 0;border-block:1px solid #759094}
.metrics b{display:block;font:42px Georgia;color:#a1e1d4}.metrics div{font-size:15px}
a{color:inherit;text-decoration:underline;text-underline-offset:3px}.intro p{font-size:18px}.intro h3{color:#fac483}
svg{display:block;width:100%}svg text{font:14px Arial;fill:#294b5c}
.twocol .row{grid-template-columns:153px 1fr 32px;font-size:13px;min-height:27px}
#p4 .heat td{padding:8px 4px}
#p4 .row{grid-template-columns:225px 1fr 88px;min-height:27px}
#p4 h2,#p10 h2{font-size:37px}
#p5 .row{min-height:27px}
#p5 td,#p9 td,#p12 td{padding:6px}
#p8 figure{margin:8px 0}
#p8 .twocol .row{grid-template-columns:155px 1fr 31px;font-size:13px}
#p8 aside,#p10 aside,#p13 aside,#p14 aside{margin:12px 0;padding:10px 14px}
#p10 svg{height:342px}
#p4 h3,#p5 h3,#p8 h3,#p9 h3,#p10 h3,#p12 h3,#p14 h3{margin-top:14px}
#p3 .lead,#p4 .lead,#p5 .lead,#p8 .lead,#p9 .lead,#p10 .lead,#p12 .lead{margin-bottom:13px}
#p12 p,#p14 p{font-size:16px}
#p1 h3{margin-top:40px}
@media print{*{print-color-adjust:exact;-webkit-print-color-adjust:exact}section{margin:0}}
"""
pages=[]
def page(topic,title,lead,body):
    n=len(pages)+1
    pages.append(f'<section class="{"intro" if n==1 else ""}" id="p{n if n==1 else (n-3 if n>4 else n+20)}"><header><span>AI Resume Analyzer</span><span>{topic}</span></header><main><h{1 if n==1 else 2}>{title}</h{1 if n==1 else 2}><div class="lead">{lead}</div>{body}</main><footer><span>Career discovery for freshers &nbsp; / &nbsp; 13 December 2026</span><span>Research report &nbsp; {n:02}</span></footer></section>')
def table(names,rows,cl=''):
    return '<table class="'+cl+'"><tr>'+''.join(f'<th>{s}</th>' for s in names.split('|'))+'</tr>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in r)+'</tr>' for r in rows)+'</table>'
def bars(title,rows,maxval,note='',color='#08766d'):
    return f'<figure><figcaption>{title}</figcaption>'+''.join(f'<div class="row"><span>{name}</span><div class="track"><div class="ink" style="width:{100*v/maxval}%;background:{color}"></div></div><div class="num">{label}</div></div>' for name,v,label in rows)+f'<small>{note}</small></figure>'
def pct(x,n):return f'{100*x/n:.1f}%'
def legend(s):return f'<small>{s}</small>'
def takeaway(s):return f'<aside>{s}</aside>'
def name(s):return {'HR':'HR','BPO':'BPO','INFORMATION-TECHNOLOGY':'Information tech.'}.get(s,s.replace('-',' ').title())
cvsrc='Kaggle Resume Dataset · 2,476 retained records · dates unknown'
jsrc='LinkedIn 2024 and Naukri 2015–17 · 24,143 retained postings, including five without dates'
from scripts.pooled_pages import render
combined=read(out/'joint.json')
for title,series in combined.items():
    fields=list(series[0])
    export(title,'|'.join(fields),[[r[key] for key in fields] for r in series])
render(combined,page,bars,table,takeaway,legend,pct,read(out/'semantic/manifest.json')['chunks'])
page('02   /   Data quality','How the early-career subset was selected','This view counts ineligible jobs first. Subsequent exclusions refer only to eligible rows. All job charts below use this narrower sample.',table('Processing stage|Resume dataset|LinkedIn|Naukri',[[s]+[f'{v.get(k,0):,}' for v in q.values()] for s,k in [('Input rows','input'),('Short or incomplete','short_or_missing'),('Outside entry filter','outside_entry_filter'),('No recognized skill','no_features'),('Exact duplicates','exact'),('Near duplicates','near'),('<b>Retained</b>','retained')]])+
bars('Share retained from each source',[(s,100*v['retained']/v['input'],pct(v['retained'],v['input'])) for s,v in zip(['Resumes','LinkedIn','Naukri'],q.values())],100,'Source-specific denominators above. Resume dates unknown, LinkedIn retained dates in 2024, Naukri retained dates in 2015–17 or unknown.')+
"""<h3>What the filters selected</h3><p>Job records needed an entry-level or internship label, or a zero-year or fresher experience range. Senior titles and some descriptions asking for prior experience were excluded. These rules can miss junior roles and retain conflicting requirements.</p>
<p>The cleaner compares normalized text hashes and five-word sequences across the combined table. A 90% overlap threshold flags likely repeats among candidate pairs. Employer and title help group jobs.</p>"""+
takeaway('<b>Counting rule.</b> A retained resume is a document record. A person may have several documents, and repeated ads may represent different offices. Cross-source overlap and borderline duplicates still need manual checks.'))
cats=rs.sizes.most_common()
export('document_lengths','group|metric|p25|median|p75',[[label,key,*np.percentile([len(r[key]) if key=='skills' else r[key] for r in sample],[25,50,75])] for label,sample in [('resumes',cv),('postings',jobs)] for key in ['skills','length']])
page('03   /   Resume composition','Most categories have similar sample sizes','Twenty-four source labels describe the retained resumes. The largest groups contain 119 records each. The smallest contains 22.',
'<div class="twocol">'+''.join(bars(title,[(name(k),v,v) for k,v in group],120) for title,group in [('Largest 12 groups',cats[:12]),('Other 12 groups',cats[12:])])+'</div>'+legend(cvsrc+'. Both charts run from 0 to 120 records. Labels follow the source taxonomy.')+
table('Document type|Median characters|Median distinct skills|Middle 50% of skill counts',[['Resume','5,546','10','7–14'],['Posting','3,340','4','2–6']])+legend(jsrc+'. Lengths use normalized text. Skills count distinct dictionary terms per record.')+
takeaway('<b>Why the mix matters.</b> These proportions describe the collection. They cannot estimate how many graduates work in each field. BPO falls below the 30-record threshold for category matching.')+
'<p>Resumes typically mention more distinct skills than postings. That difference in document structure affects every comparison of mention rates.</p>')

def heat():
    terms=['Excel','SQL','Python','Statistics','Accounting','Recruiting']
    groups=['INFORMATION-TECHNOLOGY','ENGINEERING','FINANCE','ACCOUNTANT','HR','HEALTHCARE','TEACHER','DESIGNER']
    text='<table class="heat"><tr><th>Group (n)</th>'+''.join(f'<th>{s}</th>' for s in terms)+'</tr>'
    for g in [*groups,None]:
        n=rs.sizes[g] if g else rs.total
        text+=f'<tr><td>{name(g) if g else "All resumes"} ({n})</td>'
        for s in terms:
            ratio=(rs.by_family[g] if g else rs.counts)[s]/n
            text+=f'<td style="background:rgba(5,109,98,{.05+.94*ratio});color:{"white" if ratio>.58 else "#15394b"}">{ratio:.1%}</td>'
        text+='</tr>'
    return text+'</table>'
page('04   /   Skill profiles','The same skill means different things across fields','SQL is concentrated in information technology. Excel appears in many fields, which makes it less useful on its own for identifying a career direction.',
'<h3>Share of resumes mentioning each skill</h3>'+heat()+legend(cvsrc+'. Selected groups and terms. Darker cells indicate higher rates within each row. The final row includes all 24 groups.')+
bars('How often selected skills appear in their associated category',[(s+' · '+name(k),100*rs.by_family[k][s]/rs.sizes[k],f'{rs.by_family[k][s]} / {rs.sizes[k]}') for k,s in [('ACCOUNTANT','Accounting'),('HR','Recruiting'),('TEACHER','Teaching'),('DESIGNER','Photoshop'),('HEALTHCARE','Nursing')]],100,'Bars show category percentages on a 0–100% scale. Counts at right show the numerator and denominator.')+
takeaway('<b>Read the denominator.</b> Python appears in 11 of 118 engineering resumes versus 40 of 2,476 overall. The relative difference is large, but the category estimate depends on just 11 mentions. A source label can also overlap directly with a skill, as with accounting.'))
pairs=[('Communication','Training'),('Sales','Training'),('Communication','Sales'),('Excel','SQL'),('SQL','Statistics'),('Python','SQL'),('Python','Statistics')]
def pairrow(a,b):
    v=rs.pairs[tuple(sorted((a,b)))]
    return [a+' + '+b,v,pct(v,rs.total),pct(v,rs.counts[a]),f'{v*rs.total/(rs.counts[a]*rs.counts[b]):.2f}×']
page('05   /   Skill combinations','Common pairs and distinctive pairs tell different stories','Training appears in nearly seven out of ten resumes. Its high frequency makes it a frequent companion to many other terms.',
bars('Most frequently mentioned skills',[(s,100*v/rs.total,f'{v:,} · {pct(v,rs.total)}') for s,v in rs.counts.most_common(8)],100,cvsrc+'. Each skill counts once per resume. The scale runs from 0 to 100%.')+
'<h3>Which terms occur together?</h3>'+table('Selected pair|Both|All resumes|Of first skill¹|Lift²',[pairrow(*p) for p in pairs])+
legend('¹ Among resumes with the first term, the percentage also mentioning the second. ² Lift divides the observed pair rate by the rate expected if mentions were independent. The same 2,476 resumes underlie both charts.')+
takeaway(f'<b>Example.</b> SQL and statistics appear together 29 times, {pairrow("SQL","Statistics")[-1]} the frequency expected under independence. This suggests a skill combination to explore. The data do not establish a prerequisite or a return on learning.'))
gap=sorted(data['skills'][1:],key=lambda x:x[-1],reverse=True)
def gap_chart(items):
    text='<svg viewBox="0 0 728 444">'
    for x,label in [(12,'Term'),(182,'Resumes'),(262,'Postings'),(395,'More in resumes'),(565,'More in postings')]:
        text+=f'<text x="{x}" y="18">{label}</text>'
    text+='<line x1="555" y1="29" x2="555" y2="438" stroke="#687d87"/>'
    for i,(s,_,__,a,b,d) in enumerate(items):
        y=49+i*32
        text+=f'<text x="12" y="{y}">{s}</text><text x="239" text-anchor="end" y="{y}">{a:.1f}%</text><text x="319" text-anchor="end" y="{y}">{b:.1f}%</text>'
        text+=f'<rect x="{555+min(0,d)*5.5}" y="{y-12}" width="{abs(d)*5.5}" height="13" fill="{"#08766d" if d<0 else "#b96524"}"/><text x="714" text-anchor="end" y="{y}">{d:+.1f} pp</text>'
    return text+'</svg>'
page('06   /   Cross-sample comparison','Job descriptions emphasize patient care more often','The largest differences favor resume mentions. Sales, training and leadership appear particularly often in resumes, which typically list more skills per document.',
'<h3>Posting rate minus resume rate, in percentage points</h3>'+gap_chart(gap[:6]+gap[-7:])+legend(cvsrc+'. '+jsrc+'. The six largest positive and seven largest negative differences use a common scale. Rates are rounded after calculation.')+
takeaway('<b>Why this is not a shortage estimate.</b> The samples differ in occupation mix, geography, time and writing style. A healthcare-heavy posting sample can raise the patient care rate even if applicants in that field have strong experience.')+
'<p>For a learning decision, compare a profile with a specific role and market. The worked example in section 13 shows how the application does this.</p>')
def timeline(labels,values,ticks):
    mx=max(values)
    w=661/len(values)
    text='<svg viewBox="0 0 728 186">'
    for level in ticks:
        y=151-128*level/mx
        text+=f'<path d="M 55 {y} H 722" stroke="#d8e5e3"/><text x="48" text-anchor="end" y="{y+4}">{level:,}</text>'
    for i,(lab,v) in enumerate(zip(labels,values)):
        x=56+i*w
        h=128*v/mx
        text+=f'<rect x="{x+3}" y="{151-h}" width="{w-6}" height="{h}" fill="{"#bc6526" if v==mx else "#08766d"}"/><text x="{x+w/2}" text-anchor="middle" y="172">{lab}</text>'
        if v==mx:text+=f'<text x="{x+w/2}" text-anchor="middle" y="16">{v:,}</text>'
    return text+'</svg>'
dates=Counter(r['date'] for r in jobs if r['source']=='linkedin_jobs')
months=Counter(r['date'][:7] for r in jobs if r['source']=='naukri_jobs')
monthlist=['2015-11','2015-12']+[f'2016-{i:02}' for i in range(1,13)]+['2017-01']
export('time_coverage','source|date_or_month|retained',[['LinkedIn',k,v] for k,v in sorted(dates.items())]+[['Naukri',k,months[k]] for k in monthlist]+[['Naukri','unknown',months['']]])
page('07   /   Time coverage','Two days account for nearly half of the LinkedIn sample','The available records cluster around short collection windows. Their timing supports a description of the sample, but cannot establish a long-term hiring trend.',
'<h3>LinkedIn · retained postings by day in April 2024</h3>'+timeline(range(1,21),[dates[f'2024-04-{d:02}'] for d in range(1,21)],[0,2000,4000,6000])+legend('21,653 records dated April 1–20, out of 21,992 LinkedIn records. The other 339 are dated January–March. April 18 and 19 together contribute 10,696 records, or 48.6% of the full LinkedIn sample.')+
'<h3>Naukri · retained postings by month, November 2015 to January 2017</h3>'+timeline(['N','D','J','F','M','A','M','J','J','A','S','O','N','D','J'],[months[k] for k in monthlist],[0,150,300,450])+legend('2,146 dated records out of 2,151 Naukri records. Five have no usable date. The peak is May 2016. July 2016 has no retained rows.')+
takeaway('<b>Scope of the trend.</b> Bars count retained records by posting date. Sparse days and months may reflect collection gaps, filters or deduplication. The resume dataset has no reliable dates, so it cannot show a change in graduate skills over time.'))

market={k:Counter({t:sum(j['market']==k for j in g) for t,g in engine.jobs.items()}) for k in ['US','India']}
page('08   /   Catalog coverage','The catalog represents one in eight retained postings','Most titles fall outside the current dictionary. The 34 published roles give examples of possible careers, with uneven coverage across markets.',
bars('From job descriptions to supported roles',[(a,b,f'{b:,} · {pct(b,24143)}') for a,b in [('Retained postings',24143),('Recognized title',3117),('Published in catalog',2999)]],24143,jsrc+'. Each row is a subset of the row above. Catalog roles require a recognized market, date, three postings and two recurring skills.')+
'<h3>Top roles by number of catalog postings</h3><div class="twocol">'+''.join(bars(f'{k} · {sum(v.values()):,} postings',[(t,n,n) for t,n in v.most_common(7)],v.most_common(1)[0][1]) for k,v in market.items())+'</div>'+
legend('US sample from LinkedIn 2024. India sample from Naukri 2015–17. Each panel uses its own scale. Locations come from address patterns and a limited list of Indian cities.')+
table('Assigned market|Retained|In catalog|Coverage',[[k,f'{eda["markets"][k]:,}',f'{sum(v.values()):,}',pct(sum(v.values()),eda['markets'][k])] for k,v in market.items()]+[['Other or unknown','623','0','0.0%']])+
takeaway('<b>Different collection frames.</b> Sales Representative accounts for 30.2% of the US catalog. In India, Recruiter and Customer Support tie at 53 postings each. The samples come from different platforms and periods, so these rankings cannot isolate a country effect.'))
analyst=next(c for c in roles if c['title']=='Data Analyst')
srows=[]
for s,c in analyst['counts'].items():
    n=rs.by_family['INFORMATION-TECHNOLOGY'][s]
    srows.append([s,c,pct(c,58),n,pct(n,119),f'{engine.stats.factor("Data Analyst",s):.3f}'])
export('analyst','skill|job_mentions|job_share|IT_mentions|IT_share|weight_factor',srows)
page('09   /   Role evidence','What 58 Data Analyst postings actually mention','Data analysis and Excel lead the role profile. SQL appears in fewer postings but stands out in the broader information technology resume group.',
table('Skill|Ads / 58|Ad rate|IT / 119|IT rate|Factor',srows)+legend('LinkedIn US 2024 (56) and Naukri India 2015–17 (2). The 119 information technology resumes come from the undated Kaggle dataset. The factor adjusts each original job weight, as shown in section 13.')+
'<h3>Three signals that need different interpretations</h3>'+
'<p><b>Employer demand.</b> Excel appears in 25 ads. It also occurs in 957 of 2,476 resumes overall. A broadly shared term can matter to a role even when it does little to distinguish a field.</p>'+
'<p><b>Field specificity.</b> SQL occurs in 51 of 119 IT resumes, compared with 191 of 2,476 across all fields. The adjustment increases its relative weight.</p>'+
'<p><b>Extraction noise.</b> Eleven ads mention recruiting. That could describe an employer’s hiring process. A keyword occurrence alone does not prove that an analyst must know recruiting.</p>'+
takeaway('Two Indian postings fall below the three-posting minimum for a standalone India role card. The pooled example mostly reflects the US sample. The IT comparison group spans occupations and experience levels.'))
pay=[(c['title'],s['n'],p) for c in roles for s in c['sources'] for p in s['salary'] if s['market']=='US' and p['currency']=='USD']
export('pay','role|US_postings|period|currency|ranges|q1|median|q3',[[t,n,p['unit'],'USD',p['n'],*p['quartiles']] for t,n,p in pay])
def ranges():
    text='<svg viewBox="0 0 728 381">'
    def pos(x):return 201+x/180000*347
    for tick in range(0,181,60):
        x=pos(tick*1000)
        text+=f'<path d="M{x} 31 V 373" stroke="#dce4e7"/><text x="{x}" y="19" text-anchor="middle">{tick}k</text>'
    text+='<text x="635" y="19" text-anchor="end">Median</text><text x="724" y="19" text-anchor="end">n / ads</text>'
    for i,(title,n,p) in enumerate(sorted((a for a in pay if a[2]['unit']=='year'),key=lambda a:-a[2]['quartiles'][1])):
        a,b,c=p['quartiles']
        y=49+i*31
        text+=f'<text x="0" y="{y+5}">{title}</text><path d="M{pos(a)} {y} H{pos(c)}" stroke="#75b9ab" stroke-width="8"/><circle cx="{pos(b)}" cy="{y}" r="5" fill="#12394a"/><text x="635" y="{y+5}" text-anchor="end">${b:,.0f}</text><text x="724" y="{y+5}" text-anchor="end">{p["n"]} / {n}</text>'
    return text+'</svg>'
page('10   /   Advertised compensation','Pay ranges are available for a minority of ads','Only 4,013 of 24,143 retained postings contain usable ranges (16.6%). None of the 2,126 postings assigned to India yielded a reliable range under this parser.',
'<h3>US annual advertised midpoints in USD</h3>'+ranges()+legend('LinkedIn 2024. The dot marks the median of advertised range midpoints. The line spans the middle 50%. The last column shows usable annual ranges out of catalog postings for the role. Values rounded to dollars.')+
'<h3>Hourly midpoints, shown separately</h3>'+table('US role|Ranges|Q1|Median|Q3',[[t,p['n'],*[f"${x:,.2f}" for x in p['quartiles']]] for t,n,p in pay if p['unit']=='hour'],'tight')+
legend('LinkedIn 2024 · USD per hour. Both displays require ten ranges per market, role, currency and pay period. Explicit monthly amounts are multiplied by 12 for the annual panel.')+
takeaway('The missing ranges may differ systematically from the published ones. These figures describe selected advertisements, not realized earnings or an offer for a particular graduate.'))
methods={'skills':'Binary skills','tfidf':'TF-IDF','MiniLM':'MiniLM','hybrid':'Hybrid'}
test=ev['splits']['test']
page('11   /   Held-out evaluation','The correct category ranked in the top five for 191 of 250 resumes','The hybrid method led on top-five recall. All four methods ranked the same 24 labels for the same 250 held-out resumes.',
bars('Top-five category recall',[(label,100*v['recall5'],f"{round(250*v['recall5'])} · {v['recall5']:.1%}") for k,label in methods.items() for v in [test[k]]],100,'Kaggle Resume Dataset · 250 undated test records · 24 possible labels. Scale 0–100%.')+
table('Method|First choice|Precision@5|MRR|NDCG@5',[[methods[k],f"{v['top1']:.1%}",f"{v['precision5']:.2%}",f"{v['mrr']:.3f}",f"{v['ndcg5']:.3f}"] for k,v in test.items()])+
legend('One recorded category counts as relevant per case. Precision@5 therefore cannot exceed 20%. Mean reciprocal rank (MRR) rewards earlier hits. NDCG@5 rewards early hits within the first five.')+
f'<h3>What changed against TF-IDF?</h3><p>Both methods found {191-win} labels. Hybrid alone found {win}, TF-IDF alone found {loss}, and both missed {250-191-loss}. That gives hybrid a 1.6 percentage point advantage.</p>'+
takeaway(f'<b>95% paired bootstrap interval: {lo:+.1f} to {hi:+.1f} percentage points.</b> We resampled 250 paired results with replacement 10,000 times using seed 42. The interval includes zero. It measures test-sample uncertainty with the trained prototypes held fixed.')+
'<p>Neither this experiment nor the source labels establish whether a person should pursue a role. The live app uses the separate weighting method in section 13.</p>')
group=ev['clusters'][0]['groups']
export('eight_clusters','group|records|term|mentions',[[i,g['n'],term,n] for i,g in enumerate(group,1) for term,n in g['skills']])
page('12   /   Semantic structure','The clusters mix skills across occupations','The most repeatable partition had eight groups. The 16-group partition separated the vectors slightly better, but its membership changed more across random seeds.',
table('Groups|Cosine silhouette|Seed agreement|Category agreement',[[a[0],*[f'{n:.3f}' for n in a[1:]]] for a in data['clusters'][1:]])+
legend('K-means on 2,476 normalized resume vectors. Silhouette measures separation. Adjusted Rand index measures agreement between seeds 42 and 43, or between clusters and the 24 source labels. A value of 1 means identical groupings, and 0 indicates chance-level agreement.')+
'<h3>Eight-group solution, ordered by size</h3>'+table('Cluster|Records|First term|Second term|Third term',[[i,g['n'],*[f'{s} ({n})' for s,n in g['skills'][:3]]] for i,g in sorted(enumerate(group,1),key=lambda item:-item[1]['n'])])+
legend(cvsrc+'. Counts show the number of records containing each term. Cluster numbers identify groups and do not indicate rank.')+
takeaway('Training is frequent in several groups, while the 147-record group contains 147 mentions of human resources. Some groups reflect the source taxonomy closely and others blend several kinds of work.')+
'<p>The encoder saw recognized terms grouped by section. Removing free text helps avoid storing personal details but loses context about the depth, duration and quality of experience.</p>')

probes=read('reports/ranking_comparison.json')
for r in probes:
    result=engine.rank(Profile(skills=r['profile']))
    assert r['after']==[[c['title'],c['current']['fit']] for c in result['roles']]
assert all(a['before'][0][0]==a['after'][0][0] for a in probes)
assert sum([v[0] for v in a['before']]!=[v[0] for v in a['after']] for a in probes)==2
export('sensitivity','synthetic_profile|rank|old_role|old_fit|new_role|new_fit',[[r['profile'],i,*a,*b] for r in probes for i,(a,b) in enumerate(zip(r['before'],r['after']),1)])
scenario=engine.rank(Profile(skills=probes[0]['profile'],hypothetical=['Data analysis']))['roles'][0]
export('simulation','profile|added|role|current_fit|new_fit|before_posts|after_posts|threshold',[[probes[0]['profile'],'Data analysis',scenario['title'],scenario['current']['fit'],scenario['simulated']['fit'],scenario['current_jobs'],scenario['simulated_jobs'],scenario['threshold']]])
page('13   /   Product impact','How the combined dataset affects fit','Across 12 synthetic profiles, the top choice stayed the same. Two profiles had a different order or membership among their top five recommendations.',
table('Top role for each probe|Posting only|Adjusted fit|Change',[[r['after'][0][0],f"{r['before'][0][1]:.1f}%",f"{r['after'][0][1]:.1f}%",f"{r['after'][0][1]-r['before'][0][1]:+.1f} pp"] for r in probes],'tight')+
legend('Fixed skills-only probes · v3 catalog with v3 scoring. The accompanying sensitivity table lists every input and rank. The examples test responsiveness, not predictive accuracy.')+
'<h3>How the adjustment works</h3><p>For each recurring job skill, let <b>p</b> be its rate in all documents, <b>r</b> in resumes and <b>q</b> in the resume category. Multiply the job weight by <b>1 − 0.35p + 0.50 max(0, q − r)</b>. Omit the last term for unmapped roles or fewer than five category mentions. The coefficients are exploratory.</p>'+
takeaway(f'<b>Try the Data Analyst scenario.</b> Enter Python, SQL, statistics and Excel without project evidence. Fit is {scenario["current"]["fit"]:.1f}%. Adding “Data analysis” hypothetically raises it to {scenario["simulated"]["fit"]:.1f}%. Scoring each ad separately, the number reaching 60% rises from {scenario["current_jobs"]} to {scenario["simulated_jobs"]} out of 58. These are historical matches, not vacancies.')+
'<p>An explicit skill label can change a score even when a person already knows the underlying technique. Use the result to review evidence before recommending a course.</p>')
licenses=read(meta/'licenses.json')
links=''.join(f'<p><a href="{licenses[k]["url"]}">{label}</a> · {licenses[k]["license"]}</p>' for k,label in [('kaggle_resume','Snehaan Bhawal, Resume Dataset'),('linkedin_jobs','Arsh Koneru, LinkedIn Job Postings'),('naukri_jobs','PromptCloud, Jobs on Naukri.com')])
page('14   /   Methods and sources','How to interpret and reproduce the analysis','This local academic study uses a selected, historical corpus. Its strongest evidence concerns patterns within those records.',
"""<h3>Collection and processing</h3>
<p>We checked 2,501 files against the starter inventory and reconciled 17 CSV schemas. Three primary tables entered analysis. We excluded two derivative datasets with unclear provenance and two unavailable sources. Raw resumes and identifiers are absent from this report and its tables.</p>
<h3>Model and split</h3>
<p>Content hashes assigned 1,971 resumes to training, 255 to development and 250 to testing. Each method ranks mean training vectors for the 24 labels by cosine similarity. Binary features and TF-IDF use training vocabularies. Hybrid averages the binary and MiniLM similarities equally.</p>
<p>The pretrained <a href="https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2">all-MiniLM-L6-v2</a> encoder processed 2,476 resumes and 121,005 job postings in the combined study. The maximum window was 200 tokens with 35-token overlap. Mean pooling produced one normalized 384-dimensional vector per record. Only resumes entered the category experiment.</p>
<h3>Sources and publisher license metadata</h3>"""+links+
legend('Local noncommercial analysis only. The project metadata documents source URLs and observed license labels. Upstream rights and the original download revisions have not been independently established.')+
takeaway('<b>Next study.</b> Audit skill extraction and near duplicates manually. Collect current Indian postings with explicit pay periods. Ask independent reviewers to judge role relevance for sparse and complete profiles. Keep applicant percentiles suppressed until comparable experience data exist.')+
legend('Rebuild from the project root with .venv/Scripts/python -m scripts.analysis_report. Inputs include data/processed/v3, config/scoring.yaml and reports/ranking_comparison.json. Aggregate CSV tables accompany the report.'))
html='<!doctype html><html lang="en"><meta charset="utf-8"><title>AI Resume Analyzer | Career discovery evidence review</title><style>'+style+'</style><body>'+''.join(pages)+'</body></html>'
html=html.replace('–','-').replace('—','-')
base.with_suffix('.html').write_text(html,encoding='utf8')
with zipfile.ZipFile(dest/'aggregate_tables.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
    for name,values in data.items():
        stream=io.StringIO()
        csv.writer(stream).writerows(values)
        z.writestr(name+'.csv',stream.getvalue().encode('utf-8-sig'))
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    tab=browser.new_page()
    tab.goto(base.with_suffix('.html').resolve().as_uri())
    tab.emulate_media(media='print')
    spaces=tab.evaluate("""Array.from(document.querySelectorAll('section'),s=>Math.round(s.querySelector('footer').getBoundingClientRect().top-s.querySelector('main').getBoundingClientRect().bottom))""")
    print('clearances',spaces,flush=True)
    tab.pdf(path=str(base.with_suffix('.pdf')),prefer_css_page_size=True,print_background=True,tagged=True)
    browser.close()
pdf=PdfReader(base.with_suffix('.pdf'))
print('pages',len(pdf.pages),flush=True)
assert len(pdf.pages)==len(pages) and min(spaces)>5
for i,p in enumerate(pdf.pages,1):
    assert len(p.extract_text())>450,i



from scripts.dashboard_data import publish
publish(data,out,dest)

