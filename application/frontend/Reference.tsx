import React from 'react'

type Term={skill:string,overall:number}
export type Reference={
 total:number, source:string, period:string,
 categories:{family:string,n:number,shared:(Term&{count:number})[],related?:string[]}[],
 pairs:{skills:string[],count:number}[]
}
export type RoleStats={combined_total:number,total:number,family:string|null,n:number,terms:(Term&{combined:number,family_count:number|null,factor:number})[]}
const name=(family:string)=>family.replaceAll('-',' ').toLowerCase().replace(/\b\w/g,s=>s.toUpperCase()).replace(/^Hr$/,'HR')
const pct=(n:number,d:number)=>(100*n/d).toFixed(1)+'%'

export function Comparison({data}:{data:Reference}){
 return <article className="comparison">
 <strong>RESUME COMPARISON</strong><h2>Where your skills stand out</h2>
 <small>{data.total.toLocaleString()} records · {data.source} · period {data.period}. These broad categories span experience levels and markets.</small>
 {data.categories.map((c,i)=><section key={c.family}>
 <b>{i+1}. {name(c.family)}</b> · {c.n} resumes
 {c.shared.map(s=><div className="statline" key={s.skill}><span>{s.skill}</span><span>{s.count}/{c.n} · {pct(s.count,c.n)} vs {pct(s.overall,data.total)} overall</span></div>)}
 {!!c.related?.length&&<small>Related roles with skill overlap · {c.related.join(' · ')}</small>}
 </section>)}
 {!data.categories.length&&<p>Too little distinctive overlap. Try adding more specific skills or project tools.</p>}
 <details><summary>Skill combinations and method</summary>
 {data.pairs.map(p=><p key={p.skills.join()}>{p.skills.join(' + ')} appeared together in {p.count} of {data.total.toLocaleString()} records.</p>)}
 <small>We show up to three common pairs with at least five mentions. A category needs 30 records and two specific skills each appearing at least five times and 1.25× as frequently as in the full sample. We rank by summed log frequency ratios, capped at 3 per skill. Category overlap suggests areas to explore. It does not measure eligibility or applicant standing.</small></details>
 </article>
}
export function RoleComparison({data,base,fit}:{data:RoleStats,base:number,fit:number}){
 return <details><summary>Combined evidence · {data.family?name(data.family):'All categories'}</summary>
 <p>Posting-only fit {base}% → adjusted fit {fit}%</p>
 <small>{data.family?name(data.family)+' is a broad comparison group assigned to this role. It covers '+data.n+' resumes across experience levels.':'No reliable category mapping. Only overall frequencies apply.'} The same reference sample applies to every market.</small>
 <p>Skill weights use all {data.combined_total.toLocaleString()} documents. The group comparison uses only resumes.</p><div className="scrollTable"><table><thead><tr><th>Skill</th>{data.family&&<th>Group</th>}<th>Resumes</th><th>Combined</th><th>Weight</th></tr></thead>
 <tbody>{data.terms.map(x=><tr key={x.skill}><td>{x.skill}</td>{x.family_count!==null&&<td>{pct(x.family_count,data.n)}</td>}<td>{pct(x.overall,data.total)}</td><td>{pct(x.combined,data.combined_total)}</td><td>{x.factor.toFixed(3)}×</td></tr>)}</tbody></table></div>
 <small>Each job weight starts at 1× its original value. We subtract 0.35 times the combined mention rate and add 0.5 times any positive difference between the group and overall resume rates with at least five mentions. These exploratory weights also apply to simulated postings. No hiring outcomes were used.</small>
 </details>
}

