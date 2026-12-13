import React,{useState} from 'react'
import {atlas} from './atlas'
import {market} from './market'

const places=Object.entries(atlas).sort((a,b)=>a[1].name.localeCompare(b[1].name))
const tones=['#d7eee8','#9dd7c8','#52b499','#15836f','#10584e','#073733']
export default function WorldMap(){
 const [metric,setMetric]=useState<'u'|'e'>('u')
 const [year,setYear]=useState(2025)
 const [country,setCountry]=useState('IND')
 const [hover,preview]=useState('')
 const [zoom,scale]=useState(1)
 const unemployment=metric==='u'
 const indicator=unemployment?'SL.UEM.TOTL.ZS':'SL.EMP.TOTL.SP.ZS'
 const world:Record<string,number>=market.world[indicator]
 const breaks=unemployment?[2,4,6,8,12]:[40,50,55,60,65]
 const focus=atlas[hover||country]
 const value=focus[metric][year]
 const pct=(v:number)=>v==null?'No data':v.toFixed(2)+'%'
 const color=(v:number)=>v==null?'#d4d9dc':tones[breaks.filter(b=>v>=b).length]
 return <article className="atlas" id="world">
 <div className="row"><h2>Global job market</h2>
 {(['u','e'] as const).map(m=><button key={m} aria-pressed={metric===m} onClick={()=>setMetric(m)}>{m==='u'?'Unemployment':'Employment'}</button>)}</div>
 <p>{unemployment?'Unemployed people as a share of the labor force':'Employed people as a share of the population aged 15+'} · Modeled ILO estimates</p>
 <div className="mapgrid"><div>
 <div className="row"><button aria-label="Zoom out" disabled={zoom===1} onClick={()=>scale(zoom-1)}>−</button><button aria-label="Zoom in" disabled={zoom===4} onClick={()=>scale(zoom+1)}>+</button>
 <strong>{year} · World {pct(world[year])}</strong></div>
 <div className="ocean"><svg viewBox="0 0 1080 428" style={{width:zoom*100+'%'}} aria-label="World labor market map" onMouseLeave={()=>preview('')}>
 {places.map(([id,c])=>c.path&&<path key={id} d={c.path} fillRule="evenodd" fill={color(c[metric][year])} stroke={country===id?'#e77423':'white'} strokeWidth={country===id?3:0.75}
 onMouseEnter={()=>preview(id)} onClick={()=>{setCountry(id);preview('')}}><title>{c.name} · {pct(c[metric][year])}</title></path>)}</svg></div>
 <div className="legend">{tones.map((tone,i)=><span key={tone}><b style={{background:tone}}/>{i===0?'Under '+breaks[0]:i===5?breaks[4]+'+':breaks[i-1]+'–'+breaks[i]}%</span>)}<span><b style={{background:'#d4d9dc'}}/>No data</span></div>
 <label>Year · {year}<input type="range" min="2019" max="2025" value={year} onChange={e=>setYear(+e.target.value)}/></label>
 </div><aside><label>Country or economy<select value={country} onChange={e=>setCountry(e.target.value)}>{places.map(([id,c])=><option key={id} value={id}>{c.name}</option>)}</select></label>
 <h3>{focus.name} · {year}</h3><div className="bigpct">{pct(value)}</div>
 <small>{value==null?'Estimate unavailable':Math.abs(value-world[year]).toFixed(2)+' percentage points '+(value>=world[year]?'above':'below')+' world'}</small>
 {Object.keys(world).map(y=><button key={y} className="yearbar" aria-pressed={+y===year} onClick={()=>setYear(+y)}>
 {y}<span style={{width:100*(focus[metric][y]||0)/Math.max(1,...Object.values(focus[metric]))+'%'}}/>{pct(focus[metric][y])}</button>)}
 </aside></div>
 <small>Select a country on the map or from the list. Zoom and scroll for smaller regions. <a href={'https://data.worldbank.org/indicator/'+indicator} target="_blank" rel="noreferrer">World Bank ↗</a> · <a href="https://www.naturalearthdata.com/" target="_blank" rel="noreferrer">Natural Earth boundaries ↗</a></small>
 </article>
}
