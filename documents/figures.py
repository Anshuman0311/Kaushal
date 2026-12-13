import json,os
from pathlib import Path
os.environ['MPLCONFIGDIR']=str(Path('figures/.cache').resolve())
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':14,'text.color':'#123e41','axes.labelcolor':'#123e41','xtick.color':'#123e41','ytick.color':'#123e41'})
d=json.loads(Path('../data/processed/v3/joint.json').read_text())
r=json.loads(Path('../tests/expected.json').read_text(encoding='utf8'))[1][1]['roles']
def bars(name,labels,values,suffix='',color='#097665'):
 fig,ax=plt.subplots(figsize=(9,4.8),layout='constrained')
 b=ax.barh(labels,values,color=[color]+['#58998e']*(len(values)-1),height=.61)
 ax.invert_yaxis()
 ax.bar_label(b,labels=[f'{x:,.2f}%' if suffix else f'{x:,}' for x in values],padding=9)
 ax.set_xlim(0,max(values)*1.3)
 ax.set_xticks([])
 ax.tick_params(length=0,pad=10)
 ax.spines[:].set_visible(False)
 fig.savefig('figures/'+name+'.png',dpi=180)
bars('skills',[a['skill'] for a in d['combined_skills'][:7]],[a['percent'] for a in d['combined_skills'][:7]],'%')
bars('fit',[a['title'] for a in r],[a['current']['fit'] for a in r],'%')
bars('clean',['Exact duplicates','Near duplicates','No tracked skill','Short or missing'],[12562,7445,4773,72])
bars('source',['LinkedIn ads','Naukri ads','Resumes'],[99538,21467,2476])
bars('test',['Co-occurrence, top 5','Frequency, top 5','Co-occurrence, top 1','Frequency, top 1'],[46.554,35.451,17.835,14.005],'%')
data=lambda n:json.loads(Path('../application/frontend/'+n+'.ts').read_text(encoding='utf8').split(' = ',1)[1])
fig,axes=plt.subplots(2,1,figsize=(9,5.6),layout='constrained')
for ax,series,label in zip(axes,[data('national')['estimates']['Data Analyst']['pay'],data('us')['roles']['Data Analyst']['history']],['India, INR thousands','United States, USD thousands']):
 years=sorted(series)
 ax.plot(range(len(years)),[series[y]/1000 for y in years],color='#097665',marker='o',ms=5,lw=2)
 ax.set_title(label,loc='left',fontsize=14)
 ax.spines[:].set_visible(False)
 ax.grid(axis='y',alpha=.25)
 step=1 if len(years)<10 else 4
 ax.set_xticks(range(0,len(years),step),years[::step],fontsize=10)
fig.savefig('figures/pay.png',dpi=180)
