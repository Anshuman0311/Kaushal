import {us} from './us'
import {indiaTitles} from './indiaTitles'
import {national} from './national'
import React,{useEffect,useState} from 'react'
import type {Role,Profile} from './main'
import {guides} from './guides'
import {market} from './market'
import {practice,resources} from './learning'

type Snapshot={r:Role,focus?:string,education:boolean,work:boolean,country:string,filter:string}
const channels=new Set<BroadcastChannel>()
export function forget(){
 for(const c of channels){c.postMessage('clear');c.close()}
 channels.clear()
}
export function inspect(r:Role,p:Profile,focus?:string){
 const key=crypto.randomUUID()
 const c=new BroadcastChannel(key)
 const present=(...keys:string[])=>keys.some(k=>String(p[k]||'').trim())
 const snapshot:Snapshot={r,focus,education:present('education','field','courses','certifications'),
   work:present('experience','internships','projects'),country:String(p.market||''),filter:(p.market||'All markets')+(p.remote?' · Remote':'')}
 channels.add(c)
 c.onmessage=e=>{if(e.data==='ready')c.postMessage(snapshot)}
 window.open('/#role/'+key,'_blank','noopener,noreferrer')
}

function Chart({title,data,unit}:{title:string,data:Record<string,number>,unit:string}){
 const rows=Object.entries(data).sort(([a],[b])=>a.localeCompare(b)),max=Math.max(...Object.values(data))
 const delta=rows.at(-1)![1]-rows[0][1]
 const change=unit==='%'?delta:delta/rows[0][1]*100
 return <section className="history"><h3>{title}</h3>
 {rows[0][0].includes("–")?<strong>2017–18 to 2025 · Series breaks</strong>:<strong>{change>0?'+':''}{change.toFixed(2)}{unit==='%'?' percentage points':'%'} · {rows[0][0]}–{rows.at(-1)![0]}</strong>}
 {rows.map(([year,value])=><div key={year}><span>{year}</span><span className="track"><span style={{width:100*value/max+'%'}}/></span><b>{unit==='₹'||unit==='$'?unit:''}{value.toLocaleString(rows[0][0].includes("–")?'en-IN':'en-US')}{unit==='%'?'%':''}</b></div>)}
 </section>
}

export default function RolePage(){
 const [data,set]=useState<Snapshot|null>(null)
 useEffect(()=>{
  const c=new BroadcastChannel(location.hash.slice(6))
  c.onmessage=e=>{
   if(e.data==='clear'){set(null);document.title='Career explorer';c.close()}
   else if(e.data?.r){set(e.data);document.title=e.data.r.title+' | Career explorer'}
  }
  c.postMessage('ready')
  return ()=>c.close()
 },[])
 if(!data)return <main><article>Waiting for an active profile. If your profile changed, reopen the recommendation from <a href="/">Career explorer</a>.</article></main>
 const {r,focus,education,work,filter,country}=data
 const [code,summary,topic,project,group]=guides[r.title]
 const occupation=us.wages[code]
 const reference=us.roles[r.title as keyof typeof us.roles]
 const older:Record<string,string>='prior' in occupation?occupation.prior:{}
 const years=Object.keys(reference.history)
 const gapsUS=Array.from({length:2026-Number(years[0])},(_,i)=>String(Number(years[0])+i)).filter(y=>!years.includes(y))
 const india=national.india[group]
 const salary=indiaTitles[r.title]
 const estimate=national.estimates[r.title as keyof typeof national.estimates]
 const gaps=[...r.roadmap].sort((a,b)=>Number(b.skill===focus)-Number(a.skill===focus))
 const proof=r.matched.filter(s=>!r.supported.includes(s))
 return <><header><nav><b><i>↗</i> Career explorer / Role report</b><button onClick={()=>window.close()}>Close report</button></nav></header>
 <main className="report"><div className="intro"><strong>{filter} · {r.n} HISTORICAL POSTINGS</strong>
 <h1>{r.title}</h1><p>{summary}.</p></div>
 <article className="scorebox"><div><b>ATS-style skill match</b><h1>{r.current.skill}%</h1><progress max="100" value={r.current.skill}/></div>
 <div><h2>{r.matched.length} of {r.matched.length+r.missing.length} tracked skills · {r.current.fit}% overall fit</h2>
 Weighted keyword coverage across related ads, adjusted using the combined study. Overall fit also considers supporting evidence when available. This estimate cannot predict an employer’s ATS decision.
 <p>{r.sources.map(s=>s.market+' · '+s.period.join('–')+' ('+s.n+')').join(' / ')}</p></div></article>
 <article><h2>What to add to your resume</h2>
 <p>Only include work you can demonstrate. {focus&&<>Selected skill · <b>{focus}</b></>}</p>
 <h3>01 &nbsp; Skills to build</h3>
 {gaps.slice(0,5).map(x=><section className="gapitem" key={x.skill}>
 <b>{x.skill}</b> · {x.demand} ads · +{x.fit_gain} estimated fit points if added alone
 <div>{practice[x.skill]||'Show how you used '+x.skill+' in the project below and explain one decision.'} {resources[x.skill]&&<a href={resources[x.skill]} target="_blank" rel="noreferrer">Study {x.skill} ↗</a>}</div></section>)}
 {!gaps.length&&<p>All tracked skills appear in your profile. Prioritize examples of your work.</p>}
 <div className="grid"><section><h3>02 &nbsp; Education</h3>
 {education?'Connect your studies to this role with a relevant assignment.':'Add your degree or training, institution and completion date if applicable.'} Consider coursework in <b>{topic}</b>. Check local qualification and licensing rules for the specific vacancy.</section>
 <section><h3>03 &nbsp; Experience</h3>{work?'Strengthen an existing example with your contribution and a measurable result.':'Add a project or supervised placement and describe your contribution.'} {project}.
 {proof.length>0&&<p>Listed without a supporting example · <b>{proof.join(', ')}</b></p>}</section></div></article>
 <article><h2>Required skills and other mentions</h2>
 <p>Counts show ads mentioning each skill and the subset classified as required by wording. Check the actual vacancy for mandatory criteria.</p>
 {Object.keys(r.counts).sort((a,b)=>r.required[b]-r.required[a]||r.counts[b]-r.counts[a]).map(s=><div className="skillrow" key={s}><b>{s}</b><span>{r.counts[s]} mentions · {r.required[s]} required</span><strong>{r.supported.includes(s)?'Supported':r.matched.includes(s)?'Listed':'To build'}</strong></div>)}</article>
 {country!=='US'&&<article className="india-series"><h2>India · Salary and employment</h2>
 <h3>{r.title} · Annual base pay reference</h3>
 <strong>₹{salary.pay.toLocaleString('en-IN')} per year</strong> · {salary.title} · <a href={salary.url} target="_blank" rel="noreferrer">{salary.url.includes('indeed')?'Indeed':'Glassdoor'} ↗</a> · {salary.date}{salary.count&&' · '+salary.count+' reported salaries'}
 <p>Historical pay is modeled from this reference. The survey measures broader occupations. Employment counts apply to the whole group.</p>
 <div className="grid"><Chart title={r.title+' · Estimated INR'} unit="₹" data={estimate.pay}/><Chart title="Salaried workers · Group estimate" unit="" data={india.jobs}/></div>
 <p>Survey years run July to June through 2023–24. Calendar 2024 overlaps that period by six months. Occupation codes changed in 2021–22 and the survey was redesigned in 2025. Treat changes across these breaks cautiously.</p>
 <details><summary>How the estimates were calculated</summary>
 <p>{india.name} · NCO 2015 code {group} · approximate earlier NCO 2004 code {india.oldCode}.</p>
 <p>We annualize monthly base pay and use the role reference as a proxy for 2025, even when reported in 2026. Its position in the weighted 2025 pay distribution sets the percentile used each year ({(estimate.rank*100).toFixed(1)}%, limited to 10–90% to reduce extreme values).</p>
 <p>Each bar equals the role reference multiplied by that year's pay at this percentile divided by the equivalent 2025 pay, rounded to ₹1,000. This assumes a stable relative pay position. It cannot establish actual historical salaries for this title. Small samples and changes in the occupation mix can distort the trend.</p>
 <p>Survey responses · {Object.entries(india.samples).sort().map(([year,n])=>year+' ('+n+')').join(' · ')}</p>
 <small>July–June PLFS first visits with positive regular earnings. Small samples can fluctuate. Figures are nominal and cover all work arrangements.
 {' '}<a href="https://microdata.gov.in/nada/index.php/catalog/213/variable/V307" target="_blank" rel="noreferrer">MoSPI PLFS</a> · <a href="https://github.com/melvin-kunjumon/plfs_india/tree/52a8e608d6626d613700ed33faf10bf3778e5cf4/01_data/01_data_input/02_clean_data" target="_blank" rel="noreferrer">Survey data</a></small></details></article>}
 {country!=='India'&&<article className="us-series"><h2>US · Salary and employment</h2>
 <h3>{r.title} · Annual base pay reference</h3>
 <strong>${reference.pay.toLocaleString('en-US')} per year</strong> · {reference.title} · <a target="_blank" rel="noreferrer" href={'https://www.indeed.com/career/'+reference.title.replaceAll(' ','-')+'/salaries'}>Indeed ↗</a> · {reference.date}
 <p>{reference.n} posted salaries over {reference.months} months. {reference.unit==='hour'&&'Hourly pay annualized at 2,080 hours.'} Historical salaries are modeled estimates. Employment covers the broader occupation, {occupation.name}.</p>
 {gapsUS.length>0&&<p>Unavailable years · {gapsUS.join(', ')}</p>}
 <div className="grid"><Chart title={r.title+' · Estimated USD'} unit="$" data={reference.history}/><Chart title="Estimated employment · Occupation" unit="" data={occupation.jobs}/></div>
 <details><summary>Sources, annual medians and calculation</summary>
 <p>Each estimate scales the Indeed reference by the BLS occupational median for that year divided by the 2025 median, rounded to $100. This assumes the same relative pay over time. The 2026 reference stands in for 2025. These are nominal estimates, not observed annual salaries for this exact title.</p>
 <p>Older occupations may be broader. Overlapping samples, classification changes and the 2021 methodology change limit comparisons. <a target="_blank" rel="noreferrer" href="https://www.bls.gov/oes/oes_ques.htm">BLS guidance ↗</a></p>
 {Object.entries(occupation.pay).map(([y,v])=><p key={y}><a target="_blank" rel="noreferrer" href={Number(y)<2021?us.archive+us.files[y as keyof typeof us.files]:market.mirror}>{y} ↗</a> · ${v.toLocaleString('en-US')} · {older[y]||occupation.name}</p>)}</details></article>}
 {country&&<article><h2>{country} job market</h2><p>National indicators across all occupations.</p>
 <div className="grid">{Object.entries(national.indicators[country==='India'?'IND':'USA']).map(([id,series])=><section key={id}>
 <Chart title={id.includes('UEM')?'Unemployment · % of labor force':'Employment · % of people aged 15+'} data={series} unit="%"/>
 <a href={'https://data.worldbank.org/indicator/'+id+'?locations='+(country==='India'?'IN':'US')} target="_blank" rel="noreferrer">World Bank · modeled ILO estimates ↗</a></section>)}</div></article>}
 <article><h2>Global job market</h2><p>Worldwide context across all occupations. These indicators do not measure demand for {r.title} specifically.</p>
 <div className="grid">{Object.entries(market.world).map(([id,series])=><section key={id}>
 <Chart title={id.includes('UEM')?'Unemployment · % of labor force':'Employment · % of people aged 15+'} data={series} unit="%"/>
 <a href={'https://data.worldbank.org/indicator/'+id} target="_blank" rel="noreferrer">World Bank · modeled ILO estimates ↗</a></section>)}</div></article></main></>
}
