from .resume_stats import ResumeStats
from .catalog import *
from .features import skills
from functools import lru_cache
from pydantic import BaseModel,ConfigDict,Field

class Profile(BaseModel):
    model_config=ConfigDict(extra='forbid',str_max_length=4000)
    skills:str=''
    education:str=''
    field:str=''
    proficiency:str=''
    projects:str=''
    courses:str=''
    certifications:str=''
    experience:str=''
    internships:str=''
    interests:str=''
    market:str=Field(default='',pattern='^(US|India)?$')
    remote:bool=False
    hypothetical:list[str]=Field(default_factory=list,max_length=15)
    role:str=''

def percentile(value,cohort):
    if len(cohort)<cfg['min_cohort']: return None
    return 100*(sum(x<value for x in cohort)+.5*cohort.count(value))/len(cohort)

def score(weights,known,evidence):
    total=sum(weights.values())
    s=sum(v for k,v in weights.items() if k in known)/total
    e=sum(v for k,v in weights.items() if k in evidence)/total if evidence else None
    value=(s*cfg['skill']+e*cfg['evidence'])/(cfg['skill']+cfg['evidence']) if e is not None else s
    return dict(fit=round(100*value,1),skill=round(100*s,1),evidence=None if e is None else round(100*e,1),semantic=None,entry=None)

def benchmark(value,cohort=()):
    return dict(n=len(cohort),percentile=percentile(value,list(cohort)),minimum=cfg['min_cohort'],reason='Reference resumes lack verified comparable experience. No applicant percentile available.')

class Engine:
    def __init__(self,out):
        self.out=out
        self.pair_counts={}
        self.term_counts={}
        self.corpus_size=0
        if (out/'joint.json').exists():
            joint=read(out/'joint.json')
            self.corpus_size=joint['corpus'][0]['retained']
            self.term_counts={r['skill']:r['count'] for r in joint['combined_skills']}
            self.pair_counts={(r['first'],r['second']):r['count'] for r in joint['combined_pairs']}
        require(self.corpus_size and self.term_counts, 'Run joint analysis before serving')
        self.stats=ResumeStats(read(out/'stats.json'),self.term_counts,self.corpus_size)
        self.views=read(out/'views.json')
        self.jobs={k:v[1] for k,v in self.filtered().items()}

    @lru_cache(maxsize=6)
    def filtered(self,market='',remote=False):
        view=self.views[market+str(int(remote))]
        return {title:(card,[dict(skills=skills,requirements=req)
                for skills,req,n in patterns for _ in range(n)])
                for title,(card,patterns) in view.items()}

    def candidates(self,p,known,evidence,interests):
        result=[]
        for title,(c,jobs) in self.filtered(p.market,p.remote).items():
            if p.role and title!=p.role: continue
            w=self.stats.adjust(title,c['weights'])
            matched=[s for s in w if s in known]
            if not (set(matched)-generic): continue
            current=score(w,known,evidence)
            posting_only=score(c['weights'],known,evidence)['fit']
            result.append(dict(c,weights=w,current=current,posting_only=posting_only,
                               reference=self.stats.evidence(title,w),matched=matched,
                               missing=[s for s in w if s not in known],
                               interest=len(interests&w.keys()),
                               confidence='Preliminary' if len(matched)<2 or len(jobs)<10 else 'Unvalidated estimate',
                               benchmark=benchmark(current['fit'])))
        result.sort(key=lambda c:(-c['current']['fit'],-c['interest'],-c['n'],c['title']))
        return result

    def joint_evidence(self,known,term):
        # Rank terms for review using observed co-occurrence, never an eligibility rule.
        links=[]
        for other in sorted(known):
            denominator=self.term_counts.get(other,0)
            count=self.pair_counts.get(tuple(sorted((term,other))),0)
            if count and denominator>=30:
                links.append(dict(skill=other,n=denominator,count=count,rate=round(100*count/denominator,2)))
        return dict(records=self.corpus_size,mentions=self.term_counts.get(term,0),
                    association=round(sum(x['rate'] for x in links),3),
                    strongest=max(links,key=lambda r:r['rate'],default=None))

    def rank(self,p):
        evidence=set(skills(', '.join([p.projects,p.courses,p.certifications,p.experience,p.internships])))
        known=set(skills(p.skills))|evidence
        added=set(skills(', '.join(p.hypothetical)))-known
        interests=set(skills(p.interests))
        result=self.candidates(p,known,evidence,interests)
        future=self.candidates(p,known|added,evidence,interests) if added else result
        reference=self.stats.compare(known)
        for family in reference['categories']:
            family['related']=[c['title'] for c in result if c['reference']['family']==family['family'] and len(set(c['matched'])-generic)>=2][:4]
        for c in result[:5]:
            title=c['title']

            jobs=self.filtered(p.market,p.remote)[title][1]
            c['required']={s:sum(j['requirements'].get(s)=='required' for j in jobs)
                           for s in c['weights']}
            c['supported']=sorted(evidence.intersection(c['matched']))
            posting_weights=[self.stats.adjust(title,{
                s:{'required':1.5,'preferred':1.2}.get(j['requirements'].get(s),1)*(.35 if s in generic else 1)
                for s in j['skills']}) for j in jobs]
            def count(extra):
                return sum(score(w,known|extra,evidence)['fit']>=cfg['threshold'] for w in posting_weights)
            base=count(set())
            c.update(current_jobs=base,simulated_jobs=count(added),threshold=cfg['threshold'],
                     simulated=score(c['weights'],known|added,evidence))
            family=c['reference']['family']
            roadmap=[]
            for s in c['missing']:
                roadmap.append(dict(skill=s,combined=self.joint_evidence(known,s),gain=count({s})-base,demand=c['counts'][s],
                    family_count=self.stats.by_family[family][s] if family else None,
                    fit_gain=round(score(c['weights'],known|{s},evidence)['fit']-c['current']['fit'],1)))
            c['roadmap']=sorted(roadmap,key=lambda a:(-a['gain'],-a['fit_gain'],-a['combined']['association'],-a['demand'],a['skill']))
        return dict(roles=result[:5],recognized=sorted(known),hypothetical=sorted(added),
                    reference=reference,simulated_reference=self.stats.compare(known|added) if added else None,
                    simulated_roles=[dict(title=c['title'],fit=c['current']['fit']) for c in future[:5]] if added else [],
                    warning='Compatibility only. Verify education, experience and licensing requirements independently. Semantic and eligibility components unavailable.')




