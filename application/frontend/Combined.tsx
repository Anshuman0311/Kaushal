import React,{useState} from 'react'
import study from './study'
import {Bar,Choose,Insight,Table,num,pct,sorted} from './Research'

export default function Combined(){
 const t=study.tables, c=t.corpus[0]
 const [picked,choose]=useState('All skills'),[pairSort,order]=useState('Occurrences'),[k,select]=useState('8')
 const [search,query]=useState('')
 const matches=t.combined_skills.filter(s=>s.skill.toLowerCase().includes(search.trim().toLowerCase()))
 const pairs=t.combined_pairs.filter(p=>picked==='All skills'||p.first===picked||p.second===picked)
 const listed=sorted(pairs,p=>pairSort==='Occurrences'?p.count:p.lift).slice(0,12)
 const terms=t.combined_skills.map(r=>r.skill).sort()
 const [base,test]=t.masked_test
 const [focus,changeFocus]=useState('Communication')
 const ordered=[focus,...t.combined_skills.filter(x=>x.skill!==focus).slice(0,7).map(x=>x.skill)]
 const pairCounts=new Map(t.combined_pairs.map(x=>[[x.first,x.second].sort().join('|'),x.count]))
 return <>
 <Insight><b>One combined dataset.</b> The three tables were concatenated before cleaning. Every retained document has equal weight. Job postings make up {pct(c.jobs,c.retained)} of the result, so these figures mostly reflect employer language. Use the early-career views for narrower questions.</Insight>
 <div className="duo">
 <article><h2>Top terms across all documents</h2>
 <small>Kaggle resumes, LinkedIn and Naukri ads · {num(c.retained)} documents · one mention per term per record</small>
 <label className="choose">Search all {c.vocabulary} terms<input type="search" placeholder="Try SQL or Excel" value={search} onChange={e=>query(e.target.value)}/></label>
 {matches.slice(0,search?matches.length:10).map(s=><Bar label={s.skill} key={s.skill} value={s.count} max={c.retained} text={num(s.count)+' · '+pct(s.percent)}/>)}
 {!matches.length&&<p>No matching terms.</p>}</article>
 <article><h2>From input to analysis</h2><small>Rows reconciled across the full table before selecting career sample records.</small>
 <Table columns={['Stage','Records','Input share']} rows={([
 ['Concatenated',c.input],['Short or incomplete',c.short_or_missing],['No recognized skill',c.no_features],['Exact duplicates',c.exact],['Near duplicates',c.near],['Retained',c.retained]] as [string,number][]).map(([name,n])=>[name,num(n),pct(n,c.input)])}/>
 <small>Shared duplicate checks found {c.across_sources} cross-source matches. The bounded search may miss others. Employer and job title contribute to the matching key.</small>
 <p>The career sample includes {num(c.career_sample)} of these documents. It keeps all {num(c.resumes)} resumes and {num(c.career_sample-c.resumes)} entry-filtered job postings.</p>
 </article></div>
 <article><h2>How many distinct skills appear together?</h2>
 <small>All {num(c.retained)} records · median {c.median_skills} recognized terms · middle 50% from {c.p25} to {c.p75} · median text length {num(c.median_chars)} characters</small>
 <div className="catBars distribution">{t.skill_counts.map(s=><Bar key={s.terms} label={s.terms===15?'15 or more':s.terms+' skill'+(s.terms===1?'':'s')} value={s.n} max={Math.max(...t.skill_counts.map(x=>x.n))} text={num(s.n)}/>)}</div>
 <small>Bars use the largest group as their maximum. Records without recognized terms were excluded.</small></article>
 <article><div className="rhead"><h2>Which terms appear together?</h2><Choose label="Highlight skill" options={terms} value={focus} change={changeFocus}/></div>
 <small>Read across each row. Cells show the percentage of records mentioning the row term that also include the column term. The selected term appears first, followed by seven frequent terms.</small>
 <div className="heat"><Table columns={['Given',...ordered]} rows={ordered.map(first=>{
 const n=t.combined_skills.find(x=>x.skill===first)!.count
 return [first,...ordered.map(second=>{
 const v=pairCounts.get([first,second].sort().join('|'))
 if(first===second||v===undefined)return first===second?'—':'<5 records'
 return <span title={num(v)+' of '+num(n)} style={{backgroundColor:'rgba(5,105,91,'+(.04+v/n*.95)+')',color:v/n>.55?'white':'#143c36'}}>{pct(v,n)}</span>
 })]})}/></div>
 <small>All {num(c.retained)} documents contribute. The same pair can show different percentages because each row uses a different denominator.</small>
 </article>
 <article><div className="rhead"><h2>Combined skill pairs</h2><Choose label="Pair includes" value={picked} options={['All skills',...terms]} change={choose}/><Choose label="Sort pairs" value={pairSort} options={['Occurrences','Lift']} change={order}/></div>
 <small>Top 12 pairs with at least five shared records. Lift compares observed frequency with what independent mentions would predict.</small>
 <Table columns={['First term','Second term','Together','All records','Given first term','Lift']} rows={listed.map(p=>{
 const first=picked===p.second?p.second:p.first
 return [first,first===p.first?p.second:p.first,num(p.count),pct(p.percent),pct(p.count,t.combined_skills.find(x=>x.skill===first)!.count),p.lift.toFixed(2)+'×']})}/>
 {!pairs.length&&<p>No pairs meet the minimum for this skill.</p>}
 <small>“Given first term” is the share of records with the first term that also mention the second. Rare terms can have high lift even when the count is small.</small></article>
 <article><h2>Can the combined data recover a hidden skill?</h2>
 <p>We kept identical skill sets in the same split. Training used {num(test.training)} documents. Of {num(test.held_out)} held-out documents, {num(test.eligible)} had at least three skills. One term was hidden in each eligible document.</p>
 {t.masked_test.map(m=><Bar key={m.method} label={m.method} value={m.top5} max={100} text={pct(m.top5)+' top five'}/>)}
 <Table columns={['Method','First guess','Top five','Top-five hits']} rows={t.masked_test.map(m=>[m.method,pct(m.top1),pct(m.top5),num(m.hits)])}/>
 <Insight>The difference is {(test.top5-base.top5).toFixed(1)} percentage points. This tests recovery of a term in a document. It cannot establish the effect of learning a skill on hiring.</Insight>
 <details><summary>Test method</summary><p>Frequency ranks terms by their training count. Co-occurrence adds the training probability of each candidate term given each visible skill. Both exclude visible terms. The split and task do not use source or category labels.</p></details></article>
 <article><div className="rhead"><h2>Which skills cluster together?</h2><Choose label="Combined clusters" value={k} options={['8','16','24']} change={select}/></div>
 <small>MiniLM vectors for all {num(c.retained)} records. Mini-batch k-means uses equal document weights. Silhouette measures separation on a fixed sample of {num(t.pooled_trials[0].diagnostic_n)} records. Adjusted Rand agreement compares seeds 42 and 43 across the full dataset.</small>
 <Table columns={['Groups','Silhouette','Seed agreement']} rows={t.pooled_trials.map(r=>[r.k,r.silhouette.toFixed(3),r.stability.toFixed(3)])}/>
 <Table columns={['Cluster','Records','Share','Most frequent terms (counts)']} rows={sorted(t.pooled_clusters.filter(x=>x.k===+k),x=>x.n).map(x=>[x.cluster,num(x.n),pct(x.n,c.retained),x.terms])}/>
 <small>Clusters describe recurring language. They can contain both resumes and job ads. Group labels are arbitrary.</small></article>
 <article><h2>Posting dates in the combined sample</h2><small>Posting year where known. Undated resumes and records with no usable date appear under Unknown.</small>
 {t.combined_years.map(x=><Bar key={x.year} label={x.year} value={x.n} max={c.retained} text={num(x.n)+' · '+pct(x.n,c.retained)}/>)}
 <p>Uneven coverage and different sampling periods prevent inferring changes in employment from these totals.</p></article></>
}



