import WorldMap from './WorldMap'
import RolePage,{inspect,forget} from './RolePage'
import Research from './Research'
import {Comparison,RoleComparison,type Reference,type RoleStats} from './Reference'
import {resources,prerequisites,practice} from './learning'
import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'

export type Profile=Record<string,string|boolean>
type Source={source:string,market:string,period:string[],n:number,missing:number,employers:[string,number][],salary:{currency:string,unit:string,n:number,quartiles:number[]}[]}
export type Role={counts:Record<string,number>,required:Record<string,number>,supported:string[],reference:RoleStats,posting_only:number,title:string,n:number,matched:string[],missing:string[],current:{fit:number,skill:number,evidence:number|null},simulated:{fit:number},confidence:string,benchmark:{reason:string},roadmap:{skill:string,demand:number,gain:number,fit_gain:number,combined?:{records:number,mentions:number,strongest:{skill:string,n:number,count:number,rate:number}|null},family_count:number|null}[],current_jobs:number,simulated_jobs:number,threshold:number,sources:Source[]}
type Results={reference:Reference,simulated_reference:Reference|null,simulated_roles:{title:string,fit:number}[],roles:Role[],recognized:string[],warning:string}
const fields=['skills','projects','education','field','experience','courses','certifications','internships','proficiency','interests']
const names:Record<string,string>={skills:'Skills',projects:'Projects',field:'Field of study',interests:'Interests · tie-breaker'}
async function api(path:string,options?:RequestInit){
 const res=await fetch(path,options)
 const data=await res.json()
 if(!res.ok)throw Error(data.detail||'Please try again.')
 return data
}
function SourcePanel({sources}:{sources:Source[]}){
 return <details><summary>Employers & advertised pay</summary>{sources.map(s=><section key={s.market+s.source}>
 <strong>{s.market} · {s.source} · {s.n} postings</strong>
 <p>{s.period.join(' to ')} · {s.missing} without usable pay ranges</p>
 <p>{s.employers.map(([c,n])=>c+' ('+n+')').join(' · ')||'Employer unavailable'}</p>
 {s.salary.length?s.salary.map(p=><p key={p.unit+p.currency}>{p.currency} per {p.unit} · Median {p.quartiles[1].toLocaleString()} · middle 50% {p.quartiles[0].toLocaleString()}–{p.quartiles[2].toLocaleString()} · n = {p.n} advertised range midpoints</p>):<p>Fewer than 10 usable ranges in each pay group.</p>}
 </section>)}<small>Historical listings only. Monthly ranges annualized. Employer counts show observed postings.</small></details>
}
function App(){
 const [research,view]=useState(location.hash==='#research'),[p,set]=useState<Profile>({}),[result,show]=useState<Results|null>(null),[added,simulate]=useState<string[]>([]),[msg,status]=useState(''),[upload,parsed]=useState(''),[busy,loading]=useState(false)
 useEffect(()=>{
 const sync=()=>{view(location.hash==='#research');window.scrollTo(0,0)}
 window.addEventListener('hashchange',sync)
 return ()=>window.removeEventListener('hashchange',sync)
 },[])
 const token=useRef(0)
 function edit(next:Profile){forget();token.current++;loading(false);set(next);show(null);simulate([]);status('')}
 function clear(){edit({});parsed('');location.hash='';view(false)}
 async function run(extra:string[]=[],file?:File){
 const id=++token.current; loading(true);status('')
 try{
 if(file){
 if(file.size>4000000)throw Error('Choose a file under 4 MB.')
 const d=await api('/profiles/parse',{method:'POST',body:file,headers:{'Content-Type':file.type}})
 if(id!==token.current)return
 parsed(d.skills.join(', ')||'No recognized skills. Enter them below.')
 edit({...p,skills:[p.skills,...d.skills].filter(Boolean).join(', ')})
 }else{
 const d=await api(extra.length?'/simulate':'/recommendations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...p,hypothetical:extra})})
 if(id!==token.current)return
 if(!d.reference){status('This server is outdated. Open the updated app on port 8772.');return}
 simulate(extra);show(d)
 if(!extra.length)requestAnimationFrame(()=>document.getElementById('results')?.focus())
 }
 }catch(e){if(id===token.current)status((e as Error).message)}finally{if(id===token.current)loading(false)}
 }
 function field(k:string){return <label key={k}>{names[k]||k[0].toUpperCase()+k.slice(1)}<textarea rows={k==='skills'?3:2} placeholder={k==='skills'?'Python, Excel, SQL…':k==='projects'?'What did you build, and with which tools?':''} maxLength={4000} value={String(p[k]||'')} onChange={e=>edit({...p,[k]:e.target.value})}/></label>}
 return <><header><nav><b><i>↗</i> Kaushal</b><button onClick={()=>{location.hash=research?'':'research'}}>{research?'Career explorer':'Research'}</button><button onClick={clear}>Clear profile</button></nav></header>
 <main>{research?<Research/>:<><div className={result?"intro":"intro welcome"}><strong>CAREER DISCOVERY / EARLY CAREERS</strong><h1>Not sure what career to choose?</h1><p>Explore roles through the skills you already have. A resume is optional.</p></div>
 <div className={result?"layout":"landing"}><article><h2>Your profile</h2><label className="upload">Import skills from PDF or DOCX<input type="file" accept=".pdf,.docx" onChange={e=>{const f=e.target.files?.[0];if(f)run([],f);e.target.value=''}}/></label><small>Local processing only · 4 MB limit · no upload saved</small>
 {upload&&<p>Extracted for review — {upload}</p>}<div className="entryfields">{field('skills')}{field('projects')}</div>
 <details><summary>Education, experience & interests</summary>{fields.slice(2).map(field)}<small>Education, field and proficiency are for your notes. Evidence uses projects, courses, certifications, internships and experience.</small></details>
 <label>Job market<select value={String(p.market||'')} onChange={e=>edit({...p,market:e.target.value})}><option value="">All supported markets</option><option>India</option><option>US</option></select></label>
 <label><input type="checkbox" checked={!!p.remote} onChange={e=>edit({...p,remote:e.target.checked})}/> Explicitly remote only</label>
 <button className="primary" disabled={busy} onClick={()=>run()}>Explore careers →</button><p role="status">{busy?'Analyzing…':msg}</p></article>
 <div id="results" tabIndex={-1}>{result&&<>
 <h2>Your matches</h2><p>Recognized skills · {result.recognized.join(', ')||'None yet'}</p><small>{result.warning} Fit is not hiring probability.</small>
  {!!result.recognized.length&&<Comparison data={result.reference}/>}
 {added.length>0&&<article aria-live="polite"><h2>With hypothetical skills</h2>
 {result.simulated_roles.map(x=><div className="statline" key={x.title}><b>{x.title}</b><span>{x.fit}% fit</span></div>)}
 <small>Closest resume categories · {result.simulated_reference?.categories.map(x=>x.family).join(' · ')||'Insufficient overlap'}</small>
 <p>Your current matches below stay unchanged.</p></article>}
 {!result.roles.length&&<article>Insufficient evidence. Add specific tools or activities, or broaden your market filter.</article>}
 {added.length>0&&<div className="stick">Hypothetical · {added.join(', ')} <button onClick={()=>run()}>Reset</button></div>}
 {result.roles.map(r=><article key={r.title} className="recommendation" onClick={e=>{if(!(e.target as Element).closest('details,button,a,input,label')&&!window.getSelection()?.toString())inspect(r,p)}}><div className="row"><h2>{r.title}</h2><strong>{r.current.fit}% fit</strong></div><progress value={r.current.fit} max={100}/><p>{r.confidence} · {r.n} historical postings</p>
 <div>{r.matched.map(s=><span className="pill" key={s}>{s}</span>)}</div>
 <p><button className="primary reportlink" onClick={()=>inspect(r,p)}>View role &amp; ATS match ↗</button></p>
 <div className="skilllinks">{r.roadmap.slice(0,5).map(x=><button key={x.skill} onClick={()=>inspect(r,p,x.skill)}>{x.skill} ↗</button>)}</div>
 <p>Missing mentions · {r.missing.join(', ')||'All tracked skills covered'}</p>
 <details><summary>How your fit was calculated</summary><p>Weighted coverage {r.current.skill}% · Supporting evidence {r.current.evidence===null?'unknown, coverage only':r.current.evidence+'% (25% of fit)'}</p><p>Up to ten recurring terms, weighted by posting frequency, combined skill frequency and resume evidence. Required terms count 1.5×, preferred 1.2× and broad terms 0.35×. Mentions can be optional.</p><p>{r.benchmark.reason}</p></details>
 <RoleComparison data={r.reference} base={r.posting_only} fit={r.current.fit}/><SourcePanel sources={r.sources}/>
 <details><summary>Learning roadmap & what-if</summary><p>At least {r.threshold}% fit · {r.current_jobs} of {r.n} postings now. Hypothetical fit {r.simulated.fit}% · {r.simulated_jobs} postings.</p>
 {r.roadmap.map(x=><label key={x.skill}><input type="checkbox" disabled={busy} checked={added.includes(x.skill)} onChange={()=>run(added.includes(x.skill)?added.filter(s=>s!==x.skill):[...added,x.skill])}/> {x.skill} · {x.demand} postings · +{x.gain} postings if added alone <small>+{x.fit_gain} fit points {x.family_count!==null&&<>· {x.family_count}/{r.reference.n} comparison resumes mention this</>}</small>
  {!!x.combined?.records&&<small>Combined study · {x.combined.mentions.toLocaleString()} of {x.combined.records.toLocaleString()} documents mention {x.skill}. {x.combined.strongest&&<>Among those mentioning {x.combined.strongest.skill}, {x.combined.strongest.count.toLocaleString()} of {x.combined.strongest.n.toLocaleString()} also mention {x.skill} ({x.combined.strongest.rate}%).</>}</small>}
 {prerequisites[x.skill]?.filter(k=>!result.recognized.includes(k)).map(k=><small key={k}>Suggested first step · {k}</small>)}
 {practice[x.skill]&&<small>{practice[x.skill]}</small>}
 {resources[x.skill]&&<a href={resources[x.skill]} target="_blank" rel="noreferrer"> Study {x.skill} ↗</a>}</label>)}
 {r.roadmap.length>0&&<p>Practice {r.roadmap[0].skill} by creating a short {r.title.toLowerCase()} case study. Publish a worked example, check the result and explain one trade-off.</p>}</details></article>)}</>}</div></div><WorldMap/></>}</main></>
}
async function mount(){
 const root=createRoot(document.getElementById('root')!)
 if(location.hash.startsWith('#role/')){root.render(<RolePage/>);return}
 if(location.port==='8770'){
  const health=await api('/health').catch(()=>null)
  if(!health?.scoring_model?.includes('resume-weighted')){
   root.render(<main><article><h1>Career explorer has moved</h1><a href="http://127.0.0.1:8772/">Open the updated resume comparison →</a></article></main>)
   return
  }
 }
 root.render(<App/>)
}
mount()






