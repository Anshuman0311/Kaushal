"""Build anonymous, version-bound reference statistics once at startup."""
from collections import Counter, defaultdict
from itertools import combinations
from math import log2
from .common import read, require
from .catalog import cfg, generic


class ResumeStats:
    def __init__(self, rows, pooled_counts=None, pooled_total=0):
        self.total = 0
        self.counts = Counter()
        self.sizes = Counter()
        self.by_family = defaultdict(Counter)
        self.pairs = Counter()
        if isinstance(rows,dict):
            self.total=rows['total']
            self.counts.update(rows['counts'])
            self.sizes.update(rows['sizes'])
            for family,counts in rows['by_family'].items():
                self.by_family[family].update(counts)
            self.pairs.update({(a,b):n for a,b,n in rows['pairs']})
        else:
            ids = set()
            for row in rows:
                if row['kind'] != 'resume':
                    continue
                require(row['id'] not in ids and row['source']=='kaggle_resume', 'Unexpected reference record')
                ids.add(row['id'])
                family = row['role']
                terms = sorted(set(row['skills']))
                self.total += 1
                self.counts.update(terms)
                self.sizes[family] += 1
                self.by_family[family].update(terms)
                self.pairs.update(combinations(terms, 2))
        require(self.total >= cfg['min_cohort'], 'Insufficient reference data')
        self.pooled_total=pooled_total
        self.pooled_counts=pooled_counts or {}
        require(pooled_total>=self.total and all(self.pooled_counts.get(k,0)>=n for k,n in self.counts.items())
                and all(0 < n <= pooled_total for n in self.pooled_counts.values()), 'Invalid combined frequencies')
        self.mapping = {}
        for family, titles in read('config/role_families.json').items():
            for title in titles:
                require(title not in self.mapping, 'Ambiguous family')
                if self.sizes[family] >= cfg['min_cohort']:
                    self.mapping[title] = family
        self.prototypes = {}
        for family, n in self.sizes.items():
            if n >= cfg['min_cohort']:
                self.prototypes[family] = {
                    s: min(3,log2(count*self.total/(n*self.counts[s]))) for s, count in self.by_family[family].items()
                    if s not in generic and count >= 5 and count*self.total >= 1.25*n*self.counts[s]
                }

    def excess(self, skill, family):
        if not family or self.by_family[family][skill] < 5:
            return 0
        return max(0, self.by_family[family][skill]/self.sizes[family] - self.counts[skill]/self.total)

    def factor(self, title, skill):
        # Bounded change to a posting-derived weight. Never introduce a new requirement.
        common = self.pooled_counts.get(skill,0)/self.pooled_total
        return 1 - cfg['common_discount']*common + cfg['family_boost']*self.excess(skill,self.mapping.get(title))

    def adjust(self, title, weights):
        return {s: v*self.factor(title,s) for s,v in weights.items()}

    def evidence(self, title, weights):
        family=self.mapping.get(title)
        return dict(family=family, n=self.sizes[family], total=self.total, combined_total=self.pooled_total, terms=[
            dict(skill=s, combined=self.pooled_counts.get(s,0), overall=self.counts[s],
                 family_count=self.by_family[family][s] if family else None,
                 factor=round(self.factor(title,s),3)) for s in weights])

    def compare(self, known):
        terms=sorted((known-generic) & self.counts.keys())
        categories=[]
        if len(terms)>=2:
            for family, vector in self.prototypes.items():
                overlap=sorted(set(terms)&vector.keys(),key=lambda s:(-vector[s],s))
                if len(overlap)<2:
                    continue
                similarity=sum(vector[s] for s in overlap)/(3*len(terms))
                categories.append(dict(family=family,n=self.sizes[family],similarity=round(similarity,4),
                    shared=[dict(skill=s,count=self.by_family[family][s],overall=self.counts[s]) for s in overlap[:4]]))
        categories.sort(key=lambda c:(-c['similarity'],c['family']))
        pairs=sorted(((self.pairs[p],p) for p in combinations(terms,2) if self.pairs[p]>=5),key=lambda x:(-x[0],x[1]))
        return dict(total=self.total,source='Kaggle Resume Dataset',period='unknown',
                    categories=categories[:3],pairs=[dict(skills=p,count=n) for n,p in pairs[:3]])


