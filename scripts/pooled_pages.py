"""Main findings from the concatenated corpus. Render using the report's HTML components."""
def render(joint, page, bars, table, takeaway, legend, pct, chunks):
    f=joint['corpus'][0]
    n=f['retained']
    freq=joint['combined_skills']
    pairs=joint['combined_pairs']
    baseline,model=joint['masked_test']
    source=f'Combined study · {n:,} records · Kaggle resumes (undated) and historical LinkedIn and Naukri ads'
    page('Combined study / v3','Skills across resumes and job postings',
         'A single analysis of three datasets, followed by a closer look at early careers.',f"""
    <div class="metrics"><div><b>{f['input']:,}</b>rows combined</div><div><b>{n:,}</b>records analyzed</div><div><b>{f['vocabulary']}</b>distinct skill terms</div></div>
    <h3>What appears most often?</h3>
    <p>{freq[0]['skill']} leads the combined sample with {freq[0]['count']:,} mentions in distinct records ({freq[0]['percent']:.1f}%). {freq[1]['skill']} follows at {freq[1]['percent']:.1f}%.</p>
    <h3>What tends to appear together?</h3>
    <p>{pairs[0]['first']} and {pairs[0]['second'].lower()} occur together in {pairs[0]['count']:,} records. In a held-out test, a model using skill combinations recovered a hidden term in its top five {model['top5']:.1f}% of the time.</p>
    <h3>Whose vocabulary does this reflect?</h3>
    <p>Every retained record carries the same weight. Job ads account for {pct(f['jobs'],n)} of the total, so the results mostly describe employer language. Only {f['resumes']:,} records are resumes.</p>
    <small>Sections A–C present the full corpus. Sections 02–14 examine the career sample, role evidence, pay, category evaluation and scoring.</small>""")
    page('A / Combined sample','From raw rows to one cleaned dataset',
         'We aligned the columns and concatenated the three tables before cleaning. One set of duplicate checks covered the full table.',
         table('Stage|Records|Share of input',[[label,f"{f[key]:,}",pct(f[key],f['input'])] for label,key in [
           ('Input rows','input'),('Short or missing','short_or_missing'),('No recognized terms','no_features'),
           ('Exact duplicate exclusions','exact'),('Near duplicate exclusions','near'),('Retained','retained')]])+
         f"""<p>The shared index linked {f['across_sources']:,} duplicates to a record from another source. Normalized wording, employer and job title define job identity. The near-match search uses a limited set of candidate pairs and can miss overlaps.</p>"""+
         bars('Most common skill mentions',[(s['skill'],s['count'],f"{s['count']:,} · {s['percent']:.1f}%") for s in freq[:8]],n,source+'. Bars run from 0 to 100%. A term counts once per record.')+
         takeaway(f"The median record has {f['median_skills']:.0f} recognized terms. The middle half have {f['p25']:.0f} to {f['p75']:.0f}. The career explorer draws on {f['career_sample']:,} of these records, keeping resumes and postings that meet its entry-level rules."))
    page('B / Combined patterns','Which terms help recover a missing skill?',
         'A frequent pair is useful context. Lift measures how often the terms co-occur relative to what their separate frequencies predict.',
         table('Pair|Both|Share|Given first term|Lift',[[s['first']+' + '+s['second'],f"{s['count']:,}",f"{s['percent']:.1f}%",f"{s['conditional']:.1f}%",f"{s['lift']:.2f}×"] for s in pairs[:8]])+
         legend(source+'. The fourth column gives the share of records with the first term that also include the second.')+
         '<h3>One test across all document types</h3>'+
         f"""<p>We assigned identical skill sets to the same split. The training pool contains {model['training']:,} records. Of {model['held_out']:,} held-out records, {model['eligible']:,} have at least three skills. For each eligible record we hid one term and ranked the remaining candidate terms.</p>"""+
         table('Method|First guess|Top five|Top-five hits',[[r['method'],f"{r['top1']:.1f}%",f"{r['top5']:.1f}%",f"{r['hits']:,}"] for r in [baseline,model]])+
         '<p>The baseline orders unseen terms by training frequency. The co-occurrence method sums the training probability of each candidate given each visible skill. Both exclude terms already visible.</p>'+
         takeaway(f"The difference in top-five recovery was {model['top5']-baseline['top5']:+.1f} percentage points. This measures recovery of an observed term. It cannot establish that learning it improves hiring prospects."))
    page('C / Combined clusters','How the records group by skill language',
         f"MiniLM encoded {chunks:,} chunks across all {n:,} documents. We averaged normalized chunk vectors for each record and fit one clustering model per candidate group count.",
         table('Groups|Silhouette|Seed agreement',[[r['k'],r['silhouette'],r['stability']] for r in joint['pooled_trials']])+
         legend(source+'. Mini-batch k-means, seeds 42 and 43. Cosine silhouette uses a fixed random sample of 3,000. Adjusted Rand agreement uses every document.')+
         '<h3>Eight-group view</h3>'+
         table('Group|Records|Frequent terms and record counts',[[r['cluster'],f"{r['n']:,}",r['terms']] for r in sorted(joint['pooled_clusters'],key=lambda v:-v['n']) if r['k']==8],'tight')+
         '<p>Group numbers are arbitrary. Each row lists the four terms with the most mentions in that cluster. A single group may include both resumes and postings.</p>'+
         takeaway('A shared vector space allows like-for-like comparisons of skill terms. Document length, occupational mix and formulaic language can also influence clusters. The following sections use narrower samples when a question needs a resume label or an entry-level posting.'))

