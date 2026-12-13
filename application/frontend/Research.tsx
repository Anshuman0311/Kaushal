import Combined from './Combined'
import React,{useEffect,useState} from 'react'
import study from './study'

type Summary={
 catalog:string,scoring_model:string,roles:number,postings:number,
 eda:{markets:Record<string,number>,categories:Record<string,number>,mapped:Record<string,number>,salary_observed:number},
 model:{combined:string,records:string,sha256:string,n:number,chunks:number,window:number,revision:string},
 metrics:{clusters:{k:number,groups:{n:number,skills:[string,number][]}[]}[]},
 sources:Record<string,{url:string,license:string}>
}
const t=study.tables
export const num=(n:number)=>n.toLocaleString('en-US')
export const pct=(n:number,total=100)=>(100*n/total).toFixed(1)+'%'
const pp=(v:number)=>(v>0?'+':'')+v.toFixed(1)+' pp'
export const sorted=<T,>(a:T[],value:(v:T)=>number)=>[...a].sort((a,b)=>value(b)-value(a))
const family=(s:string)=>['HR','BPO'].includes(s)?s:s.toLowerCase().replaceAll('-',' ').replace(/\b\w/g,x=>x.toUpperCase())
const source=(s:string)=>({kaggle_resume:'Kaggle resumes',linkedin_jobs:'LinkedIn',naukri_jobs:'Naukri'}[s]||s)
const ncv=t.flow.find(x=>x.source==='kaggle_resume')!.retained
const jobs=t.flow.filter(x=>x.source!=='kaggle_resume').reduce((a,x)=>a+x.retained,0)
const cvNote='Kaggle Resume Dataset · '+num(ncv)+' records · dates unknown'
const jobNote='LinkedIn 2024 and Naukri 2015–17 · '+num(jobs)+' postings, including five without dates'
const sections=['Combined','Overview','Skills & gaps','Job markets','Pay ranges','Model results','Scoring impact']
const labels:Record<string,string>={skills:'Binary skills',tfidf:'TF-IDF',MiniLM:'MiniLM',hybrid:'Hybrid'}
function download(key:'pdf'|'zip'){
 const url=URL.createObjectURL(new Blob([Uint8Array.from(atob(study.downloads[key]),s=>s.charCodeAt(0))],{type:'application/'+key}))
 const a=document.createElement('a');a.href=url;a.download=key==='pdf'?'career_discovery_analysis.pdf':'aggregate_tables.zip';a.click()
 setTimeout(()=>URL.revokeObjectURL(url),30000)
}
export function Table({columns,rows}:{columns:string[],rows:React.ReactNode[][]}){
 return <div className="scrollTable" tabIndex={0} role="region" aria-label={columns.join(', ')}><table><thead><tr>{columns.map(x=><th key={x} scope="col">{x}</th>)}</tr></thead>
 <tbody>{rows.map((r,i)=><tr key={i}>{r.map((x,j)=><td key={j}>{x}</td>)}</tr>)}</tbody></table></div>
}
export function Choose({label,value,options,change}:{label:string,value:string,options:string[],change:(s:string)=>void}){
 return <label className="choose">{label}<select aria-label={label} value={value} onChange={e=>change(e.target.value)}>{options.map(v=><option key={v}>{v}</option>)}</select></label>
}
export function Bar({label,value,max,text,alt=false}:{label:string,value:number,max:number,text:string,alt?:boolean}){
 return <div className="chartLine"><span>{label}</span><div className="rail"><div style={{width:pct(value,max||1)}} className={alt?'amber':''}/></div><b>{text}</b></div>
}
export function Insight({children}:{children:React.ReactNode}){return <aside>{children}</aside>}
function Overview({d}:{d:Summary}){
 const cats=sorted(Object.entries(d.eda.categories),x=>x[1])
 const [group,select]=useState('Resumes')
 const cv=group==='Resumes'
 const mapped=jobs-d.eda.mapped.Unmapped
 const best=sorted(t.skills,x=>cv?x.resume_n:x.posting_n).slice(0,8)
 return <>
 <div className="duo"><article><div className="rhead"><h2>Most mentioned skills</h2><Choose label="Sample" value={group} options={['Resumes','Postings']} change={select}/></div>
 <small>{cv?cvNote:jobNote} · share mentioning each skill</small>
 {best.map(x=>{const n=cv?x.resume_n:x.posting_n;const total=cv?ncv:jobs;return <Bar key={x.skill} label={x.skill} value={n} max={total} text={num(n)+' · '+pct(n,total)} alt={!cv}/>})}
 </article><article><h2>From postings to the catalog</h2><small>{jobNote}</small>
 {[['Retained',jobs],['Title mapped',mapped],['In catalog',d.postings]].map(([label,n])=><Bar key={label} label={String(label)} value={Number(n)} max={jobs} text={num(+n)+' · '+pct(+n,jobs)}/>)}
 <Insight>{num(d.eda.mapped.Unmapped)} job titles fell outside the dictionary. A missing recommendation can reflect limited catalog coverage.</Insight>
 <p>Published roles need a date, a supported market, three ads and two recurring skills. The role catalog covers {pct(d.postings,jobs)} of retained postings.</p></article></div>
 <article><h2>Which records enter the career sample?</h2><small>This subset counts postings outside the entry filter first. Each exclusion counts once. The first column counts input rows before filtering.</small>
 <Table columns={['Source','Input','Short','Outside entry filter','No skill','Exact copies','Near copies','Retained','Share']} rows={t.flow.map(x=>[source(x.source),...[x.input,x.short_or_missing,x.outside_entry_filter,x.no_features,x.exact,x.near,x.retained].map(num),pct(x.retained,x.input)])}/>
 <p>Entry-level and internship labels or zero-year experience ranges qualify for review. Senior titles and some conflicting experience requirements are excluded. Exact text hashes and 90% overlap of five-word sequences identify likely duplicates across the full dataset.</p>
 <Table columns={['Sample','Median characters','Median skills','Middle 50% of skill counts']} rows={t.document_lengths.filter(x=>x.metric==='skills').map(x=>[x.group,num(t.document_lengths.find(y=>y.group===x.group&&y.metric==='length')!.median),x.median,x.p25+'–'+x.p75])}/>
 <small>Normalized text length and distinct recognized skills per document. Resumes typically mention more skills, which affects comparisons.</small></article>
 <article><h2>Resume categories</h2><small>{cvNote} · {cats.length} source labels · common scale from zero to {cats[0][1]} records</small>
 <div className="catBars">{cats.map(([k,n])=><Bar key={k} label={family(k)} value={n} max={cats[0][1]} text={num(n)}/>)}</div>
 <Insight>The collection is relatively balanced across most categories. These counts cannot estimate employment shares. BPO falls below the 30-record comparison minimum.</Insight></article>
 <article><h2>Sources and limitations</h2>{Object.entries(d.sources).map(([k,v])=><p key={k}><a href={v.url} rel="noreferrer" target="_blank">{source(k)} ↗</a> · {v.license}</p>)}
 <p>Three primary tables from five downloaded collections entered the analysis. Two derivative sources were excluded and two other candidates were unavailable. Counts refer to records. Cross-source duplicates, extraction accuracy and publisher rights still need independent review.</p></article>
 </>
}

function Skills({d}:{d:Summary}){
 const terms=t.skills.map(x=>x.skill)
 const [focus,choose]=useState('SQL'),[pair,filter]=useState('All pairs'),[sort,order]=useState('Frequency'),[search,query]=useState(''),[more,expand]=useState(false)
 const cols=[...new Set([focus,'Excel','SQL','Python','Statistics','Accounting','Recruiting','Teaching','Photoshop','Nursing'])]
 const counts=new Map(t.categories.map(x=>[x.category+'|'+x.skill,x.mentions]))
 const heat=sorted(Object.entries(d.eda.categories),([k,n])=>(counts.get(k+'|'+focus)||0)/n)
 const shown=more?heat:heat.slice(0,8)
 const matches=t.pairs.filter(p=>pair==='All pairs'||p.first===pair||p.second===pair)
 const top=sorted(matches,x=>sort==='Frequency'?x.count:x.lift).slice(0,12)
 const gap=sorted(t.skills.filter(x=>x.skill.toLowerCase().includes(search.trim().toLowerCase())),x=>x.gap_pp)
 const visible=search||gap.length<14?gap:[...gap.slice(0,6),...gap.slice(-7)]
 const max=Math.max(...t.skills.map(x=>Math.abs(x.gap_pp)))
 const selected=t.skills.find(s=>s.skill===focus)!
 const [group,n]=heat[0]
 const hits=counts.get(group+'|'+focus)||0
 return <>
 <article><div className="rhead"><h2>Which fields mention a skill most often?</h2><Choose label="Rank by skill" value={focus} options={terms} change={choose}/></div>
 <small>{cvNote} · darker shades indicate a higher percentage within the row. The first skill sets the order.</small>
 <Insight>{hits?<>{family(group)} leads for {focus} with {hits} of {n} records ({pct(hits,n)}), compared with {pct(selected.resume_pct)} across all categories.</>:'No resume mentions this term.'}</Insight>
 <div className="heat"><Table columns={['Category (records)',...cols]} rows={[...shown,['Overall',ncv] as [string,number]].map(([k,n])=>[family(k)+' ('+n+')',...cols.map(s=>{
 const c=k==='Overall'?t.skills.find(x=>x.skill===s)!.resume_n:counts.get(k+'|'+s)||0
 return <span title={c+' of '+n} style={{backgroundColor:'rgba(5,105,91,'+(.04+c/n*.95)+')',color:c/n>.55?'white':'#143c36'}}>{pct(c,n)}</span>
 })])}/></div>
 <button onClick={()=>expand(!more)}>{more?'Show top eight':'Show all categories'}</button><small>Small groups are sensitive to a few mentions. Some labels overlap with terms such as accounting.</small></article>
 <article><h2>How common are signature skills?</h2><small>{cvNote} · within-category mentions on a 0–100% scale</small>
 {['ACCOUNTANT','HR','TEACHER','DESIGNER','HEALTHCARE'].map((category,i)=>{
 const skill=['Accounting','Recruiting','Teaching','Photoshop','Nursing'][i]
 const n=counts.get(category+'|'+skill)||0,total=d.eda.categories[category]
 return <Bar key={category} label={family(category)+' · '+skill} value={n} max={total} text={n+' / '+total}/>
 })}
 <p>Python appears in 11 of 118 engineering resumes but only 40 of 2,476 overall. A large relative difference can depend on a small number of mentions.</p></article>
 <article><div className="rhead"><h2>Skills that occur together</h2><Choose label="Includes" value={pair} options={['All pairs',...terms.filter(s=>t.pairs.some(x=>x.first===s||x.second===s))]} change={filter}/><Choose label="Order by" value={sort} options={['Frequency','Lift']} change={order}/></div>
 <small>{cvNote} · up to 12 pairs with five or more co-mentions. Lift compares observed frequency with the rate expected under independence.</small>
 <Table columns={['First skill','Second skill','Together','All resumes','Among first skill','Lift']} rows={top.map(x=>{
 const first=pair===x.second?x.second:x.first
 return [first,first===x.first?x.second:x.first,x.count,pct(x.count,ncv),pct(x.count,t.skills.find(s=>s.skill===first)!.resume_n),x.lift.toFixed(2)+'×']
 })}/>
 <p>Frequent pairs can reflect common terms. High lift can come from very few records. Neither proves that one skill is a prerequisite for the other.</p></article>
 <article><div className="rhead"><h2>Where mention rates differ</h2><label className="choose">Find a skill<input type="search" placeholder="Search skills" value={search} onChange={e=>query(e.target.value)}/></label></div>
 <small>{cvNote}. {jobNote}. {search?'Showing matching skills.':'Six largest positive and seven largest negative differences.'} Difference = posting rate minus resume rate, in percentage points.</small>
 <div className="gapLine key"><b>Skill</b><b>CV</b><b>Jobs</b><span>← CV · Jobs →</span><b>Gap</b></div>
 {visible.map(x=><div className="gapLine" key={x.skill}><span>{x.skill}</span><span>{pct(x.resume_pct)}</span><span>{pct(x.posting_pct)}</span><div className="splitRail"><div style={{width:pct(Math.abs(x.gap_pp),2*max),[x.gap_pp<0?'right':'left']:'50%',background:x.gap_pp<0?'#117565':'#bc6422'}}/></div><b>{pp(x.gap_pp)}</b></div>)}
 {!visible.length&&<p>No matching skills.</p>}
 <Insight>Patient care appears more frequently in postings. Sales and training appear more frequently in resumes. Differences in occupation, market, date and document length prevent interpreting these gaps as worker shortages.</Insight></article></>
}
function Timeline({source,heading}:{source:string,heading:string}){
 const all=t.time_coverage.filter(x=>x.source===source)
 const linked=source==='LinkedIn'
 const rows=all.filter(x=>linked?x.date_or_month.startsWith('2024-04'):x.date_or_month!=='unknown')
 const [i,set]=useState(rows.indexOf(sorted(rows,x=>x.retained)[0]))
 const max=Math.max(...rows.map(x=>x.retained))
 const sum=rows.reduce((a,x)=>a+x.retained,0)
 return <article><h2>{heading}</h2><small>{source} · {num(sum)} records shown of {num(all.reduce((a,x)=>a+x.retained,0))} · zero to {num(max)} per {linked?'day':'month'}. Choose a bar for counts.</small>
 <div className="timeValue" aria-live="polite">{rows[i].date_or_month} · <b>{num(rows[i].retained)} postings</b> · {pct(rows[i].retained,sum)} of this window</div>
 <div className="timeline">{rows.map((x,j)=><button key={x.date_or_month} aria-label={x.date_or_month+' · '+x.retained+' postings'} aria-pressed={i===j} title={x.date_or_month+' · '+x.retained} onFocus={()=>set(j)} onClick={()=>set(j)} onMouseEnter={()=>set(j)}>
 <span style={{height:pct(x.retained,max)}}/><em>{linked?j+1:'NDJFMAMJJASONDJ'[j]}</em></button>)}</div>
 {linked?<p>April 18 and 19 account for {pct(rows[17].retained+rows[18].retained,all.reduce((a,x)=>a+x.retained,0))} of the full LinkedIn sample. Another 339 records fall in January through March.</p>:<p>May 2016 has the most records. July has no retained rows. Five records lack dates.</p>}</article>
}
function Markets({d}:{d:Summary}){
 const [market,pick]=useState('India'),[full,setFull]=useState(false)
 const list=sorted(t.catalog.filter(x=>x.market===market),x=>x.records)
 const total=list.reduce((s,x)=>s+x.records,0)
 return <>
 <Insight>These charts show when the retained ads were posted. Platforms, periods and market definitions differ. Sparse dates can reflect gaps in collection, so these counts cannot establish a long-term hiring trend.</Insight>
 <Timeline source="LinkedIn" heading="Daily postings · April 1–20, 2024"/>
 <Timeline source="Naukri" heading="Monthly postings · November 2015 to January 2017"/>
 <article><div className="rhead"><h2>Which roles make up the catalog?</h2><Choose label="Market" value={market} options={['India','US']} change={pick}/></div>
 <small>{market==='India'?'Naukri 2015–17':'LinkedIn 2024'} · {num(total)} dated catalog postings. Bars scaled to the most common role. Percentages use all catalog postings in this market.</small>
 {list.slice(0,full?list.length:8).map(x=><Bar key={x.role} label={x.role} value={x.records} max={list[0].records} text={x.records+' · '+pct(x.records,total)}/>)}
 <button onClick={()=>setFull(!full)}>{full?'Show top eight':'Show all roles'}</button>
 <Table columns={['Market','Retained','Catalog','Coverage']} rows={Object.entries(d.eda.markets).map(([k,n])=>{const count=t.catalog.reduce((a,x)=>a+(x.market===k?x.records:0),0);return [k,num(n),num(count),pct(count,n)]})}/>
 <small>Markets use address patterns and selected Indian cities. Only roles with at least three matching ads and two recurring skills appear after filtering in the explorer.</small></article>
 <article><h2>Inside a Data Analyst posting</h2><small>58 ads · 56 US LinkedIn listings in 2024 and two Indian Naukri listings from 2015–17. The comparison group contains 119 undated information technology resumes across experience levels.</small>
 <Table columns={['Skill','Ads / 58','Ad rate','IT / 119','IT rate','Weight factor']} rows={t.analyst.map(x=>[x.skill,x.job_mentions,x.job_share,x.IT_mentions,x.IT_share,x.weight_factor+'×'])}/>
 <Insight>Excel appears frequently in the ads. SQL is particularly common in IT resumes. Recruiting may describe the employer’s hiring process, so a mention alone cannot establish a requirement.</Insight></article></>
}

function Pay({d}:{d:Summary}){
 const [period,set]=useState('Annual')
 const annual=period==='Annual'
 const rows=sorted(t.pay.filter(x=>x.period===(annual?'year':'hour')),x=>x.median)
 const max=Math.ceil(Math.max(...rows.map(x=>x.q3))/(annual?10000:5))*(annual?10000:5)
 const money=(v:number)=>v.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:annual?0:2})
 return <>
 <article><div className="rhead"><h2>Advertised pay in US postings</h2><Choose label="Pay period" value={period} options={['Annual','Hourly']} change={set}/></div>
 <small>LinkedIn 2024 · USD per {annual?'year':'hour'} · at least ten ranges per role and unit. The line shows the middle 50% of advertised midpoints. The dot marks the median.</small>
 <div className="payRow key"><span>Role</span><div className="ends"><span>$0</span><span>{money(max)}</span></div><b>Median</b></div>
 {rows.map(x=><div key={x.role} className="payRow"><span>{x.role}</span><div className="payTrack" title={money(x.q1)+' – '+money(x.q3)}><div style={{left:pct(x.q1,max),width:pct(x.q3-x.q1,max)}}/><i style={{left:pct(x.median,max)}}/></div><b>{money(x.median)}</b></div>)}
 <Table columns={['Role','Ranges / ads','Q1','Median','Q3']} rows={rows.map(x=>[x.role,x.ranges+' / '+x.US_postings,money(x.q1),money(x.median),money(x.q3)])}/>
 <small>Monthly salaries with an explicit unit are annualized. Hourly pay stays separate. These values describe historic advertisements. They do not predict an individual offer.</small></article>
 <Insight>Only {num(d.eda.salary_observed)} of {num(jobs)} retained ads ({pct(d.eda.salary_observed,jobs)}) supplied usable pay ranges. None of the {num(d.eda.markets.India)} postings assigned to India produced a reliable range. Missing pay may bias the results.</Insight></>
}
function Models({d}:{d:Summary}){
 const [part,set]=useState('Test'),[k,select]=useState('8')
 const rows=t.retrieval.filter(x=>x.partition===(part==='Test'?'test':'dev'))
 const pair=t.paired_bootstrap[0]
 const cluster=d.metrics.clusters.find(x=>x.k===+k)!
 return <>
 <article><div className="rhead"><h2>Can we recover the recorded category?</h2><Choose label="Split" options={['Test','Development']} value={part} change={set}/></div>
 <small>Top-five recall · {rows[0].n} undated Kaggle resumes · 24 possible categories</small>
 {rows.map(x=><Bar key={x.method} label={labels[x.method]} value={x.recall5} max={1} text={Math.round(x.n*x.recall5)+' · '+pct(x.recall5,1)}/>)}
 <Table columns={['Method','First choice','Precision@5','Recall@5','MRR','NDCG@5']} rows={rows.map(x=>[labels[x.method],pct(x.top1,1),(100*x.precision5).toFixed(2)+'%',pct(x.recall5,1),x.mrr.toFixed(3),x.ndcg5.toFixed(3)])}/>
 <small>Only one category per record counts as relevant, so precision at five cannot exceed 20%. Mean reciprocal rank rewards earlier hits. NDCG at five discounts later matches within the top five.</small>
 {part==='Test'&&<Insight>Hybrid found {pair.hybrid_only} test labels missed by TF-IDF and missed {pair.tfidf_only} found by TF-IDF. The 95% paired bootstrap interval for this difference is {pp(pair.lower_pp)} to {pp(pair.upper_pp)} across {num(pair.draws)} resamples. It includes zero, so the apparent advantage is uncertain.</Insight>}
 <details><summary>How the experiment works</summary><p>Content hashes split the resumes into 1,971 training, 255 development and 250 test records. We rank average training vectors for each category by cosine similarity. Hybrid averages binary skill and MiniLM similarities. Source labels measure category retrieval, not career suitability.</p>
 <p>Pretrained MiniLM processed {num(d.model.n)} records including {num(t.corpus[0].jobs)} job postings. We averaged normalized representations of {num(d.model.chunks)} chunks of section-level skill terms, using windows of {d.model.window} tokens with 35-token overlap. Only resumes entered this evaluation. Removing free text loses some context.</p>
 <small>all-MiniLM-L6-v2 · revision {d.model.revision}</small></details></article>
 <article><h2>How stable are the skill clusters?</h2><small>{cvNote} · K-means on normalized resume vectors</small>
 <Table columns={['Groups','Cosine silhouette','Seed agreement','Label agreement']} rows={t.clusters.map(x=>[x.k,x.silhouette.toFixed(3),x.stability_ari.toFixed(3),x.category_ari.toFixed(3)])}/>
 <p>Eight groups reproduced most closely across seeds 42 and 43. Sixteen groups had the best separation. Agreement uses the adjusted Rand index, where 1 means identical membership and 0 indicates chance-level agreement.</p>
 <Choose label="Explore clusters" value={k} options={t.clusters.map(x=>String(x.k))} change={select}/>
 <Table columns={['Cluster','Resumes','Most frequent','Second','Third']} rows={sorted(cluster.groups.map((g,i)=>({...g,index:i+1})),g=>g.n).map(g=>[g.index,g.n,...g.skills.slice(0,3).map(([s,n])=>s+' ('+n+')')])}/>
 <small>Numbers in parentheses count mentions within each cluster. Cluster numbers are identifiers, not ranks.</small></article></>
}
function Impact(){
 const tests=t.sensitivity.filter(x=>x.rank===1)
 const [profile,set]=useState(tests[0].synthetic_profile)
 const changed=tests.filter(x=>t.sensitivity.some(y=>y.synthetic_profile===x.synthetic_profile&&y.old_role!==y.new_role)).length
 const sim=t.simulation[0]
 return <>
 <article><h2>What changed with combined evidence?</h2>
 <p>Across {tests.length} synthetic profiles, the first choice stayed the same. The order or membership of the top five changed for {changed}. This checks score sensitivity. Independent reviewers still need to assess career relevance.</p>
 <Table columns={['Top role','Posting only','Adjusted fit','Change']} rows={tests.map(x=>[x.new_role,pct(x.old_fit),pct(x.new_fit),pp(x.new_fit-x.old_fit)])}/>
 <Choose label="Inspect a synthetic profile" value={profile} options={tests.map(x=>x.synthetic_profile)} change={set}/>
 <Table columns={['Rank','Posting only','Fit','Adjusted ranking','Fit']} rows={t.sensitivity.filter(x=>x.synthetic_profile===profile).map(x=>[x.rank,x.old_role,pct(x.old_fit),x.new_role,pct(x.new_fit)])}/>
 <small>Fixed skills-only examples · catalog v3 · combined coverage v3. No personal profiles were used.</small></article>
 <article><h2>How the adjustment works</h2>
 <p>For each skill already in the posting, <b>p</b> is the share of all documents mentioning the skill, <b>r</b> is its share among resumes and <b>q</b> is the rate for the mapped category. The exploratory weight multiplier is <b>1 − 0.35p + 0.50 × max(0, q − r)</b>.</p>
 <p>We omit the category boost when no broad comparison group applies or the group has fewer than five mentions. Resume evidence can change a weight but cannot invent a requirement.</p>
 <Insight><b>{sim.role} example</b><br/>{sim.profile}. Adding “{sim.added}” hypothetically raises fit from {pct(sim.current_fit)} to {pct(sim.new_fit)}. Scoring the ads separately, {sim.after_posts} instead of {sim.before_posts} of 58 historical postings reach the {sim.threshold}% threshold.</Insight>
 <p>A new label can change the score even when someone already knows the technique. Review their project evidence before recommending a course. The available records cannot support an experience-matched applicant percentile.</p></article></>
}
export default function Research(){
 const [summary,load]=useState<Summary|null>(null),[error,fail]=useState(''),[section,select]=useState(0)
 useEffect(()=>{
 const ctrl=new AbortController()
 fetch('/research/summary',{signal:ctrl.signal}).then(async res=>{
 if(!res.ok)throw Error('Research data unavailable. Please retry.')
 const d:Summary=await res.json()
 if(d.model.combined!==study.combined||d.catalog!==study.catalog||d.model.records!==study.records||d.model.sha256!==study.vectors||d.scoring_model!=='combined coverage v3'||d.postings!==t.catalog.reduce((a,x)=>a+x.records,0))throw Error('This report differs from the active catalog. Rebuild the analysis report and frontend to view this study.')
 load(d)
 }).catch(e=>{if(!ctrl.signal.aborted)fail(e.message)})
 return ()=>ctrl.abort()
 },[])
 if(error)return <p role="alert">{error}</p>
 if(!summary)return <p role="status">Loading research…</p>
 const d=summary
 return <div className="study">
 <div className="studyIntro"><div className="rhead"><div><strong>RESEARCH / {d.catalog.toUpperCase()} · 13 DEC 2026</strong><h1>What the data shows</h1></div><div className="exports"><button onClick={()=>download('pdf')}>↓ Report PDF</button><button onClick={()=>download('zip')}>↓ CSV tables</button></div></div>
 <div className="numbers">{[[t.corpus[0].input,'Combined rows'],[t.corpus[0].retained,'Clean documents'],[t.corpus[0].resumes,'Resumes'],[t.corpus[0].jobs,'Job postings']].map(([n,s])=><div key={s}><b>{num(+n)}</b><span>{s}</span></div>)}</div></div>
 <div className="switches" role="group" aria-label="Research sections">{sections.map((s,i)=><button key={s} aria-pressed={section===i} onClick={()=>select(i)}>{s}</button>)}</div>
 {section>0&&<small className='scope'>Career sample · {num(ncv)} resumes and {num(jobs)} entry-filtered ads selected from the combined dataset. Each chart identifies its own denominator.</small>}
 {[<Combined/>,<Overview d={d}/>,<Skills d={d}/>,<Markets d={d}/>,<Pay d={d}/>,<Models d={d}/>,<Impact/>][section]}
 </div>
}




