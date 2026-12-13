"""Compare fixed synthetic probes. This is a sensitivity check, not a quality metric."""
from application.backend.main import engine, Profile
from src.common import save
probes=['Python, SQL, Statistics, Excel','SQL, Tableau, Power BI','JavaScript, HTML, CSS, React',
        'Java, Python, Git','Accounting, Excel, QuickBooks','Sales, Negotiation, CRM',
        'Recruitment, Sourcing, Onboarding','Nursing, Patient care, Communication',
        'Photoshop, Illustrator, Graphic design','AutoCAD, Engineering, Construction',
        'Marketing, Social media, SEO','Teaching, Lesson planning, Classroom management']
rows=[]
for profile in probes:
    p=Profile(skills=profile)
    candidates=engine.candidates(p,set(engine.rank(p)['recognized']),set(),set())
    before=sorted(candidates,key=lambda c:(-c['posting_only'],-c['n'],c['title']))
    rows.append(dict(profile=profile,before=[(c['title'],c['posting_only']) for c in before[:5]],
                     after=[(c['title'],c['current']['fit']) for c in candidates[:5]]))
save('reports/ranking_comparison.json',rows)
for r in rows:
    print(r['profile'],r['before'][:1],r['after'][:1])
print('Order changes',sum([x[0] for x in r['before']]!=[x[0] for x in r['after']] for r in rows))

